#!/usr/bin/env python3
"""
Recolha de dados da Nazare — estacionamento pago de superficie (Zonas de
Estacionamento de Duracao Limitada) gerido pela Nazare Qualifica, E.M.

WRAPPER FINO sobre o engine generico osm_zonas.py. A logica (parques fee=yes +
buffer do eixo das ruas com parquimetro + pracas de parque) e partilhada; a
config (bbox do nucleo da Praia, buffer/snap/alcance, operador, tarifa, horario,
layers) vive em cidades_osm.CIDADES["nazare"].

FONTE: OpenStreetMap (Overpass) — parquimetros operator="Nazare Qualifica, E.M."
(Flowbird), bem mapeados. Nao ha poligonos oficiais das zonas em vetor (GeoPortal
Oestedigital/MapGuide sem REST; dados.gov.pt sem datasets do Municipio da Nazare).
METODO: misto (buffer por eixo de rua + parques fee=yes + pracas de parque).
CONFIANCA: media — localizacao dos parquimetros real; tarifa/horario oficiais;
contorno zona-a-zona aproximado pelo buffer de eixo. Licenca dados: OSM (c) ODbL.

So biblioteca-padrao. Escrita atomica. Como correr:
    python3 dados/descarregar_nazare.py
    python3 cidades_osm.py nazare --offline   # usa raws ja em disco (sem rede)
"""

from osm_zonas import correr_cidade
from cidades_osm import CIDADES

if __name__ == "__main__":
    correr_cidade(CIDADES["nazare"])
