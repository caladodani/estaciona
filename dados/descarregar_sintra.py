#!/usr/bin/env python3
"""
Recolha de dados de estacionamento PAGO de Sintra (slug "sintra").

ESTE SCRIPT E CUSTOM (can_be_generic=false) — REFACTOR PARCIAL SOBRE O ENGINE
----------------------------------------------------------------------------
Sintra NAO encaixa 100% no engine generico osm_zonas.py: precisa de (a) uma
LISTA CURADA de ruas EMES casada por substring sem acentos; (b) uma caixa CORE de
recorte DISTINTA do bbox/concelho; (c) TARIFARIO MULTI-ZONA por palavra-chave
(Portela/Estefania/Vila) — cada rua/praca recebe a tarifa da sua sub-zona, nao uma
tarifa unica; (d) PRACAS com DUPLA PROVA tambem com tarifa por sub-zona.

Por isso NAO foi migrado para `correr_cidade(...)`. Em vez disso, importa-se do
engine TUDO o que e comum (pedido Overpass com escrita atomica, construcao das
queries, primitivas de geometria, buffer de polyline §2B = 1 poligono por TROCO,
ray-casting, recorte por concelho, parquimetros, gravacao atomica, resumo) e
mantem-se aqui SO a logica custom acima. Isto elimina a duplicacao das funcoes
genericas que existiam neste ficheiro (geometria, overpass, concelho, escrita).

§2B (herdado do engine): o buffer de eixo deixa de emitir 1 retangulo por aresta;
agrupa as arestas cobertas em TROCOS contiguos e bufferiza cada troco numa SO tira
(_buffer_polyline). A COBERTURA (mesmas ruas marcadas pago) mantem-se; a contagem
de poligonos desce (1 por troco em vez de dezenas por rua).

CONTEXTO / INVESTIGACAO DE FONTES (inalterado)
----------------------------------------------
O estacionamento pago de superficie de Sintra e gerido pela EMES — Empresa
Municipal de Estacionamento de Sintra (https://www.emes.pt), em zonas de duracao
limitada: Zona 1 - Portela, Zona 2 - Estefania, Zona 3 - Vila de Sintra (centro
historico). Zonas 4/5 (Praia das Macas/Praia Grande) sao SAZONAIS (Jun-Set) e NAO
sao incluidas. Nao ha poligonos oficiais publicados (dados.gov.pt: 0 datasets;
GeoPortal ArcGIS so PDM). Usa-se OSM/Overpass (ODbL) + lista curada EMES.

  (1) PARQUES/GARAGENS PAGOS: amenity=parking + fee=yes (ways e relations).
  (2) PARQUIMETROS: vending=parking_tickets / man_made=parking_meter -> via mais
      proxima dentro de SNAP_M -> buffer do EIXO do troco a <= ALCANCE_M.
  (2b) LISTA CURADA EMES: ruas listadas pela EMES por zona, casadas por substring
      sem acentos contra as vias REAIS do OSM, recortadas ao CORE apertado.
  (3) PRACAS/LARGOS: place=square / highway=pedestrian(area) com DUPLA PROVA
      (parking_aisle/parking_entrance la dentro E parquimetro a <= PRACA_PARQ_M).
  (4) FILTRO DE CONCELHO: centroide fora de Sintra -> descartado.

  categoria='pago'; tarifa/horario por SUB-ZONA (fonte: operador EMES, 2026).

So biblioteca-padrao. Como correr:
    python3 dados/descarregar_sintra.py            # descarrega + normaliza
    python3 dados/descarregar_sintra.py --offline  # usa os raws ja em disco

Fontes:
  Overpass:        https://overpass-api.de/api/interpreter (fallbacks no engine)
  Operador EMES:   https://www.emes.pt/pages/467 (Vila), /pages/406 (Portela),
                   /pages/466 (Estefania)
"""

import sys
import collections
import unicodedata
from pathlib import Path

