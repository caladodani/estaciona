#!/usr/bin/env python3
"""
Etapa 2 (Guarda) - Recolha de dados de estacionamento PAGO.

CONTEXTO / INVESTIGACAO DE FONTES OFICIAIS
------------------------------------------
A Guarda (capital de distrito, cidade mais alta de Portugal, ~1024 m) tem
estacionamento pago de superficie na Zona de Duracao Limitada (ZDL) do
Centro Historico, gerido diretamente pelo Municipio (parquimetros na via +
parques cobertos). Pagamento movel via EasyPark (protocolo CM Guarda x EasyPark).

Quadro legal: Regulamento n.o 159/2015 (DR 2.a serie, 01-04-2015) —
"Estacionamento de Duracao Limitada e dos Parques de Estacionamento",
que revogou o Regulamento n.o 117/2012.

DELIMITACAO DO CENTRO HISTORICO / ZDL (Art. 3.o b) do Reg. 159/2015)
----------------------------------------------------------------------
"Zona interior a delimitada pela Rua Comandante Salvador do Nascimento,
Avenida Monsenhor Mendes do Carmo, Avenida dos Bombeiros Voluntarios
Egitanienses, Rua Alves Rocadas, Rua Dr. Vasco Borges, Rua Soeiro Viegas,
Rua Dona Maria Luisa Godinho."

O regulamento NAO lista ruas especificas com parquimetro: as ZDLs sao as
"assinaladas de acordo com o Regulamento de Sinalizacao de Transito"
(sinalizacao horizontal/vertical). Nao existe geometria oficial publicada.

CONFIRMADO PAGO (fonte direta)
------------------------------
- Rua Marques de Pombal: confirmado pago via publicacao oficial CM Guarda
  (Instagram, 2026).
- Av. Arrais Batista Cera: mencionada na mesma publicacao, mas NAO existe em
  OSM com esse nome — omitida.

HORARIO E MAX. PERMANENCIA (Art. 17.o e 18.o do Reg. 159/2015)
----------------------------------------------------------------
Funcionamento: 08:30-12:30 e 14:00-19:00, Seg-Sex;
               08:30-12:30, Sabado.
Fora deste horario: gratuito e sem limite de duracao.
Periodo maximo de estacionamento: 200 minutos (Art. 17.o n.o 2).

TARIFA
------
Os montantes constam do "Regulamento de Taxas e Outras Receitas do Municipio
da Guarda" (Art. 20.o n.o 1) — nao acessivel em fonte estruturada; tarifa
exacta desconhecida neste ambiente.

SITUACAO OSM
------------
0 features amenity=parking + fee=yes no centro da Guarda.
0 parquimetros mapeados (vending=parking_tickets / man_made=parking_meter).
Razao provavel: mapeamento voluntario esparso, nao ausencia de estacionamento.

METODO (identico ao de descarregar_marinha_grande.py)
-----------------------------------------------------
1. PARQUES/BOLSAS REAIS (OSM, bbox): amenity=parking + fee=yes dentro do BBOX.
   Usados tal como estao (0 no momento; mantidos para captar futuros mapeamentos).

2. ZONA AZUL DE RUA (RUAS_PAGAS_CENTRO + buffer):
   Como o OSM nao mapeia vagas individuais, vai-se buscar a GEOMETRIA das
   vias do nucleo central (Overpass, bbox) e bufferiza-se so as ruas da lista
   curada RUAS_PAGAS_CENTRO — interseccao do perimetro da ZDL com as ruas
   confirmadas e as principais articulacoes civicas do Centro Historico.
   O CORE recorta os tracados para que o buffer nao extravase o nucleo central.

CONFIANCA: media-baixa. Perimetro da ZDL confirmado pelo Reg. 159/2015;
ruas internas baseadas em fontes secundarias (sinalizacao nao publicada).
Horario e max. permanencia do regulamento publicado em DR.

So biblioteca-padrao (urllib). Como correr:
    python3 dados/descarregar_guarda.py

Fontes:
  Regulamento: https://dre.pt/dre/detalhe/regulamento/159-2015-66699765
               (DR 2.a serie, n.o 65, 01-04-2015)
  Instagram CM Guarda (2026): rua Marques de Pombal confirmada paga
  Overpass:    https://overpass-api.de/api/interpreter
  EasyPark:    protocolo CM Guarda x EasyPark (pagamento movel)
"""

