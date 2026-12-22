#!/usr/bin/env python3
"""
Recolha de dados de Braga — Estacionamento de Duracao Limitada (zonas A/B, TUB).

WRAPPER FINO sobre o engine generico osm_zonas.py. A logica (parques fee=yes +
buffer por eixo de rua com 1 poligono por troco + pracas com dupla prova) vive em
osm_zonas.py; a config (bbox central, buffer, operador TUB, zonas A/B via
tag_zona) vive em cidades_osm.py (CIDADES["braga"]).

FONTE: OpenStreetMap / Overpass (ODbL, dados de voluntarios). Nao ha conjunto
oficial de poligonos das ZEDL: dados.gov.pt sem dataset de Braga; GeoPortal
municipal corre sobre Intergraph/Hexagon WebSIG, sem REST ArcGIS publico. Zonas
A/B existem so em texto/regulamento (PDM), sem coordenadas.

METODO: misto (buffer por eixo de rua a partir dos parquimetros TUB + parques
fee=yes + pracas). Cada parquimetro traz tag zone=A/B, propagada (tag_zona) para
o `tipo` do troco mais proximo. Tarifa (EUR/h) e horario nao constam de fonte
estruturada -> ficam null.

CONFIANCA: media-baixa (OSM, nao oficial). Ver BRAGA.md.

So biblioteca-padrao. Escrita atomica. Como correr:
    python3 dados/descarregar_braga.py
"""

from osm_zonas import correr_cidade
from cidades_osm import CIDADES

if __name__ == "__main__":
    correr_cidade(CIDADES["braga"])
