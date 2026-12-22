#!/usr/bin/env python3
"""
Recolha de dados de Aveiro — Estacionamento Tarifado (MoveAveiro / CM Aveiro).

WRAPPER FINO. A logica vive no engine generico osm_zonas.py; a config (bbox,
buffer, operador, tarifa, horario, layers) vive em cidades_osm.CIDADES["aveiro"].
Ver osm_zonas.py para o algoritmo.

FONTE:     OSM/Overpass (ODbL). amenity=parking fee=yes (parques/bolsas);
           parquimetros vending=parking_tickets -> buffer do EIXO da rua paga;
           pracas place=square/highway=pedestrian com prova dupla de uso pago.
           CM Aveiro / MoveAveiro (zonas A e B, em vigor desde 01-03-2024).
           Regulamento: https://www.cm-aveiro.pt/visitantes/estacionamento
CONFIANCA: media. Dados OSM de voluntarios; tarifas verificadas por noticia
           publica (noticiasdeaveiro.pt, 2024) mas sem open data estruturado.
           Parquimetros OSM (32) sem tag de zona -> tarifa agregada no campo
           tarifa (nao diferenciada por zona A/B por feature).
METODO:    engine generico (parques_fee + parquimetros_buffer + pracas);
           bbox apertada do nucleo urbano central (sem recorte por concelho).

So biblioteca-padrao. Como correr:
    python3 dados/descarregar_aveiro.py
    python3 dados/descarregar_aveiro.py --offline   # usa raws ja em disco

Saida: dados/zonas_aveiro.geojson (escrita atomica).
"""

from osm_zonas import correr_cidade
from cidades_osm import CIDADES

if __name__ == "__main__":
    import sys
    correr_cidade(CIDADES["aveiro"], descarregar="--offline" not in sys.argv)
