#!/usr/bin/env python3
"""
Etapa 2 (Marinha Grande) - Recolha de dados de estacionamento PAGO.

PROBLEMA QUE ESTE SCRIPT RESOLVE
--------------------------------
A primeira versao deste script so descarregava do OSM os parques/bolsas com
amenity=parking + fee=yes -> 11 poligonos (faixas street_side a poente da igreja
+ bolsas de superficie). NAO apanhava o estacionamento PAGO NA RUA da zona azul
central (a volta da Igreja Paroquial / Praca Guilherme Stephens), pelo que ruas
pagas apareciam como gratis na app — nomeadamente ao pe da igreja, como foi
reportado.

A delimitacao oficial da zona azul (~573 lugares, em vigor desde 1-Jul-2011,
operada pela TUMG) consta do "Regulamento Municipal de Zonas de Estacionamento
de Duracao Limitada do Concelho da Marinha Grande", mas APENAS por nome de rua,
em texto, num PDF que o servidor da Camara (cm-mgrande.pt) recusa servir a
clientes nao-browser (ERR_CONNECTION_CLOSED / SSL exit 35; sem snapshot no
Wayback). Nao ha geometria oficial publicada (GeoJSON/KML/WFS), e dados.gov.pt
nao tem dataset da Marinha Grande.

METODO (estilo Oeiras/Braga: metros->graus com cos(lat), Python puro)
---------------------------------------------------------------------
1. PARQUES/BOLSAS REAIS (OSM): amenity=parking + fee=yes dentro do limite
   administrativo -> 11 poligonos reais, usados tal como estao (os mesmos da
   v1). access=private -> categoria 'outro'.

2. ZONA AZUL DE RUA (centro): como o OSM nao mapeia as ~573 vagas como
   poligonos, vamos buscar ao Overpass a GEOMETRIA das vias do nucleo central
   (por bbox a volta da igreja) e ficamos com uma LISTA CURADA de arruamentos
   pagos. Essa lista e a interseccao do que as fontes (Regulamento citado via
   TUMG/Telpark + nucleo OSM street_side + malha do centro) concordam ser a
   zona azul central, a volta da Igreja Paroquial (39.75075,-8.93097) e da
   Praca Guilherme Stephens / Camara. A cada troco aplicamos um buffer de
   BUFFER_M metros -> poligono 'pago'. Isto da uma mancha CONTINUA no centro
   que inclui o ponto da igreja e as ruas adjacentes pagas.

   NAO se inventam ruas: cada poligono esta ancorado a uma via REAL do OSM cujo
   nome consta da zona azul central. Vias do centro que NAO constam da lista
   curada (ex. ruas residenciais a periferia) NAO sao incluidas, para nao
   marcar a vila inteira como paga.

CONFIANCA: media. Tarifa/horario vem do operador (TUMG/Telpark) e sao fiaveis;
a delimitacao rua-a-rua e a melhor aproximacao possivel sem o quadro oficial do
Regulamento (PDF inacessivel deste ambiente). Ver MARINHA_GRANDE.md.

So biblioteca-padrao (urllib). Como correr:
    python3 dados/descarregar_marinha_grande.py

Fontes:
  Overpass:    https://overpass-api.de/api/interpreter
  Regulamento: https://www.cm-mgrande.pt/.../file/697/Regulamento...pdf  (inacessivel via script)
  TUMG:        https://www.tumg.pt/servicos/estacionamento/
  Telpark:     https://www.telpark.com/en/cities/marinha-grande-2/
"""

import json
import collections
import unicodedata
from pathlib import Path

# ---------------------------------------------------------------------------
# REUTILIZACAO DO ENGINE GENERICO (osm_zonas.py)
# ---------------------------------------------------------------------------
# Esta cidade tem logica de dominio CUSTOM que NAO encaixa no engine generico
# (lista curada de arruamentos + matching por substring sem acentos; dois bbox
# BBOX/CORE com recorte por caixa apertada e nao por concelho; agrupamento das
# arestas em runs). Essa parte fica LOCAL, abaixo.
#
# Mas a infra-estrutura COMUM e' importada do engine, para nao duplicar codigo:
#   - pedir_overpass  : pedido Overpass com fallback de espelhos + escrita
#                       ATOMICA (.tmp.{pid} + os.replace) + validacao de JSON;
#   - anel            : geometria do Overpass -> anel [lon,lat] fechado;
#   - _buffer_polyline: offset miter de uma polyline -> 1 anel (substitui o
#                       _offset_lado/_contorno_polilinha locais, identicos);
#   - gravar_atomico  : escrita ATOMICA do GeoJSON final.
from osm_zonas import (
    pedir_overpass,
    anel as _anel,
    _buffer_polyline,
    gravar_atomico,
    costurar_segmentos,
    costurar_por_proximidade,
    _slug_nome,
)

