#!/usr/bin/env python3
"""
Recolha de dados de Torres Vedras — Estacionamento de Duracao Limitada (bolsas
mistas / "zona azul") gerido pela Promotorres, E.M.

REFACTOR PARCIAL SOBRE O ENGINE (osm_zonas.py)
----------------------------------------------
Torres Vedras NAO e' uma cidade 100% generica (can_be_generic=false): tem uma
ANCORA CURADA do centro civico (lista de ruas + caixa CORE de recorte + matching
de nomes sem acentos) que o engine generico nao cobre. Por isso este script faz
um refactor PARCIAL:

  - reutiliza do engine TUDO o que e' comum: pedido Overpass (escrita atomica
    .tmp.{pid}), construcao das queries por layers, geometria, parques fee=yes,
    parquimetros (dupla prova vending=parking_tickets / man_made=parking_meter),
    buffer do eixo das ruas com parquimetro (agora §2B: 1 poligono por TROCO
    contiguo, nao 1 retangulo por aresta), pracas com dupla prova, gravar_atomico
    e resumo;
  - mantem LOCAL apenas a peca custom: _features_vias_curadas (centro civico).

As ZONAS A..J (tag zone=A..J de cada parquimetro) sao propagadas para o campo
`tipo` de cada troco pelo engine via flag tag_zona=True.

CONTEXTO / INVESTIGACAO DE FONTES OFICIAIS
------------------------------------------
O estacionamento pago de superficie na cidade de Torres Vedras e gerido pela
Promotorres — Promocao e Desenvolvimento de Torres Vedras, E.M. A cidade esta
dividida em Zonas de Estacionamento (A a J). Dentro dessas zonas ha "Bolsas de
Estacionamento de Duracao Limitada Mista" (estacionamento pago + limite de
permanencia) e bolsas reservadas a residentes. O pagamento e' por parcometros
Parkeon (marca Strada, 2013) ou pela app paySimplex.

Nao existe conjunto de POLIGONOS OFICIAIS exportavel (GeoPortal municipal corre
sobre Intergraph/Hexagon, sem REST/GeoJSON; dados.gov.pt sem dataset com
geometria; a delimitacao oficial existe so em PDF raster — ANEXO I). Por isso a
mancha paga e' aproximada por buffer do EIXO das ruas com parquimetro.

  (1) PARQUES/BOLSAS PAGOS (poligonos reais): amenity=parking + fee=yes.
  (2) PARCOMETROS (nodes): vending=parking_tickets / man_made=parking_meter
      (operator=Promotorres, cada um com tag zone=A..J). Snap a' via mais
      proxima dentro de SNAP_M.
  (3) Buffer do eixo das ruas com parquimetro (semi-largura BUFFER_M ~13,5 m,
      banda ~27 m), so o troco a <= ALCANCE_M de um parquimetro. A zona (A..J)
      do parquimetro mais proximo vai para `tipo`.
  (2b) ANCORA CURADA DO CENTRO CIVICO: o parcometro OSM mais proximo do centro
      esta a ~78 m ao longo da Avenida 5 de Outubro, fora da janela ALCANCE_M.
      Em vez de alargar a janela, bufferiza-se o EIXO INTEIRO de uma lista curada
      de vias centrais (RUAS_PAGAS_CENTRO), recortada ao CORE. Estilo Amadora.
  (4) PRACAS/LARGOS DE PARQUE: poligono real de place=square / highway=pedestrian
      (area), mas SO com dupla prova (parking_entrance/parking_aisle dentro do
      poligono E um parcometro a <= PRACA_PARQ_M).

TARIFA/HORARIO: oficiais do operador (Promotorres / mobilidade-tvedras.pt):
  - Horario pago: Seg-Sex 09:00-19:00; Sab 09:00-13:00 (fora disto: gratis).
  - Tarifa bolsas mistas: 1a hora 0,30 EUR; 2a hora 0,50 EUR; 3a e 4a hora
    1,00 EUR cada.

So biblioteca-padrao (urllib, via engine). Como correr:
    python3 dados/descarregar_torres_vedras.py            (com rede)
    python3 dados/descarregar_torres_vedras.py --offline  (raws ja em disco)

Fontes consultadas:
  Overpass:       https://overpass-api.de/api/interpreter
  Operador:       https://www.mobilidade-tvedras.pt/ (Promotorres, E.M.)
  Tarifas/horario:https://promotorres.pt/mobilidade-index/estacionamento-a-superficie/
  ANEXO I (mapa): https://www.mobilidade-tvedras.pt/wp-content/uploads/zonas-estacionamentos/ANEXO-I-MAPA-DAS-ZONAS-E-BOLSAS-DE-ESTACIONAMENTO.pdf
  GeoPortal:      https://portalgeo.cm-tvedras.pt/PortalEPL/  (Intergraph, sem REST)
"""

