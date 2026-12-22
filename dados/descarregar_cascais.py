#!/usr/bin/env python3
"""
Recolha de dados de Cascais — Zonas de Parqueamento Tarifado.

Fonte: Portal de Dados Abertos de Cascais (CKAN), dataset "Zonas de
Parqueamento Tarifado" (Cascais Proxima). Licenca aberta (CC-Zero),
coordenadas WGS84 (lat/lon, as mesmas do GPS).

O URL de download muda a cada atualizacao, por isso descobrimo-lo em tempo
real pela API do CKAN (package_search) em vez de o fixar aqui.

Nao precisa de instalar nada: usa so a biblioteca-padrao do Python.

Como correr:
    python3 dados/descarregar_cascais.py
"""

import json
import re
import collections
import urllib.request
from pathlib import Path

# API do CKAN de Cascais — procura o dataset e devolve o recurso GeoJSON atual.
API_PROCURA = (
    "https://dadosabertos.cascais.pt/api/3/action/"
    "package_search?q=parqueamento+tarifado&rows=5"
)

PASTA = Path(__file__).resolve().parent
RAW = PASTA / "raw" / "cascais_parqueamento.geojson"
SAIDA = PASTA / "zonas_cascais.geojson"


def _pedir(url):
    from rede import pedir   # download com retries/backoff (dados/rede.py)
    return pedir(url)


def url_geojson():
    """Descobre o URL de download do GeoJSON mais recente via CKAN."""
    dados = json.loads(_pedir(API_PROCURA))
    if not dados.get("success") or "result" not in dados:
        raise RuntimeError(f"Resposta inesperada do CKAN de Cascais: {dados.get('error', dados)}")
    for res in dados["result"].get("results", []):
        if "parqueamento tarifado" in res.get("title", "").lower():
            for r in res.get("resources", []):
                if r.get("format", "").lower() == "geojson":
                    return r["url"]
    raise RuntimeError("Nao encontrei o recurso GeoJSON no portal de Cascais.")


def descarregar():
    RAW.parent.mkdir(parents=True, exist_ok=True)
    url = url_geojson()
    print(f"A descarregar zonas de Cascais...\n  {url}")
    RAW.write_bytes(_pedir(url))
    print(f"  guardado em {RAW}  ({RAW.stat().st_size // 1024} KB)")


def _sem_z(coords):
    """Remove a 3a coordenada (Z=0) que vem no GeoJSON de Cascais."""
    if coords and isinstance(coords[0], (int, float)):
        return coords[:2]
    return [_sem_z(c) for c in coords]


def _tarifa(nome):
    """Extrai o eixo/cor (Vermelho, Laranja, ...) do nome 'Z01 Eixo Vermelho'."""
    m = re.search(r"eixo\s+(\w+)", nome or "", re.IGNORECASE)
    return f"Eixo {m.group(1).capitalize()}" if m else None


def _horario(desc):
    """Limpa o texto-livre do horario (colapsa espacos repetidos)."""
    return re.sub(r"\s+", " ", (desc or "").strip()) or None


def normalizar():
    data = json.loads(RAW.read_text(encoding="utf-8"))
    zonas = []
    for i, f in enumerate(data["features"]):
        p = f["properties"]
        g = f["geometry"]
        zonas.append({
            "type": "Feature",
            "geometry": {"type": g["type"], "coordinates": _sem_z(g["coordinates"])},
            "properties": {
                "id": p.get("Name") or f"cascais-{i}",
                "tarifa": _tarifa(p.get("Name")),
                "horario": _horario(p.get("description")),
                "tipo": "Tarifado",
                "produto": None,
                "categoria": "pago",   # todas as zonas deste dataset sao tarifadas
            },
        })
    saida = {"type": "FeatureCollection", "features": zonas}
    SAIDA.write_text(json.dumps(saida, ensure_ascii=False), encoding="utf-8")
    return zonas


def resumo(zonas):
    print(f"\nTotal de zonas: {len(zonas)}")
    cat = collections.Counter(z["properties"]["tarifa"] for z in zonas)
    print("Por eixo/tarifa:")
    for k, n in cat.most_common():
        print(f"  {n:4d}  {k}")
    print(f"\nFicheiro limpo escrito em: {SAIDA}")


if __name__ == "__main__":
    descarregar()
    resumo(normalizar())
