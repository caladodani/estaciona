#!/usr/bin/env python3
"""
Recolha de dados do Porto — estacionamento na via publica.

Fonte: Portal de Dados Abertos do Porto (CKAN) — opendata.porto.digital,
operado pela Porto Digital / Camara Municipal do Porto. Dois datasets:

  1. "Zonas de estacionamento de duracao limitada (ZEDL)"
     -> zonas PAGAS (parquimetro/duracao limitada), poligonos em WGS84.
        Props originais: {zona, valor_taxa, last_update, objectid}.
        Mapeadas para categoria "pago".
        Dataset: zonas-de-estacionamento-de-duracao-limitada-zedl

  2. "Zonas de Avencas de Residentes"
     -> zonas de RESIDENTES (avenca municipal), poligonos em WGS84.
        Props originais: {num_zona, nom_zona, objectid}.
        Mapeadas para categoria "residentes".
        Dataset: zonas-de-avencas-de-residentes

Licenca: Creative Commons CCZero (CC0) — dominio publico.
Coordenadas: WGS84 (lon/lat, 2D) — as mesmas do GPS; nao precisa reprojeccao.

O URL de download muda a cada atualizacao, por isso descobrimo-lo em tempo real
pela API do CKAN (package_show) em vez de o fixar aqui. Usamos sempre o URL de
download NATIVO do portal (opendata.porto.digital), nao o espelho dados.gov.pt.

Nao precisa de instalar nada: usa so a biblioteca-padrao do Python.

Como correr:
    python3 dados/descarregar_porto.py

Endpoints:
  CKAN procura: https://opendata.porto.digital/api/3/action/package_search?q=ZEDL
  Dataset ZEDL: https://opendata.porto.digital/dataset/zonas-de-estacionamento-de-duracao-limitada-zedl
  Dataset Aven: https://opendata.porto.digital/dataset/zonas-de-avencas-de-residentes
"""

import json
import collections
from pathlib import Path

API_BASE = "https://opendata.porto.digital/api/3/action"

# Os dois datasets a recolher: (id-do-dataset CKAN, categoria, prefixo-do-id).
DATASETS = [
    ("zonas-de-estacionamento-de-duracao-limitada-zedl", "pago", "zedl"),
    ("zonas-de-avencas-de-residentes", "residentes", "avenca"),
]

PASTA = Path(__file__).resolve().parent
RAW_DIR = PASTA / "raw"
SAIDA = PASTA / "zonas_porto.geojson"


def _pedir(url):
    from rede import pedir   # download com retries/backoff (dados/rede.py)
    return pedir(url)


def url_geojson(dataset_id):
    """Descobre o URL de download nativo do recurso GeoJSON de um dataset CKAN."""
    url = f"{API_BASE}/package_show?id={dataset_id}"
    dados = json.loads(_pedir(url))
    if not dados.get("success") or "result" not in dados:
        raise RuntimeError(f"Resposta inesperada do CKAN do Porto: {dados.get('error', dados)}")
    for r in dados["result"].get("resources", []):
        if (r.get("format") or "").lower() == "geojson":
            return r["url"]
    raise RuntimeError(f"Nao encontrei recurso GeoJSON no dataset '{dataset_id}'.")


def descarregar():
    """Descarrega os GeoJSON brutos dos dois datasets para dados/raw/."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    brutos = {}
    for dataset_id, _categoria, prefixo in DATASETS:
        url = url_geojson(dataset_id)
        print(f"A descarregar '{dataset_id}'...\n  {url}")
        bruto = _pedir(url)
        raw = RAW_DIR / f"porto_{prefixo}.geojson"
        raw.write_bytes(bruto)
        print(f"  guardado em {raw}  ({raw.stat().st_size // 1024} KB)")
        brutos[prefixo] = raw
    return brutos


# ---------------------------------------------------------------------------
# Normalizacao para o esquema da app.
# Coordenadas ja vem em WGS84 lon/lat 2D; so reembrulhamos as properties.
# ---------------------------------------------------------------------------
def _feature_zedl(f, i):
    p = f.get("properties") or {}
    zona = p.get("zona")
    taxa = p.get("valor_taxa")
    tarifa = f"{taxa} €/h" if taxa not in (None, "") else None
    return {
        "type": "Feature",
        "geometry": f["geometry"],
        "properties": {
            "id": f"porto-zedl-{p.get('objectid', i)}",
            "tarifa": tarifa,
            "horario": None,        # nao publicado neste dataset (ver PORTO.md)
            "tipo": f"ZEDL - Zona {zona}" if zona else "ZEDL",
            "produto": None,
            "categoria": "pago",
            # extras informativos (a app usa so os campos acima):
            "zona": zona,
            "valor_taxa": taxa,
        },
    }


def _feature_avenca(f, i):
    p = f.get("properties") or {}
    num = p.get("num_zona")
    nome = p.get("nom_zona")
    return {
        "type": "Feature",
        "geometry": f["geometry"],
        "properties": {
            "id": f"porto-avenca-{p.get('objectid', i)}",
            "tarifa": None,
            "horario": None,        # nao publicado neste dataset (ver PORTO.md)
            "tipo": f"Avenca de residentes - {nome}" if nome else "Avenca de residentes",
            "produto": None,
            "categoria": "residentes",
            # extras informativos:
            "num_zona": num,
            "nom_zona": nome,
        },
    }


def normalizar(brutos):
    zonas = []
    # ZEDL (pago) primeiro: assim, num eventual overlap, o ray-casting da app
    # devolve "pago" antes de "residentes" para o mesmo ponto.
    raw_zedl = json.loads((RAW_DIR / "porto_zedl.geojson").read_text(encoding="utf-8"))
    for i, f in enumerate(raw_zedl.get("features", [])):
        if (f.get("geometry") or {}).get("type") in ("Polygon", "MultiPolygon"):
            zonas.append(_feature_zedl(f, i))

    raw_av = json.loads((RAW_DIR / "porto_avenca.geojson").read_text(encoding="utf-8"))
    for i, f in enumerate(raw_av.get("features", [])):
        if (f.get("geometry") or {}).get("type") in ("Polygon", "MultiPolygon"):
            zonas.append(_feature_avenca(f, i))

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
    brutos = descarregar()
    resumo(normalizar(brutos))
