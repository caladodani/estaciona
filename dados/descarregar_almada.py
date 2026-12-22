#!/usr/bin/env python3
"""
Recolha de dados de estacionamento PAGO de Almada (slug "almada").

ESTADO: CUSTOM, REFACTOR PARCIAL SOBRE O ENGINE (osm_zonas.py)
--------------------------------------------------------------
Almada NAO encaixa no engine generico puro ("parques + buffer eixo + pracas +
recorte concelho"): tem logica que o engine nao cobre e que fica AQUI local —

  (A) LISTA CURADA WeMob (RUAS_PAGAS_CENTRO): bufferiza eixos que as fontes
      WeMob/CM-Almada confirmam tarifados, casados por SUBSTRING sem acentos
      contra os nomes reais das vias OSM (_features_vias_curadas);
  (B) CAIXAS "CORE" (CORE_ALMADA, CORE_COSTA): a lista curada so e bufferizada
      nos dois nucleos pagos distintos (Almada centro / Costa da Caparica);
  (C) TARIFARIO POR COR DE ZONA (_tarifa_para_rua): verde/amarela/vermelha/Costa;
  (D) PRACAS por DUPLA PROVA com tarifa por cor (_features_pracas).

Tudo o que e COMUM importa-se do engine osm_zonas.py (sem duplicacao):
  - rede Overpass (pedir_overpass, espelhos, escrita atomica .tmp.{pid});
  - geometria (anel, via_dist_min, abcissas/comprimentos, _buffer_polyline §2B);
  - ray-casting / recorte de concelho (ponto_no_poligono, carregar_limite_concelho,
    dentro_concelho, _feature_no_concelho);
  - parques fee=yes (features_parques);
  - escrita atomica do GeoJSON (gravar_atomico).

§2B — GEOMETRIA: ao contrario da versao anterior (1 retangulo _buffer_aresta POR
ARESTA), agora cada rua/eixo emite 1 POLIGONO POR TROCO CONTIGUO via
_buffer_polyline(). A COBERTURA (que ruas ficam pagas) e a mesma; a CONTAGEM de
features desce (uma rua que tinha N retangulos passa a 1 poligono). Isto e o
objetivo, nao regressao.

CONTEXTO / FONTES
-----------------
Estacionamento pago de superficie gerido pela WeMob, EM, SA (ex-ECALMA),
organizado por eixos tarifados por cor (verde ~0,40 / amarela ~0,60 / vermelha
~0,80 EUR/h; Costa amarela ~0,60). Dois nucleos: centro de Almada (Velha /
Cacilhas / eixo central) e centro da Costa da Caparica. Nao ha poligonos oficiais
publicados (dados.gov.pt / GeoPortal M.App / WeMob so imagens) -> usa-se OSM
(parquimetros + parques fee=yes) reforcado pela lista curada WeMob.

So biblioteca-padrao (via engine). Como correr:
    python3 dados/descarregar_almada.py            # descarrega + normaliza
    python3 dados/descarregar_almada.py --offline  # usa os raws ja em disco

Fontes:
  Overpass:        https://overpass-api.de/api/interpreter (fallbacks no engine)
  CM-Almada:       https://www.cm-almada.pt/como-funciona-o-estacionamento-no-concelho-de-almada
  Operador WeMob:  https://wemob.pt/estacionamento-tarifado-novo/
"""

import sys
import collections
import unicodedata
from pathlib import Path

# --- tudo o que e COMUM vem do engine generico (sem duplicacao) ---
from osm_zonas import (
    pedir_overpass,
    anel,
    via_dist_min,
    _comprimentos_cumulativos,
    _abcissa_parquimetro,
    _buffer_polyline,
    costurar_segmentos,
    ponto_no_poligono,
    carregar_limite_concelho,
    _feature_no_concelho,
    features_parques,
    gravar_atomico,
)