# Centro civico / igreja matriz da Marinha Grande.
IGREJA_LAT, IGREJA_LON = 39.7507548, -8.9309734

# bbox do nucleo central (south,west,north,east) a volta da igreja/Praca.
# Usado na query Overpass (apanha vias que TOCAM nesta caixa).
# Sul estendido a 39.7460 para apanhar a Av. da Liberdade (77 lugares oficiais).
BBOX = (39.7460, -8.9360, 39.7530, -8.9270)

# CORE: caixa mais apertada usada para RECORTAR os tracos. O Overpass devolve a
# geometria COMPLETA de uma via que toca a BBOX (mesmo que a via se estenda
# 1-2 km para fora do centro, p.ex. a Avenida 1 de Maio). So bufferizamos as
# arestas cujo ponto medio cai dentro do CORE -> a zona paga fica colada ao
# nucleo central e nao escorrega para a periferia.
# Sul estendido a 39.7460 para incluir a Av. da Liberdade (regulamento 2011).
CORE = (39.7460, -8.9352, 39.7522, -8.9282)

# (1) Parques/bolsas pagos no limite administrativo (poligonos reais).
QUERY_PARQUES = r"""
[out:json][timeout:120];
area["name"="Marinha Grande"]["admin_level"~"7|8"]->.a;
(
  way["amenity"="parking"]["fee"="yes"](area.a);
  relation["amenity"="parking"]["fee"="yes"](area.a);
);
out tags geom;
"""

# (2) Geometria das vias do nucleo central (por bbox; area-lookup faz timeout).
QUERY_VIAS = """
[out:json][timeout:90];
(
  way["highway"]["name"]({s},{w},{n},{e});
);
out tags geom;
""".format(s=BBOX[0], w=BBOX[1], n=BBOX[2], e=BBOX[3])

# Buffer (metros) aplicado a cada eixo de via paga. ~22 m cobre a largura tipica
# da via + as faixas de estacionamento de ambos os lados, e garante que a mancha
# central (largos a volta da igreja) e' continua e inclui o ponto da igreja.
BUFFER_M = 22.0

# (A junta miter/MITER_LIMIT das curvas e' agora tratada por _buffer_polyline
#  no engine osm_zonas.py.)

# ---------------------------------------------------------------------------
# LISTA CURADA de arruamentos da zona azul CENTRAL (a volta da igreja/Praca).
# Interseccao das 3 fontes (Regulamento citado por TUMG/Telpark + nucleo OSM
# street_side + malha do centro). Casa-se por substring, sem acentos/maiusculas.
# NAO incluir vias soltas residenciais da periferia: so o nucleo central pago.
# ---------------------------------------------------------------------------
RUAS_PAGAS_CENTRO = [
    # nucleo civico imediato a volta da igreja matriz (largos/praca)
    "praca guilherme stephens",
    "largo nossa senhora do rosario da marinha",
    "largo 5 de outubro",
    "largo ilidio de carvalho",
    "largo do albuquerque",
    "largo da alegria",
    "rua da alegria",
    # eixos centrais confirmados (street_side fee=yes / regulamento)
    "avenida 1",                     # Avenida 1 de Maio / 1o de Maio
    "avenida jose gregorio",
    "avenida dom dinis",
    "avenida jose henriques vareda",
    "avenida vitor gallo",
    "rua diogo stephens",
    "rua doutor pedro viana",
    "rua vieira de leiria",
    "rua marques de pombal",
    "rua alexandre herculano",
    "rua luis de camoes",
    "rua comendador santos barosa",
    "rua da restauracao",
    "rua das flores",
    "rua de santo antonio",
    "rua pereira crespo",
    "rua dom joao pereira venancio",
    "rua professor doutor virgilio de morais",
    "rua 25 de abril",
    "rua 9 de abril",
    # ruas que ladeiam diretamente a igreja (asseguram cobertura do ponto)
    "rua marques de pombal",
    "rua antonio lopes de almeida",
    "rua machado dos santos",
    "rua jose ferreira custodio junior",
    # arruamentos do Anexo I do Regulamento Municipal 2011 (confirmados no OSM)
    "avenida da liberdade",          # 77 lugares (maior arteria fora do nucleo)
    "rua infante dom henrique",      # 15 lugares
    "rua rui couceiro neto",         # 19 lugares (Rua Rui Couceiro Neto da Silva)
    "rua joaquim carvalho de oliveira",  # 12 lugares
    "travessa joaquim matias",       # 7 lugares (Travessa Joaquim Matias Sobrinho)
    "travessa marques de pombal",    # 27 lugares
]

