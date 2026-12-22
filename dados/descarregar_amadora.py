#!/usr/bin/env python3
"""
Recolha de dados de estacionamento PAGO da Amadora (slug "amadora").

REFACTOR PARCIAL (Phase 3/4): este script CONTINUA custom (can_be_generic=false)
porque depende de uma LISTA CURADA de eixos centrais que o OSM nao mapeia. Mas as
PARTES COMUNS passam a vir do engine generico `osm_zonas.py` em vez de duplicadas:

  - Overpass (pedir_overpass) + queries (construir_query_alvo/_vias)
  - geometria (anel, proj_local, distancias, _buffer_polyline, abcissas)
  - parques fee=yes (features_parques)
  - parquimetros + buffer de eixo OSM (parquimetros + features_buffer_eixo)
  - pracas com dupla prova (features_pracas)
  - recorte pelo concelho (carregar_limite_concelho, _feature_no_concelho)
  - escrita atomica (gravar_atomico) e resumo (resumo)

Fica LOCAL apenas o que o engine NAO cobre (a logica custom da Amadora):

  (2b) LISTA CURADA DA ZEDL CENTRAL: o OSM quase NAO mapeia parquimetros da
      Amadora (a consulta Overpass devolve apenas ~2 nodes parking_tickets, no
      extremo NO/Reboleira, a ~800 m do centro civico). So com esses 2 nodes a
      zona paga nao cobriria a Venteira / Av. Miguel Bombarda. Por isso, alem das
      ruas com parquimetro OSM, bufferiza-se TAMBEM o eixo de uma LISTA CURADA dos
      arruamentos estruturantes tarifados pelo operador (Amadora Mobility / ZEDL
      Regulamento 344/2026):
        - casa nomes de via por SUBSTRING sem acentos contra RUAS_PAGAS_CENTRO;
        - recorta ao CORE (segunda caixa, distinta do recorte por concelho) para
          a mancha colar ao nucleo civico e nao escorrer para a periferia;
        - salta vias ja cobertas por parquimetro OSM (ja_usadas);
        - §2B: agrupa arestas cobertas em TROCOS CONTIGUOS e bufferiza cada troco
          de UMA SO VEZ com osm_zonas._buffer_polyline (1 poligono por troco, nao
          1 retangulo por aresta — como no engine).

  categoria='pago'; tarifa/horario do operador Amadora Mobility (ZEDL).

CONFIANCA: media-baixa. Dados de voluntarios (OSM, ODbL), nao oficiais. Ver
dados/AMADORA.md.

So biblioteca-padrao (urllib, via osm_zonas). Como correr:
    python3 dados/descarregar_amadora.py
    python3 dados/descarregar_amadora.py --offline   # usa raws em disco (sem rede)

Fontes:
  Overpass:        https://overpass-api.de/api/interpreter (fallbacks no engine)
  Regulamento:     https://files.diariodarepublica.pt/2s/2026/04/065000000/0035800381.pdf
  Operador:        https://amadoramobility.pt/onde-estacionar/
  Telpark:         https://www.telpark.com/en/cities/amadora/
"""

import sys
import unicodedata

import osm_zonas as oz

# ---------------------------------------------------------------------------
# CONFIG da cidade (consumida pelo engine para as partes comuns).
# ---------------------------------------------------------------------------
CONFIG = {
    "slug": "amadora",
    "bbox": [38.745, -9.245, 38.770, -9.205],
    "layers": ["parques_fee", "parquimetros_buffer", "pracas"],
    # Semi-largura (m) do buffer de eixo -> banda ~26 m. Estreito o suficiente
    # para NAO alcancar as ruas perpendiculares (que ficam gratis).
    "buffer_m": 13.0,
    # Raio (m) de snap parquimetro->via mais proxima (ponto-a-segmento).
    "snap_m": 28.0,
    # Comprimento (m) do troco bufferizado a volta de cada parquimetro.
    "alcance_m": 60.0,
    # Distancia maxima (m) parquimetro<->praca-de-parque para a aceitar.
    "praca_parq_m": 80.0,
    "operador": "Amadora Mobility (ZEDL / Regulamento 344/2026)",
    "tarifa": (
        "Zona 1/Azul ~0,30-1,55 EUR; Zona 2/Verde ~0,25-2,40 EUR "
        "(por duracao, ate ao maximo da zona)"
    ),
    "horario": "Seg-Sex 09:00-19:00; Sab/Dom/feriados gratis",
    "tipo": "zona azul/verde (estacionamento de rua, eixo de via)",
    "recorte_concelho": True,
}