import sys
import json
import collections
import unicodedata
from pathlib import Path

# --- engine generico partilhado (so partes COMUNS; logica custom fica local) ---
# Reutilizamos do osm_zonas.py: rede Overpass (espelhos + escrita atomica +
# guarda anti-rate-limit), o anel de poligono, o buffer de polyline por normais
# (mesma matematica miter que estava duplicada aqui) e a escrita atomica final.
# Mantemos LOCAL: lista curada RUAS_PAGAS_CENTRO, matching por substring sem
# acentos, e o recorte por caixa CORE (em vez de fronteira de concelho).
sys.path.insert(0, str(Path(__file__).resolve().parent))
from osm_zonas import (  # noqa: E402
    pedir_overpass,
    anel as _anel,
    _buffer_polyline,
    costurar_segmentos,
    gravar_atomico,
)

# Centro civico da Guarda (Se / Praca Luis de Camoes, referencia).
CENTRO_LAT, CENTRO_LON = 40.5379, -7.2677

# bbox do nucleo urbano central (south,west,north,east). Usado na query Overpass
# (apanha vias que TOCAM nesta caixa, incluindo as do perimetro da ZDL).
BBOX = (40.528, -7.282, 40.547, -7.258)

# CORE: caixa de recorte para os tracados de via. So bufferizamos as arestas
# cujo ponto medio cai dentro do CORE -> a zona paga fica colada ao nucleo
# historico e nao escorrega para a periferia.
# Cobre o Centro Historico (perimetro Reg. 159/2015) com margem minima.
CORE = (40.533, -7.277, 40.543, -7.264)

# (1) Parques/bolsas pagos no bbox (poligonos reais OSM).
QUERY_PARQUES = r"""
[out:json][timeout:120];
(
  way["amenity"="parking"]["fee"="yes"]({s},{w},{n},{e});
  relation["amenity"="parking"]["fee"="yes"]({s},{w},{n},{e});
);
out tags geom;
""".format(s=BBOX[0], w=BBOX[1], n=BBOX[2], e=BBOX[3])

# (2) Geometria de todas as vias highway com nome no bbox.
QUERY_VIAS = """
[out:json][timeout:90];
(
  way["highway"]["name"]({s},{w},{n},{e});
);
out tags geom;
""".format(s=BBOX[0], w=BBOX[1], n=BBOX[2], e=BBOX[3])

# Buffer (metros) aplicado a cada eixo de via paga. 20 m cobre via + faixas de
# estacionamento de ambos os lados na maioria das ruas do centro historico.
BUFFER_M = 20.0

# (O limite de "miter" das juntas do contorno vive agora no engine osm_zonas.)

# ---------------------------------------------------------------------------
# LISTA CURADA de arruamentos da ZDL do Centro Historico (Reg. 159/2015).
# Inclui: (a) ruas do perimetro da ZDL; (b) ruas confirmadas pagas; (c) vias
# civicas/comerciais principais no interior do perimetro.
# Casamento por substring, sem acentos/maiusculas.
# NAO incluir vias residenciais a periferia do centro.
# ---------------------------------------------------------------------------
RUAS_PAGAS_CENTRO = [
    # Perimetro da ZDL (Art. 3.o b) do Reg. 159/2015)
    "rua comandante salvador de nascimento",   # limite oeste (OSM: 'de'; DR: 'do')
    "avenida monsenhor mendes do carmo",        # limite norte
    "avenida dos bombeiros voluntarios egitanienses",  # limite nordeste
    "rua alves rocadas",                        # limite este
    "rua soeiro viegas",                        # limite sul (entrada Parque Cerca)
    "rua dona maria luisa godinho",             # limite sudoeste
    # Confirmado pago (Instagram CM Guarda 2026)
    "rua marques de pombal",                    # arteria central confirmada
    # Centro civico / comercial (interior da ZDL)
    "praca luis de camoes",                     # largo da Se / principal
    "praca do municipio",                       # camara municipal
    "rua dom miguel de alarcao",                # junto a Se
    "rua infante dom henrique",                 # centro historico
    "rua do comercio",                          # eixo comercial
    "rua alexandre herculano",                  # centro
    "rua dom sancho i",                         # centro
    "rua dom dinis",                            # centro
    "largo de sao vicente",                     # largo central
    "rua da liberdade",                         # eixo
    "rua mouzinho de albuquerque",              # eixo
    "rua serpa pinto",                          # eixo
]

