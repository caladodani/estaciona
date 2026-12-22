#!/usr/bin/env python3
"""
osm_zonas.py — ENGINE GENERICO de recolha de estacionamento tarifado a partir do
OpenStreetMap (Overpass), partilhado por todas as cidades cujo padrao encaixa em:

    parques fee=yes (poligonos reais)
  + buffer do EIXO das ruas com parquimetro
  + pracas/largos de parque (dupla prova)   [opcional]
  + recorte pela fronteira do concelho       [opcional]
  + escrita atomica (.tmp.{pid} + os.replace)

Extraido e generalizado das implementacoes canonicas validadas
descarregar_alcobaca.py e descarregar_leiria.py. So biblioteca-padrao (urllib).

A configuracao de cada cidade vive em cidades_osm.py (dict CIDADES). Para correr
uma cidade:
    from osm_zonas import correr_cidade
    from cidades_osm import CIDADES
    correr_cidade(CIDADES["leiria"])

================================================================================
§2B — GEOMETRIA: 1 FEATURE POR RUA NOMEADA (costurar ways + 1 poligono/troco)
================================================================================
O codigo de referencia emitia UM retangulo Polygon POR CADA ARESTA da polyline
da rua (id "osm-way-{eid}-buf{i}"), o que enchia o mapa de dezenas de
quadradinhos encostados ao longo da mesma rua. Uma rua longa partida em N ways
OSM gerava ainda varios poligonos encostados, um por way.

features_buffer_eixo implementa agora 1 Feature por RUA NOMEADA:

  1. Cada parquimetro e snapado (SNAP_M) a via (way OSM) mais proxima.
  2. Todas as ways com >=1 parquimetro snapado sao AGRUPADAS pelo nome da rua.
  3. Para cada nome, as ways sao encadeadas por costurar_segmentos() em uma ou
     mais cadeias continuas (ways contiguas formam 1 polyline; pedacos
     desligados ficam em cadeias separadas).
  4. Ao longo de cada cadeia, determinam-se as ARESTAS COBERTAS (cujo ponto
     medio esta a <= ALCANCE_M, medido ao longo do eixo, de algum parquimetro
     snapado a essa rua). Arestas contiguas formam um TROCO.
  5. Cada troco contiguo e bufferizado de UMA SO VEZ por _buffer_polyline()
     (offset lateral BUFFER_M com junta miter); resulta UM anel unico por troco.
  6. Todos os aneis da rua sao emitidos como 1 Feature: Polygon (1 anel) ou
     MultiPolygon (varios trocos/cadeias). Id estavel: "osm-rua-{slug-do-nome}".
  7. Rua reta -> 1 poligono; rua com curva -> 1 poligono que segue a curva;
     rua com gap de cobertura -> MultiPolygon; rua partida em N ways -> 1 Feature.

A antiga _buffer_aresta (retangulo por aresta) foi SUBSTITUIDA por
_buffer_polyline(pts_troco, buffer_m) que devolve 1 anel para o troco inteiro.

================================================================================
Schema de saida (properties de cada Feature):
    {id, tarifa, horario, tipo, produto, categoria, fonte}
    categoria in {pago, residentes, outro}
================================================================================
"""

import json
import math
import collections
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path
from os import replace as _os_replace, getpid as _getpid

# ---------------------------------------------------------------------------
# Constantes globais
# ---------------------------------------------------------------------------

# Espelhos do Overpass; tenta por ordem se algum estiver em baixo/timeout.
OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]

PASTA = Path(__file__).resolve().parent
CONCELHOS = PASTA / "concelhos_pt.geojson"

# Junta miter: limite de alongamento da ponta nas dobras (evita pontas gigantes
# em curvas fechadas). Igual ao usado em descarregar_marinha_grande / guarda.
MITER_LIMIT = 3.0


