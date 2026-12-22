#!/usr/bin/env python3
"""
Recolha de dados de Guimarães — Estacionamento de Duração Limitada (ZEDL).

REFACTOR PARCIAL SOBRE O ENGINE osm_zonas.py
--------------------------------------------
Guimarães tem lógica CUSTOM que o engine genérico não cobre por inteiro: o
tarifário ZEDL é por COR de zona (mapa zona->tarifa, verde €0.60/h, vermelha
€0.80/h, cinzenta €1.00/h), enquanto o engine só sabe propagar a zona para o
campo `tipo` (tag_zona) com uma tarifa única.

Por isso este script NÃO migra para a tabela genérica, mas REUTILIZA do engine
tudo o que é comum, eliminando a duplicação que existia aqui:

  - rede Overpass (pedir_overpass, espelhos, escrita atómica .tmp.{pid})
  - construção das queries por layers/bbox (construir_query_alvo / _vias)
  - leitura dos raws com dedup (_elementos)
  - geometria base (via_dist_min, _comprimentos_cumulativos,
    _abcissa_parquimetro, _buffer_polyline — §2B: 1 polígono por TROÇO)
  - parques fee=yes (features_parques)
  - praças/largos com dupla prova (features_pracas)
  - extração de parquímetros (parquimetros) — já aceita
    vending=parking_tickets E man_made=parking_meter
  - escrita atómica (gravar_atomico) e resumo (resumo)

A ÚNICA parte que fica LOCAL é `_features_buffer_zedl`: o buffer do eixo das
ruas com parquímetro, em que a tarifa de cada troço é a da COR do parquímetro
mais próximo (TARIFAS_ZONA). É uma cópia fina do features_buffer_eixo do engine
que reaproveita o mesmo algoritmo §2B (_buffer_polyline), acrescentando só o
mapa zona->tarifa.

CONTEXTO / FONTES
-----------------
Estacionamento pago de superfície gerido pela VITRUS Ambiente, EM, SA (empresa
municipal) via sistema ZEDL com 3 zonas cromáticas (verde/vermelha/cinzenta).
Não há polígonos oficiais das zonas ZEDL publicados; usa-se a aproximação por
buffer do eixo das ruas com parquímetro OSM (mesma abordagem de Braga/Leiria/
Marinha Grande), mais parques fee=yes e praças de parque (dupla prova).

CONFIANÇA: média-baixa. Dados de voluntários (OSM, ODbL), não oficiais.

Só biblioteca-padrão (urllib, via engine). Como correr:
    python3 dados/descarregar_guimaraes.py            # descarrega + normaliza
    python3 dados/descarregar_guimaraes.py --offline  # usa raws em disco

Fontes consultadas:
  Overpass:   https://overpass-api.de/api/interpreter
  VITRUS:     https://vitrusambiente.pt/
  Regulamento ZEDL: https://www.cm-guimaraes.pt/cmguimaraes/uploads/document/file/16280/0036900380.pdf
"""

import sys

from osm_zonas import (
    PASTA,
    pedir_overpass,
    construir_query_alvo,
    construir_query_vias,
    _elementos,
    parquimetros,
    features_parques,
    features_pracas,
    via_dist_min,
    _comprimentos_cumulativos,
    _abcissa_parquimetro,
    _buffer_polyline,
    gravar_atomico,
    resumo,
)
import collections

SLUG = "guimaraes"

# bbox do núcleo urbano (south, west, north, east). Recorte só por bbox (sem
# concelhos_pt.geojson), conforme special_logic desta cidade.
BBOX = (41.43, -8.31, 41.46, -8.27)

# Parâmetros de buffer/snap (mesmos do padrão validado em Braga/Leiria).
BUFFER_M = 13.0
SNAP_M = 28.0
ALCANCE_M = 60.0
PRACA_PARQ_M = 80.0

# Horário ZEDL de Guimarães (sistema VITRUS).
HORARIO_ZEDL = "Mo-Fr 08:30-19:30; Sa 08:30-12:30; Su,PH off"