# Centro civico: Almada centro (Praca da Liberdade / eixo central).
CENTRO_LAT, CENTRO_LON = 38.6790, -9.1570

# bbox Overpass (south, west, north, east). Cobre os DOIS nucleos pagos.
BBOX = (38.630, -9.245, 38.690, -9.140)

# CORES: caixas apertadas que RECORTAM os tracos da lista curada (so bufferizamos
# arestas curadas cujo ponto medio cai num CORE).
CORE_ALMADA = (38.6730, -9.1700, 38.6870, -9.1450)   # Almada Velha + eixo central + Cacilhas
CORE_COSTA = (38.6380, -9.2400, 38.6520, -9.2230)    # Costa da Caparica centro
CORES = (CORE_ALMADA, CORE_COSTA)

# (1+2+3) Parques pagos + parquimetros + pracas + provas de uso pago no bbox.
QUERY_ALVO = r"""
[out:json][timeout:180];
(
  way["amenity"="parking"]["fee"="yes"]({s},{w},{n},{e});
  relation["amenity"="parking"]["fee"="yes"]({s},{w},{n},{e});
  node["vending"="parking_tickets"]({s},{w},{n},{e});
  node["amenity"="vending_machine"]["vending"="parking_tickets"]({s},{w},{n},{e});
  node["man_made"="parking_meter"]({s},{w},{n},{e});
  node["amenity"="parking_entrance"]({s},{w},{n},{e});
  way["place"="square"]({s},{w},{n},{e});
  way["highway"="pedestrian"]["area"="yes"]({s},{w},{n},{e});
  way["service"="parking_aisle"]({s},{w},{n},{e});
);
out tags geom;
""".format(s=BBOX[0], w=BBOX[1], n=BBOX[2], e=BBOX[3])

# (vias) Geometria de todas as vias highway com nome no bbox.
QUERY_VIAS = r"""
[out:json][timeout:180];
(
  way["highway"]["name"]({s},{w},{n},{e});
);
out tags geom;
""".format(s=BBOX[0], w=BBOX[1], n=BBOX[2], e=BBOX[3])

# Semi-largura (m) do buffer de eixo -> banda ~26 m. (SNAP/ALCANCE mais
# permissivos que o padrao por ser malha densa de centro.)
BUFFER_M = 13.0
SNAP_M = 28.0
ALCANCE_M = 60.0
PRACA_PARQ_M = 80.0   # dist. max parquimetro->praca para a aceitar

# ---------------------------------------------------------------------------
# LISTA CURADA WeMob (custom, nao migravel): casa por substring sem acentos
# contra as vias REAIS do OSM e recorta-se aos CORES.
# ---------------------------------------------------------------------------
RUAS_PAGAS_CENTRO = [
    # --- Almada Velha / centro (zona amarela A4 + eixo central) ---
    "rua manuel de sousa coutinho",
    "adelaide coutinho",                 # Praca Dr.a Adelaide Coutinho
    "rua conde ferreira",
    "leonel duarte ferreira",
    "visconde almeida garrett",
    "academia almadense",                # Travessa da Academia Almadense
    "rua capitao leitao",                # eixo vermelho (alta rotacao)
    "rua das pescadoras",
    "rua bernardo francisco da costa",
    "rua latino coelho",
    "rua dom joao de castro",
    "rua trindade coelho",
    "rua marcos de assuncao",
    "rua santa joana princesa",
    "rua infante dom henrique",          # eixo central
    "rua dom nuno alvares pereira",
    "rua jose maria barbosa",
    "rua francisco lazaro",
    "praca da liberdade",
    "praca mac bride",
    "rua doutor antonio jose de almeida",
    "avenida aliança povo mfa",          # eixo central ate Rotunda dos Bancos
    "alianca povo mfa",
    # --- Cacilhas (interface fluvial) ---
    "rua do ginjal",
    "rua cândido dos reis",
    "candido dos reis",
    # --- Costa da Caparica (centro, zona amarela) ---
    "avenida 1 de maio",
    "avenida general humberto delgado",
    "rua dos pescadores",
    "rua mestre manuel",
    "avenida dom afonso henriques",
    "rua muralha da praia",
]

