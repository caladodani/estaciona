#!/usr/bin/env python3
"""
Geocodificacao de moradas (texto -> coordenadas) para a pesquisa da app.

So biblioteca-padrao. Usa o Nominatim do OpenStreetMap (o mesmo ecossistema dos
tiles e do Overpass que a app ja usa), do lado do SERVIDOR — assim podemos pôr
o User-Agent que a politica do Nominatim exige e centralizar cache/throttle,
em vez de cada browser bater diretamente no servico.

Politica de uso do Nominatim: maximo ~1 pedido/segundo e User-Agent valido.
Por isso aplicamos um throttle simples e guardamos em cache os termos ja
pesquisados (em memoria, por processo).

  procurar("Praca Guilherme Stephens, Marinha Grande")
    -> [{"nome": "...", "lat": 39.75.., "lon": -8.93..}, ...]
"""
import json
import os
import time
import threading
import urllib.parse
import urllib.request
from collections import OrderedDict

NOMINATIM = "https://nominatim.openstreetmap.org/search"
# User-Agent identificavel, como pede a politica de uso do Nominatim.
UA = "estaciona-pt/0.1 (+{}; {})".format(
    os.environ.get("PUBLIC_URL", "https://example.com/estaciona/"),
    os.environ.get("CONTACT_EMAIL", "contact@example.com"),
)

_LOCK = threading.Lock()      # serializa a reserva do throttle (nao a chamada de rede)
_ULTIMO = [0.0]               # timestamp reservado para o proximo pedido a montante
_CACHE_MAX = 2000              # tamanho maximo da cache (evicao LRU acima disto)
_CACHE = OrderedDict()         # termo normalizado -> lista de resultados (LRU)
_CACHE_LOCK = threading.Lock()  # protege TODO o acesso (leitura+escrita) a _CACHE


def _normalizar(q):
    return " ".join((q or "").split()).lower()


def _cache_guardar(chave, res):
    with _CACHE_LOCK:
        _CACHE[chave] = res
        _CACHE.move_to_end(chave)
        while len(_CACHE) > _CACHE_MAX:
            _CACHE.popitem(last=False)   # descarta a entrada mais antiga (LRU)


def procurar(q, limite=5):
    """Devolve ate `limite` candidatos para a morada `q` (lista, possivelmente
    vazia). Nunca levanta excecao: em erro/timeout devolve []."""
    termo = (q or "").strip()
    if len(termo) < 3:
        return []
    chave = _normalizar(termo)

    # leitura da cache sob _CACHE_LOCK (critica curta, so' em memoria): tem de
    # ser o MESMO lock que protege a escrita/evicao em _cache_guardar, senao
    # um popitem() concorrente pode apanhar um move_to_end() a meio (KeyError).
    with _CACHE_LOCK:
        if chave in _CACHE:
            _CACHE.move_to_end(chave)
            return _CACHE[chave]

    params = urllib.parse.urlencode({
        "q": termo,
        "format": "jsonv2",
        "countrycodes": "pt",   # bias para Portugal
        "limit": limite,
        "addressdetails": 0,
    })
    req = urllib.request.Request(
        NOMINATIM + "?" + params, headers={"User-Agent": UA},
    )
    # So a reserva do proximo slot de throttle e' feita sob lock (critica curta);
    # a espera e a chamada de rede ficam fora do lock para nao serializar pedidos
    # concorrentes por termos diferentes (cada um so espera o SEU proprio slot).
    with _LOCK:
        agora = time.time()
        espera = max(0.0, _ULTIMO[0] + 1.0 - agora)
        _ULTIMO[0] = agora + espera
    if espera > 0:
        time.sleep(espera)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            dados = json.loads(r.read())
    except Exception:       # noqa: BLE001 - rede/timeout/json -> degrada
        return []
    res = []
    for d in dados:
        try:
            res.append({
                "nome": d.get("display_name"),
                "lat": float(d["lat"]),
                "lon": float(d["lon"]),
            })
        except (KeyError, TypeError, ValueError):
            continue
    _cache_guardar(chave, res)
    return res
