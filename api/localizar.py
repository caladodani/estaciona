#!/usr/bin/env python3
"""
Logica geografica da app: dada uma coordenada (lat, lon), descobre em que zona
de estacionamento de Lisboa ela cai e devolve uma resposta pronta para a app.

Usa Python puro (sem bibliotecas extra). O ficheiro de zonas e gerado pela
Etapa 2 (dados/descarregar_zonas.py).
"""
import json
import threading
from pathlib import Path

import geo   # simplificacao de geometria (mesmo diretorio api/)

CAMINHO_DADOS = Path(__file__).resolve().parent.parent / "dados"

# Cache em memoria: lista de (bbox, feature). O bbox (caixa min/max) e' pre-calculado
# uma vez para podermos saltar rapidamente zonas longe do ponto antes do ray-casting.
_ZONAS = None
# Serializa o 1.º carregamento: sem isto, um pedido concorrente podia ver _ZONAS
# ja' nao-None mas ainda a meio do preenchimento (lista vazia/parcial -> "sem zona").
_ZONAS_LOCK = threading.Lock()

# Conectores que ficam em minuscula ao "embelezar" um slug (ex: Vila Nova de Gaia).
_CONECTORES = {"de", "da", "do", "das", "dos", "e"}

# Cache de cidades() (mesmo padrao de _ZONAS): evita re-globar o disco em
# cada pedido a /cidades ou cada miss em _slugs_cobertos().
_CIDADES = None
_CIDADES_LOCK = threading.Lock()


def carregar():
    """Le todos os ficheiros de zonas (zonas_*.geojson) uma vez e junta-os em memoria.

    Cada cidade tem o seu ficheiro (zonas_lisboa.geojson, zonas_marinha_grande.geojson, ...);
    basta acrescentar um novo ficheiro para a app passar a cobrir essa cidade.
    Guarda (bbox, feature) para o pre-filtro por caixa em localizar().
    """
    global _ZONAS
    if _ZONAS is None:
        with _ZONAS_LOCK:
            if _ZONAS is None:                            # double-check dentro do lock
                zonas = []
                for ficheiro in sorted(CAMINHO_DADOS.glob("zonas_*.geojson")):
                    try:
                        dados = json.loads(ficheiro.read_text(encoding="utf-8"))
                    except (OSError, ValueError):
                        continue                          # ficheiro corrompido/ilegivel — ignora
                    for feat in dados.get("features", []):   # ficheiro sem "features" nao rebenta
                        try:
                            zonas.append((geo.bbox(feat["geometry"]), feat))
                        except (KeyError, ValueError, TypeError):
                            continue                      # feature sem geometria valida — ignora
                _ZONAS = zonas                            # publica so' quando ja' esta' completo
    return _ZONAS


def _nome_bonito(slug):
    """'vila_nova_de_gaia' -> 'Vila Nova de Gaia'; 'montemor-o-velho' -> 'Montemor-o-Velho'."""
    def cap_hifen(tok):
        return "-".join(s if s in _CONECTORES else s.capitalize() for s in tok.split("-"))
    palavras = slug.replace("_", " ").split()
    return " ".join(
        p if (i > 0 and p in _CONECTORES) else cap_hifen(p)
        for i, p in enumerate(palavras)
    )


def cidades():
    """Lista das cidades cobertas, deduzida dos ficheiros zonas_<cidade>.geojson.

    Acrescentar um novo ficheiro de cidade faz com que ela apareca aqui (e na app)
    automaticamente — nao e preciso editar mais nada (so' lido uma vez por processo).
    """
    global _CIDADES
    if _CIDADES is None:
        with _CIDADES_LOCK:
            if _CIDADES is None:
                _CIDADES = [_nome_bonito(f.stem[len("zonas_"):])
                            for f in sorted(CAMINHO_DADOS.glob("zonas_*.geojson"))]
    return _CIDADES


def _ponto_no_anel(lon, lat, anel):
    """Algoritmo 'ray casting': diz se o ponto esta dentro de um anel de pontos.

    Lanca um raio horizontal e conta cruzamentos com as arestas. A guarda
    `(yi > lat) != (yj > lat)` garante que a aresta cruza a latitude do ponto —
    e, de caminho, que `yj != yi`, pelo que a divisao seguinte nunca e por zero.
    """
    dentro = False
    n = len(anel)
    j = n - 1
    for i in range(n):
        xi, yi = anel[i][0], anel[i][1]
        xj, yj = anel[j][0], anel[j][1]
        if ((yi > lat) != (yj > lat)) and \
           (lon < (xj - xi) * (lat - yi) / (yj - yi) + xi):
            dentro = not dentro
        j = i
    return dentro