# Eixos VERMELHOS (alta rotacao) -> tarifa vermelha.
_ZONA_VERMELHA = (
    "rua capitao leitao",
    "alianca povo mfa",
)
# Eixos da COSTA DA CAPARICA -> tarifa Costa (amarela).
_ZONA_COSTA = (
    "avenida 1 de maio", "avenida general humberto delgado", "rua dos pescadores",
    "rua mestre manuel", "avenida dom afonso henriques", "rua muralha da praia",
)

# Tarifa/horario por cor de zona (fonte: WeMob / CM-Almada, 2026).
TARIFA_VERDE = "Zona verde (baixa rotacao): ~0,40 EUR/h"
TARIFA_AMARELA = "Zona amarela (media rotacao): ~0,60 EUR/h (Almada Velha: 0,15 EUR/15min)"
TARIFA_VERMELHA = "Zona vermelha (alta rotacao): ~0,80 EUR/h"
TARIFA_COSTA = "Costa da Caparica (zona amarela): ~0,60 EUR/h"
HORARIO_ZONA = "Dias uteis ~09:00-19:00 (Dom/feriados gratis); residentes c/ distico isentos"
TIPO_RUA = "eixo viario tarifado WeMob (estacionamento de rua)"

PASTA = Path(__file__).resolve().parent
RAW = PASTA / "raw" / "almada_overpass.json"
RAW_VIAS = PASTA / "raw" / "almada_vias_centro.json"
SAIDA = PASTA / "zonas_almada.geojson"


# ---------------------------------------------------------------------------
def descarregar():
    print("A descarregar parques pagos + parquimetros de Almada (OSM/Overpass)...")
    pedir_overpass(QUERY_ALVO, RAW)
    print("A descarregar geometria das vias do nucleo (OSM/Overpass)...")
    pedir_overpass(QUERY_VIAS, RAW_VIAS)


# ---------------------------------------------------------------------------
# Custom: normalizacao de texto + CORES + tarifa por cor (engine nao cobre)
# ---------------------------------------------------------------------------
def _sem_acentos(s):
    return "".join(
        c for c in unicodedata.normalize("NFD", s or "")
        if unicodedata.category(c) != "Mn"
    ).lower()


def _ponto_nos_cores(lon, lat):
    """O ponto cai dentro de algum CORE apertado (Almada centro / Costa)?"""
    for (s, w, n, e) in CORES:
        if s <= lat <= n and w <= lon <= e:
            return True
    return False


def _tarifa_para_rua(nome):
    """Escolhe a tarifa textual da zona/cor WeMob a que a rua pertence."""
    n = _sem_acentos(nome)
    if any(a in n for a in _ZONA_VERMELHA):
        return TARIFA_VERMELHA
    if any(a in n for a in _ZONA_COSTA):
        return TARIFA_COSTA
    return TARIFA_AMARELA


def _runs_contiguos(indices):
    """Agrupa indices de aresta em runs de indices consecutivos (§2B)."""
    runs = []
    for i in indices:
        if runs and i == runs[-1][-1] + 1:
            runs[-1].append(i)
        else:
            runs.append([i])
    return runs


