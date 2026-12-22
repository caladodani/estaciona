#!/usr/bin/env python3
"""
Recolha de dados de Proenca-a-Nova — Estacionamento pago.

WRAPPER FINO sobre o engine generico osm_zonas.py (config em cidades_osm.py).

Fonte:     OSM/Overpass (amenity=parking fee=yes + parquimetros como POIs).
Confianca: investigacao oficial (jun/2026) nao encontrou estacionamento pago em
           Proenca-a-Nova -> resultado esperado GeoJSON VAZIO (0 features).
Metodo:    parking_only. layers=[parques_fee], parquimetros_poi=True,
           recorte_concelho=True (descarta falsos positivos da bbox retangular
           que sangra para concelhos vizinhos, p.ex. Macao — way 1052813562,
           via point-in-polygon contra concelhos_pt.geojson, slug proenca-a-nova).
Licenca dados OSM: OpenStreetMap (c) contribuidores, ODbL.

Como correr:
    python3 dados/descarregar_proenca_a_nova.py
"""

from osm_zonas import correr_cidade
from cidades_osm import CIDADES

if __name__ == "__main__":
    correr_cidade(CIDADES["proenca-a-nova"])
