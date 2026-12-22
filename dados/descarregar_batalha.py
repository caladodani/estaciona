#!/usr/bin/env python3
"""
Recolha de dados de Batalha — estacionamento tarifado (parques + buffer eixo + pracas).

WRAPPER FINO. A logica vive no engine generico osm_zonas.py; a config (bbox,
buffer, operador, tarifa, horario, layers, heuristica de pracas com prova dupla)
vive em cidades_osm.CIDADES["batalha"]. Ver osm_zonas.py para o algoritmo.

FONTE:     OSM/Overpass (ODbL). amenity=parking fee=yes (2 parques: Largo Papa
           Paulo VI e bolsa street_side). 5 parquimetros vending=parking_tickets
           no nucleo historico junto ao Mosteiro da Batalha (UNESCO).
           Buffer do EIXO das ruas proximas dos parquimetros. Sem dado oficial
           aberto do municipio (dados.gov.pt: 0 datasets CM Batalha; geoportal
           CM nao disponivel).
CONFIANCA: media. Dados OSM de voluntarios; tarifa e horario nao publicados em
           fonte estruturada aberta — campos null.
METODO:    engine generico (parques_fee + parquimetros_buffer + pracas),
           bbox apertada ao nucleo central (sem recorte por concelho).

So biblioteca-padrao. Como correr:
    python3 dados/descarregar_batalha.py
    python3 dados/descarregar_batalha.py --offline   # usa raws ja em disco

Saida: dados/zonas_batalha.geojson (escrita atomica).
"""

from osm_zonas import correr_cidade
from cidades_osm import CIDADES

if __name__ == "__main__":
    import sys
    correr_cidade(CIDADES["batalha"], descarregar="--offline" not in sys.argv)
