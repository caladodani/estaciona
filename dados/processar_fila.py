#!/usr/bin/env python3
"""
Gestao deterministica da fila de pedidos de cidades (Fase 2).

A parte aberta (investigar a fonte de dados de cada concelho e gerar o
zonas_<slug>.geojson) e feita a parte (a mao ou por um assistente). ESTE script trata
de tudo o que e mecanico e deve ser fiavel:

  listar            -> JSON dos concelhos a tratar (deduplicado, ordenado por
                       procura, excluindo ja-cobertos e falhados nao-expirados,
                       limitado a MAX_POR_RUN)
  marcar-coberto  <slug>
  marcar-falhado  <slug> "<motivo>" [dias_retry]
  consumir          -> esvazia a fila (pedidos.jsonl) preservando contagens/estado

Estado em estado/estado.json. So biblioteca-padrao.
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
API = RAIZ / "api"
ESTADO_DIR = RAIZ / "estado"
PEDIDOS = ESTADO_DIR / "pedidos.jsonl"
ESTADO = ESTADO_DIR / "estado.json"

MAX_POR_RUN = 3          # cap de cidades novas por execucao
RETRY_DIAS = 180         # nao repetir um concelho sem dados durante 6 meses

sys.path.insert(0, str(API))
import localizar          # noqa: E402  (para cidades() / slugs cobertos atuais)
import pedidos            # noqa: E402  (para slugify)


def _hoje():
    return datetime.now(timezone.utc).date()


def _ler_estado():
    if ESTADO.exists():
        try:
            return json.loads(ESTADO.read_text(encoding="utf-8"))
        except ValueError:
            pass
    return {"cobertos": [], "falhados": [], "contagens": {}, "ultima_execucao": None}


def _gravar_estado(e):
    ESTADO_DIR.mkdir(parents=True, exist_ok=True)
    ESTADO.write_text(json.dumps(e, ensure_ascii=False, indent=2), encoding="utf-8")


def _ler_pedidos():
    """Linhas da fila -> dict slug -> {concelho, count, lat, lon}."""
    agg = {}
    if not PEDIDOS.exists():
        return agg
    for linha in PEDIDOS.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha:
            continue
        try:
            p = json.loads(linha)
            slug = p["slug"]
        except (ValueError, KeyError):
            continue
        r = agg.setdefault(slug, {"concelho": p.get("concelho", slug), "count": 0,
                                  "lat": p.get("lat"), "lon": p.get("lon")})
        r["count"] += 1
    return agg


def _cobertos(estado):
    """Slugs ja cobertos: ficheiros zonas_*.geojson atuais + marcados no estado."""
    vivos = {pedidos.slugify(c) for c in localizar.cidades()}
    return vivos | set(estado.get("cobertos", []))


def _falhados_ativos(estado):
    hoje = _hoje()
    ativos = set()
    for f in estado.get("falhados", []):
        ra = f.get("retry_after")
        try:
            if ra and datetime.fromisoformat(ra).date() > hoje:
                ativos.add(f["slug"])
        except ValueError:
            ativos.add(f["slug"])
    return ativos


def cmd_listar():
    estado = _ler_estado()
    agg = _ler_pedidos()
    excluir = {s.replace("-", "_") for s in (_cobertos(estado) | _falhados_ativos(estado))}
    pend = [{"slug": s, **v} for s, v in agg.items() if s.replace("-", "_") not in excluir]
    pend.sort(key=lambda x: x["count"], reverse=True)
    print(json.dumps(pend[:MAX_POR_RUN], ensure_ascii=False, indent=2))


def cmd_marcar_coberto(slug):
    e = _ler_estado()
    if slug not in e["cobertos"]:
        e["cobertos"].append(slug)
    e["falhados"] = [f for f in e["falhados"] if f.get("slug") != slug]
    _gravar_estado(e)
    print(f"coberto: {slug}")


def cmd_marcar_falhado(slug, motivo, dias=RETRY_DIAS):
    e = _ler_estado()
    e["falhados"] = [f for f in e["falhados"] if f.get("slug") != slug]
    ra = (_hoje() + timedelta(days=int(dias))).isoformat()
    e["falhados"].append({"slug": slug, "motivo": motivo, "retry_after": ra})
    _gravar_estado(e)
    print(f"falhado: {slug} (retry apos {ra})")


def cmd_consumir():
    """Acumula contagens no estado e esvazia a fila."""
    e = _ler_estado()
    agg = _ler_pedidos()
    for slug, v in agg.items():
        e["contagens"][slug] = e["contagens"].get(slug, 0) + v["count"]
    e["ultima_execucao"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _gravar_estado(e)
    if PEDIDOS.exists():
        PEDIDOS.write_text("", encoding="utf-8")
    print("fila esvaziada; contagens atualizadas")


def main(argv):
    if not argv:
        print(__doc__); return 1
    cmd, *args = argv
    if cmd == "listar":
        cmd_listar()
    elif cmd == "marcar-coberto" and args:
        cmd_marcar_coberto(args[0])
    elif cmd == "marcar-falhado" and len(args) >= 2:
        cmd_marcar_falhado(args[0], args[1], args[2] if len(args) > 2 else RETRY_DIAS)
    elif cmd == "consumir":
        cmd_consumir()
    else:
        print(__doc__); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