# Tarifário por COR de zona ZEDL — a parte CUSTOM que o engine não cobre.
TARIFAS_ZONA = {
    "verde":    "Zona verde: €0.60/h",
    "vermelha": "Zona vermelha: €0.80/h",
    "cinzenta": "Zona cinzenta: €1.00/h",
}
TARIFA_PADRAO = "ZEDL Guimarães (VITRUS): €0.60-€1.00/h conforme zona"

TIPO_ZEDL = "ZEDL eixo de rua (estacionamento de duração limitada, parquímetro VITRUS)"
OPERADOR = "VITRUS Ambiente, EM, SA (empresa municipal de Guimarães)"

# Config no formato do engine (alimenta construir_query_*, features_parques,
# features_pracas). layers = parques_fee + parquimetros_buffer + pracas.
CONFIG = {
    "slug": SLUG,
    "bbox": list(BBOX),
    "layers": ["parques_fee", "parquimetros_buffer", "pracas"],
    "buffer_m": BUFFER_M,
    "snap_m": SNAP_M,
    "alcance_m": ALCANCE_M,
    "praca_parq_m": PRACA_PARQ_M,
    "operador": OPERADOR,
    "tarifa": TARIFA_PADRAO,
    "horario": HORARIO_ZEDL,
    "recorte_concelho": False,
}

RAW = PASTA / "raw" / f"{SLUG}_overpass.json"
RAW_VIAS = PASTA / "raw" / f"{SLUG}_vias_centro.json"
SAIDA = PASTA / f"zonas_{SLUG}.geojson"


# ---------------------------------------------------------------------------
def _tarifa_zona(zona):
    """Texto de tarifa com base na COR de zona ZEDL (parte custom)."""
    if not zona:
        return TARIFA_PADRAO
    z = zona.lower().strip()
    if z in TARIFAS_ZONA:
        return TARIFAS_ZONA[z]
    for k, v in TARIFAS_ZONA.items():   # tolera "zona verde", etc.
        if k in z:
            return v
    return TARIFA_PADRAO