def _ponto_no_poligono(lon, lat, poligono):
    # poligono[0] = contorno exterior; restantes = buracos
    if not _ponto_no_anel(lon, lat, poligono[0]):
        return False
    for buraco in poligono[1:]:
        if _ponto_no_anel(lon, lat, buraco):
            return False
    return True


# Memoria de geometrias simplificadas: (id do objeto feature, tolerancia) -> geom.
# id(z) e' seguro aqui porque _ZONAS guarda as mesmas referencias de feature
# durante toda a vida do processo (nunca sao recriadas nem recolhidas pelo GC).
_SIMPL_CACHE = {}


def zonas_em_bbox(minlon, minlat, maxlon, maxlat, tol=0.0, limite=3000):
    """FeatureCollection com as zonas cujo bbox interseta a caixa do viewport.

    Reutiliza o bbox pre-calculado em carregar() (so um teste de caixas por zona).
    tol>0 -> simplifica a geometria de cada zona (payload mais pequeno no mapa).
    """
    feats = []
    for (x0, y0, x1, y1), z in carregar():
        if x1 < minlon or x0 > maxlon or y1 < minlat or y0 > maxlat:
            continue                                   # caixas nao se intersetam
        chave = (id(z), tol)
        if chave in _SIMPL_CACHE:
            g = _SIMPL_CACHE[chave]
        else:
            g = geo.simplificar_geom(z["geometry"], tol)
            _SIMPL_CACHE[chave] = g
        if g is None:
            continue
        feats.append({"type": "Feature", "geometry": g, "properties": z["properties"]})
        if len(feats) >= limite:
            break
    return {"type": "FeatureCollection", "features": feats}


def localizar(lat, lon):
    """Devolve as propriedades da zona que contem o ponto, ou None."""
    for (x0, y0, x1, y1), z in carregar():
        if not (x0 <= lon <= x1 and y0 <= lat <= y1):   # pre-filtro por bbox (barato)
            continue
        g = z["geometry"]
        if g["type"] == "Point":
            continue                                      # sem area: nunca "contem" um ponto
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poligono in polys:
            if _ponto_no_poligono(lon, lat, poligono):
                return z["properties"]
    return None


def _slugs_cobertos():
    """Slugs das cidades que ja temos, normalizados como em pedidos.slugify
    (minusculas, sem acentos, espacos->_) para casar com o reverse-geocode."""
    import pedidos
    return {pedidos.slugify(c) for c in cidades()}


def resposta(lat, lon):
    """Resposta pronta para a app (dicionario que vira JSON)."""
    p = localizar(lat, lon)
    if p is None:
        # Sem zona aqui. Sera concelho coberto (mesmo livre) ou ainda nao mapeado?
        import pedidos  # import tardio: evita ciclo (pedidos importa deste modulo)
        c = pedidos.resolver_concelho(lat, lon)
        if c is None:
            return {"pago": False, "categoria": "livre",
                    "mensagem": "Estacionamento livre (fora de Portugal continental?)"}
        if c["slug"].replace("-", "_") in _slugs_cobertos():
            return {"pago": False, "categoria": "livre", "concelho": c["concelho"],
                    "mensagem": f"Sem zona paga aqui ({c['concelho']})"}
        # Concelho real mas ainda sem dados — registar pedido e dizer ao user.
        pedidos.registar_pedido(c["concelho"], c["slug"], lat, lon)
        return {"pago": None, "categoria": "nao_mapeado", "concelho": c["concelho"],
                "mensagem": f"{c['concelho']} ainda não está mapeado — pedido registado."}
    if p["categoria"] == "pago":
        # tarifa/horario podem nao existir (ex: dados OSM da Marinha Grande) — so se conhecidos
        detalhes = []
        if p.get("tarifa"):
            detalhes.append(f"tarifa {p['tarifa']}")
        if p.get("horario"):
            detalhes.append(p["horario"])
        msg = "Pago" + (" — " + " · ".join(detalhes) if detalhes else " (sem tarifa/horario conhecidos)")
        return {"pago": True, "categoria": "pago",
                "tarifa": p.get("tarifa"), "horario": p.get("horario"), "tipo": p.get("tipo"),
                "mensagem": msg}
    if p["categoria"] == "residentes":
        horario = p.get("horario") or ""
        return {"pago": False, "categoria": "residentes",
                "horario": horario, "tipo": p.get("tipo"),
                "mensagem": f"Reservado a residentes ({horario})".replace(" ()", "")}
    return {"pago": None, "categoria": "outro", "mensagem": str(p)}