# ---------------------------------------------------------------------------
# Parquimetros + vias nomeadas (leitura crua, local)
# ---------------------------------------------------------------------------
def _parquimetros(elements):
    """Pontos (lat,lon,op) dos parquimetros mapeados no OSM."""
    pts = []
    for e in elements:
        if e.get("type") != "node":
            continue
        tags = e.get("tags", {})
        if (tags.get("vending") == "parking_tickets"
                or tags.get("man_made") == "parking_meter"):
            lat, lon = e.get("lat"), e.get("lon")
            if lat is not None and lon is not None:
                pts.append((lat, lon, tags.get("operator")))
    return pts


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
# (2) Parquimetros -> snap -> buffer de eixo do troco (§2B: 1 poligono/troco)
# ---------------------------------------------------------------------------
def _features_parquimetros(named, parquimetros):
    """Buffer do eixo das ruas com parquimetro OSM -> 1 poligono por TROCO.

    Cada parquimetro -> via mais proxima dentro de SNAP_M; bufferizam-se as
    arestas a <= ALCANCE_M (ao longo do eixo) de algum parquimetro, agrupadas em
    trocos contiguos. Devolve (feats, ruas, ligados, orfaos)."""
    parq_por_via = collections.defaultdict(list)
    via_por_id = {}
    ligados, orfaos = 0, 0
    for (lat, lon, _op) in parquimetros:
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
        for nrun, run in enumerate(_runs_contiguos(cobertas)):
            sub = pts[run[0]: run[-1] + 2]
            a = _buffer_polyline(sub, BUFFER_M)
            if a is None or len(a) < 4:
                continue
            feats.append({
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [a]},
                "properties": {
                    "id": f"osm-way-{eid}-troco{nrun}",
                    "tarifa": tarifa,
                    "horario": HORARIO_ZONA,
                    "tipo": TIPO_RUA,
                    "produto": nome,
                    "categoria": "pago",
                    "fonte": (f"OSM highway (eixo) + buffer {int(BUFFER_M)} m; "
                              "parquimetro vending=parking_tickets (WeMob)"),
                },
            })
    return feats, ruas, ligados, orfaos


# ---------------------------------------------------------------------------
# (2b) Lista curada WeMob -> buffer de eixo recortado aos CORES (§2B: troco)
# ---------------------------------------------------------------------------
def _features_vias_curadas(named, ja_usadas):
    """Buffer do eixo das vias da lista curada WeMob -> 1 Feature por RUA NOMEADA
    (nao por OSM way). Os ways curados do mesmo nome sao COSTURADOS em cadeias
    contiguas (costurar_segmentos), cada cadeia recortada aos CORES e bufferizada
    por troco contiguo; os aneis da rua juntam-se num so Feature (Polygon se 1
    anel, senao MultiPolygon). Salta ways ja cobertos por parquimetro."""
    alvos = [_sem_acentos(r) for r in RUAS_PAGAS_CENTRO]
    por_nome = {}
    for (el, nome, pts) in named:
        if el["id"] in ja_usadas:
            continue
        nome_norm = _sem_acentos(nome)
        if not any(a in nome_norm for a in alvos):
            continue
        por_nome.setdefault(nome, []).append(pts)

    feats = []
    usadas = set()
    for nome, segmentos in por_nome.items():
        tarifa = _tarifa_para_rua(nome)
        aneis = []
        for cadeia in costurar_segmentos(segmentos):
            cobertas = [
                i for i in range(len(cadeia) - 1)
                if _ponto_nos_cores((cadeia[i][0] + cadeia[i + 1][0]) / 2.0,
                                    (cadeia[i][1] + cadeia[i + 1][1]) / 2.0)
            ]
            for run in _runs_contiguos(cobertas):
                sub = cadeia[run[0]: run[-1] + 2]
                a = _buffer_polyline(sub, BUFFER_M)
                if a is not None and len(a) >= 4:
                    aneis.append(a)
        if not aneis:
            continue
        usadas.add(nome)
        nome_id = "-".join(_sem_acentos(nome).split())
        if len(aneis) == 1:
            geom = {"type": "Polygon", "coordinates": [aneis[0]]}
        else:
            geom = {"type": "MultiPolygon", "coordinates": [[a] for a in aneis]}
        feats.append({
            "type": "Feature",
            "geometry": geom,
            "properties": {
                "id": f"osm-via-almada-{nome_id}",
                "tarifa": tarifa,
                "horario": HORARIO_ZONA,
                "tipo": TIPO_RUA,
                "produto": nome,
                "categoria": "pago",
                "fonte": ("OSM highway (eixo) + buffer; "
                          "lista curada de eixos tarifados WeMob (wemob.pt)"),
            },
        })
    return feats, usadas


