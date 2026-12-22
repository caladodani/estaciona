#!/usr/bin/env python3
"""
Recolha de dados de Oeiras — Estacionamento tarifado (parquimetros).

Fonte: Portal de Dados Abertos de Oeiras ("Oeiras Interativa", CKAN) — dataset
"Mobilidade: Parquimetros" do Municipio de Oeiras / Parques Tejo, E.M.
Licenca: Creative Commons Attribution (CC-BY).

Particularidade importante: ao contrario de Lisboa (EMEL) ou Cascais, Oeiras
NAO publica poligonos das zonas tarifadas (ZEDL). So publica a localizacao dos
PARQUIMETROS como PONTOS (448 pontos), com o tarifario (cor), zona, sub-zona e
arruamento de cada um. As coordenadas vem em EPSG:3763 (ETRS89/PT-TM06, em
metros), nao em WGS84.

Para a app (que faz "o ponto cai dentro de uma zona?") precisamos de poligonos
em WGS84 lon/lat. Por isso:
  1. descobrimos o GeoJSON dos parquimetros via API CKAN (package_search);
  2. convertemos cada ponto de EPSG:3763 -> WGS84 (inverso de Transverse
     Mercator, GRS80, em Python puro — sem dependencias);
  3. desenhamos um pequeno quadrado (raio ~RAIO_M metros) a volta de cada
     parquimetro, dando um poligono "pago" ancorado a um parquimetro REAL com o
     seu tarifario real. Nao inventamos zonas: cada poligono corresponde a um
     parquimetro municipal existente; o raio e uma aproximacao documentada do
     troco de rua coberto por esse parquimetro.

O URL de download muda a cada atualizacao; descobrimo-lo em tempo real pela API
do CKAN em vez de o fixar aqui.

Nao precisa de instalar nada: usa so a biblioteca-padrao do Python.

Como correr:
    python3 dados/descarregar_oeiras.py

Endpoints:
  CKAN procura: https://oeirasinterativa.oeiras.pt/dadosabertos/api/3/action/package_search?q=parquimetros
  Dataset:      https://oeirasinterativa.oeiras.pt/dadosabertos/dataset/mobilidade-parquimetros
"""

import json
import math
import unicodedata
import collections
import urllib.request
from pathlib import Path

API_PROCURA = (
    "https://oeirasinterativa.oeiras.pt/dadosabertos/api/3/action/"
    "package_search?q=parquimetros&rows=10"
)

# Raio (em metros) do quadrado desenhado a volta de cada parquimetro.
# ~30 m cobre o troco tipico de lugares geridos por um parquimetro de rua.
RAIO_M = 30.0

PASTA = Path(__file__).resolve().parent
RAW = PASTA / "raw" / "oeiras_parquimetros.geojson"
SAIDA = PASTA / "zonas_oeiras.geojson"


def _pedir(url):
    from rede import pedir   # download com retries/backoff (dados/rede.py)
    return pedir(url)


def _sem_acentos(s):
    return "".join(
        c for c in unicodedata.normalize("NFD", s or "")
        if unicodedata.category(c) != "Mn"
    ).lower()


def url_geojson():
    """Descobre o URL de download do GeoJSON dos parquimetros via CKAN."""
    dados = json.loads(_pedir(API_PROCURA))
    if not dados.get("success") or "result" not in dados:
        raise RuntimeError(f"Resposta inesperada do CKAN de Oeiras: {dados.get('error', dados)}")
    for res in dados["result"].get("results", []):
        if "parquimetros" in _sem_acentos(res.get("title", "")):
            for r in res.get("resources", []):
                if r.get("format", "").lower() == "geojson":
                    return r["url"]
    raise RuntimeError("Nao encontrei o recurso GeoJSON de parquimetros em Oeiras.")


def descarregar():
    RAW.parent.mkdir(parents=True, exist_ok=True)
    url = url_geojson()
    print(f"A descarregar parquimetros de Oeiras...\n  {url}")
    RAW.write_bytes(_pedir(url))
    print(f"  guardado em {RAW}  ({RAW.stat().st_size // 1024} KB)")


# ---------------------------------------------------------------------------
# Conversao EPSG:3763 (ETRS89 / Portugal TM06) -> WGS84 (lat/lon), Python puro.
# Transverse Mercator inverso (serie USGS), elipsoide GRS80.
# Parametros oficiais: lat_0=39.6682583333333, lon_0=-8.13310833333333,
#                      k=1, x_0=0, y_0=0.
# ---------------------------------------------------------------------------
_A = 6378137.0
_F = 1.0 / 298.257222101
_LAT0 = math.radians(39.6682583333333)
_LON0 = math.radians(-8.13310833333333)
_K0 = 1.0
_E2 = _F * (2 - _F)
_EP2 = _E2 / (1 - _E2)