# Tarifa/horario oficiais da zona azul (fonte: operador TUMG / revendedor Telpark).
# Margem (metros) para costura de cadeias OSM separadas por rotunda/cruzamento.
# Escolhido para cobrir os gaps reais observados (<=12.5 m) sem ligar trocos
# genuinamente desligados (>=18.4 m na Marinha Grande). Conservador: 15 m.
GAP_M = 15.0

TARIFA_ZONA = "0,15 EUR/15min ate 1,80 EUR/3h (max); ~0,60 EUR/h"
HORARIO_ZONA = "Seg-Sex 07:00-18:30; Sab 08:00-13:00; Dom/feriados gratis"

PASTA = Path(__file__).resolve().parent
RAW_PARQUES = PASTA / "raw" / "marinha_grande_overpass.json"
RAW_VIAS = PASTA / "raw" / "marinha_grande_vias_centro.json"
SAIDA = PASTA / "zonas_marinha_grande.geojson"


# ---------------------------------------------------------------------------
def descarregar():
    if RAW_PARQUES.exists() and RAW_PARQUES.stat().st_size > 0:
        print(f"A usar cache {RAW_PARQUES.name} ({RAW_PARQUES.stat().st_size // 1024} KB)")
    else:
        print("A descarregar parques pagos da Marinha Grande (OSM/Overpass)...")
        pedir_overpass(QUERY_PARQUES, RAW_PARQUES)
    if RAW_VIAS.exists() and RAW_VIAS.stat().st_size > 0:
        print(f"A usar cache {RAW_VIAS.name} ({RAW_VIAS.stat().st_size // 1024} KB)")
    else:
        print("A descarregar geometria das vias do centro (OSM/Overpass)...")
        pedir_overpass(QUERY_VIAS, RAW_VIAS)


