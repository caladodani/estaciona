#!/usr/bin/env python3
"""
Recolha de estacionamento PAGO do Seixal (slug "seixal") — WRAPPER FINO.

FONTE: OpenStreetMap / Overpass (ODbL). METODO: parking_only.
  So POLIGONOS REAIS de parques amenity=parking + fee=yes (park-and-ride das
  estacoes da Fertagus — Corroios/Foros de Amora/Fogueteiro — e terminal fluvial
  Empark). NAO ha parquimetros mapeados no OSM no concelho -> o motor de
  buffer-por-eixo NAO se aplica (nao se fabricam zonas ZEA de rua). Recorte do
  concelho por CENTROIDE (descarta parques de Almada/Sesimbra/Barreiro na bbox).
  access in (private,no,permit,customers,military) -> categoria "outro";
  restantes -> "pago".

CONFIANCA: media. Poligonos reais e fee=yes/operador fiaveis; nao cobre zonas
ZEA de rua (sem geometria oficial). Ver SEIXAL.md.

A logica vive no engine generico osm_zonas.py; a config em cidades_osm.py.
So biblioteca-padrao. Escrita atomica. Como correr:
    python3 dados/descarregar_seixal.py
"""

from osm_zonas import correr_cidade
from cidades_osm import CIDADES

if __name__ == "__main__":
    correr_cidade(CIDADES["seixal"])
