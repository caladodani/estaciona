#!/usr/bin/env python3
"""
Recolha de dados de Figueira da Foz — parques/bolsas tarifadas (fee=yes).

WRAPPER FINO. A logica vive no engine generico osm_zonas.py; a config (bbox,
buffer, operador, tarifa, horario, layers) vive em
cidades_osm.CIDADES["figueira_da_foz"]. Ver osm_zonas.py para o algoritmo.

FONTE:     OSM/Overpass (ODbL). amenity=parking fee=yes (5 parques/bolsas na
           faixa balnear: Av. 25 de Abril / Av. de Espanha / area campismo).
           Operador: Figueira Parques, E.M. (empresa municipal mista) /
           Dornier Portugal, SA (concessao parquimetros coletivos, Telpark).
           CM Figueira da Foz — tabela taxas e tarifas (dados.gov.pt ausentes;
           portalgeo sem FeatureServer aberto). DRE 2019/12 (Edital 258/2024
           concurso Dornier). Telpark.com (zonas Azul/Amarela/Laranja/Vermelha,
           horarios, tarifas). dados.gov.pt: 0 datasets abertos do municipio.
CONFIANCA: media. Parques balneiros fee=yes confirmados por operador CM/Figueira
           Parques. Parquimetros urbanos (Dornier) existem em ~1100 lugares mas
           NAO mapeados no OSM (2026-06) -> so parques_fee disponivel. Tarifas
           balnear (sazonais: 15-jun a 15-set) vs urbano (dias uteis/Sab manha)
           confirmadas por Telpark e regulamento municipal.
METODO:    parques_fee apenas (sem parquimetros_buffer: 0 vending=parking_tickets
           / man_made=parking_meter em OSM). bbox alargada [40.143,-8.882,
           40.182,-8.842] cobrindo nucleo urbano (lat 40.168) e faixa balnear
           (lat 40.148). Sem recorte_concelho.

So biblioteca-padrao. Como correr:
    python3 dados/descarregar_figueira_da_foz.py
    python3 dados/descarregar_figueira_da_foz.py --offline   # usa raws ja em disco

Saida: dados/zonas_figueira_da_foz.geojson (escrita atomica).
"""

from osm_zonas import correr_cidade
from cidades_osm import CIDADES

if __name__ == "__main__":
    import sys
    correr_cidade(CIDADES["figueira_da_foz"], descarregar="--offline" not in sys.argv)