# ---------------------------------------------------------------------------
# Geometria: aneis dos parques + buffer das vias.
#
# O offset de uma polyline -> 1 anel (junta miter, MITER_LIMIT=3.0) e' agora
# feito por _buffer_polyline importado do engine osm_zonas.py — substitui os
# antigos _normais/_offset_lado/_contorno_polilinha locais (logica identica).
# O que fica LOCAL e' o recorte CUSTOM ao CORE e o agrupamento em runs.
# ---------------------------------------------------------------------------
def _buffer_troço(pts, raio_m):
    """Eixo completo de uma via -> lista de aneis (um por troço contínuo no CORE).

    Recorta ao nucleo central como antes (so arestas com ponto medio no CORE),
    mas em vez de um retangulo POR ARESTA agrupa as arestas consecutivas que
    ficam no CORE em "runs" e devolve UM contorno por run. Assim cada rua vira
    1 poligono continuo (ou 2-3 se entrar/sair do CORE), em vez de dezenas de
    caixinhas sobrepostas.
    """
    s, w, n, e = CORE
    runs = []
    atual = []
    for (lon1, lat1), (lon2, lat2) in zip(pts, pts[1:]):
        mlon, mlat = (lon1 + lon2) / 2.0, (lat1 + lat2) / 2.0
        if s <= mlat <= n and w <= mlon <= e:        # aresta dentro do CORE
            if not atual:
                atual = [(lon1, lat1)]
            atual.append((lon2, lat2))
        elif atual:                                  # saiu do CORE: fecha o run
            runs.append(atual)
            atual = []
    if atual:
        runs.append(atual)
    aneis = []
    for run in runs:
        a = _buffer_polyline(run, raio_m)
        if a and len(a) >= 4:
            aneis.append(a)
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
    """Os 11 parques/bolsas reais do OSM (poligonos tal como estao)."""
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
    """Buffer das vias da lista curada -> 1 Feature por NOME CURADO.

    Agrupa todas as ways OSM que dão match ao mesmo nome curado, costura-as em
    cadeias contínuas (nó exato + proximidade <= GAP_M para pontes por rotundas
    / cruzamentos), recorta ao CORE e bufferiza. Emite 1 Feature por nome:
    Polygon (1 troco) ou MultiPolygon (trocos genuinamente desligados).
    Id estável: osm-rua-{slug}.
    """
    data = json.loads(RAW_VIAS.read_text(encoding="utf-8"))

    # dedup lista curada mantendo a primeira ocorrência (há duplicados na lista)
    _vistas: set = set()
    alvos_unicos = []
    for r in RUAS_PAGAS_CENTRO:
        k = _sem_acentos(r)
        if k not in _vistas:
            _vistas.add(k)
            alvos_unicos.append(r)
    alvos_norm = [_sem_acentos(r) for r in alvos_unicos]

    # agrupa por nome curado: {nome_curado: [pts, ...]}
    ways_por_curado: dict = collections.defaultdict(list)
    for e in data.get("elements", []):
        if e.get("type") != "way" or "geometry" not in e:
            continue
        nome_osm = e.get("tags", {}).get("name")
        if not nome_osm:
            continue
        nome_norm = _sem_acentos(nome_osm)
        padded = " " + nome_norm + " "
        for i, a in enumerate(alvos_norm):
            if (" " + a + " ") in padded:
                pts = [(p["lon"], p["lat"]) for p in e["geometry"]]
                if len(pts) >= 2:
                    ways_por_curado[alvos_unicos[i]].append(pts)
                break   # 1.ª correspondência evita duplicação entre nomes sobrepostos

    feats = []
    usadas: set = set()
    for nome_curado in alvos_unicos:     # ordem estável da lista curada
        ways = ways_por_curado.get(nome_curado)
        if not ways:
            continue

        # 1. costura por nó OSM exato
        cadeias = costurar_segmentos(ways)
        # 2. costura por proximidade (rotundas/cruzamentos, gap <= GAP_M)
        cadeias = costurar_por_proximidade(cadeias, GAP_M)

        # 3. recorta ao CORE e bufferiza cada cadeia costurada
        all_aneis = []
        for cadeia in cadeias:
            all_aneis.extend(_buffer_troço(cadeia, BUFFER_M))

        if not all_aneis:
            continue

        usadas.add(nome_curado)
        slug = _slug_nome(nome_curado)

        if len(all_aneis) == 1:
            geom = {"type": "Polygon", "coordinates": [all_aneis[0]]}
        else:
            geom = {"type": "MultiPolygon", "coordinates": [[a] for a in all_aneis]}

        feats.append({
            "type": "Feature",
            "geometry": geom,
            "properties": {
                "id": f"osm-rua-{slug}",
                "tarifa": TARIFA_ZONA,
                "horario": HORARIO_ZONA,
                "tipo": "zona azul (estacionamento de rua)",
                "produto": nome_curado,
                "categoria": "pago",
                "fonte": "OSM highway (eixo) + buffer; zona azul TUMG/Regulamento",
            },
        })

    print(f"  vias da zona azul central usadas ({len(usadas)}):")
    for n in sorted(usadas):
        print(f"     {n}")
    return feats


def normalizar():
    feats = _features_parques() + _features_vias()
    saida = {"type": "FeatureCollection", "features": feats}
    gravar_atomico(saida, SAIDA)   # escrita ATOMICA (.tmp.{pid} + os.replace)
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


if __name__ == "__main__":
    import sys
    offline = "--offline" in sys.argv
    if offline:
        em_falta = [p.name for p in (RAW_PARQUES, RAW_VIAS) if not p.exists()]
        if em_falta:
            sys.exit(
                f"--offline: raw em falta ({', '.join(em_falta)}). "
                f"Corre sem --offline primeiro para descarregar do Overpass."
            )
    else:
        descarregar()
    resumo(normalizar())