# ===========================================================================
# 1. REDE — Overpass
# ===========================================================================
def pedir_overpass(query, destino):
    """Faz o pedido Overpass (tenta os espelhos OVERPASS_URLS por ordem) e guarda
    o JSON cru em `destino` de forma ATOMICA (.tmp.{pid} + os.replace).

    Levanta RuntimeError se todos os espelhos falharem ou devolverem nao-JSON
    (Overpass devolve por vezes HTML de rate-limit com HTTP 200)."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    data = urllib.parse.urlencode({"data": query}).encode()
    ultimo = None
    for url in OVERPASS_URLS:
        try:
            req = urllib.request.Request(
                url, data=data, headers={"User-Agent": "estaciona-pt/0.1"},
            )
            with urllib.request.urlopen(req, timeout=240) as r:
                corpo = r.read()
            if corpo.lstrip()[:1] not in (b"{", b"["):
                raise RuntimeError("resposta nao-JSON (rate-limit/erro Overpass)")
            tmp = destino.with_name(destino.name + f".tmp.{_getpid()}")
            tmp.write_bytes(corpo)
            _os_replace(tmp, destino)
            print(f"  guardado em {destino}  ({destino.stat().st_size // 1024} KB)  [{url}]")
            return
        except Exception as e:  # noqa: BLE001 - espelho em baixo/timeout
            ultimo = e
            print(f"  falhou {url}: {e}")
    raise RuntimeError(f"Todos os espelhos Overpass falharam: {ultimo}")


def _bboxes(config):
    """Normaliza config['bbox'] para uma LISTA de bboxes (s,w,n,e).

    Aceita uma unica bbox [s,w,n,e] OU uma lista de bboxes [[s,w,n,e], ...]
    (multi-bbox, ex.: Loures)."""
    bbox = config["bbox"]
    if bbox and isinstance(bbox[0], (list, tuple)):
        return [tuple(b) for b in bbox]
    return [tuple(bbox)]


def construir_query_alvo(config):
    """Query Overpass dos elementos-alvo (parques fee + parquimetros + provas/
    pracas), conforme as `layers` pedidas e as bboxes da cidade."""
    layers = config.get("layers", [])
    poi = config.get("parquimetros_poi", False)
    blocos = []
    for (s, w, n, e) in _bboxes(config):
        bb = f"({s},{w},{n},{e})"
        if "parques_fee" in layers:
            blocos.append(f'  way["amenity"="parking"]["fee"="yes"]{bb};')
            blocos.append(f'  relation["amenity"="parking"]["fee"="yes"]{bb};')
        if "parquimetros_buffer" in layers or poi:
            blocos.append(f'  node["vending"="parking_tickets"]{bb};')
            blocos.append(f'  node["amenity"="vending_machine"]["vending"="parking_tickets"]{bb};')
            blocos.append(f'  node["man_made"="parking_meter"]{bb};')
        if "pracas" in layers:
            blocos.append(f'  node["amenity"="parking_entrance"]{bb};')
            blocos.append(f'  way["place"="square"]{bb};')
            blocos.append(f'  way["highway"="pedestrian"]["area"="yes"]{bb};')
            blocos.append(f'  way["service"="parking_aisle"]{bb};')
    corpo = "\n".join(blocos)
    return f"[out:json][timeout:180];\n(\n{corpo}\n);\nout tags geom;\n"


def construir_query_vias(config):
    """Query Overpass da geometria de todas as highways com nome nas bboxes."""
    blocos = []
    for (s, w, n, e) in _bboxes(config):
        blocos.append(f'  way["highway"]["name"]({s},{w},{n},{e});')
    corpo = "\n".join(blocos)
    return f"[out:json][timeout:180];\n(\n{corpo}\n);\nout tags geom;\n"


def _elementos(raw_path):
    """Le um ficheiro raw Overpass e devolve a lista de elements (dedup por
    (type,id) — necessario quando ha multiplas bboxes que se sobrepoem)."""
    if not raw_path.exists():
        return []
    elements = json.loads(raw_path.read_text(encoding="utf-8")).get("elements", [])
    visto = {}
    for e in elements:
        visto[(e.get("type"), e.get("id"))] = e
    return list(visto.values())


# ===========================================================================
# 2. GEOMETRIA — base
# ===========================================================================
def anel(geom):
    """Lista de pontos do Overpass -> anel [lon, lat] fechado (2D)."""
    a = [[p["lon"], p["lat"]] for p in geom]
    if a and a[0] != a[-1]:
        a.append(a[0])
    return a


def _m_para_graus(lat):
    """(metros->graus) graus de lat por metro, graus de lon por metro a esta lat."""
    dlat = 1.0 / 111320.0
    dlon = 1.0 / (111320.0 * math.cos(math.radians(lat)))
    return dlat, dlon


def proj_local(lat0, lon0, lat, lon):
    """Projecao local plana (metros) a volta de (lat0, lon0). Devolve (x,y)."""
    dlat, dlon = _m_para_graus(lat0)
    return ((lon - lon0) / dlon, (lat - lat0) / dlat)


def dist_ponto_segmento_m(plat, plon, a, b):
    """Distancia (m) do ponto (plat,plon) ao segmento a-b (a,b=(lon,lat)).

    Devolve (distancia_m, t) onde t in [0,1] e o parametro do ponto mais proximo
    ao longo do segmento (util para recortar o troco por abcissa)."""
    ax, ay = proj_local(plat, plon, a[1], a[0])
    bx, by = proj_local(plat, plon, b[1], b[0])
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 < 1e-9:
        return math.hypot(ax, ay), 0.0
    t = -(ax * dx + ay * dy) / L2
    t = max(0.0, min(1.0, t))
    cx, cy = ax + t * dx, ay + t * dy
    return math.hypot(cx, cy), t


def via_dist_min(plat, plon, pts):
    """Menor distancia (m) do ponto a polyline `pts` [(lon,lat),...]."""
    melhor = 1e9
    for i in range(len(pts) - 1):
        d, _ = dist_ponto_segmento_m(plat, plon, pts[i], pts[i + 1])
        if d < melhor:
            melhor = d
    return melhor


def _comprimentos_cumulativos(pts):
    """Distancia acumulada (m) ao longo da polyline em cada vertice."""
    if not pts:
        return []
    cum = [0.0]
    lat0, lon0 = pts[0][1], pts[0][0]   # referencia FIXA
    for i in range(len(pts) - 1):
        ax, ay = proj_local(lat0, lon0, pts[i][1], pts[i][0])
        bx, by = proj_local(lat0, lon0, pts[i + 1][1], pts[i + 1][0])
        cum.append(cum[-1] + math.hypot(bx - ax, by - ay))
    return cum


def _abcissa_parquimetro(plat, plon, pts, cum):
    """Posicao (m) ao longo da via do ponto da via mais proximo do parquimetro."""
    melhor_d, melhor_s = 1e9, 0.0
    for i in range(len(pts) - 1):
        d, t = dist_ponto_segmento_m(plat, plon, pts[i], pts[i + 1])
        if d < melhor_d:
            melhor_d = d
            melhor_s = cum[i] + t * (cum[i + 1] - cum[i])
    return melhor_s


def _buffer_polyline(pts_troco, buffer_m):
    """§2B — Bufferiza a POLYLINE INTEIRA de um troco numa tira de semi-largura
    `buffer_m`, devolvendo UM anel [lon,lat] fechado (nao um retangulo por aresta).

    Algoritmo (em projecao local em metros, referencia = 1.o ponto do troco):
      - normal unitaria de cada segmento;
      - em cada vertice, junta MITER pela normal MEDIA dos segmentos adjacentes,
        com fator de alongamento limitado por MITER_LIMIT (curvas fechadas nao
        criam pontas gigantes); nos extremos usa a normal do unico segmento;
      - lado esquerdo L0..Lk = vertice + normal*buffer_m;
      - lado direito  R0..Rk = vertice - normal*buffer_m;
      - anel = [L0..Lk, Rk..R0, L0].

    Devolve None se o troco tiver < 2 pontos ou o anel < 4 vertices."""
    if len(pts_troco) < 2:
        return None
    lat0, lon0 = pts_troco[0][1], pts_troco[0][0]
    dlat_m, dlon_m = _m_para_graus(lat0)
    # vertices em metros locais
    P = [proj_local(lat0, lon0, lat, lon) for (lon, lat) in pts_troco]
    n = len(P)

    # normais unitarias por segmento
    seg = []
    for i in range(n - 1):
        dx = P[i + 1][0] - P[i][0]
        dy = P[i + 1][1] - P[i][1]
        L = math.hypot(dx, dy)
        seg.append(None if L < 1e-9 else (-dy / L, dx / L))

    # offset (vetor lateral) por vertice
    off = []
    for i in range(n):
        n1 = seg[i - 1] if i - 1 >= 0 else None
        n2 = seg[i] if i < n - 1 else None
        if n1 and n2:
            mx, my = n1[0] + n2[0], n1[1] + n2[1]
            L = math.hypot(mx, my)
            if L < 1e-9:
                # reversao ~180 graus: usa uma das normais, sem alongar
                off.append((n2[0] * buffer_m, n2[1] * buffer_m))
            else:
                mux, muy = mx / L, my / L
                cos_half = mux * n1[0] + muy * n1[1]      # = m . n1
                escala = buffer_m / max(cos_half, 1.0 / MITER_LIMIT)
                off.append((mux * escala, muy * escala))
        elif n2:
            off.append((n2[0] * buffer_m, n2[1] * buffer_m))
        elif n1:
            off.append((n1[0] * buffer_m, n1[1] * buffer_m))
        else:
            off.append((0.0, 0.0))

    esquerda = [(P[i][0] + off[i][0], P[i][1] + off[i][1]) for i in range(n)]
    direita = [(P[i][0] - off[i][0], P[i][1] - off[i][1]) for i in range(n)]
    anel_local = esquerda + direita[::-1]
    anel_local.append(anel_local[0])  # fechar
    if len(anel_local) < 4:
        return None
    # de volta a lon/lat
    return [[lon0 + x * dlon_m, lat0 + y * dlat_m] for (x, y) in anel_local]


def _chave_extremo(p):
    """Chave de comparacao de um ponto (lon,lat) tolerante a ruido de float.
    OSM partilha o MESMO node entre ways adjacentes, logo as coords batem certo;
    arredondar a ~1 cm (7 casas) absorve qualquer ruido residual."""
    return (round(p[0], 7), round(p[1], 7))


def costurar_segmentos(segmentos):
    """Costura uma lista de polylines (cada uma [(lon,lat),...]) em cadeias
    continuas, encadeando segmentos que PARTILHAM um extremo (fim de um == inicio
    de outro, em qualquer orientacao). Uma rua partida em N ways OSM contiguas
    vira 1 polyline; pedacos desligados ficam em cadeias separadas.

    Devolve lista de polylines costuradas (>= 2 pontos cada)."""
    pend = [list(s) for s in segmentos if s and len(s) >= 2]
    cadeias = []
    while pend:
        cur = pend.pop(0)
        mudou = True
        while mudou:
            mudou = False
            ini, fim = _chave_extremo(cur[0]), _chave_extremo(cur[-1])
            for i, s in enumerate(pend):
                s0, s1 = _chave_extremo(s[0]), _chave_extremo(s[-1])
                if fim == s0:          # cur ... -> s ...
                    cur = cur + s[1:]
                elif fim == s1:        # cur ... -> s invertido
                    cur = cur + s[-2::-1]
                elif ini == s1:        # s ... -> cur ...
                    cur = s + cur[1:]
                elif ini == s0:        # s invertido -> cur ...
                    cur = s[::-1] + cur[1:]
                else:
                    continue
                pend.pop(i)
                mudou = True
                break
        cadeias.append(cur)
    return cadeias


def costurar_por_proximidade(cadeias, gap_m):
    """Costura cadeias cujos extremos distam <= gap_m (metros), mesmo sem nó OSM
    partilhado. Útil para ways separadas por rotundas/cruzamentos onde não há nó
    comum mas os extremos ficam a poucos metros um do outro.

    Calcula distâncias em metros com correção cos(lat) (equivalente a proj_local
    mas sem ponto de referência fixo — suficiente para distâncias < 100 m).
    Conservador: o chamador já agrupou por nome antes de chamar esta função,
    pelo que os extremos avaliados pertencem todos à mesma rua curada.

    Reutilizável por qualquer cidade; chame após costurar_segmentos.
    Devolve lista de cadeias (>= 2 pontos cada)."""

    def _dist_m(p1, p2):
        lat_m = (p1[1] + p2[1]) / 2.0
        dlat = (p2[1] - p1[1]) * 111320.0
        dlon = (p2[0] - p1[0]) * 111320.0 * math.cos(math.radians(lat_m))
        return math.hypot(dlat, dlon)

    pend = [list(c) for c in cadeias if c and len(c) >= 2]
    while len(pend) > 1:
        # Procura o par + orientacao com MENOR distancia entre extremos (junta o
        # mais proximo primeiro; evita ligar A->B quando A->C e' mais perto).
        melhor = None  # (dist, i, j, cadeia_juntada)
        for i in range(len(pend)):
            for j in range(i + 1, len(pend)):
                c1, c2 = pend[i], pend[j]
                # 4 orientacoes. NAO se fatia nenhum extremo: ao contrario de
                # costurar_segmentos (no partilhado identico), aqui os extremos
                # so estao PERTO (<= gap_m), logo c2[0] e' um no real da estrada;
                # mante-lo preserva o troco da ponte (rotunda/cruzamento) no buffer.
                cands = (
                    (_dist_m(c1[-1], c2[0]),  c1 + c2),           # c1 fim -> c2 inicio
                    (_dist_m(c1[-1], c2[-1]), c1 + c2[::-1]),     # c1 fim -> c2 fim inv.
                    (_dist_m(c1[0],  c2[-1]), c2 + c1),           # c2 fim -> c1 inicio
                    (_dist_m(c1[0],  c2[0]),  c2[::-1] + c1),     # c2 inicio inv. -> c1
                )
                d, juntada = min(cands, key=lambda t: t[0])
                if d <= gap_m and (melhor is None or d < melhor[0]):
                    melhor = (d, i, j, juntada)
        if melhor is None:
            break
        _d, i, j, juntada = melhor
        pend[i] = juntada
        pend.pop(j)
    return pend


# ===========================================================================
# 3. RECORTE — fronteira do concelho (ponto-em-poligono / ray-casting)
# ===========================================================================
def ponto_no_poligono(lon, lat, anel_):
    """Ray-casting: o ponto (lon,lat) esta dentro do anel [[lon,lat],...]?"""
    dentro = False
    n = len(anel_)
    j = n - 1
    for i in range(n):
        xi, yi = anel_[i][0], anel_[i][1]
        xj, yj = anel_[j][0], anel_[j][1]
        if ((yi > lat) != (yj > lat)) and \
           (lon < (xj - xi) * (lat - yi) / (yj - yi) + xi):
            dentro = not dentro
        j = i
    return dentro


def carregar_limite_concelho(slug):
    """Aneis exteriores do poligono do concelho `slug` (lista de aneis [lon,lat]).

    Le dados/concelhos_pt.geojson; devolve [] se o concelho/ficheiro faltar
    (o chamador desativa o recorte silenciosamente)."""
    if not CONCELHOS.exists():
        return []
    d = json.loads(CONCELHOS.read_text(encoding="utf-8"))
    feats = d.get("features", []) if isinstance(d, dict) else d
    for f in feats:
        p = f.get("properties", {})
        if p.get("slug") == slug:
            g = f["geometry"]
            aneis = []
            if g["type"] == "Polygon":
                aneis.append(g["coordinates"][0])
            elif g["type"] == "MultiPolygon":
                for poly in g["coordinates"]:
                    aneis.append(poly[0])
            return aneis
    return []


def dentro_concelho(lon, lat, aneis):
    """True se (lon,lat) cai dentro de algum anel exterior do concelho."""
    return any(ponto_no_poligono(lon, lat, a) for a in aneis)


def _centroide_anel(anel_):
    xs = [p[0] for p in anel_]
    ys = [p[1] for p in anel_]
    if not xs:
        return (0.0, 0.0)
    return sum(xs) / len(xs), sum(ys) / len(ys)


def _feature_no_concelho(feat, aneis):
    """Aceita a feature se o seu centroide cair dentro do concelho. Sem aneis,
    aceita tudo (recorte desativado)."""
    if not aneis:
        return True
    g = feat["geometry"]
    if g["type"] == "Polygon":
        aneis_feat = [g["coordinates"][0]]
    elif g["type"] == "MultiPolygon":
        # 1 Feature/rua pode ter varios poligonos (troços desligados). Aceita se
        # QUALQUER troço cair dentro do concelho (cada anel testado individualmente).
        aneis_feat = [poly[0] for poly in g["coordinates"]]
    elif g["type"] == "Point":
        lon, lat = g["coordinates"]
        return dentro_concelho(lon, lat, aneis)
    else:
        return True
    return any(
        dentro_concelho(*_centroide_anel(a), aneis) for a in aneis_feat
    )


# ===========================================================================
# 4. FEATURES
# ===========================================================================
def _zona_tag(tags):
    """Etiqueta de zona de um parquimetro (convencao OSM): zone / parking:zone /
    colour. Devolve None se nenhuma existir."""
    return tags.get("zone") or tags.get("parking:zone") or tags.get("colour")


def _categoria_parque(tags):
    if tags.get("access") in ("private", "no", "permit", "customers", "military"):
        return "outro"
    return "pago"


def features_parques(elements, config):
    """Parques/bolsas reais do OSM (poligonos amenity=parking fee=yes) e, quando
    for o caso, relations multipolygon (junta aneis role=outer)."""
    tarifa_def = config.get("tarifa")
    horario_def = config.get("horario")
    feats = []
    for e in elements:
        tags = e.get("tags", {})
        if tags.get("amenity") != "parking":
            continue
        # Re-valida fee=yes: o raw pode conter amenity=parking sem fee (ou fee=no)
        # vindos da query de pracas (place=square/parking_aisle); sem este guard
        # apareciam como pago com fonte "fee=yes" (ex: Largo do Mercado, Batalha).
        if tags.get("fee") != "yes":
            continue
        if e.get("type") == "way" and "geometry" in e:
            a = anel(e["geometry"])
            if len(a) < 4:
                continue
            geom = {"type": "Polygon", "coordinates": [a]}
        elif e.get("type") == "relation" and "members" in e:
            outers = []
            for m in e.get("members", []):
                if m.get("role") == "outer" and "geometry" in m:
                    a = anel(m["geometry"])
                    if len(a) >= 4:
                        outers.append([a])
            if not outers:
                continue
            geom = {"type": "MultiPolygon", "coordinates": outers}
        else:
            continue
        feats.append({
            "type": "Feature",
            "geometry": geom,
            "properties": {
                "id": f"osm-{e['type']}-{e['id']}",
                "tarifa": tags.get("charge") or tags.get("fee:amount") or tarifa_def,
                "horario": tags.get("opening_hours") or tags.get("fee:conditions") or horario_def,
                "tipo": tags.get("parking") or "estacionamento pago",
                # nome do parque; sem nome, cai para o operador (nunca a string
                # literal "None (...)" — bug antigo de f-string com name=None).
                "produto": tags.get("name") or tags.get("operator") or None,
                "categoria": _categoria_parque(tags),
                "fonte": "OSM amenity=parking fee=yes",
            },
        })
    return feats


def parquimetros(elements):
    """Parquimetros mapeados -> lista de dicts {lat, lon, zone, operator}.

    Fonte dupla: vending=parking_tickets (ou amenity=vending_machine+vending=
    parking_tickets) E man_made=parking_meter."""
    out = []
    for e in elements:
        if e.get("type") != "node":
            continue
        t = e.get("tags", {})
        if t.get("vending") == "parking_tickets" or t.get("man_made") == "parking_meter":
            lat, lon = e.get("lat"), e.get("lon")
            if lat is not None and lon is not None:
                out.append({"lat": lat, "lon": lon,
                            "zone": _zona_tag(t), "operator": t.get("operator")})
    return out


def features_parquimetros_poi(parqs, config):
    """Emite cada parquimetro como Point Feature (POI), para cidades parking_only
    que querem mostrar os parquimetros sem bufferizar (ex.: Proenca-a-Nova)."""
    feats = []
    for i, p in enumerate(parqs):
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [p["lon"], p["lat"]]},
            "properties": {
                "id": f"osm-parquimetro-{i}",
                "tarifa": config.get("tarifa"),
                "horario": config.get("horario"),
                "tipo": "parquimetro",
                "produto": p.get("operator"),
                "categoria": "pago",
                "fonte": "OSM parquimetro (vending=parking_tickets / man_made=parking_meter)",
            },
        })
    return feats


def _slug_nome(nome):
    """Slug estavel a partir do nome da rua: sem acentos, minusculas, so
    [a-z0-9] e hifens (usado no id `osm-rua-{slug}`)."""
    base = unicodedata.normalize("NFD", nome or "")
    base = "".join(c for c in base
                   if unicodedata.category(c) != "Mn" and c not in "ºª").lower()
    out = []
    for c in base:
        if c.isalnum():
            out.append(c)
        elif out and out[-1] != "-":
            out.append("-")
    return "".join(out).strip("-") or "rua"


def features_buffer_eixo(vias_elements, parqs, config):
    """§2B — Buffer do EIXO das ruas com parquimetro -> 1 Feature por RUA NOMEADA.

    Uma rua longa partida em varias ways OSM e COSTURADA (costurar_segmentos)
    numa ou mais cadeias continuas antes de bufferizar, para emitir UM poligono
    por troco contiguo coberto e UMA Feature por nome (Polygon ou MultiPolygon),
    em vez de varios poligonos encostados (um por way).

    Devolve (features, ruas_usadas, parq_ligados, parq_orfaos)."""
    buffer_m = config["buffer_m"]
    snap_m = config["snap_m"]
    alcance_m = config["alcance_m"]
    tag_zona = config.get("tag_zona", False)
    tarifa = config.get("tarifa")
    horario = config.get("horario")
    tipo_base = config.get("tipo") or "estacionamento tarifado (eixo de rua, parquimetro)"
    operador = config.get("operador")
    fonte_base = (f"OSM highway (eixo) + buffer {int(buffer_m)} m; "
                  "parquimetro (vending=parking_tickets / man_made=parking_meter)")
    if operador:
        fonte_base += f"; operador {operador}"

    # vias com nome
    named = []
    for e in vias_elements:
        if e.get("type") != "way" or "geometry" not in e:
            continue
        nome = e.get("tags", {}).get("name")
        if not nome:
            continue
        pts = [(p["lon"], p["lat"]) for p in e["geometry"]]
        if len(pts) >= 2:
            named.append((e, nome, pts))

    # cada parquimetro -> via mais proxima dentro de SNAP_M
    parq_por_via = collections.defaultdict(list)   # eid -> [(lat,lon,zone)]
    via_por_id = {}
    ligados, orfaos = 0, 0
    for p in parqs:
        lat, lon = p["lat"], p["lon"]
        melhor, melhor_d = None, snap_m
        for (e, nome, pts) in named:
            d = via_dist_min(lat, lon, pts)
            if d <= melhor_d:
                melhor_d = d
                melhor = (e, nome, pts)
        if melhor is None:
            orfaos += 1
            continue
        ligados += 1
        eid = melhor[0]["id"]
        via_por_id[eid] = melhor
        parq_por_via[eid].append((lat, lon, p.get("zone")))

    # AGRUPA por NOME de rua todas as ways com >=1 parquimetro snapado.
    # nome -> {"ways": [pts,...], "parqs": [(lat,lon,zone),...]}
    por_nome = collections.OrderedDict()
    for eid, lista in parq_por_via.items():
        e, nome, pts = via_por_id[eid]
        g = por_nome.setdefault(nome, {"ways": [], "parqs": []})
        g["ways"].append(pts)
        g["parqs"].extend(lista)

    # buffer por troco contiguo, agora sobre o eixo COSTURADO de cada nome
    feats = []
    ruas = {}
    slugs_usados = {}
    ids_usados = set()   # garante feat_ids unicos (inclui variantes de zona -z*)

    def _id_unico(base):
        # O dedup de slug protege slug-base vs slug-base, mas e' cego ao sufixo
        # de zona; ex: rua "X" zona A (-> osm-rua-x-za) pode bater com rua "X-zA"
        # sem zona (-> osm-rua-x-za). Desempata de forma determinista (a iteracao
        # em sorted(por_nome) garante a mesma atribuicao entre runs).
        if base not in ids_usados:
            ids_usados.add(base)
            return base
        k = 2
        while f"{base}-{k}" in ids_usados:
            k += 1
        novo = f"{base}-{k}"
        ids_usados.add(novo)
        return novo

    # FINDING 2: ordena os nomes deterministicamente antes de atribuir slugs;
    # assim "Rua Sol" recebe sempre "rua-sol" e "Rua Sol 2" recebe "rua-sol-2",
    # independente da ordem em que o OSM devolve as ways.
    for nome in sorted(por_nome):
        g = por_nome[nome]
        ruas[nome] = ruas.get(nome, 0) + len(g["parqs"])

        # encadeia as ways do mesmo nome em cadeia(s) continua(s)
        cadeias = costurar_segmentos(g["ways"])
        if not cadeias:
            continue
        # cada parquimetro -> cadeia mais proxima. Como cada parquimetro foi
        # snapado a uma way dentro de SNAP_M e essa way pertence a exactamente
        # uma cadeia, a cadeia mais proxima e a que a contem -> preserva o
        # vinculo parquimetro->via de hoje (cobertura por-cadeia, nao global).
        parqs_por_cadeia = [[] for _ in cadeias]
        for (la, lo, zo) in g["parqs"]:
            ic = min(range(len(cadeias)),
                     key=lambda k: via_dist_min(la, lo, cadeias[k]))
            parqs_por_cadeia[ic].append((la, lo, zo))

        aneis = []   # [(anel, zona_do_troco)]
        for cadeia, parqs_c in zip(cadeias, parqs_por_cadeia):
            if not parqs_c:
                continue
            cum = _comprimentos_cumulativos(cadeia)
            # (abcissa, zona) de cada parquimetro ao longo desta cadeia
            anchors = [(_abcissa_parquimetro(la, lo, cadeia, cum), zo)
                       for (la, lo, zo) in parqs_c]
            abcissas = [a for (a, _z) in anchors]

            # arestas cobertas (ponto medio a <= ALCANCE_M de algum parquimetro,
            # medido ao longo do eixo costurado) — MESMA regra de hoje
            cobertas = []
            for i in range(len(cadeia) - 1):
                s_mid = (cum[i] + cum[i + 1]) / 2.0
                if any(abs(s_mid - a) <= alcance_m for a in abcissas):
                    cobertas.append(i)

            # agrupar em runs de indices consecutivos
            runs = []
            for i in cobertas:
                if runs and i == runs[-1][-1] + 1:
                    runs[-1].append(i)
                else:
                    runs.append([i])

            for run in runs:
                sub = cadeia[run[0]: run[-1] + 2]   # vertices do troco
                a = _buffer_polyline(sub, buffer_m)
                if a is None or len(a) < 4:
                    continue
                zona = None
                if tag_zona and anchors:
                    s_mid_run = (cum[run[0]] + cum[run[-1] + 1]) / 2.0
                    zona = min(anchors, key=lambda az: abs(az[0] - s_mid_run))[1]
                aneis.append((a, zona))

        if not aneis:
            continue

        # id estavel por nome; desempata slugs que colidam.
        # (a iteracao em sorted(por_nome) — FINDING 2 — garante que o while
        # atribui sempre o mesmo sufixo a cada nome, independente da ordem OSM.)
        slug = _slug_nome(nome)
        cand, n2 = slug, 2
        while cand in slugs_usados and slugs_usados[cand] != nome:
            cand, n2 = f"{slug}-{n2}", n2 + 1
        slugs_usados[cand] = nome
        slug = cand

        if tag_zona:
            # FINDING 1: com tag_zona ativo, emite 1 Feature por (nome, zona)
            # para que um lookup point-in-polygon devolva a zona exata do ponto,
            # em vez de uma label agregada "zonas A/B" sem resolucao.
            # Trocos sem zona (None) agrupam numa Feature sem sufixo de zona.
            by_zona = collections.defaultdict(list)
            for (a, zona) in aneis:
                by_zona[zona].append(a)
            # ordem estavel: None primeiro (generico, desenhado por baixo), depois
            # zonas alfabeticas por cima — para a zona exacta ficar visivel/no topo.
            for zona in sorted(by_zona, key=lambda z: (z is not None, z or "")):
                aneis_z = by_zona[zona]
                if len(aneis_z) == 1:
                    geom = {"type": "Polygon", "coordinates": [aneis_z[0]]}
                else:
                    geom = {"type": "MultiPolygon",
                            "coordinates": [[a] for a in aneis_z]}
                if zona is None:
                    feat_id = _id_unico(f"osm-rua-{slug}")
                    tipo = tipo_base
                else:
                    feat_id = _id_unico(f"osm-rua-{slug}-z{_slug_nome(zona)}")
                    tipo = f"{tipo_base} — zona {zona}"
                feats.append({
                    "type": "Feature",
                    "geometry": geom,
                    "properties": {
                        "id": feat_id,
                        "tarifa": tarifa,
                        "horario": horario,
                        "tipo": tipo,
                        "produto": nome,
                        "categoria": "pago",
                        "fonte": fonte_base,
                    },
                })
        else:
            # sem tag_zona: comportamento original, 1 Feature por nome
            if len(aneis) == 1:
                geom = {"type": "Polygon", "coordinates": [aneis[0][0]]}
            else:
                geom = {"type": "MultiPolygon",
                        "coordinates": [[a] for (a, _z) in aneis]}
            feats.append({
                "type": "Feature",
                "geometry": geom,
                "properties": {
                    "id": _id_unico(f"osm-rua-{slug}"),
                    "tarifa": tarifa,
                    "horario": horario,
                    "tipo": tipo_base,
                    "produto": nome,
                    "categoria": "pago",
                    "fonte": fonte_base,
                },
            })
    return feats, ruas, ligados, orfaos


def features_pracas(elements, parqs, config):
    """Pracas/largos abertos usados como parque pago -> poligono REAL, com DUPLA
    prova:
      (a) >=1 prova de uso pago dentro do anel: node amenity=parking_entrance OU
          vertice de way service=parking_aisle (ray-casting); E
      (b) um parquimetro dentro do anel ou a <= PRACA_PARQ_M dele.

    Devolve (features, nomes_usados)."""
    praca_parq_m = config["praca_parq_m"]
    tarifa = config.get("tarifa")
    horario = config.get("horario")
    operador = config.get("operador")

    candidatas = []
    for e in elements:
        if e.get("type") != "way" or "geometry" not in e:
            continue
        t = e.get("tags", {})
        if t.get("place") == "square" or (t.get("highway") == "pedestrian"
                                          and t.get("area") == "yes"):
            a = anel(e["geometry"])
            if len(a) >= 4:
                candidatas.append((e, t.get("name"), a))

    provas = []
    for e in elements:
        t = e.get("tags", {})
        if e.get("type") == "node" and t.get("amenity") == "parking_entrance":
            if e.get("lat") is not None:
                provas.append((e["lon"], e["lat"]))
        elif (e.get("type") == "way" and t.get("service") == "parking_aisle"
              and "geometry" in e):
            for p in e["geometry"]:
                provas.append((p["lon"], p["lat"]))

    feats = []
    usadas = []
    for (e, nome, a) in candidatas:
        if not any(ponto_no_poligono(lon, lat, a) for (lon, lat) in provas):
            continue
        perto = False
        pts = [(a[i][0], a[i][1]) for i in range(len(a))]
        for p in parqs:
            la, lo = p["lat"], p["lon"]
            if ponto_no_poligono(lo, la, a) or via_dist_min(la, lo, pts) <= praca_parq_m:
                perto = True
                break
        if not perto:
            continue
        usadas.append(nome or f"praca {e['id']}")
        fonte = "OSM place=square com parking_aisle/parking_entrance + parquimetro"
        if operador:
            fonte += f"; operador {operador}"
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [a]},
            "properties": {
                "id": f"osm-square-{e['id']}",
                "tarifa": tarifa,
                "horario": horario,
                "tipo": "estacionamento tarifado (praca de parque)",
                "produto": nome,
                "categoria": "pago",
                "fonte": fonte,
            },
        })
    return feats, usadas


# ===========================================================================
# 5. SAIDA
# ===========================================================================
def gravar_atomico(obj, destino):
    """Escreve `obj` como JSON num ficheiro temporario .tmp.{pid} na MESMA pasta
    e os.replace() para o nome final — escrita ATOMICA (validar.py faz glob de
    zonas_*.geojson; um ficheiro meio-escrito faria crashar)."""
    tmp = destino.with_name(destino.name + f".tmp.{_getpid()}")
    tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    _os_replace(tmp, destino)


def resumo(feats):
    """Contagem de features por categoria (devolve o Counter; imprime tabela)."""
    cat = collections.Counter(f["properties"]["categoria"] for f in feats)
    print(f"\nTotal de features: {len(feats)}")
    print("Por categoria:")
    for k, n in cat.most_common():
        print(f"  {n:4d}  {k}")
    return cat


# ===========================================================================
# 6. ORQUESTRACAO
# ===========================================================================
def correr_cidade(config, descarregar=True):
    """Orquestra a recolha de uma cidade a partir do seu dict de config.

    config (chaves):
      slug              (obrig.) — slug do concelho/cidade
      bbox              (obrig.) — [s,w,n,e] OU lista de bboxes (multi-bbox)
      layers            (obrig.) — subconjunto de
                                   {parques_fee, parquimetros_buffer, pracas}
      buffer_m, snap_m, alcance_m, praca_parq_m   (conforme layers)
      operador, tarifa, horario   — metadados (fallback dos tags OSM nos parques)
      recorte_concelho  (bool)  — recortar pela fronteira do concelho
      tag_zona          (bool, opcional) — propagar zona do parquimetro p/ `tipo`
      parquimetros_poi  (bool, opcional) — emitir parquimetros como Point POIs
      tipo              (str, opcional)  — texto base do campo `tipo` no buffer
      descarregar=True  — se False, usa os raws ja em disco (sem rede)

    Devolve a lista de features escritas. Escreve dados/zonas_{slug}.geojson.
    """
    slug = config["slug"]
    # O slug pode ter hifen (ex. "proenca-a-nova", como em concelhos_pt.geojson),
    # mas os ficheiros seguem a convencao com underscore (zonas_proenca_a_nova.geojson).
    fslug = slug.replace("-", "_")
    layers = config.get("layers", [])
    raw_alvo = PASTA / "raw" / f"{fslug}_overpass.json"
    raw_vias = PASTA / "raw" / f"{fslug}_vias_centro.json"
    saida = PASTA / f"zonas_{fslug}.geojson"

    usa_buffer = "parquimetros_buffer" in layers

    print(f"== {slug} ==  layers={layers}  recorte_concelho={config.get('recorte_concelho')}")

    # --- recorte ---
    aneis = carregar_limite_concelho(slug) if config.get("recorte_concelho") else []
    if config.get("recorte_concelho") and not aneis:
        print(f"  AVISO: fronteira de '{slug}' nao encontrada em concelhos_pt.geojson; sem recorte")

    # --- download alvo ---
    if descarregar:
        print("A descarregar elementos-alvo (OSM/Overpass)...")
        pedir_overpass(construir_query_alvo(config), raw_alvo)
    alvo = _elementos(raw_alvo)

    parqs = parquimetros(alvo)
    # recorte dos parquimetros ao concelho (afeta o download lazy das vias)
    if aneis:
        parqs = [p for p in parqs if dentro_concelho(p["lon"], p["lat"], aneis)]

    # --- download vias (LAZY: so se ha parquimetro a bufferizar) ---
    vias = []
    if usa_buffer and parqs:
        if descarregar:
            print("A descarregar geometria das vias do centro (OSM/Overpass)...")
            pedir_overpass(construir_query_vias(config), raw_vias)
        vias = _elementos(raw_vias)
    elif usa_buffer and not parqs:
        print("  sem parquimetros no concelho -> buffer de eixo nao aplicado (lazy skip)")

    # --- features ---
    feats = []
    if "parques_fee" in layers:
        fp = features_parques(alvo, config)
        print(f"  parques fee=yes: {len(fp)}")
        feats += fp

    if usa_buffer and vias:
        fv, ruas, ligados, orfaos = features_buffer_eixo(vias, parqs, config)
        print(f"  parquimetros: {len(parqs)} (ligados a rua: {ligados}, "
              f"orfaos >{int(config['snap_m'])}m: {orfaos})")
        print(f"  ruas com parquimetro ({len(ruas)}): {', '.join(sorted(ruas)) or '—'}")
        print(f"  trocos bufferizados: {len(fv)}")
        feats += fv

    if config.get("parquimetros_poi") and parqs:
        fpoi = features_parquimetros_poi(parqs, config)
        print(f"  parquimetros (POI): {len(fpoi)}")
        feats += fpoi

    if "pracas" in layers:
        fpr, usadas = features_pracas(alvo, parqs, config)
        print(f"  pracas de parque ({len(usadas)}): {', '.join(usadas) or '—'}")
        feats += fpr

    # --- recorte concelho (centroide) ---
    if aneis:
        antes = len(feats)
        feats = [f for f in feats if _feature_no_concelho(f, aneis)]
        print(f"  recorte pelo concelho: {antes} -> {len(feats)} "
              f"(descartadas {antes - len(feats)} fora de {slug})")

    saida_obj = {"type": "FeatureCollection", "features": feats}
    gravar_atomico(saida_obj, saida)
    resumo(feats)
    print(f"\nFicheiro escrito em: {saida}")
    return feats


if __name__ == "__main__":
    import sys
    print("osm_zonas.py e um MODULO (engine). Para correr uma cidade:")
    print("    python3 cidades_osm.py <slug>")
    print("ou no Python: from osm_zonas import correr_cidade; "
          "from cidades_osm import CIDADES; correr_cidade(CIDADES['leiria'])")
    sys.exit(0)
