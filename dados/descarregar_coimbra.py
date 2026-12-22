#!/usr/bin/env python3
"""
Recolha de dados de Coimbra — ZOE (Zonas de Estacionamento Organizado) + parques.

WRAPPER FINO. A logica vive no engine generico osm_zonas.py; a config (bbox,
buffer, operador, tarifa, horario, layers, heuristica de pracas com prova dupla)
vive em cidades_osm.CIDADES["coimbra"]. Ver osm_zonas.py para o algoritmo.

FONTE:     OSM/Overpass (ODbL). amenity=parking fee=yes (parques/bolsas),
           parquimetros vending=parking_tickets -> buffer do EIXO da rua paga,
           pracas place=square/highway=pedestrian com prova dupla de uso pago.
           SMTUC (Servicos Municipalizados de Transportes Urbanos de Coimbra):
           ZOE com 73 parquimetros mapeados (zonas 1-9, iParque/Via Verde/EasyPark).
           https://www.smtuc.pt/estacionamentos/
CONFIANCA: media. Dados de voluntarios OSM (73 parquimetros com zone= mapeados,
           verosimil). Tarifa unica para todas as zonas: 0,20 EUR/15 min (0,80 EUR/h),
           max 4,80 EUR/6h. Horario ZOE standard: dias uteis 08:00-19:00,
           Sab 10:00-14:00, dom/feriados gratuito.
METODO:    misto (parques fee + buffer por eixo de rua + pracas dupla-prova),
           so bbox apertada do nucleo central (sem recorte por concelho).
           tag_zona=True propaga zone OSM (1-9) para o campo `tipo`.

So biblioteca-padrao. Como correr:
    python3 dados/descarregar_coimbra.py
    python3 dados/descarregar_coimbra.py --offline   # usa raws ja em disco

Saida: dados/zonas_coimbra.geojson (escrita atomica).
"""

from osm_zonas import correr_cidade
from cidades_osm import CIDADES

if __name__ == "__main__":
    import sys
    correr_cidade(CIDADES["coimbra"], descarregar="--offline" not in sys.argv)