def _features_buffer_zedl(vias_elements, parqs):
    """Buffer do eixo das ruas com parquímetro -> 1 polígono por TROÇO contíguo
    (algoritmo §2B do engine, via _buffer_polyline), com tarifa por COR de zona.

    Cópia fina de osm_zonas.features_buffer_eixo: o que muda é só
      tarifa = _tarifa_zona(cor da zona do parquímetro mais próximo)
      tipo   = TIPO_ZEDL + " — zona <cor>"

    Devolve (features, ruas_usadas, parq_ligados, parq_orfaos, zonas)."""
    named = []
    for e in vias_elements:
        if e.get("type") != "way" or "geometry" not in e:
            continue
        nome = e.get("tags", {}).get("name")
        if not nome:
            continue
        pts = [(p["lon"], p["lat"]) for p in e["geometry"]]
        if len(pts) >= 2:
            named.append((e, nome, pts))

    # cada parquímetro -> via mais próxima dentro de SNAP_M
    parq_por_via = collections.defaultdict(list)   # eid -> [(lat,lon,zona)]
    via_por_id = {}
    ligados, orfaos = 0, 0
    for p in parqs:
        lat, lon = p["lat"], p["lon"]
        melhor, melhor_d = None, SNAP_M
        for (e, nome, pts) in named:
            d = via_dist_min(lat, lon, pts)
            if d <= melhor_d:
                melhor_d = d
                melhor = (e, nome, pts)
        if melhor is None:
            orfaos += 1
            continue
        ligados += 1
        eid = melhor[0]["id"]
        via_por_id[eid] = melhor
        parq_por_via[eid].append((lat, lon, p.get("zone")))

    feats = []
    ruas = {}
    zonas = collections.Counter()
    for eid, lista in parq_por_via.items():
        e, nome, pts = via_por_id[eid]
        cum = _comprimentos_cumulativos(pts)
        anchors = []
        for (la, lo, zona) in lista:
            anchors.append((_abcissa_parquimetro(la, lo, pts, cum), zona))
            zonas[zona] += 1
        abcissas = [a for (a, _z) in anchors]
        ruas[nome] = ruas.get(nome, 0) + len(lista)

        # arestas cobertas (ponto médio a <= ALCANCE_M de algum parquímetro)
        cobertas = []
        for i in range(len(pts) - 1):
            s_mid = (cum[i] + cum[i + 1]) / 2.0
            if any(abs(s_mid - a) <= ALCANCE_M for a in abcissas):
                cobertas.append(i)

        # agrupar em runs de índices consecutivos (1 troço por run)
        runs = []
        for i in cobertas:
            if runs and i == runs[-1][-1] + 1:
                runs[-1].append(i)
            else:
                runs.append([i])

        for nrun, run in enumerate(runs):
            sub = pts[run[0]: run[-1] + 2]
            a = _buffer_polyline(sub, BUFFER_M)
            if a is None or len(a) < 4:
                continue
            # zona = cor do parquímetro mais próximo do meio do troço
            s_mid_run = (cum[run[0]] + cum[run[-1] + 1]) / 2.0
            zona = min(anchors, key=lambda az: abs(az[0] - s_mid_run))[1]
            zona_label = zona or "desconhecida"
            feats.append({
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [a]},
                "properties": {
                    "id": f"osm-way-{eid}-troco{nrun}",
                    "tarifa": _tarifa_zona(zona),
                    "horario": HORARIO_ZEDL,
                    "tipo": TIPO_ZEDL + f" — zona {zona_label}",
                    "produto": nome,
                    "categoria": "pago",
                    "fonte": (
                        f"OSM highway (eixo) + buffer {int(BUFFER_M)} m; "
                        "parquímetro (vending=parking_tickets / "
                        "man_made=parking_meter) VITRUS; "
                        "zonas verde/vermelha/cinzenta"
                    ),
                },
            })
    return feats, ruas, ligados, orfaos, zonas


# ---------------------------------------------------------------------------
def descarregar():
    print("A descarregar parques pagos + parquímetros de Guimarães (OSM/Overpass)...")
    pedir_overpass(construir_query_alvo(CONFIG), RAW)
    print("A descarregar geometria das vias do centro (OSM/Overpass)...")
    pedir_overpass(construir_query_vias(CONFIG), RAW_VIAS)


def normalizar():
    alvo = _elementos(RAW)
    vias = _elementos(RAW_VIAS)

    parq = parquimetros(alvo)
    parques = features_parques(alvo, CONFIG)
    feats_vias, ruas, ligados, orfaos, zonas = _features_buffer_zedl(vias, parq)
    feats_pracas, pracas_usadas = features_pracas(alvo, parq, CONFIG)

    print(f"  parquímetros OSM: {len(parq)} (ligados a rua: {ligados}, "
          f"órfãos >{int(SNAP_M)}m: {orfaos})")
    print(f"  parques fee=yes: {len(parques)}")
    print("  zonas dos parquímetros: " + ", ".join(
        f"{z or '?'}={n}" for z, n in sorted(zonas.items(), key=lambda kv: str(kv[0]))))
    print(f"  ruas com parquímetro ({len(ruas)}):")
    for nome in sorted(ruas):
        print(f"     {nome}  ({ruas[nome]} parq.)")
    print(f"  praças de parque ({len(pracas_usadas)}): {', '.join(pracas_usadas) or '—'}")

    feats = parques + feats_vias + feats_pracas
    gravar_atomico({"type": "FeatureCollection", "features": feats}, SAIDA)
    return feats


if __name__ == "__main__":
    if "--offline" not in sys.argv:
        descarregar()
    feats = normalizar()
    resumo(feats)
    print(f"\nFicheiro escrito em: {SAIDA}")
