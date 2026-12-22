#!/usr/bin/env python3
"""
Patch de Oeiras — corrige tarifas desatualizadas e adiciona ruas novas.

Aplica-se DEPOIS de descarregar_oeiras.py (que produz zonas_oeiras.geojson
a partir do dataset CKAN de 2021/2022).

Alterações documentadas:
1. CASTANHA (desde 04/12/2023, em vigor 11/06/2024):
   Parquímetros em certas ruas mudam Vermelha → Tarifa Castanha.
   Fonte: https://www.parquestejo.pt/inicio-de-vigencia-de-novas-taxas-em-zedl-2/
   (Algés, Miraflores, Linda-a-Velha, Carnaxide, Paço de Arcos)

2. NOVAS RUAS — Santo Amaro (junho 2024):
   Rua Gonçalo Mendes da Maia, Rua José Dias Ferreira, Rua Elias Garcia,
   Rua Dr. José Joaquim de Almeida → Taxa Verde
   Fonte: https://www.parquestejo.pt/alargamento-da-zedl-de-oeiras-a-santo-amaro/

3. NOVAS RUAS — Oeiras Nascente (16/03/2026):
   Rua Inês de Castro, Rua da Torre → Taxa Verde
   Rua Piedade Franco Rodrigues → Taxa Vermelha
   Impasse à Rua Infanta Dona Isabel → Taxa Verde
   Fonte: https://www.parquestejo.pt/estacionamento-regulado-chega-a-mais-ruas-do-concelho-de-oeiras/

4. NOVAS RUAS — Oeiras (16/03/2026):
   Avenida Salvador Allende → Taxa Verde
   Calçada do Rio (norte, Algés) → Taxa Vermelha
   Rua do acesso ao Cemitério de Carnaxide, Rua Quinta das Acácias → Taxa Verde

5. BOLSAS ORLA RIBEIRINHA (junho 2024) → Taxa Azul
   Praia de Santo Amaro/SAISA, Praia de Caxias, Caxias–Curva dos Pinheiros,
   Paço de Arcos–Avenida Miratejo
   Fonte: https://www.oeiras.pt/-/parques-tejo-alargamento-zedl-oeiras

Como correr:
    python3 dados/descarregar_oeiras_patch.py
(Presume zonas_oeiras.geojson existente, gerado por descarregar_oeiras.py)
"""

import json
import math
import urllib.request
import urllib.parse
from pathlib import Path

PASTA = Path(__file__).resolve().parent
ZONAS = PASTA / "zonas_oeiras.geojson"
WAYS_CACHE = PASTA / "raw" / "oeiras_new_ways.geojson"

# Raio do quadrado sintético (metros) — mesmo valor do script principal.
RAIO_M = 30.0
# Passo de amostragem ao longo de cada nova rua (metros).
# < 2*RAIO_M (60m) garante sobreposição entre buffers consecutivos.
PASSO_M = 35.0

# ---------------------------------------------------------------------------
# 1. Ruas a atualizar de Vermelha → Castanha (+ raros casos de Verde).
#    Apenas Vermelha é promovida; Verde/Laranja mantêm-se.
# ---------------------------------------------------------------------------
CASTANHA_RUAS = {
    # ZEDL Algés
    "Alameda Hermano Patrone",
    "Praça 25 de Abril de 1974",
    "Rua Damião de Góis",
    "Avenida dos Combatentes da Grande Guerra",
    "Rua General Humberto Delgado",
    "Praça Manuel Martins",
    "Rua Ernesto da Silva",
    "Rua Luis de Camões",
    "Rua Doutor Manuel de Arriaga",
    "Rua Sport Algés e Dafundo",
    "Rua Doutor António Granjo",
    "Avenida Bombeiros Voluntários de Algés",
    "Rua João Chagas",
    # ZEDL Miraflores
    "Avenida General Norton de Matos",
    "Rua Professor Ricardo Jorge",
    "Rua Santa Teresa Menino Jesus",
    # ZEDL Linda-a-Velha
    "Alameda António Sérgio",
    "Avenida 25 de Abril de 1974",
    "Avenida Carolina Michaelis",
    # ZEDL Carnaxide
    "Avenida Professor Doutor Reinaldo dos Santos",
    "Avenida do Forte",
    # ZEDL Paço de Arcos
    "Rua Marquês de Pombal",
    "Praça Guilherme Gomes Fernandes",
    "Rua Costa Pinto",
    "Travessa Caetano Félix",
    "Avenida Patrão Joaquim Lopes",
    "Largo Leonor Faria Gomes",
}