# ---------------------------------------------------------------------------
# (3) Pracas de parque (dupla prova) — custom (tarifa por cor)
# ---------------------------------------------------------------------------
def _features_pracas(elements, parquimetros):
    """Pracas/largos abertos usados como parque pago -> poligono REAL, com dupla
    prova (prova de uso pago dentro + parquimetro a <= PRACA_PARQ_M). Usa
    ponto_no_poligono/via_dist_min do engine; tarifa por cor de zona."""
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
        perto = False
        pts = [(a[i][0], a[i][1]) for i in range(len(a))]
        for (la, lo, _op) in parquimetros:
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
                "tipo": "praca de parque (estacionamento tarifado WeMob)",
                "produto": nome,
                "categoria": "pago",
                "fonte": ("OSM place=square com parking_aisle/parking_entrance "
                          "+ parquimetro WeMob"),
            },
        })
    return feats, usadas


# ---------------------------------------------------------------------------
def normalizar():
    import json
    alvo = json.loads(RAW.read_text(encoding="utf-8")).get("elements", [])
    vias = json.loads(RAW_VIAS.read_text(encoding="utf-8")).get("elements", [])

    parq = _parquimetros(alvo)
    named = _vias_nomeadas(vias)

    # (1) parques fee=yes via engine (sem tarifa default -> tarifa dos tags ou None)
    parques = features_parques(alvo, {})
    # (2) buffer de eixo (parquimetros OSM, tarifa por cor)
    feats_parq, ruas_parq, ligados, orfaos = _features_parquimetros(named, parq)
    ja_usadas = {int(f["properties"]["id"].split("-")[2]) for f in feats_parq}
    # (2b) lista curada WeMob recortada aos CORES
    feats_curadas, ruas_curadas = _features_vias_curadas(named, ja_usadas)
    # (3) pracas de parque (dupla prova)
    feats_pracas, pracas_usadas = _features_pracas(alvo, parq)

    todas = parques + feats_parq + feats_curadas + feats_pracas

    # (4) recorte: centroide da feature dentro do concelho de Almada (engine)
    aneis_conc = carregar_limite_concelho("almada")
    if not aneis_conc:
        print("  AVISO: fronteira de 'almada' nao encontrada; sem recorte")
        feats = todas
        descartadas = 0
    else:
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
    print(f"  vias curadas WeMob usadas ({len(ruas_curadas)}):")
    for nome in sorted(ruas_curadas):
        print(f"     {nome}")
    print(f"  pracas de parque ({len(pracas_usadas)}): {', '.join(pracas_usadas) or '—'}")
    print(f"  features descartadas (fora do concelho): {descartadas}")

    gravar_atomico({"type": "FeatureCollection", "features": feats}, SAIDA)
    return feats


def resumo(feats):
    print(f"\nTotal de features: {len(feats)}")
    cat = collections.Counter(f["properties"]["categoria"] for f in feats)
    print("Por categoria:")
    for k, n in cat.most_common():
        print(f"  {n:4d}  {k}")
    origem = collections.Counter(
        ("praca" if "-square-" in f["properties"]["id"]
         else ("rua" if ("-troco" in f["properties"]["id"]
                         or "-via-almada-" in f["properties"]["id"]) else "parque"))
        for f in feats
    )
    print("Por origem:")
    for k, n in origem.most_common():
        print(f"  {n:4d}  {k}")
    print(f"\nFicheiro escrito em: {SAIDA}")


if __name__ == "__main__":
    if "--offline" not in sys.argv:
        descarregar()
    resumo(normalizar())
