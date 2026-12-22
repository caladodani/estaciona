#!/usr/bin/env python3
"""
Download com tentativas/backoff — partilhado pelos scripts de recolha (stdlib).

Os portais (CKAN, Overpass, EMEL, opendatasoft) falham de vez em quando com erros
transitorios (timeout, 5xx). Em vez de cada script ter o seu `urlopen` numa unica
tentativa, usam todos este `pedir()` com retry e espera crescente.
"""
import time
import urllib.error
import urllib.request


def pedir(url, tentativas=3, timeout=60, espera=2.0, user_agent="estaciona-pt/0.1"):
    """GET ao `url` com ate `tentativas`, backoff linear (espera, 2*espera, ...).

    Devolve os bytes da resposta. Se todas as tentativas falharem, levanta a
    ultima excecao.
    """
    req = urllib.request.Request(url, headers={"User-Agent": user_agent})
    ultima = None
    for n in range(1, tentativas + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            ultima = e
            if n < tentativas:
                print(f"  tentativa {n} falhou ({e}); a repetir...")
                time.sleep(espera * n)
    raise ultima
