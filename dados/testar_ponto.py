#!/usr/bin/env python3
"""
Teste de validacao: dada uma coordenada GPS (lat, lon), descobre em que zona
de estacionamento cai. E uma previa do que a API vai fazer na Etapa 3.

Usa o algoritmo "ray casting" (ponto-dentro-de-poligono) em Python puro,
sem bibliotecas extra.

Uso:  python3 dados/testar_ponto.py [lat] [lon]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))
from localizar import _ponto_no_poligono as ponto_no_poligono  # noqa: E402

ZONAS = json.loads((Path(__file__).resolve().parent / "zonas_lisboa.geojson")
                   .read_text(encoding="utf-8"))["features"]


def encontrar_zona(lat, lon):
    for z in ZONAS:
        g = z["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poligono in polys:
            if ponto_no_poligono(lon, lat, poligono):
                return z["properties"]
    return None


def descrever(lat, lon):
    p = encontrar_zona(lat, lon)
    print(f"\n({lat}, {lon})")
    if p is None:
        print("  -> NAO esta em nenhuma zona regulada (estacionamento livre / fora de Lisboa)")
    elif p["categoria"] == "pago":
        print(f"  -> PAGO | tarifa {p['tarifa']} | {p['horario']} | {p['tipo']}")
    elif p["categoria"] == "residentes":
        print(f"  -> SO RESIDENTES | {p['horario']} | {p['tipo']}")
    else:
        print(f"  -> {p}")


if __name__ == "__main__":
    if len(sys.argv) == 3:
        descrever(float(sys.argv[1]), float(sys.argv[2]))
    else:
        # Pontos de teste
        descrever(38.7139, -9.1394)   # Baixa / Rossio (centro de Lisboa)
        descrever(38.7223, -9.1393)   # Avenida da Liberdade / Saldanha
        descrever(38.7376, -9.1542)   # zona de Campolide/Sete Rios
        descrever(41.1496, -8.6109)   # Porto (fora de Lisboa) -> deve dar "nenhuma zona"
