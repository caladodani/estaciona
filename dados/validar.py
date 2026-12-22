#!/usr/bin/env python3
"""
Valida um ficheiro de cidade novo antes de o aprovar/ativar.

Carrega TODAS as zonas (como a app faz) e, se for dado um ponto, confirma que
esse ponto resolve a uma zona paga/residentes. Util antes de ativar
uma cidade nova.

Uso:
    python3 dados/validar.py <slug> [lat lon]
"""
import json
import sys
from pathlib import Path

API = Path(__file__).resolve().parent.parent / "api"
sys.path.insert(0, str(API))


def main(argv):
    if not argv:
        print("uso: python3 dados/validar.py <slug> [lat lon]")
        return 1
    slug = argv[0]
    f = Path(__file__).resolve().parent / f"zonas_{slug}.geojson"
    if not f.exists():
        print(f"FALHA: {f} nao existe")
        return 1
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except ValueError as e:
        print(f"FALHA: JSON invalido: {e}")
        return 1
    n = len(d.get("features", []))
    if n == 0:
        print("FALHA: 0 features")
        return 1

    import localizar
    localizar._ZONAS = None                 # forcar recarregar com o ficheiro novo
    total = len(localizar.carregar())
    print(f"OK: {slug} tem {n} zonas; total carregado {total}")

    if len(argv) >= 3:
        lat, lon = float(argv[1]), float(argv[2])
        r = localizar.resposta(lat, lon)
        print(f"ponto ({lat},{lon}) -> {r.get('categoria')}: {r.get('mensagem')}")
        if r.get("categoria") not in ("pago", "residentes"):
            print("AVISO: o ponto de teste nao caiu numa zona paga")
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
