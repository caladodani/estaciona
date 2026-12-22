#!/usr/bin/env python3
"""
Recolha de dados de Vila Nova de Gaia — estacionamento tarifado (Telpark/Empark).

WRAPPER FINO. A logica vive no engine generico osm_zonas.py; a config (bbox,
buffer, operador, tarifa, horario, layers, heuristica de pracas com prova dupla)
vive em cidades_osm.CIDADES["vila_nova_de_gaia"]. Ver osm_zonas.py para o algoritmo.

FONTE:     OSM/Overpass (ODbL). amenity=parking fee=yes (parques/bolsas),
           parquimetros vending=parking_tickets -> buffer do EIXO da rua paga,
           pracas place=square/highway=pedestrian com prova dupla de uso pago.
           Telpark (https://www.telpark.com/pt/cidades/vila-nova-de-gaia/):
           Zona Azul/Laranja (0,65 EUR/h, Seg-Sex 09:00-19:00) e Zona Verde
           (0,75 EUR/h, todos os dias). 3 parques geridos (Luiz I, Centro
           Historico, Centro Civico). CM Gaia: Regulamento de Estacionamento
           (PDF em cm-gaia.pt).
CONFIANCA: media. Parquimetros OSM mapeados sem tag de zona (tag_zona=False);
           tarifas por zona obtidas do site Telpark (nao da fonte oficial OSM).
           62 parquimetros mapeados no nucleo urbano (bbox 41.110,-8.640,
           41.140,-8.595); validados com 2 nodes com operator=Telpark.
METODO:    engine generico (parques fee + buffer por eixo de rua + pracas
           dupla-prova); so bbox apertada do nucleo central (sem recorte concelho).

Como correr:
    python3 dados/descarregar_vila_nova_de_gaia.py
    python3 dados/descarregar_vila_nova_de_gaia.py --offline   # usa raws ja em disco

Saida: dados/zonas_vila_nova_de_gaia.geojson (escrita atomica).
"""

from osm_zonas import correr_cidade
from cidades_osm import CIDADES

if __name__ == "__main__":
    import sys
    correr_cidade(CIDADES["vila_nova_de_gaia"], descarregar="--offline" not in sys.argv)
