#!/usr/bin/env python3
"""
Recolha de dados de Odivelas — Estacionamento PAGO (parques municipais).

Fonte: OpenStreetMap (Overpass). Confianca: media-baixa.
  - Nao ha estacionamento de superficie pago/mapeado no concelho (zona azul
    inexistente operacionalmente; sem geometria oficial em dados.gov.pt / CKAN /
    ArcGIS). Cobertura assenta em parques amenity=parking fee=yes do OSM.
Metodo: misto (parques fee=yes + buffer de eixo ancorado a parquimetros, este
  ultimo LAZY — so corre se houver >=1 parquimetro dentro do concelho, hoje 0).
  Recorte por fronteira do concelho.

Wrapper fino sobre o engine generico osm_zonas.py. A logica e a config vivem em
osm_zonas.correr_cidade + cidades_osm.CIDADES["odivelas"].
"""
from osm_zonas import correr_cidade
from cidades_osm import CIDADES

if __name__ == "__main__":
    correr_cidade(CIDADES["odivelas"])
