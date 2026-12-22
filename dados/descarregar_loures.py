#!/usr/bin/env python3
"""
Recolha de dados de Loures — Estacionamento de Duracao Limitada (ZEDL) gerido
pela Loures Parque, E.M.

WRAPPER FINO sobre o engine generico osm_zonas.py (Phase 3). A logica vive em
osm_zonas.correr_cidade(); a config (multi-bbox nucleo norte + cluster sul,
buffer por eixo, pracas, recorte concelho, tag_zona Loures Parque zone=NNN)
vive em cidades_osm.CIDADES["loures"].

FONTE: OpenStreetMap (parquimetros operator="Loures Parque" com zone=NNN/ref;
amenity=parking fee=yes; place=square). Sem poligonos oficiais de zona pagos em
vetor publicados pelo municipio (SIG so tem "Areas de Estacionamento" sem tarifa).
METODO: misto — parques fee=yes + buffer por eixo de rua a partir dos
parquimetros + pracas com dupla prova; recorte ao concelho de Loures.
CONFIANCA: media. Localizacao dos parquimetros real e bem mapeada no OSM; o
contorno exato zona-a-zona nao e' publicado em vetor — o buffer por eixo e' a
melhor aproximacao. tarifa=null, horario textual a confirmar por humano.

So biblioteca-padrao. Como correr:
    python3 dados/descarregar_loures.py
    python3 dados/descarregar_loures.py --offline   # usa raws ja em disco
"""

import sys

from osm_zonas import correr_cidade
from cidades_osm import CIDADES

if __name__ == "__main__":
    correr_cidade(CIDADES["loures"], descarregar="--offline" not in sys.argv)
