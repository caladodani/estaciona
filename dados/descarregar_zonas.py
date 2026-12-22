#!/usr/bin/env python3
"""
Etapa 2 - Recolha de dados de Lisboa (EMEL)

Descarrega as "Areas reguladas de estacionamento na via publica" da EMEL
(dados abertos, licenca Creative Commons) e prepara-as para a base de dados.

Nao precisa de instalar nada: usa so a biblioteca-padrao do Python.

Como correr:
    python3 dados/descarregar_zonas.py
"""

import json
import collections
import urllib.request
from pathlib import Path

# Fonte oficial (EMEL, dados abertos). GeoJSON das zonas, em coordenadas
# WGS84 (lat/lon - as mesmas do GPS, por isso nao e preciso converter nada).
URL_ZONAS = (
    "https://dados.emel.pt/dataset/cf8487d1-c781-4838-9d09-d1a3f85710ef/"
    "resource/159c3da2-7cd2-49fb-884a-8bd2c34a3cfe/download/listzones.json"
)

PASTA = Path(__file__).resolve().parent
RAW = PASTA / "raw" / "listzones.json"        # ficheiro original (ignorado pelo git)
SAIDA = PASTA / "zonas_lisboa.geojson"        # ficheiro limpo (ignorado pelo git)

# Que tipos de estacionamento sao "pagos" para o publico em geral.
# As "Bolsas de Residentes" sao reservadas a residentes (nao e pagar e ficar).
TIPOS_PAGOS = {
    "Rotativo",
    "Bilhete Diario",
    "Bilhete Diário",
    "Rotativo + Residentes Noturno",
}


def descarregar():
    """Vai buscar o ficheiro mais recente a EMEL e guarda-o em dados/raw/."""
    RAW.parent.mkdir(parents=True, exist_ok=True)
    print("A descarregar zonas da EMEL...")
    from rede import pedir   # download com retries/backoff (dados/rede.py)
    RAW.write_bytes(pedir(URL_ZONAS))
    print(f"  guardado em {RAW}  ({RAW.stat().st_size // 1024} KB)")


def categoria(tipo):
    """Traduz o tipo da EMEL numa categoria simples para a app."""
    if tipo in TIPOS_PAGOS:
        return "pago"
    if tipo == "Bolsa de Residentes":
        return "residentes"
    return "outro"


def normalizar():
    """Le o GeoJSON original e escreve uma versao limpa, so com os campos uteis."""
    data = json.loads(RAW.read_text(encoding="utf-8"))
    zonas = []
    for f in data["features"]:
        p = f["properties"]
        zonas.append({
            "type": "Feature",
            "geometry": f["geometry"],          # MultiPolygon em lat/lon
            "properties": {
                "id": p.get("id"),
                "tarifa": p.get("tarifa"),       # cor: Verde/Amarela/Vermelha/Castanha/ZAAC
                "horario": p.get("horario"),     # ex: "2a A 6a 9-19H", "24 HORAS"
                "tipo": p.get("tipo_estacionamento"),
                "produto": p.get("produto"),
                "categoria": categoria(p.get("tipo_estacionamento")),
            },
        })
    saida = {"type": "FeatureCollection", "features": zonas}
    SAIDA.write_text(json.dumps(saida, ensure_ascii=False), encoding="utf-8")
    return zonas


def resumo(zonas):
    print(f"\nTotal de zonas: {len(zonas)}")
    cat = collections.Counter(z["properties"]["categoria"] for z in zonas)
    print("Por categoria:")
    for k, n in cat.most_common():
        print(f"  {n:4d}  {k}")
    print(f"\nFicheiro limpo escrito em: {SAIDA}")


if __name__ == "__main__":
    descarregar()
    zonas = normalizar()
    resumo(zonas)