# --- engine generico: tudo o que e comum vem daqui (sem duplicacao) ----------
from osm_zonas import (
    pedir_overpass,
    construir_query_alvo,
    construir_query_vias,
    _elementos,
    anel,
    via_dist_min,
    _comprimentos_cumulativos,
    _abcissa_parquimetro,
    _buffer_polyline,
    ponto_no_poligono,
    carregar_limite_concelho,
    _feature_no_concelho,
    parquimetros,
    gravar_atomico,
    resumo,
)

# ---------------------------------------------------------------------------
# CONFIG da cidade (consumida pelos construtores de query do engine).
# ---------------------------------------------------------------------------
SLUG = "sintra"

# bbox de pesquisa Overpass (south, west, north, east): Vila + Estefania + Portela.
BBOX = (38.788, -9.405, 38.812, -9.368)

CONFIG = {
    "slug": SLUG,
    "bbox": list(BBOX),
    "layers": ["parques_fee", "parquimetros_buffer", "pracas"],
}

# CORE: caixa apertada (DISTINTA do bbox/concelho) para RECORTAR a lista curada.
# So se bufferiza uma aresta curada cujo ponto medio cai no CORE -> a mancha fica
# colada ao nucleo Vila/Estefania/Portela e nao escorrega.
CORE = (38.7935, -9.4010, 38.8075, -9.3720)

# Buffer de eixo (semi-largura ~13 m -> banda ~26 m), snap parquimetro->via,
# alcance do troco ao longo do eixo, e raio praca<->parquimetro.
BUFFER_M = 13.0
SNAP_M = 28.0
ALCANCE_M = 60.0
PRACA_PARQ_M = 80.0

# ---------------------------------------------------------------------------
# LISTA CURADA das ruas tarifadas pela EMES, por zona (fonte: emes.pt, 2026).
# ---------------------------------------------------------------------------
RUAS_PAGAS_CENTRO = [
    # Zona 3 - Vila de Sintra (centro historico)
    "rua gomes amorim",
    "barao de almeida santos",
    "combatentes da grande guerra",
    "afonso de albuquerque",
    "largo d. manuel i",
    "largo dom manuel i",
    "alfredo da costa",
    "miguel bombarda",
    "vasco vidal",
    "praca da republica",
    "marechal saldanha",
    "consiglieri pedroso",
    "volta do duche",
    # Zona 2 - Estefania
    "camara pestana",
    "adriano julio coelho",
    "mario alberto soares pimentel",
    "morais sarmento",
    "tome de barros queiroz",
    "ulisses alves",
    "jose antunes dos santos",
    # Zona 1 - Portela (sub-zonas 11/12/13)
    "movimento das forcas armadas",
    "praca dom afonso henriques",
    "almada guerra",
    "praca dom afonso v",
    "alvaro de vasconcelos",
    "travessa da portela",
    "felix alves pereira",
    "pedro de cintra",
    "jose bento costa",
    "praceta 25 abril",
    "largo vasco da gama",
    "francisco cordeiro baptista",
    "antonio jose soares",
    "mario costa ferreira lima",
]

# Tarifa/horario por SUB-ZONA (fonte: operador EMES, 2026).
TARIFA_VILA = (
    "Zona 3/Vila: 0,40 EUR (15 min, minimo) -> 0,90 EUR (1h), 4,65 EUR (4h), "
    "14,00 EUR/dia"
)
TARIFA_ESTEFANIA = (
    "Zona 2/Estefania: 0,30 EUR (15 min, minimo) -> 0,60 EUR (1h), 2,80 EUR (4h)"
)
TARIFA_PORTELA = (
    "Zona 1/Portela: ~0,40 EUR (15 min, minimo) por fracao; avenca mensal 45,00 EUR"
)
HORARIO_ZONA = "Todos os dias 08:00-20:00 (Sab ate 13:00 nas Zonas 1/2; Dom variavel)"
TIPO_RUA = "zona de duracao limitada EMES (estacionamento de rua, eixo de via)"