# Horario oficial da ZDL (Art. 17.o do Reg. 159/2015).
HORARIO_ZONA = ("Seg-Sex 08:30-12:30 e 14:00-19:00; Sab 08:30-12:30; "
                "fora deste horario gratuito; max 200 min")
# Tarifa: consta do Regulamento de Taxas do Municipio (nao publicado em fonte
# estruturada acessivel); valor exacto desconhecido.
TARIFA_ZONA = None

PASTA = Path(__file__).resolve().parent
RAW_PARQUES = PASTA / "raw" / "guarda_overpass.json"
RAW_VIAS = PASTA / "raw" / "guarda_vias_centro.json"
SAIDA = PASTA / "zonas_guarda.geojson"


# ---------------------------------------------------------------------------
def descarregar():
    if RAW_PARQUES.exists() and RAW_PARQUES.stat().st_size > 0:
        print(f"A usar cache {RAW_PARQUES.name} ({RAW_PARQUES.stat().st_size // 1024} KB)")
    else:
        print("A descarregar parques pagos da Guarda (OSM/Overpass)...")
        pedir_overpass(QUERY_PARQUES, RAW_PARQUES)
    if RAW_VIAS.exists() and RAW_VIAS.stat().st_size > 0:
        print(f"A usar cache {RAW_VIAS.name} ({RAW_VIAS.stat().st_size // 1024} KB)")
    else:
        print("A descarregar geometria das vias do centro (OSM/Overpass)...")
        pedir_overpass(QUERY_VIAS, RAW_VIAS)


# ---------------------------------------------------------------------------
# Geometria CUSTOM: recorte por caixa CORE + buffer das vias.
# O contorno por normais/miter e o anel de poligono vem do engine (osm_zonas):
# _buffer_polyline() e a mesma matematica que aqui estava duplicada
# (_contorno_polilinha/_offset_lado/_normais). O que e proprio da Guarda — e
# fica aqui — e partir a via em TROCOS pela caixa CORE (ponto medio de cada
# aresta dentro do CORE), em vez do recorte por fronteira de concelho do engine.
# ---------------------------------------------------------------------------
def _buffer_troço(pts, raio_m):
    """Eixo completo de uma via -> lista de aneis (um por troco continuo no CORE)."""
    s, w, n, e = CORE
    runs = []
    atual = []
    for (lon1, lat1), (lon2, lat2) in zip(pts, pts[1:]):
        mlon, mlat = (lon1 + lon2) / 2.0, (lat1 + lat2) / 2.0
        if s <= mlat <= n and w <= mlon <= e:
            if not atual:
                atual = [(lon1, lat1)]
            atual.append((lon2, lat2))
        elif atual:
            runs.append(atual)
            atual = []
    if atual:
        runs.append(atual)
    aneis = []
    for run in runs:
        anel = _buffer_polyline(run, raio_m)
        if anel and len(anel) >= 4:
            aneis.append(anel)
    return aneis


# ---------------------------------------------------------------------------
def _sem_acentos(s):
    return "".join(
        c for c in unicodedata.normalize("NFD", s or "")
        if unicodedata.category(c) != "Mn" and c not in "ºª"
    ).lower()


def _categoria_parque(tags):
    if tags.get("access") in ("private", "no"):
        return "outro"
    return "pago"


