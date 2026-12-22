#!/usr/bin/env python3
"""
Recolha de dados de Leiria — Estacionamento de Duracao Limitada (ZEDL) + parques.

WRAPPER FINO. A logica vive no engine generico osm_zonas.py; a config (bbox,
buffer, operador, tarifa, horario, layers, heuristica de pracas com prova dupla)
vive em cidades_osm.CIDADES["leiria"]. Ver osm_zonas.py para o algoritmo.

FONTE:     OSM/Overpass (ODbL). amenity=parking fee=yes (parques/bolsas),
           parquimetros vending=parking_tickets -> buffer do EIXO da rua paga,
           pracas place=square/highway=pedestrian com prova dupla de uso pago.
           CM-Leiria (ZEDL A/B/C/Largo da Republica; paySimplex). dados.gov.pt:
           Municipio de Leiria -> 0 datasets; portalgeo ArcGIS -> HTTP 500.
CONFIANCA: media-baixa. Dados de voluntarios, nao oficiais. Tarifa null (sem
           fonte estruturada aberta); horario ZEDL como referencia textual.
METODO:    misto (parques fee + buffer por eixo de rua + pracas dupla-prova),
           so bbox apertado do nucleo central (sem recorte por concelho).

So biblioteca-padrao. Como correr:
    python3 dados/descarregar_leiria.py
    python3 dados/descarregar_leiria.py --offline   # usa raws ja em disco

Saida: dados/zonas_leiria.geojson (escrita atomica).
"""

from osm_zonas import correr_cidade
from cidades_osm import CIDADES

if __name__ == "__main__":
    import sys
    correr_cidade(CIDADES["leiria"], descarregar="--offline" not in sys.argv)