# ---------------------------------------------------------------------------
# 2. Novas ruas a adicionar como parquímetros sintéticos.
#    Formato: nome_OSM → {"tarifa": "...", "zona": ..., "sub_zona": ...}
# ---------------------------------------------------------------------------
NOVAS_RUAS = {
    # Oeiras Nascente (16/03/2026)
    "Rua Inês de Castro":          {"tarifa": "Tarifa Verde",    "zona": 10, "sub_zona": 1},
    "Rua da Torre":                {"tarifa": "Tarifa Verde",    "zona": 10, "sub_zona": 1},
    "Rua Piedade Franco Rodrigues":{"tarifa": "Tarifa Vermelha", "zona": 10, "sub_zona": 1},
    # Santo Amaro (junho 2024)
    "Rua Gonçalo Mendes da Maia":          {"tarifa": "Tarifa Verde",    "zona": 10, "sub_zona": 2},
    "Rua Elias Garcia":                    {"tarifa": "Tarifa Verde",    "zona": 10, "sub_zona": 2},
    "Rua Doutor José Joaquim de Almeida":  {"tarifa": "Tarifa Verde",    "zona": 10, "sub_zona": 2},
    # Oeiras alargamento (16/03/2026)
    "Avenida Salvador Allende":            {"tarifa": "Tarifa Verde",    "zona": 10, "sub_zona": 3},
    "Calçada do Rio":                      {"tarifa": "Tarifa Vermelha", "zona": 1,  "sub_zona": 1},
    # Carnaxide expansão (desde ~2024)
    "Avenida Tomás Ribeiro":               {"tarifa": "Tarifa Verde",    "zona": 5,  "sub_zona": 1},
    "Rua José Afonso":                     {"tarifa": "Tarifa Verde",    "zona": 5,  "sub_zona": 1},
    # Orla ribeirinha / bolsas Azul (junho 2024)
    "Praia de Caxias":                     {"tarifa": "Tarifa Azul",     "zona": 11, "sub_zona": 2},
}


# ---------------------------------------------------------------------------
# Geometria — ponto WGS84 → quadrado ~RAIO_M metros
# ---------------------------------------------------------------------------
_M_PER_DEG_LAT = 111320.0


def _quadrado_wgs84(lat, lon, raio=RAIO_M):
    m_per_deg_lon = _M_PER_DEG_LAT * math.cos(math.radians(lat))
    dlat = raio / _M_PER_DEG_LAT
    dlon = raio / m_per_deg_lon
    return [
        [lon - dlon, lat - dlat],
        [lon + dlon, lat - dlat],
        [lon + dlon, lat + dlat],
        [lon - dlon, lat + dlat],
        [lon - dlon, lat - dlat],
    ]


def _dist_m(lat1, lon1, lat2, lon2):
    dlat = (lat2 - lat1) * _M_PER_DEG_LAT
    dlon = (lon2 - lon1) * _M_PER_DEG_LAT * math.cos(math.radians((lat1 + lat2) / 2))
    return math.sqrt(dlat ** 2 + dlon ** 2)


def _amostrar_via(nodes, passo=PASSO_M):
    """Retorna lista de (lat, lon) espaçados ~passo metros ao longo da via."""
    if not nodes:
        return []
    pontos = [(nodes[0]["lat"], nodes[0]["lon"])]
    dist_desde_ultimo = 0.0
    for i in range(1, len(nodes)):
        n0, n1 = nodes[i - 1], nodes[i]
        seg = _dist_m(n0["lat"], n0["lon"], n1["lat"], n1["lon"])
        if seg < 1:
            continue
        d = passo - dist_desde_ultimo  # distance from segment start to next sample point
        while d <= seg + 1e-6:
            t = min(d / seg, 1.0)
            lat = n0["lat"] + t * (n1["lat"] - n0["lat"])
            lon = n0["lon"] + t * (n1["lon"] - n0["lon"])
            pontos.append((lat, lon))
            d += passo
        dist_desde_ultimo = seg - (d - passo)  # distance from last point to segment end
    return pontos


