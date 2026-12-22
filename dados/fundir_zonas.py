#!/usr/bin/env python3
"""
Funde poligonos contiguos da mesma zona tarifaria num so poligono.

Motivo: cidades como Oeiras (974 quadrados, um por parquimetro) ou Cascais
enchem o mapa de poligonos encostados uns aos outros, todos com a mesma
tarifa. Este script agrupa as features por propriedades (tarifa, horario,
categoria, zona, ...), une as geometrias que se tocam e escreve um ficheiro
com muito menos poligonos — o aspeto no mapa e a resposta da API ficam iguais.

  - Agrupa por TODAS as propriedades exceto `id` e `tipo` (o `tipo` em Oeiras
    e o arruamento de cada parquimetro, unico por feature — agrupar por ele
    impedia qualquer fusao). No resultado, `tipo` fica se for igual em todo o
    grupo, senao passa a None.
  - `--ponte METROS` (opcional): antes de unir, dilata e volta a encolher as
    geometrias (buffer +/-) para fundir tambem poligonos separados por
    pequenos intervalos (ex.: quadrados de parquimetros na mesma rua a 30-40m
    um do outro). A area ACRESCENTADA pela ponte nunca invade area que ja
    pertencia a outra tarifa (e recortada). So faz sentido em zonas
    aproximadas como Oeiras; em poligonos oficiais (Cascais) usar 0.
  - Valida no fim: um ponto representativo de cada poligono original tem de
    continuar a cair num poligono fundido com as mesmas propriedades.

O original fica guardado em raw/zonas_<slug>.pre-fusao.geojson (so na
primeira execucao). Re-execucoes leem SEMPRE desse backup, por isso e seguro
correr outra vez com outra --ponte sem restaurar nada a mao.

Ao contrario do resto da pasta, PRECISA de shapely (so para esta ferramenta
offline; a API continua em Python puro):
    pip install --user --break-system-packages shapely

Uso:
    python3 fundir_zonas.py oeiras --ponte 20
    python3 fundir_zonas.py cascais
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

try:
    from shapely.geometry import shape, mapping
    from shapely.ops import unary_union
except ImportError:
    sys.exit("Falta o shapely: pip install --user --break-system-packages shapely")

PASTA = Path(__file__).resolve().parent
GRAU_POR_METRO = 1 / 111320.0   # aproximacao valida nesta latitude
CASAS_DECIMAIS = 7              # ~1 cm; mesma ordem de grandeza dos originais

# Propriedades que NAO entram na chave de agrupamento.
IGNORAR_NA_CHAVE = {"id", "tipo"}


def _chave(props):
    return tuple(sorted(
        (k, json.dumps(v, ensure_ascii=False))
        for k, v in props.items() if k not in IGNORAR_NA_CHAVE
    ))


def _arredondar(coords):
    if isinstance(coords, (int, float)):
        return round(coords, CASAS_DECIMAIS)
    return [_arredondar(c) for c in coords]


def fundir(slug, ponte_m):
    caminho = PASTA / f"zonas_{slug}.geojson"
    backup = PASTA / "raw" / f"zonas_{slug}.pre-fusao.geojson"
    fonte = backup if backup.exists() else caminho   # re-execucao parte sempre do original
    dados = json.loads(fonte.read_text(encoding="utf-8"))
    originais = dados["features"]

    # 1) agrupar por propriedades
    grupos = {}
    for f in originais:
        grupos.setdefault(_chave(f["properties"]), []).append(f)

    # 2) unir cada grupo (com ponte opcional) e separar em poligonos independentes
    eps = ponte_m * GRAU_POR_METRO
    unioes = {k: unary_union([shape(f["geometry"]).buffer(0) for f in fs])
              for k, fs in grupos.items()}
    novas = []
    for k, fs in grupos.items():
        uniao = unioes[k]
        if eps:
            # dilata para fechar intervalos pequenos e encolhe de volta;
            # 'mitre' evita cantos arredondados a mais nos quadrados
            dilatada = uniao.buffer(eps, join_style="mitre").buffer(-eps, join_style="mitre")
            # a area nova da ponte nao pode tapar area que ja era de outra tarifa
            acrescento = dilatada.difference(uniao)
            outras = unary_union([g for k2, g in unioes.items() if k2 != k])
            uniao = uniao.union(acrescento.difference(outras))
        partes = [uniao] if uniao.geom_type == "Polygon" else list(uniao.geoms)
        # o difference pode, em teoria, deixar restos degenerados (linhas/pontos)
        partes = [p for p in partes if p.geom_type == "Polygon" and not p.is_empty]
        tipos = {f["properties"].get("tipo") for f in fs}
        props_base = dict(fs[0]["properties"])
        props_base["tipo"] = tipos.pop() if len(tipos) == 1 else None
        for parte in partes:
            props = dict(props_base)
            geom = mapping(parte)
            novas.append({
                "type": "Feature",
                "geometry": {"type": geom["type"],
                             "coordinates": _arredondar([list(map(list, anel)) for anel in geom["coordinates"]])},
                "properties": props,
            })
    for i, f in enumerate(novas, 1):
        f["properties"]["id"] = f"{slug}-fusao-{i}"

    # 3) validar: cada poligono original continua coberto com as mesmas propriedades
    fundidas = [(shape(f["geometry"]), f["properties"]) for f in novas]
    erros = 0
    for f in originais:
        ponto = shape(f["geometry"]).representative_point()
        chave_orig = _chave(f["properties"])
        # basta que ALGUM poligono fundido com a mesma chave contenha o ponto;
        # sobreposicoes entre tarifas diferentes ja existiam nos originais
        if not any(props_chave == chave_orig and g.covers(ponto)
                   for g, p in fundidas
                   for props_chave in [_chave(p)]):
            erros += 1
    if erros:
        sys.exit(f"ABORTADO: {erros}/{len(originais)} poligonos originais ficaram descobertos "
                 f"(ponte demasiado agressiva?) — nada foi escrito.")

    # 4) escrever (backup do original so na primeira vez)
    if not backup.exists():
        shutil.copy2(caminho, backup)
    caminho.write_text(json.dumps({"type": "FeatureCollection", "features": novas},
                                  ensure_ascii=False), encoding="utf-8")
    print(f"{slug}: {len(originais)} -> {len(novas)} poligonos "
          f"({len(grupos)} grupos, ponte {ponte_m}m); backup em {backup.relative_to(PASTA)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("slug", help="cidade (ex.: oeiras, cascais)")
    ap.add_argument("--ponte", type=float, default=0.0, metavar="METROS",
                    help="funde tambem poligonos separados ate ~2x esta distancia (default 0)")
    args = ap.parse_args()
    fundir(args.slug, args.ponte)
