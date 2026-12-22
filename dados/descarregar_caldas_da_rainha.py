#!/usr/bin/env python3
"""
Recolha de dados de Caldas da Rainha — parques/bolsas de estacionamento pago.

WRAPPER FINO. A logica vive no engine generico osm_zonas.py; a config (bbox,
buffer, operador, tarifa, horario, layers) vive em
cidades_osm.CIDADES["caldas_da_rainha"]. Ver osm_zonas.py para o algoritmo.

FONTE:     OSM/Overpass (ODbL). amenity=parking fee=yes (parques/bolsas).
           7 parques fee=yes mapeados no nucleo urbano: surface (Montepio /
           Bombeiros / Rua Filinto Elisio / Rua Prof. Antonio Maria Rodrigues),
           multi-storey (Rua Fonte do Pinheiro) e underground.
           0 parquimetros OSM — concurso para 350 parcometros em 13 zonas
           aprovado na Assembleia Municipal de Jan-2019 (concessao privada
           8 anos) mas elementos nao mapeados. Fonte complementar consultada:
           Gazeta das Caldas / Regiao de Leiria (2019).
CONFIANCA: media. Dados de voluntarios (ODbL), nao oficiais. Tarifa/horario
           nulos (subscricoes mensais CM 50 EUR/24h; sem tarifa horaria publica
           estruturada disponivel). Parquimetros de rua a confirmar em campo.
METODO:    parques_fee (engine generico); so bbox apertada do nucleo central
           (recorte_concelho=False, mais robusto).

So biblioteca-padrao. Como correr:
    python3 dados/descarregar_caldas_da_rainha.py
    python3 dados/descarregar_caldas_da_rainha.py --offline   # usa raws ja em disco

Saida: dados/zonas_caldas_da_rainha.geojson (escrita atomica).
"""

from osm_zonas import correr_cidade
from cidades_osm import CIDADES

if __name__ == "__main__":
    import sys
    correr_cidade(CIDADES["caldas_da_rainha"], descarregar="--offline" not in sys.argv)