import sys
import collections
import unicodedata

from osm_zonas import (
    PASTA,
    pedir_overpass,
    construir_query_alvo,
    construir_query_vias,
    _elementos,
    _buffer_polyline,
    features_parques,
    parquimetros,
    features_buffer_eixo,
    features_pracas,
    gravar_atomico,
    resumo,
)

# ---------------------------------------------------------------------------
# Configuracao da cidade (parametros do engine + extras custom).
# ---------------------------------------------------------------------------
TARIFA_ZONA = "1a h 0,30 EUR; 2a h 0,50 EUR; 3a/4a h 1,00 EUR cada"
HORARIO_ZONA = "Seg-Sex 09:00-19:00; Sab 09:00-13:00; restante gratis"
TIPO_BOLSA = "bolsa de duracao limitada (eixo de rua, parcometro Promotorres)"

CONFIG = {
    "slug": "torres_vedras",
    # bbox do NUCLEO CENTRAL (s, w, n, e). Apertado para nao marcar a cidade toda.
    "bbox": [39.080, -9.275, 39.105, -9.245],
    "layers": ["parques_fee", "parquimetros_buffer", "pracas"],
    "buffer_m": 13.5,     # semi-largura do buffer do eixo (banda ~27 m)
    "snap_m": 28.0,       # raio de snap parcometro -> via
    "alcance_m": 45.0,    # comprimento do troco bufferizado a volta do parcometro
    "praca_parq_m": 80.0,  # dist. max. parcometro -> praca para a aceitar
    "operador": "Promotorres, E.M. (Promocao e Desenvolvimento de Torres Vedras)",
    "tarifa": TARIFA_ZONA,
    "horario": HORARIO_ZONA,
    "tipo": TIPO_BOLSA,
    "tag_zona": True,     # propaga zona A..J do parquimetro para `tipo`
    "recorte_concelho": False,  # recorte por bbox + CORE, nao por concelho
}

# (2b) ANCORA CURADA DO CENTRO CIVICO. O parcometro OSM mais proximo do centro
# de Torres Vedras esta a ~78 m do ponto de referencia ao longo da Avenida 5 de
# Outubro — fora da janela ALCANCE_M (45 m). Em vez de alargar ALCANCE_M para
# todos os parcometros (re-introduz bleed em toda a cidade), bufferiza-se o EIXO
# INTEIRO de uma lista curada de vias centrais, recortado ao CORE — o mesmo
# padrao da Amadora. Continua a ser buffer de eixo, nao escorre para as
# perpendiculares. Casa-se por substring, sem acentos/maiusculas.
RUAS_PAGAS_CENTRO = [
    "avenida 5 de outubro",   # eixo central onde assenta o centro civico
]

# CORE: caixa apertada que recorta a lista curada — so se bufferiza a aresta cujo
# ponto medio caia aqui, para a mancha ficar colada ao nucleo civico.
CORE = (39.0885, -9.2625, 39.0950, -9.2520)   # (s, w, n, e)

RAW = PASTA / "raw" / "torres_vedras_overpass.json"
RAW_VIAS = PASTA / "raw" / "torres_vedras_vias_centro.json"
SAIDA = PASTA / "zonas_torres_vedras.geojson"


# ---------------------------------------------------------------------------
# PECA CUSTOM (nao coberta pelo engine generico): ancora curada do centro civico.
# ---------------------------------------------------------------------------
def _sem_acentos(s):
    """minusculas sem acentos (para casar nomes de rua de forma robusta)."""
    return "".join(c for c in unicodedata.normalize("NFD", (s or "").lower())
                   if unicodedata.category(c) != "Mn")


