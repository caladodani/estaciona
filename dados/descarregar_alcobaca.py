#!/usr/bin/env python3
"""
Recolha de dados de Alcobaca — Estacionamento tarifado de superficie (parquimetros
do Municipio de Alcobaca). WRAPPER FINO sobre o engine generico osm_zonas.py.

FONTE: OpenStreetMap (ODbL) via Overpass. O OSM mapeia em Alcobaca os parquimetros
municipais (operator=Camara Municipal de Alcobaca, vending=parking_tickets) no
nucleo historico junto ao Mosteiro. Nao ha poligonos oficiais das zonas pagas
(geoportal municipal e dados.gov.pt inspecionados: sem camada de estacionamento).

METODO: misto — parques fee=yes (poligonos reais) + buffer do eixo das ruas com
parquimetro + pracas de parque (place=square com prova de uso pago), tudo
recortado pela fronteira do concelho de Alcobaca.

CONFIANCA: media. Localizacao dos parquimetros e operador reais (OSM); tarifa e
horario oficiais (imprensa: Gazeta das Caldas / wemob.pt). Contorno exato nao e
publicado em vetor; o buffer por eixo e a melhor aproximacao.

Toda a logica (queries, buffer de eixo §2B, recorte por concelho, escrita
atomica, schema {id,tarifa,horario,tipo,produto,categoria}) vive no engine.
Config em cidades_osm.CIDADES["alcobaca"].

So biblioteca-padrao. Como correr:
    python3 dados/descarregar_alcobaca.py
"""

from osm_zonas import correr_cidade
from cidades_osm import CIDADES

if __name__ == "__main__":
    correr_cidade(CIDADES["alcobaca"])