# ---------------------------------------------------------------------------
# Overpass — busca geometrias das novas ruas
# ---------------------------------------------------------------------------
def _overpass(names):
    names_q = "\n".join(
        f'  way["name"="{n.replace(chr(34), chr(92)+chr(34))}"](38.67,-9.34,38.73,-9.21);'
        for n in names
    )
    query = f"[out:json][timeout:30];\n(\n{names_q}\n);\nout geom;"
    req = urllib.request.Request(
        "https://overpass-api.de/api/interpreter",
        data=("data=" + urllib.parse.quote(query)).encode(),
        headers={
            "User-Agent": "estaciona-pt/0.1",
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    try:
        resp = json.loads(urllib.request.urlopen(req, timeout=35).read())
        return resp.get("elements", [])
    except Exception as e:
        print(f"  AVISO: Overpass falhou ({e}) — sem novas ruas via API")
        return []


# ---------------------------------------------------------------------------
# Patch principal
# ---------------------------------------------------------------------------
def patch_castanha(features):
    """Atualiza Tarifa Vermelha → Tarifa Castanha nas ruas especificadas."""
    updated = 0
    for f in features:
        tipo = f["properties"].get("tipo", "")
        # tipo = "Parquimetro - Rua Foo Bar"
        rua = tipo.replace("Parquimetro - ", "").strip()
        if rua in CASTANHA_RUAS and f["properties"].get("tarifa") == "Tarifa Vermelha":
            f["properties"]["tarifa"] = "Tarifa Castanha"
            updated += 1
    return updated


def adicionar_novas_ruas(features, ways):
    """Adiciona parquímetros sintéticos para as novas ruas (idempotente)."""
    # Remove patches anteriores para evitar duplicados em re-runs
    features[:] = [f for f in features if not str((f["properties"] or {}).get("id", "")).startswith("oeiras-patch-")]

    ways_by_name = {}
    for w in ways:
        name = (w.get("tags") or {}).get("name", "")
        if name in NOVAS_RUAS:
            ways_by_name.setdefault(name, []).append(w)

    added = 0
    for name, meta in NOVAS_RUAS.items():
        rua_ways = ways_by_name.get(name, [])
        if not rua_ways:
            print(f"  AVISO: sem geometria OSM para '{name}' — ignorado")
            continue

        for way in rua_ways:
            nodes = way.get("geometry", [])
            if not nodes:
                continue
            for idx, (lat, lon) in enumerate(_amostrar_via(nodes)):
                anel = _quadrado_wgs84(lat, lon)
                features.append({
                    "type": "Feature",
                    "geometry": {"type": "Polygon", "coordinates": [anel]},
                    "properties": {
                        "id": f"oeiras-patch-{name.lower().replace(' ','-')}-{way['id']}-{idx}",
                        "tarifa": meta["tarifa"],
                        "horario": None,
                        "tipo": f"Parquimetro - {name}",
                        "produto": None,
                        "categoria": "pago",
                        "zona": meta.get("zona"),
                        "sub_zona": meta.get("sub_zona"),
                        "freguesia": None,
                    },
                })
                added += 1

    return added


def main():
    if not ZONAS.exists():
        raise FileNotFoundError(f"{ZONAS} não existe — corre primeiro descarregar_oeiras.py")

    print("A ler zonas_oeiras.geojson…")
    data = json.loads(ZONAS.read_text(encoding="utf-8"))
    features = data["features"]
    print(f"  {len(features)} features originais")

    print("\n1. Castanha — atualizando tarifas…")
    n_castanha = patch_castanha(features)
    print(f"   {n_castanha} parquímetros atualizados Vermelha → Castanha")

    print("\n2. Novas ruas — a buscar geometrias via Overpass…")
    # Usa cache se existir (evita timeout em re-runs)
    cache = PASTA / "raw" / "oeiras_new_ways.geojson"
    if cache.exists():
        print(f"   A usar cache {cache.name}")
        ways = json.loads(cache.read_text(encoding="utf-8")).get("elements", [])
    else:
        ways = _overpass(list(NOVAS_RUAS.keys()))
        cache.write_text(json.dumps({"elements": ways}, ensure_ascii=False), encoding="utf-8")
    print(f"   {len(ways)} ways encontradas")
    n_added = adicionar_novas_ruas(features, ways)
    print(f"   {n_added} parquímetros sintéticos adicionados")

    data["features"] = features
    ZONAS.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    print(f"\nzOnas_oeiras.geojson atualizado: {len(features)} features totais")

    # Contagem por tarifa
    from collections import Counter
    c = Counter(f["properties"]["tarifa"] for f in features)
    print("Por tarifa:")
    for t, n in sorted(c.items(), key=lambda x: -x[1]):
        print(f"  {n:4d}  {t}")


if __name__ == "__main__":
    main()