FONTE_PARQ = ("OSM highway (eixo) + buffer {:d} m; parquimetro "
              "vending=parking_tickets operator=EMES").format(int(BUFFER_M))
FONTE_CURADA = ("OSM highway (eixo) + buffer; "
                "lista curada de ruas tarifadas EMES (emes.pt)")

# Palavras-chave -> sub-zona para anotar cada rua/praca curada.
_ZONA_ESTEFANIA = (
    "camara pestana", "adriano julio coelho", "mario alberto soares pimentel",
    "morais sarmento", "tome de barros queiroz", "ulisses alves",
    "jose antunes dos santos",
)
_ZONA_PORTELA = (
    "movimento das forcas armadas", "praca dom afonso henriques", "almada guerra",
    "praca dom afonso v", "alvaro de vasconcelos", "travessa da portela",
    "felix alves pereira", "pedro de cintra", "jose bento costa",
    "praceta 25 abril", "largo vasco da gama", "francisco cordeiro baptista",
    "antonio jose soares", "mario costa ferreira lima",
)

PASTA = Path(__file__).resolve().parent
RAW = PASTA / "raw" / f"{SLUG}_overpass.json"
RAW_VIAS = PASTA / "raw" / f"{SLUG}_vias_centro.json"
SAIDA = PASTA / f"zonas_{SLUG}.geojson"


# ---------------------------------------------------------------------------
# Custom: matching sem acentos + tarifa multi-zona
# ---------------------------------------------------------------------------
def _sem_acentos(s):
    return "".join(
        c for c in unicodedata.normalize("NFD", s or "")
        if unicodedata.category(c) != "Mn"
    ).lower()


def _tarifa_para_rua(nome):
    """Tarifa textual da sub-zona EMES a que a rua/praca pertence (default Vila)."""
    n = _sem_acentos(nome)
    if any(a in n for a in _ZONA_PORTELA):
        return TARIFA_PORTELA
    if any(a in n for a in _ZONA_ESTEFANIA):
        return TARIFA_ESTEFANIA
    return TARIFA_VILA


def _runs(indices):
    """Agrupa uma lista ordenada de indices de aresta em runs contiguos."""
    runs = []
    for i in indices:
        if runs and i == runs[-1][-1] + 1:
            runs[-1].append(i)
        else:
            runs.append([i])
    return runs


def _feat_rua(eid, nrun, anel_buf, tarifa, nome, fonte):
    return {
        "type": "Feature",
        "geometry": {"type": "Polygon", "coordinates": [anel_buf]},
        "properties": {
            "id": f"osm-way-{eid}-troco{nrun}",
            "tarifa": tarifa,
            "horario": HORARIO_ZONA,
            "tipo": TIPO_RUA,
            "produto": nome,
            "categoria": "pago",
            "fonte": fonte,
        },
    }


def _vias_nomeadas(vias_elements):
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
    return named


# ---------------------------------------------------------------------------
# (1) Parques/garagens reais (custom: 1 Polygon por anel outer)
# ---------------------------------------------------------------------------
def _categoria_parque(tags):
    if tags.get("access") in ("private", "no"):
        return "outro"
    return "pago"


def _features_parques(elements):
    feats = []
    for e in elements:
        tags = e.get("tags", {})
        if tags.get("amenity") != "parking":
            continue
        if e.get("type") == "way" and "geometry" in e:
            a = anel(e["geometry"])
            if len(a) < 4:
                continue
            geoms = [a]
        elif e.get("type") == "relation":
            geoms = []
            for m in e.get("members", []):
                if (m.get("type") == "way" and m.get("role") in ("outer", "")
                        and "geometry" in m):
                    a = anel(m["geometry"])
                    if len(a) >= 4:
                        geoms.append(a)
            if not geoms:
                continue
        else:
            continue
        for k, a in enumerate(geoms):
            suf = f"-{k}" if len(geoms) > 1 else ""
            feats.append({
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [a]},
                "properties": {
                    "id": f"osm-{e['type']}-{e['id']}{suf}",
                    "tarifa": tags.get("charge") or tags.get("fee:amount"),
                    "horario": tags.get("opening_hours") or tags.get("fee:conditions"),
                    "tipo": tags.get("parking") or "parque/bolsa de estacionamento pago",
                    "produto": tags.get("name"),
                    "categoria": _categoria_parque(tags),
                    "fonte": "OSM amenity=parking fee=yes",
                },
            })
    return feats