def _M(lat):
    return _A * (
        (1 - _E2 / 4 - 3 * _E2 ** 2 / 64 - 5 * _E2 ** 3 / 256) * lat
        - (3 * _E2 / 8 + 3 * _E2 ** 2 / 32 + 45 * _E2 ** 3 / 1024) * math.sin(2 * lat)
        + (15 * _E2 ** 2 / 256 + 45 * _E2 ** 3 / 1024) * math.sin(4 * lat)
        - (35 * _E2 ** 3 / 3072) * math.sin(6 * lat)
    )


_M0 = _M(_LAT0)


def tm06_para_wgs84(E, N):
    """(easting, northing) em EPSG:3763 -> (lat, lon) em graus WGS84."""
    Mv = _M0 + N / _K0
    mu = Mv / (_A * (1 - _E2 / 4 - 3 * _E2 ** 2 / 64 - 5 * _E2 ** 3 / 256))
    e1 = (1 - math.sqrt(1 - _E2)) / (1 + math.sqrt(1 - _E2))
    phi1 = (
        mu
        + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu)
        + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
        + (151 * e1 ** 3 / 96) * math.sin(6 * mu)
        + (1097 * e1 ** 4 / 512) * math.sin(8 * mu)
    )
    C1 = _EP2 * math.cos(phi1) ** 2
    T1 = math.tan(phi1) ** 2
    N1 = _A / math.sqrt(1 - _E2 * math.sin(phi1) ** 2)
    R1 = _A * (1 - _E2) / (1 - _E2 * math.sin(phi1) ** 2) ** 1.5
    D = E / (N1 * _K0)
    lat = phi1 - (N1 * math.tan(phi1) / R1) * (
        D ** 2 / 2
        - (5 + 3 * T1 + 10 * C1 - 4 * C1 ** 2 - 9 * _EP2) * D ** 4 / 24
        + (61 + 90 * T1 + 298 * C1 + 45 * T1 ** 2 - 252 * _EP2 - 3 * C1 ** 2) * D ** 6 / 720
    )
    lon = _LON0 + (
        D
        - (1 + 2 * T1 + C1) * D ** 3 / 6
        + (5 - 2 * C1 + 28 * T1 - 3 * C1 ** 2 + 8 * _EP2 + 24 * T1 ** 2) * D ** 5 / 120
    ) / math.cos(phi1)
    return math.degrees(lat), math.degrees(lon)


def _quadrado(E, N, raio):
    """Quadrado de lado 2*raio (metros) a volta de (E,N), em WGS84 lon/lat fechado."""
    cantos = [(-raio, -raio), (raio, -raio), (raio, raio), (-raio, raio), (-raio, -raio)]
    anel = []
    for dx, dy in cantos:
        lat, lon = tm06_para_wgs84(E + dx, N + dy)
        anel.append([lon, lat])
    return anel


# ---------------------------------------------------------------------------
# Normalizacao para o esquema da app.
# ---------------------------------------------------------------------------
def _tarifa(tar):
    """'Vermelha' -> 'Tarifa Vermelha'. 'Sem informacao' -> None."""
    if not tar or "sem informa" in tar.lower():
        return None
    return f"Tarifa {tar}"


def normalizar():
    data = json.loads(RAW.read_text(encoding="utf-8"))
    zonas = []
    for f in data["features"]:
        g = f.get("geometry") or {}
        if g.get("type") != "Point":
            continue
        E, N = g["coordinates"][0], g["coordinates"][1]
        p = f["properties"]
        anel = _quadrado(E, N, RAIO_M)
        rua = p.get("Arruamento")
        zona = p.get("Zona")
        produto = "Preco semanal" if p.get("Preço Semanal") == "Sim" else None
        zonas.append({
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [anel]},
            "properties": {
                "id": f"oeiras-parq-{p.get('gid')}",
                "tarifa": _tarifa(p.get("Tarifário")),
                "horario": None,        # nao publicado no dataset (ver OEIRAS.md)
                "tipo": f"Parquimetro - {rua}" if rua else "Parquimetro",
                "produto": produto,
                "categoria": "pago",    # todo o dataset sao parquimetros (tarifado)
                # extras informativos (a app usa so os campos acima):
                "zona": zona,
                "sub_zona": p.get("Sub-Zona"),
                "freguesia": p.get("Freguesia"),
            },
        })
    saida = {"type": "FeatureCollection", "features": zonas}
    SAIDA.write_text(json.dumps(saida, ensure_ascii=False), encoding="utf-8")
    return zonas


def resumo(zonas):
    print(f"\nTotal de zonas (parquimetros -> poligonos): {len(zonas)}")
    cat = collections.Counter(z["properties"]["tarifa"] for z in zonas)
    print("Por tarifa:")
    for k, n in cat.most_common():
        print(f"  {n:4d}  {k}")
    print(f"\nFicheiro limpo escrito em: {SAIDA}")


if __name__ == "__main__":
    descarregar()
    resumo(normalizar())
