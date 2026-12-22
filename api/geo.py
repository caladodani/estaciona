#!/usr/bin/env python3
"""
Utilitarios de geometria (stdlib): simplificacao de poligonos para reduzir o
tamanho do GeoJSON servido ao mapa.

Douglas-Peucker iterativo (compara distancias AO QUADRADO contra tol*tol, sem
raiz) + arredondamento de coordenadas. O _dp/_perp2 sao partilhados com
dados/descarregar_concelhos.py (simplificacao dos limites dos concelhos), para
nao duplicar o algoritmo.
"""


def bbox(geom):
    """Caixa envolvente (min_lon, min_lat, max_lon, max_lat) da geometria.

    So o anel exterior de cada poligono basta para o bbox. Partilhada por
    localizar.py e pedidos.py (zonas e concelhos usam o mesmo pre-filtro).
    """
    if geom["type"] == "Point":
        x, y = geom["coordinates"][0], geom["coordinates"][1]
        return (x, y, x, y)
    polis = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    xs, ys = [], []
    for poli in polis:
        for x, y in poli[0]:
            xs.append(x); ys.append(y)
    return (min(xs), min(ys), max(xs), max(ys))


def _perp2(p, a, b):
    """Distancia perpendicular ao quadrado de p ao segmento a-b (em graus)."""
    ax, ay = a; bx, by = b; px, py = p
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return (px - ax) ** 2 + (py - ay) ** 2
    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    cx, cy = ax + t * dx, ay + t * dy
    return (px - cx) ** 2 + (py - cy) ** 2


def _dp(pontos, tol):
    """Douglas-Peucker iterativo (evita estourar a recursao em aneis grandes)."""
    n = len(pontos)
    if n < 3:
        return pontos[:]
    tol2 = tol * tol
    manter = [False] * n
    manter[0] = manter[n - 1] = True
    pilha = [(0, n - 1)]
    while pilha:
        ini, fim = pilha.pop()
        dmax, idx = 0.0, -1
        for i in range(ini + 1, fim):
            d = _perp2(pontos[i], pontos[ini], pontos[fim])
            if d > dmax:
                dmax, idx = d, i
        if idx != -1 and dmax > tol2:
            manter[idx] = True
            pilha.append((ini, idx))
            pilha.append((idx, fim))
    return [pontos[i] for i in range(n) if manter[i]]


def _simplificar_anel(anel, tol, casas):
    pts = [pt[:2] for pt in anel]                 # ignora Z se existir
    s = _dp(pts, tol) if tol > 0 else pts
    s = [[round(p[0], casas), round(p[1], casas)] for p in s]
    if s and s[0] != s[-1]:                        # garante anel fechado
        s.append(s[0])
    # anel valido: >=4 pontos E >=3 vertices distintos (evita triangulos/segmentos
    # degenerados que a simplificacao/arredondamento possam produzir)
    if len(s) < 4 or len({(p[0], p[1]) for p in s}) < 3:
        return None
    return s


def simplificar_geom(geom, tol, casas=5):
    """Devolve a geometria simplificada (Polygon/MultiPolygon) ou None se degenerar.

    tol=0 nao simplifica vertices, mas ainda arredonda as coordenadas (~1 m).
    """
    t = geom.get("type")
    if t == "Polygon":
        polis = [geom["coordinates"]]
    elif t == "MultiPolygon":
        polis = geom["coordinates"]
    else:
        return geom
    novos = []
    for poli in polis:
        aneis = [a for a in (_simplificar_anel(r, tol, casas) for r in poli) if a]
        if aneis:
            novos.append(aneis)
    if not novos:
        return None
    if t == "Polygon":
        return {"type": "Polygon", "coordinates": novos[0]}
    return {"type": "MultiPolygon", "coordinates": novos}