# ---------------------------------------------------------------------------
# (2) Parquimetros -> snap -> buffer de eixo por TROCO (§2B)
# ---------------------------------------------------------------------------
def _features_parquimetros(named, parqs):
    """Buffer do eixo das ruas com parquimetro OSM -> 1 poligono por troco.

    Devolve (feats, ruas, ligados, orfaos)."""
    parq_por_via = collections.defaultdict(list)
    via_por_id = {}
    ligados, orfaos = 0, 0
    for p in parqs:
        lat, lon = p["lat"], p["lon"]
        melhor, melhor_d = None, SNAP_M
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
        parq_por_via[eid].append((lat, lon))

    feats = []
    ruas = {}
    for eid, lista in parq_por_via.items():
        e, nome, pts = via_por_id[eid]
        cum = _comprimentos_cumulativos(pts)
        abcissas = [_abcissa_parquimetro(la, lo, pts, cum) for (la, lo) in lista]
        ruas[nome] = ruas.get(nome, 0) + len(lista)
        tarifa = _tarifa_para_rua(nome)
        cobertas = [
            i for i in range(len(pts) - 1)
            if any(abs((cum[i] + cum[i + 1]) / 2.0 - a) <= ALCANCE_M for a in abcissas)
        ]
        for nrun, run in enumerate(_runs(cobertas)):
            sub = pts[run[0]: run[-1] + 2]
            a = _buffer_polyline(sub, BUFFER_M)
            if a is None or len(a) < 4:
                continue
            feats.append(_feat_rua(eid, nrun, a, tarifa, nome, FONTE_PARQ))
    return feats, ruas, ligados, orfaos


# ---------------------------------------------------------------------------
# (2b) Lista curada EMES -> buffer de eixo por troco, recortado ao CORE
# ---------------------------------------------------------------------------
def _features_vias_curadas(named, ja_usadas):
    """Buffer do eixo das vias da lista curada EMES, recortado ao CORE.

    So entram nos trocos as arestas cujo ponto medio cai no CORE. Salta vias ja
    cobertas por parquimetro (ja_usadas)."""
    alvos = [_sem_acentos(r) for r in RUAS_PAGAS_CENTRO]
    s, w, n, e = CORE
    feats = []
    usadas = set()
    for (el, nome, pts) in named:
        if el["id"] in ja_usadas:
            continue
        nome_norm = _sem_acentos(nome)
        if not any(a in nome_norm for a in alvos):
            continue
        tarifa = _tarifa_para_rua(nome)
        cobertas = [
            i for i in range(len(pts) - 1)
            if (s <= (pts[i][1] + pts[i + 1][1]) / 2.0 <= n
                and w <= (pts[i][0] + pts[i + 1][0]) / 2.0 <= e)
        ]
        if cobertas:
            usadas.add(nome)
        for nrun, run in enumerate(_runs(cobertas)):
            sub = pts[run[0]: run[-1] + 2]
            a = _buffer_polyline(sub, BUFFER_M)
            if a is None or len(a) < 4:
                continue
            feats.append(_feat_rua(el["id"], nrun, a, tarifa, nome, FONTE_CURADA))
    return feats, usadas