# CORE: caixa apertada (s, w, n, e) usada para RECORTAR os tracos da lista curada
# (2b). O Overpass devolve a geometria completa de uma via mesmo que se estenda
# para fora do centro; so bufferizamos as arestas curadas cujo ponto medio cai no
# CORE -> a mancha fica colada ao nucleo central e nao escorre para a periferia.
# DISTINTA do recorte por concelho.
CORE = (38.7505, -9.2400, 38.7660, -9.2185)

# LISTA CURADA dos eixos centrais tarifados (ZEDL central, Venteira + nucleo da
# Mina de Agua, a volta da Camara). O OSM nao mapeia parquimetros aqui, por isso
# estes eixos sao a ancora da zona paga central. Casa-se por substring, sem
# acentos/maiusculas.
RUAS_PAGAS_CENTRO = [
    # eixos estruturantes do centro (Venteira / Mina de Agua)
    "avenida miguel bombarda",
    "avenida da republica",
    "avenida combatentes da grande guerra",
    "avenida cardoso lopes",
    "avenida gago coutinho",
    "avenida dom jose i",
    "avenida doutor jose pontes",
    "avenida conde castro guimaraes",
    "avenida dom carlos i",
    # nucleo civico imediato (Camara / Praca 25 de Abril / centro historico)
    "praca 25 de abril",
    "praca dona maria ii",
    "praca jose cardoso pires",
    "largo doutor dario gandra nunes",
    "largo 1 de dezembro",
    "rua elias garcia",
    "rua 5 de outubro",
    "rua 1 de maio",
    "rua 1 de dezembro",
    "rua 9 de abril",
    "rua dom dinis",
    "rua dona maria i",
    "rua afonso de albuquerque",
    "rua antero de quental",
    "rua antonio aleixo",
    "rua augusto gil",
]


# ---------------------------------------------------------------------------
# LOGICA CUSTOM (nao coberta pelo engine): lista curada + recorte CORE.
# Reusa a geometria do engine (_buffer_polyline, troços contiguos) — §2B.
# ---------------------------------------------------------------------------
def _sem_acentos(s):
    return "".join(
        c for c in unicodedata.normalize("NFD", s or "")
        if unicodedata.category(c) != "Mn"
    ).lower()


def _id_rua(nome):
    """Slug estavel a partir do nome da rua (sem acentos, hifens)."""
    base = _sem_acentos(nome)
    slug = "".join(c if c.isalnum() else "-" for c in base)
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-")


def _features_vias_curadas(vias_elements, ja_usadas, config):
    """Buffer do eixo das vias da lista curada da ZEDL central (recortado ao CORE).

    Recolhe, por RUA NOMEADA, os troços contiguos cujo ponto medio cai no CORE;
    COSTURA os troços de todas as ways dessa rua em cadeias continuas
    (osm_zonas.costurar_segmentos) e bufferiza cada cadeia
    (osm_zonas._buffer_polyline). Emite 1 Feature por nome (Polygon se 1 anel,
    senao MultiPolygon) — em vez de 1 poligono por aresta/way.
    Salta vias ja cobertas por parquimetro OSM (ja_usadas). Devolve (feats, ruas).
    """
    buffer_m = config["buffer_m"]
    tarifa = config.get("tarifa")
    horario = config.get("horario")
    tipo = config.get("tipo")
    alvos = [_sem_acentos(r) for r in RUAS_PAGAS_CENTRO]
    s, w, n, e = CORE

    # vias com nome (mesmo formato que osm_zonas.features_buffer_eixo)
    named = []
    for el in vias_elements:
        if el.get("type") != "way" or "geometry" not in el:
            continue
        nome = el.get("tags", {}).get("name")
        if not nome:
            continue
        pts = [(p["lon"], p["lat"]) for p in el["geometry"]]
        if len(pts) >= 2:
            named.append((el, nome, pts))

    # acumula, por nome de rua, as polylines CRUAS das ways que casam a lista
    # curada (matching por fronteira de palavra). A costura junta ways contiguas
    # ANTES de cortar ao CORE; o recorte ao CORE e o buffer sao feitos por cadeia
    # costurada (ordem correta: costurar -> clip -> buffer).
    por_nome = {}
    for (el, nome, pts) in named:
        if el["id"] in ja_usadas:
            continue
        padded = " " + _sem_acentos(nome) + " "
        if not any((" " + a + " ") in padded for a in alvos):
            continue
        por_nome.setdefault(nome, []).append(pts)

    feats = []
    ruas = {}
    for nome, segmentos in por_nome.items():
        aneis = []
        for cadeia in oz.costurar_segmentos(segmentos):
            # corta a cadeia costurada em runs contiguos dentro do CORE, depois
            # bufferiza cada run (1 anel por troco continuo no CORE).
            run = []
            for (lon1, lat1), (lon2, lat2) in zip(cadeia, cadeia[1:]):
                mlon, mlat = (lon1 + lon2) / 2.0, (lat1 + lat2) / 2.0
                if s <= mlat <= n and w <= mlon <= e:
                    if not run:
                        run = [(lon1, lat1)]
                    run.append((lon2, lat2))
                elif run:
                    a = oz._buffer_polyline(run, buffer_m)
                    if a is not None and len(a) >= 4:
                        aneis.append(a)
                    run = []
            if run:
                a = oz._buffer_polyline(run, buffer_m)
                if a is not None and len(a) >= 4:
                    aneis.append(a)
        if not aneis:
            continue
        ruas[nome] = len(aneis)
        if len(aneis) == 1:
            geometry = {"type": "Polygon", "coordinates": [aneis[0]]}
        else:
            geometry = {"type": "MultiPolygon",
                        "coordinates": [[a] for a in aneis]}
        feats.append({
            "type": "Feature",
            "geometry": geometry,
            "properties": {
                "id": f"osm-zedl-amadora-{_id_rua(nome)}",
                "tarifa": tarifa,
                "horario": horario,
                "tipo": tipo,
                "produto": nome,
                "categoria": "pago",
                "fonte": ("OSM highway (eixo) + buffer; lista curada "
                          "ZEDL Amadora Mobility/Regulamento 344/2026"),
            },
        })
    return feats, ruas