def _features_vias_curadas(vias_elements):
    """(2b) Buffer do eixo das vias da lista curada, recortado ao CORE.

    So considera arestas cujo ponto medio cai no CORE; agrupa-as em TROCOS
    contiguos e bufferiza cada troco de UMA so vez com _buffer_polyline do engine
    (1 poligono por troco, estilo §2B, em vez de 1 retangulo por aresta). NAO
    salta vias com parcometro: a avenida central tem parcometros so num extremo, e
    a janela ALCANCE_M deixaria o centro de fora; queremos o eixo da via curada
    dentro do CORE pago. A sobreposicao com os trocos por parcometro e' inocua
    (ids distintos `-cur` vs `-troco`, ponto-em-poligono por feature).

    Devolve (features, nomes_usados).
    """
    alvos = [_sem_acentos(r) for r in RUAS_PAGAS_CENTRO]
    s, w, n, e = CORE
    feats, usadas = [], set()
    for el in vias_elements:
        if el.get("type") != "way" or "geometry" not in el:
            continue
        tags = el.get("tags", {})
        nome = tags.get("name")
        if not nome or not tags.get("highway"):
            continue
        nome_norm = _sem_acentos(nome)
        if not any(a in nome_norm for a in alvos):
            continue
        pts = [(p["lon"], p["lat"]) for p in el["geometry"]]
        # indices das arestas cujo ponto medio cai no CORE
        cobertas = []
        for i in range(len(pts) - 1):
            mlon = (pts[i][0] + pts[i + 1][0]) / 2.0
            mlat = (pts[i][1] + pts[i + 1][1]) / 2.0
            if s <= mlat <= n and w <= mlon <= e:
                cobertas.append(i)
        # agrupar em runs de indices consecutivos -> 1 poligono por troco
        runs = []
        for i in cobertas:
            if runs and i == runs[-1][-1] + 1:
                runs[-1].append(i)
            else:
                runs.append([i])
        for nrun, run in enumerate(runs):
            sub = pts[run[0]: run[-1] + 2]
            anel_ = _buffer_polyline(sub, CONFIG["buffer_m"])
            if anel_ is None or len(anel_) < 4:
                continue
            usadas.add(nome)
            feats.append({
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [anel_]},
                "properties": {
                    "id": f"osm-way-{el['id']}-cur{nrun}",
                    "tarifa": TARIFA_ZONA,
                    "horario": HORARIO_ZONA,
                    "tipo": TIPO_BOLSA + " — centro civico",
                    "produto": nome,
                    "categoria": "pago",
                    "fonte": ("OSM highway (eixo) + buffer; ancora curada do "
                              "centro civico (ZEDL Promotorres)"),
                },
            })
    return feats, usadas


# ---------------------------------------------------------------------------
def descarregar():
    print("A descarregar parques pagos + parcometros de Torres Vedras (OSM/Overpass)...")
    pedir_overpass(construir_query_alvo(CONFIG), RAW)
    print("A descarregar geometria das vias do centro (OSM/Overpass)...")
    pedir_overpass(construir_query_vias(CONFIG), RAW_VIAS)


def normalizar():
    alvo = _elementos(RAW)
    vias = _elementos(RAW_VIAS)

    parc = parquimetros(alvo)
    parques = features_parques(alvo, CONFIG)
    feats_vias, ruas, ligados, orfaos = features_buffer_eixo(vias, parc, CONFIG)
    feats_curadas, ruas_curadas = _features_vias_curadas(vias)
    feats_pracas, pracas_usadas = features_pracas(alvo, parc, CONFIG)

    zonas = collections.Counter(p.get("zone") for p in parc)

    print(f"  parcometros OSM: {len(parc)} (ligados a rua: {ligados}, orfaos >{int(CONFIG['snap_m'])}m: {orfaos})")
    print(f"  parques fee=yes: {len(parques)}")
    print(f"  ruas com parcometro ({len(ruas)}):")
    for nome in sorted(ruas):
        print(f"     {nome}  ({ruas[nome]} parc.)")
    print("  parcometros por zona:")
    for z, qt in sorted(zonas.items(), key=lambda kv: (kv[0] or "~")):
        print(f"     zona {z or '?'}: {qt}")
    print(f"  trocos bufferizados: {len(feats_vias)}")
    print(f"  vias curadas do centro civico ({len(ruas_curadas)}): {', '.join(sorted(ruas_curadas)) or '—'}")
    print(f"  pracas de parque ({len(pracas_usadas)}): {', '.join(pracas_usadas) or '—'}")

    feats = parques + feats_vias + feats_curadas + feats_pracas
    saida = {"type": "FeatureCollection", "features": feats}
    gravar_atomico(saida, SAIDA)
    return feats


if __name__ == "__main__":
    if "--offline" not in sys.argv:
        descarregar()
    feats = normalizar()
    resumo(feats)
    print(f"\nFicheiro escrito em: {SAIDA}")