# ---------------------------------------------------------------------------
# (3) Pracas de parque (dupla prova) com tarifa por sub-zona
# ---------------------------------------------------------------------------
def _features_pracas(elements, parqs):
    pracas = []
    for e in elements:
        if e.get("type") != "way" or "geometry" not in e:
            continue
        t = e.get("tags", {})
        if t.get("place") == "square" or (t.get("highway") == "pedestrian"
                                          and t.get("area") == "yes"):
            a = anel(e["geometry"])
            if len(a) >= 4:
                pracas.append((e, t.get("name"), a))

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
    for (e, nome, a) in pracas:
        if not any(ponto_no_poligono(lon, lat, a) for (lon, lat) in provas):
            continue
        pts = [(a[i][0], a[i][1]) for i in range(len(a))]
        perto = False
        for p in parqs:
            la, lo = p["lat"], p["lon"]
            if ponto_no_poligono(lo, la, a) or via_dist_min(la, lo, pts) <= PRACA_PARQ_M:
                perto = True
                break
        if not perto:
            continue
        usadas.append(nome or f"praca {e['id']}")
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [a]},
            "properties": {
                "id": f"osm-square-{e['id']}",
                "tarifa": _tarifa_para_rua(nome or ""),
                "horario": HORARIO_ZONA,
                "tipo": "praca de parque (estacionamento de duracao limitada EMES)",
                "produto": nome,
                "categoria": "pago",
                "fonte": ("OSM place=square com parking_aisle/parking_entrance "
                          "+ parquimetro EMES"),
            },
        })
    return feats, usadas


# ---------------------------------------------------------------------------
def descarregar():
    print("A descarregar parques pagos + parquimetros de Sintra (OSM/Overpass)...")
    pedir_overpass(construir_query_alvo(CONFIG), RAW)
    print("A descarregar geometria das vias do nucleo (OSM/Overpass)...")
    pedir_overpass(construir_query_vias(CONFIG), RAW_VIAS)


def normalizar():
    alvo = _elementos(RAW)
    vias = _elementos(RAW_VIAS)

    parq = parquimetros(alvo)
    named = _vias_nomeadas(vias)

    parques = _features_parques(alvo)
    feats_parq, ruas_parq, ligados, orfaos = _features_parquimetros(named, parq)
    ja_usadas = {int(f["properties"]["id"].split("-")[2]) for f in feats_parq}
    feats_curadas, ruas_curadas = _features_vias_curadas(named, ja_usadas)
    feats_pracas, pracas_usadas = _features_pracas(alvo, parq)

    todas = parques + feats_parq + feats_curadas + feats_pracas

    # (4) filtra features cujo centroide nao caia no concelho de Sintra.
    aneis_conc = carregar_limite_concelho(SLUG)
    feats, descartadas = [], 0
    for f in todas:
        if _feature_no_concelho(f, aneis_conc):
            feats.append(f)
        else:
            descartadas += 1
            print(f"  DESCARTADA (fora do concelho): {f['properties']['id']} "
                  f"{f['properties'].get('produto')}")

    print(f"  parquimetros OSM: {len(parq)} (ligados a rua: {ligados}, orfaos >{int(SNAP_M)}m: {orfaos})")
    print(f"  parques fee=yes: {len(parques)}")
    print(f"  ruas com parquimetro OSM ({len(ruas_parq)}):")
    for nome in sorted(ruas_parq):
        print(f"     {nome}  ({ruas_parq[nome]} parq.)")
    print(f"  vias curadas EMES usadas ({len(ruas_curadas)}):")
    for nome in sorted(ruas_curadas):
        print(f"     {nome}")
    print(f"  pracas de parque ({len(pracas_usadas)}): {', '.join(pracas_usadas) or '—'}")
    print(f"  features descartadas (fora do concelho): {descartadas}")

    gravar_atomico({"type": "FeatureCollection", "features": feats}, SAIDA)
    print(f"\nFicheiro escrito em: {SAIDA}")
    return feats


if __name__ == "__main__":
    if "--offline" not in sys.argv:
        descarregar()
    resumo(normalizar())