# ---------------------------------------------------------------------------
def correr(descarregar=True):
    slug = CONFIG["slug"]
    raw_alvo = oz.PASTA / "raw" / f"{slug}_overpass.json"
    raw_vias = oz.PASTA / "raw" / f"{slug}_vias_centro.json"
    saida = oz.PASTA / f"zonas_{slug}.geojson"

    print(f"== {slug} ==  (refactor parcial sobre osm_zonas) layers={CONFIG['layers']}")

    aneis = oz.carregar_limite_concelho(slug) if CONFIG.get("recorte_concelho") else []
    if CONFIG.get("recorte_concelho") and not aneis:
        print(f"  AVISO: fronteira de '{slug}' nao encontrada; sem recorte de concelho")

    # --- download (via engine) ---
    if descarregar:
        print("A descarregar elementos-alvo (parques/parquimetros/pracas)...")
        oz.pedir_overpass(oz.construir_query_alvo(CONFIG), raw_alvo)
        print("A descarregar geometria das vias do centro...")
        oz.pedir_overpass(oz.construir_query_vias(CONFIG), raw_vias)
    alvo = oz._elementos(raw_alvo)
    vias = oz._elementos(raw_vias)

    parqs = oz.parquimetros(alvo)
    if aneis:
        parqs = [p for p in parqs if oz.dentro_concelho(p["lon"], p["lat"], aneis)]

    # (1) parques fee=yes
    parques = oz.features_parques(alvo, CONFIG)

    # (2) ruas com parquimetro OSM -> buffer de eixo por troco (engine)
    feats_parq, ruas_parq, ligados, orfaos = oz.features_buffer_eixo(vias, parqs, CONFIG)
    # vias ja cobertas por parquimetro OSM (id "osm-way-{eid}-troco{n}")
    ja_usadas = {int(f["properties"]["id"].split("-")[2]) for f in feats_parq}

    # (2b) LISTA CURADA da ZEDL central (custom, recorte CORE)
    feats_curadas, ruas_curadas = _features_vias_curadas(vias, ja_usadas, CONFIG)

    # (3) pracas de parque com dupla prova (engine)
    feats_pracas, pracas_usadas = oz.features_pracas(alvo, parqs, CONFIG)

    todas = parques + feats_parq + feats_curadas + feats_pracas

    # (4) recorte por concelho (centroide)
    if aneis:
        antes = len(todas)
        todas = [f for f in todas if oz._feature_no_concelho(f, aneis)]
        print(f"  recorte pelo concelho: {antes} -> {len(todas)} "
              f"(descartadas {antes - len(todas)} fora de {slug})")

    print(f"  parquimetros OSM: {len(parqs)} (ligados a rua: {ligados}, "
          f"orfaos >{int(CONFIG['snap_m'])}m: {orfaos})")
    print(f"  parques fee=yes: {len(parques)}")
    print(f"  ruas com parquimetro OSM ({len(ruas_parq)}): "
          f"{', '.join(sorted(ruas_parq)) or '—'}")
    print(f"  vias curadas da ZEDL central usadas ({len(ruas_curadas)}): "
          f"{', '.join(sorted(ruas_curadas)) or '—'}")
    print(f"  pracas de parque ({len(pracas_usadas)}): {', '.join(pracas_usadas) or '—'}")

    oz.gravar_atomico({"type": "FeatureCollection", "features": todas}, saida)
    oz.resumo(todas)
    print(f"\nFicheiro escrito em: {saida}")
    return todas


if __name__ == "__main__":
    correr(descarregar="--offline" not in sys.argv)
