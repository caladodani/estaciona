#!/usr/bin/env python3
"""
Reverse-geocode offline (ponto -> concelho) + fila de pedidos de cidades.

Usa os limites em dados/concelhos_pt.geojson e o mesmo ray-casting do localizar.
Quando alguem consulta um ponto num concelho que ainda nao temos, registamos o
pedido em /estado/pedidos.jsonl (volume partilhado com o host). Uma routine
agendada no host le essa fila e vai buscar os dados desse concelho.

So biblioteca-padrao. Sem dependencias.
"""
import json
import threading
import time
import unicodedata
from pathlib import Path

import geo   # bbox partilhado com localizar.py (mesmo diretorio api/)


def slugify(nome):
    """'Vila Nova de Gaia'/'Évora' -> 'vila_nova_de_gaia'/'evora' (sem acentos)."""
    n = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return "_".join(n.lower().split())

CAMINHO_CONCELHOS = Path(__file__).resolve().parent.parent / "dados" / "concelhos_pt.geojson"
# Pasta partilhada com o host (volume do docker-compose). Best-effort: se nao
# existir/escrever, a feature degrada em silencio (nao parte o pedido do user).
PEDIDOS = Path("/estado/pedidos.jsonl")

_CONCELHOS = None   # lista de (concelho, slug, bbox, geometry)
_LOCK = threading.Lock()     # escrita na fila e thread-safe (ThreadingHTTPServer)
# Serializa o 1.º carregamento de _CONCELHOS (mesmo padrao de localizar._ZONAS_LOCK):
# sem isto, um pedido concorrente podia ver _CONCELHOS ja' nao-None mas ainda vazio.
_CARGA_LOCK = threading.Lock()


def _iter_pedidos():
    """Le PEDIDOS linha a linha, yield cada obj dict valido.

    Ignora linhas vazias e linhas com JSON invalido/nao-dict.
    Best-effort: fila ainda nao existe ou esta' corrompida -> nao yield nada.
    """
    try:
        with open(PEDIDOS, encoding="utf-8") as fh:
            for linha in fh:
                linha = linha.strip()
                if not linha:
                    continue
                try:
                    obj = json.loads(linha)
                except ValueError:
                    continue
                if not isinstance(obj, dict):
                    continue
                yield obj
    except OSError:
        return


def _carregar_ja_pedidos():
    """Pre-carrega no arranque os slugs ja presentes em pedidos.jsonl.

    Sem isto, o dedup em memoria (_JA_PEDIDOS) comecava sempre vazio a cada
    restart do container, e o primeiro clique por concelho depois de um
    restart voltava a acrescentar uma linha duplicada ao ficheiro (que e'
    persistente no volume partilhado, ao contrario do set em memoria).
    Best-effort: fila ainda nao existe ou esta' corrompida -> comeca vazio.
    """
    slugs = set()
    for obj in _iter_pedidos():
        concelho = obj.get("concelho")
        slug = obj.get("slug") or (slugify(concelho) if concelho else None)
        if slug:
            slugs.add(slug)
    return slugs


_JA_PEDIDOS = _carregar_ja_pedidos()   # dedup em memoria: nao reescrever o mesmo concelho a cada clique
_CACHE_PEDIDOS = None        # (mtime, size) -> {slug: (concelho, count)}, ultimo calculado
_CACHE_PEDIDOS_CHAVE = None


def _carregar():
    global _CONCELHOS
    if _CONCELHOS is None:
        with _CARGA_LOCK:
            if _CONCELHOS is None:                # double-check dentro do lock
                concelhos = []
                try:
                    data = json.loads(CAMINHO_CONCELHOS.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    _CONCELHOS = concelhos
                    return _CONCELHOS
                for f in data.get("features", []):
                    g = f["geometry"]
                    p = f["properties"]
                    concelhos.append((p.get("concelho"), p.get("slug"), geo.bbox(g), g))
                _CONCELHOS = concelhos             # publica so' quando ja' esta' completo
    return _CONCELHOS


def resolver_concelho(lat, lon):
    """Devolve {'concelho','slug'} do concelho que contem o ponto, ou None."""
    from localizar import _ponto_no_poligono  # import tardio evita ciclo
    for concelho, slug, (x0, y0, x1, y1), g in _carregar():
        if not (x0 <= lon <= x1 and y0 <= lat <= y1):   # pre-filtro por bbox
            continue
        polis = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poli in polis:
            if _ponto_no_poligono(lon, lat, poli):
                return {"concelho": concelho, "slug": slug}
    return None


def registar_pedido(concelho, slug, lat, lon):
    """Acrescenta o pedido a fila. Best-effort: nunca levanta excecao para o user.

    Dedup em memoria (1 linha por concelho enquanto o processo vive) trava o
    crescimento sem limite por cliques repetidos; thread-safe via _LOCK.
    """
    with _LOCK:
        if slug in _JA_PEDIDOS:
            return True
        try:
            PEDIDOS.parent.mkdir(parents=True, exist_ok=True)
            linha = json.dumps({
                "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "concelho": concelho, "slug": slug,
                "lat": round(lat, 5), "lon": round(lon, 5),
            }, ensure_ascii=False)
            with open(PEDIDOS, "a", encoding="utf-8") as fh:
                fh.write(linha + "\n")
            _JA_PEDIDOS.add(slug)
            return True
        except OSError:
            return False


def _agregar_pedidos():
    """Le e agrega /estado/pedidos.jsonl (slug -> (concelho, count)), com cache
    em memoria por (mtime, tamanho): so re-le o ficheiro quando ele muda (evita
    reler/reparsear o ficheiro inteiro em cada pedido de pagina)."""
    global _CACHE_PEDIDOS, _CACHE_PEDIDOS_CHAVE
    try:
        st = PEDIDOS.stat()
    except OSError:
        return {}
    chave = (st.st_mtime, st.st_size)
    with _LOCK:
        if chave == _CACHE_PEDIDOS_CHAVE and _CACHE_PEDIDOS is not None:
            return _CACHE_PEDIDOS
    contagem = {}   # slug -> (concelho, count)
    for obj in _iter_pedidos():
        concelho = obj.get("concelho")
        if not concelho:
            continue
        slug = obj.get("slug") or slugify(concelho)
        nome, n = contagem.get(slug, (concelho, 0))
        contagem[slug] = (nome, n + 1)
    with _LOCK:
        _CACHE_PEDIDOS, _CACHE_PEDIDOS_CHAVE = contagem, chave
    return contagem


def pedidos_pendentes(cobertas=()):
    """Concelhos pedidos (na fila) que ainda nao estao cobertos, agregados.

    `cobertas` e um iteravel de nomes de cidades ja cobertas (ex.: o resultado
    de localizar.cidades()); normalizamos com o mesmo slugify para comparar.
    Devolve [{'concelho','count'}, ...] ordenado por count desc. Best-effort:
    se o ficheiro nao existir ou estiver corrompido, devolve [].
    """
    ja = {slugify(c) for c in cobertas}
    contagem = _agregar_pedidos()
    saida = [{"concelho": nome, "count": n}
             for slug, (nome, n) in contagem.items() if slug.replace("-", "_") not in ja]
    saida.sort(key=lambda d: d["count"], reverse=True)
    return saida
