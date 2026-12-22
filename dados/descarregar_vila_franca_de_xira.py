#!/usr/bin/env python3
"""
Recolha de dados de Vila Franca de Xira — estacionamento tarifado (preparado).

WRAPPER FINO. A logica vive no engine generico osm_zonas.py; a config (bbox,
buffer, operador, tarifa, horario, layers) vive em cidades_osm.CIDADES
["vila_franca_de_xira"]. Ver osm_zonas.py para o algoritmo.

FONTE:     OSM/Overpass (ODbL). amenity=parking fee=yes (parques/bolsas),
           parquimetros vending=parking_tickets -> buffer do EIXO da rua paga,
           pracas place=square/highway=pedestrian com prova dupla de uso pago.
           Regulamento Municipal de Mobilidade e Estacionamento de Vila Franca
           de Xira: aprovado em reuniao de Camara (mai-2026), consulta publica
           ate 16-Jul-2026. 4 zonas planeadas: Vermelha (max 2h, 3,20 EUR/max),
           Amarela, Verde e Azul (max 1 EUR/dia). 882 lugares em VFX, 3193 em
           Alverca, 1882 em Povoa de Santa Iria.
           dados.gov.pt: 0 datasets de estacionamento do municipio.
           ArcGIS REST (cm-vfxira.pt): sem FeatureServer de zonas de parque.
CONFIANCA: baixa / pendente. OSM: 0 elementos fee=yes / vending=parking_tickets
           / man_made=parking_meter no municipio (jun-2026). Estacionamento
           gratuito em jun-2026 (O Mirante 11-jun-2026). Regulamento em
           consulta publica, operador nao definido (concurso nao lancado).
           Retestar apos implementacao (prevista pos-consulta, estimado 2026-12).
METODO:    engine generico (parques_fee + parquimetros_buffer + pracas);
           bbox apertada ao nucleo urbano de VFX (sem recorte por concelho).
           Geojson ficara vazio (0 features) ate instalacao dos parquimetros.

So biblioteca-padrao. Como correr:
    python3 dados/descarregar_vila_franca_de_xira.py
    python3 dados/descarregar_vila_franca_de_xira.py --offline   # usa raws ja em disco

Saida: dados/zonas_vila_franca_de_xira.geojson (escrita atomica).
"""

from osm_zonas import correr_cidade
from cidades_osm import CIDADES

if __name__ == "__main__":
    import sys
    correr_cidade(CIDADES["vila_franca_de_xira"], descarregar="--offline" not in sys.argv)