def _features_parques():
    """Parques/bolsas reais do OSM (poligonos tal como estao)."""
    data = json.loads(RAW_PARQUES.read_text(encoding="utf-8"))
    feats = []
    for e in data.get("elements", []):
        if "geometry" not in e:
            continue
        anel = _anel(e["geometry"])
        if len(anel) < 4:
            continue
        tags = e.get("tags", {})
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [anel]},
            "properties": {
                "id": f"osm-{e['type']}-{e['id']}",
                "tarifa": tags.get("charge") or tags.get("fee:amount"),
                "horario": tags.get("opening_hours") or tags.get("fee:conditions"),
                "tipo": tags.get("parking") or "estacionamento pago",
                "produto": tags.get("name"),
                "categoria": _categoria_parque(tags),
                "fonte": "OSM amenity=parking fee=yes",
            },
        })
    return feats


def _features_vias():
    """Buffer das vias da lista curada da ZDL -> poligonos 'pago'."""
    data = json.loads(RAW_VIAS.read_text(encoding="utf-8"))
    alvos = [_sem_acentos(r) for r in RUAS_PAGAS_CENTRO]
    feats = []
    por_nome = collections.OrderedDict()
    for e in data.get("elements", []):
        if e.get("type") != "way" or "geometry" not in e:
            continue
        nome = e.get("tags", {}).get("name")
        if not nome:
            continue
        nome_norm = _sem_acentos(nome)
        padded = " " + nome_norm + " "
        if not any((" " + a + " ") in padded for a in alvos):
            continue
        pts = [(p["lon"], p["lat"]) for p in e["geometry"]]
        if len(pts) < 2:
            continue
        por_nome.setdefault(nome, []).append(pts)
    usadas = set()
    for nome, segmentos in por_nome.items():
        aneis_rua = []
        for cadeia in costurar_segmentos(segmentos):
            aneis_rua.extend(_buffer_troço(cadeia, BUFFER_M))
        if not aneis_rua:
            continue
        usadas.add(nome)
        if len(aneis_rua) == 1:
            geom = {"type": "Polygon", "coordinates": [aneis_rua[0]]}
        else:
            geom = {"type": "MultiPolygon", "coordinates": [[a] for a in aneis_rua]}
        feats.append({
            "type": "Feature",
            "geometry": geom,
            "properties": {
                "id": f"osm-zdl-guarda-{_sem_acentos(nome).replace(' ', '-')}",
                "tarifa": TARIFA_ZONA,
                "horario": HORARIO_ZONA,
                "tipo": "zona de estacionamento de duracao limitada (ZDL)",
                "produto": nome,
                "categoria": "pago",
                "fonte": ("OSM highway (eixo) + buffer; ZDL Centro Historico; "
                          "Reg. 159/2015 CM Guarda"),
            },
        })
    print(f"  vias da ZDL usadas ({len(usadas)}):")
    for n in sorted(usadas):
        print(f"     {n}")
    return feats


def normalizar():
    feats = _features_parques() + _features_vias()
    saida = {"type": "FeatureCollection", "features": feats}
    gravar_atomico(saida, SAIDA)  # escrita atomica .tmp.{pid} + os.replace (engine)
    return feats


def resumo(feats):
    print(f"\nTotal de features: {len(feats)}")
    cat = collections.Counter(f["properties"]["categoria"] for f in feats)
    print("Por categoria:")
    for k, n in cat.most_common():
        print(f"  {n:4d}  {k}")
    src = collections.Counter(
        "parque" if f["properties"]["fonte"].startswith("OSM amenity") else "rua"
        for f in feats)
    print("Por origem:")
    for k, n in src.most_common():
        print(f"  {n:4d}  {k}")
    print(f"\nFicheiro limpo escrito em: {SAIDA}")
    if not feats:
        print("AVISO: 0 features — verifique RUAS_PAGAS_CENTRO e CORE.")


if __name__ == "__main__":
    descarregar()
    resumo(normalizar())
