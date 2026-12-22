#!/usr/bin/env python3
"""
Recolha de dados de Porto de Mos — ZEDL (Zonas de Estacionamento de Duracao Limitada).

FONTE:     Regulamento Municipal de Zonas de Estacionamento de Duracao Limitada,
           Regulamento n.o 332/2015, Diario da Republica, 2.a serie — N.o 112 —
           11 de junho de 2015. ANEXO I lista 4 vias com ZEDL tarifada:
             Av. de Santo Antonio;  Av. da Igreja;
             Rua Francisco Sa Carneiro;  Rua Eng.o Adelino Amaro da Costa.
           Geometria: OSM/Overpass (ODbL), vias nomeadas; osm_zonas.py.
           Parquimetros: reativados em 01-02-2013 (noticia municipio-portodemos.pt
           "Reativacao de Parquimetro na Vila de Porto de Mos"); 0 nos mapeados
           no OSM em junho de 2026 (verificado via Overpass).
CONFIANCA: media. Regulamento publicado no DRE (2015, em vigor). Revoga o
           regulamento anterior de 2000 (DRE 2.a serie n.o 29, apendice n.o 20,
           4-fev-2000). Tarifa: "Tabela Geral de Taxas e outras Receitas" CM
           Porto de Mos — sem valor estruturado publico disponivel (tarifa=None).
           Horario: Anexo II do regulamento — nao publicado online (horario=None).
METODO:    curado — buffer direto (13 m) sobre o eixo das 4 vias do ANEXO I,
           ancorado a geometria OSM real. Nao usa parquimetros OSM (ausentes).
           Quando os parquimetros forem adicionados ao OSM, substituir por:
               from cidades_osm import CIDADES
               correr_cidade(CIDADES["porto_de_mos"])
           (engine generico pronto em cidades_osm.py).

So biblioteca-padrao. Como correr:
    python3 dados/descarregar_porto_de_mos.py
    python3 dados/descarregar_porto_de_mos.py --offline   # usa raws ja em disco

Saida: dados/zonas_porto_de_mos.geojson (escrita atomica).
"""

import sys
import collections
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from osm_zonas import (
    pedir_overpass, _elementos, costurar_segmentos, _buffer_polyline,
    gravar_atomico, construir_query_vias, resumo, PASTA, _slug_nome,
)

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
SLUG = "porto_de_mos"

# Bbox apertada ao nucleo urbano com as 4 vias ZEDL (ANEXO I Reg. 332/2015).
# Cobre: Av. Santo Antonio (39.5996,-8.8184), Av. Igreja (ate 39.6015,-8.8204),
# Av. Francisco Sa Carneiro (ate lon -8.8159), Rua Adelino Amaro (39.5994,-8.8189).
CONFIG_VIAS = {
    "slug": SLUG,
    "bbox": [39.595, -8.824, 39.605, -8.813],
}

BUFFER_M = 13.0

# Mapeamento: nome OSM (com acentos, tal como esta no OSM) -> nome no regulamento (ANEXO I).
# "Rua Francisco Sa Carneiro" no regulamento = "Avenida Doutor Francisco Sa Carneiro" no OSM.
RUAS_CURADAS_OSM = {
    "Avenida de Santo António":               "Av. de Santo António",
    "Avenida da Igreja":                      "Av. da Igreja",
    "Avenida Doutor Francisco Sá Carneiro":   "Rua Francisco Sá Carneiro",
    "Rua Engenheiro Adelino Amaro da Costa":  "Rua Eng.º Adelino Amaro da Costa",
}

# Normaliza para comparacao robusta: NFD + strip combining marks + lowercase.
# Garante que "Antonio" == "António" e que variantes tipograficas batem.
def _normalizar(s):
    import unicodedata
    base = unicodedata.normalize("NFD", s or "")
    return "".join(c for c in base if unicodedata.category(c) != "Mn").lower().strip()


TARIFA = None   # Tabela Geral de Taxas CM Porto de Mos (sem dados estruturados publicos)
HORARIO = None  # Anexo II do Regulamento n.o 332/2015 (nao publicado online)
OPERADOR = "Camara Municipal de Porto de Mos"
TIPO = "ZEDL eixo de rua (estacionamento de duracao limitada, parquimetro CM Porto de Mos)"
FONTE = (
    "Regulamento n.o 332/2015 (DRE 2.a serie N.o 112, 11-jun-2015) ANEXO I; "
    "OSM highway (eixo) + buffer 13 m (lista curada; parquimetros nao mapeados no OSM)"
)


# ---------------------------------------------------------------------------
# Execucao
# ---------------------------------------------------------------------------
def main(descarregar=True):
    raw_vias = PASTA / "raw" / f"{SLUG}_vias_centro.json"
    saida = PASTA / f"zonas_{SLUG}.geojson"

    # --- Download ---
    if descarregar:
        print(f"== {SLUG} ==  metodo=curado  ruas={len(RUAS_CURADAS_OSM)}")
        print("A descarregar geometria das vias do centro (OSM/Overpass)...")
        pedir_overpass(construir_query_vias(CONFIG_VIAS), raw_vias)

    vias = _elementos(raw_vias)

    # --- Filtrar vias curadas (correspondencia NFC, case-insensitive) ---
    ruas_norm = {_normalizar(k): k for k in RUAS_CURADAS_OSM}
    por_nome_osm = collections.defaultdict(list)
    for e in vias:
        if e.get("type") != "way" or "geometry" not in e:
            continue
        nome_osm = e.get("tags", {}).get("name", "")
        nome_key = _normalizar(nome_osm)
        if nome_key in ruas_norm:
            pts = [(p["lon"], p["lat"]) for p in e["geometry"]]
            if len(pts) >= 2:
                por_nome_osm[ruas_norm[nome_key]].append(pts)

    print(f"  vias curadas encontradas ({len(por_nome_osm)}): "
          f"{', '.join(sorted(por_nome_osm)) or 'nenhuma'}")
    faltam = set(RUAS_CURADAS_OSM) - set(por_nome_osm)
    if faltam:
        print(f"  AVISO: vias nao encontradas no OSM: {faltam}")

    # --- Buffer por via curada (costura ways do mesmo nome + buffer do eixo) ---
    feats = []
    for nome_osm in sorted(por_nome_osm):
        ways = por_nome_osm[nome_osm]
        cadeias = costurar_segmentos(ways)
        aneis = []
        for cadeia in cadeias:
            a = _buffer_polyline(cadeia, BUFFER_M)
            if a and len(a) >= 4:
                aneis.append(a)
        if not aneis:
            print(f"  AVISO: {nome_osm} — buffer vazio (geometria insuficiente?)")
            continue

        feat_id = f"osm-rua-{_slug_nome(nome_osm)}"
        if len(aneis) == 1:
            geom = {"type": "Polygon", "coordinates": [aneis[0]]}
        else:
            geom = {"type": "MultiPolygon", "coordinates": [[a] for a in aneis]}

        feats.append({
            "type": "Feature",
            "geometry": geom,
            "properties": {
                "id": feat_id,
                "tarifa": TARIFA,
                "horario": HORARIO,
                "tipo": TIPO,
                "produto": nome_osm,
                "categoria": "pago",
                "fonte": FONTE,
            },
        })

    # --- Gravar ---
    obj = {"type": "FeatureCollection", "features": feats}
    gravar_atomico(obj, saida)
    resumo(feats)
    print(f"\nFicheiro escrito em: {saida}")
    return feats


if __name__ == "__main__":
    main(descarregar="--offline" not in sys.argv)
