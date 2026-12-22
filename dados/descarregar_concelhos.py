#!/usr/bin/env python3
"""
Limites dos concelhos de Portugal (para saber em que concelho cai um ponto).

Fonte: E-REDES Open Data (opendatasoft), dataset "municipalities-portugal"
(308 concelhos, WGS84). Original tem ~30 MB (bordas em alta resolucao); aqui
simplificamos (Douglas-Peucker ~150 m + arredondar a 5 casas) para um ficheiro
pequeno que serve so para "este ponto esta em que concelho?".

So biblioteca-padrao. Como correr:
    python3 dados/descarregar_concelhos.py
"""

import json
import sys
import urllib.request
from pathlib import Path

# Reutiliza o MESMO slugify da app (api/pedidos) — o slug gravado aqui tem de
# casar exatamente com o reverse-geocode, senao a deteccao de "ja coberto" falha.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))
from pedidos import slugify  # noqa: E402

URL = ("https://e-redes.opendatasoft.com/api/explore/v2.1/catalog/"
       "datasets/municipalities-portugal/exports/geojson")

PASTA = Path(__file__).resolve().parent
RAW = PASTA / "raw" / "concelhos_eredes.geojson"
SAIDA = PASTA / "concelhos_pt.geojson"

TOLERANCIA = 0.0015   # ~150 m: chega para identificar o concelho
CASAS = 5             # casas decimais (~1 m)


def _pedir(url):
    from rede import pedir   # download com retries/backoff (dados/rede.py)
    return pedir(url, timeout=120)   # ficheiro grande (~30 MB)


def descarregar():
    RAW.parent.mkdir(parents=True, exist_ok=True)
    if RAW.exists() and RAW.stat().st_size > 1_000_000:
        print(f"Ja existe {RAW} ({RAW.stat().st_size // 1024 // 1024} MB), reutiliza.")
        return
    print("A descarregar concelhos (E-REDES Open Data)...")
    RAW.write_bytes(_pedir(URL))
    print(f"  guardado em {RAW}  ({RAW.stat().st_size // 1024 // 1024} MB)")


import geo  # simplificacao de geometria partilhada (api/geo.py) — evita duplicar


def normalizar():
    data = json.loads(RAW.read_text(encoding="utf-8"))
    feats = []
    for f in data["features"]:
        p = f["properties"]
        nome = p.get("con_name") or p.get("con_name_lower")
        g = geo.simplificar_geom(f["geometry"], TOLERANCIA, CASAS)
        if not nome or not g:
            continue
        feats.append({
            "type": "Feature",
            "geometry": g,
            "properties": {"concelho": nome, "slug": slugify(nome)},
        })
    saida = {"type": "FeatureCollection", "features": feats}
    SAIDA.write_text(json.dumps(saida, ensure_ascii=False), encoding="utf-8")
    return feats


if __name__ == "__main__":
    descarregar()
    feats = normalizar()
    print(f"\nConcelhos: {len(feats)}")
    print(f"Ficheiro: {SAIDA}  ({SAIDA.stat().st_size // 1024} KB)")
