#!/usr/bin/env python3
"""
Servidor da app estaciona-pt (so com o Python base, sem instalar nada).

  - GET /zona?lat=..&lon=..  -> responde em JSON se e pago
  - GET /cidades             -> lista das cidades cobertas
  - qualquer outro caminho   -> serve os ficheiros da pasta app/ (a web app)

Correr:   python3 api/servidor.py
Depois:   abrir http://localhost:8000 no browser
"""
import json
import os
import re
import threading
import time
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from pathlib import Path

import localizar     # mesmo diretorio (api/)
import pedidos        # fila de cidades pedidas (mesmo diretorio)
import geocodificar   # pesquisa de morada (texto -> coordenadas)

APP_DIR = Path(__file__).resolve().parent.parent / "app"
PORTA = int(os.environ.get("PORT", 8000))   # o Dockerfile declara ENV PORT=8000


def _tol_zoom(z):
    """Tolerancia de simplificacao (graus) por nivel de zoom: mais zoom, mais detalhe."""
    if z >= 17:
        return 0.0          # detalhe total
    if z == 16:
        return 0.00002      # ~2 m
    if z == 15:
        return 0.00004      # ~4 m
    return 0.00008          # z<=14: ~9 m


# CSP: bloqueia origens inesperadas (scripts/estilos so' de 'self' — o Leaflet
# e' servido por nos em app/vendor/, sem CDN; ligacoes de rede so' para 'self').
# app/index.html carrega o seu JS/CSS de ficheiros externos (app.js/estilos.css),
# por isso nao precisa de 'unsafe-inline': isto mantem o CSP como defesa real
# contra uma futura injecao via innerHTML (nao so' contra origens nao autorizadas).
CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "frame-ancestors 'none'"
)

# /morada faz uma chamada de rede bloqueante ao Nominatim (throttle + timeout
# podem levar 11s+). O ThreadingHTTPServer abre uma thread por ligacao sem
# limite: uma rafada de pedidos /morada com termos unicos (nao cobertos pela
# cache do geocodificar) esgotaria threads/memoria do host. Este semaforo
# limita quantos desses pedidos ficam em curso ao mesmo tempo; acima disso,
# espera um pouco e depois devolve 503 em vez de empilhar threads sem limite.
_MORADA_MAX_CONCORRENTES = 4
_MORADA_ESPERA_FILA = 5.0   # segundos a esperar por uma vaga antes de desistir
_MORADA_SEM = threading.Semaphore(_MORADA_MAX_CONCORRENTES)

# /zona e /zonas fazem trabalho de CPU (ray-casting / simplificacao de
# geometria sobre ate' ~3000 features). Sem limite, uma rajada de pedidos abre
# uma thread por ligacao (ThreadingHTTPServer) sem limite e satura a CPU/
# memoria do host. Semaforo separado do de /morada (aquele e' de rede, este e'
# de CPU): mesma logica, mas com espera mais curta, ja' que o trabalho em si e'
# tipicamente rapido.
_ZONA_MAX_CONCORRENTES = 6
_ZONA_ESPERA_FILA = 3.0
_ZONA_SEM = threading.Semaphore(_ZONA_MAX_CONCORRENTES)

# Proxy de tiles do mapa (/tiles/z/x/y.png -> tile.openstreetmap.org).
# Porque: ha' redes/operadoras que bloqueiam o dominio do OSM no cliente e o
# mapa fica preto; passando por nos, o browser so' fala com o nosso dominio.
# Cache em disco (volume /estado) para respeitar a tile usage policy do OSM:
# cada tile e' pedida ao OSM no maximo uma vez por _TILE_TTL, com User-Agent
# proprio identificando a app (obrigatorio na policy).
_TILE_DIR = Path(os.environ.get("TILES_DIR", "/estado/tiles"))
_TILE_TTL = 7 * 86400          # 7 dias: mapa base muda devagar
# Definir no ambiente: a tile usage policy do OSM exige um contacto real.
_TILE_UA = "Estaciona-PT/1.0 (+{}; {})".format(
    os.environ.get("PUBLIC_URL", "https://example.com/estaciona/"),
    os.environ.get("CONTACT_EMAIL", "contact@example.com"),
)
_TILE_RE = re.compile(r"^/tiles/(\d{1,2})/(\d{1,7})/(\d{1,7})\.png$")
_TILE_MAX_CONCORRENTES = 8     # pedidos ao OSM em simultaneo (rede, como /morada)
_TILE_ESPERA_FILA = 5.0
_TILE_SEM = threading.Semaphore(_TILE_MAX_CONCORRENTES)
# Poda da cache: de N em N gravacoes apaga as tiles mais antigas se passar do
# limite (evita crescer sem fim; contar ficheiros a cada gravacao seria caro).
_TILE_MAX_FICHEIROS = 20000    # ~600 MB no pior caso (tile media ~30 KB)
_TILE_PODA_CADA = 500
_tile_gravacoes = 0
_tile_poda_lock = threading.Lock()


def _tile_podar_se_preciso():
    """Chamado apos cada gravacao; poda a cache quando o contador dispara."""
    global _tile_gravacoes
    with _tile_poda_lock:
        _tile_gravacoes += 1
        if _tile_gravacoes % _TILE_PODA_CADA:
            return
    ficheiros = sorted(_TILE_DIR.rglob("*.png"), key=lambda p: p.stat().st_mtime)
    for p in ficheiros[: max(0, len(ficheiros) - _TILE_MAX_FICHEIROS)]:
        try:
            p.unlink()
        except OSError:
            pass


class Handler(SimpleHTTPRequestHandler):
    # Corta ligacoes lentas/paradas (slowloris): sem isto uma ligacao que abre
    # e nunca envia/le dados prende a thread do worker indefinidamente.
    timeout = 10

    def __init__(self, *args, **kwargs):
        # serve ficheiros estaticos a partir da pasta app/
        super().__init__(*args, directory=str(APP_DIR), **kwargs)

    def end_headers(self):
        self.send_header("Content-Security-Policy", CSP)
        # Cobertura para browsers antigos que nao respeitam frame-ancestors
        # (que ja' esta' no CSP acima): impede iframing/clickjacking.
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        super().end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/zona":
            return self._responder_zona(parse_qs(parsed.query))
        if parsed.path == "/cidades":
            return self._json(200, {"cidades": localizar.cidades()})
        if parsed.path == "/pedidos":
            return self._json(200, {"pedidos": pedidos.pedidos_pendentes(localizar.cidades())})
        if parsed.path == "/zonas":
            return self._responder_zonas(parse_qs(parsed.query))
        if parsed.path == "/morada":
            return self._responder_morada(parse_qs(parsed.query))
        m = _TILE_RE.match(parsed.path)
        if m:
            return self._responder_tile(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        return super().do_GET()

    def _responder_tile(self, z, x, y):
        # Valida coordenadas de tile: z 0..19, x/y dentro da grelha 2^z
        if not (0 <= z <= 19 and 0 <= x < (1 << z) and 0 <= y < (1 << z)):
            return self._json(400, {"erro": "tile fora do intervalo valido."})
        caminho = _TILE_DIR / str(z) / str(x) / f"{y}.png"
        try:
            idade = time.time() - caminho.stat().st_mtime
        except OSError:
            idade = None    # ainda nao esta' em cache
        corpo = None
        if idade is not None and idade < _TILE_TTL:
            try:
                corpo = caminho.read_bytes()
            except OSError:
                corpo = None    # a poda apagou-a entretanto: vai buscar ao OSM
        if corpo is None:
            if not _TILE_SEM.acquire(timeout=_TILE_ESPERA_FILA):
                return self._json(503, {"erro": "Servidor ocupado, tenta novamente daqui a pouco."})
            try:
                pedido = urllib.request.Request(
                    f"https://tile.openstreetmap.org/{z}/{x}/{y}.png",
                    headers={"User-Agent": _TILE_UA},
                )
                with urllib.request.urlopen(pedido, timeout=10) as resp:
                    corpo = resp.read()
                caminho.parent.mkdir(parents=True, exist_ok=True)
                tmp = caminho.with_suffix(".png.tmp")
                tmp.write_bytes(corpo)
                tmp.replace(caminho)    # escrita atomica: nunca fica tile a meio
                _tile_podar_se_preciso()
            except OSError:
                # OSM falhou: serve a versao velha da cache se existir
                try:
                    if idade is None:
                        raise OSError
                    corpo = caminho.read_bytes()
                except OSError:
                    return self._json(502, {"erro": "Nao consegui obter o mapa base."})
            finally:
                _TILE_SEM.release()
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(corpo)))
        # browser guarda 1 dia: alivia o servidor e o OSM
        self.send_header("Cache-Control", "public, max-age=86400")
        self.end_headers()
        self.wfile.write(corpo)

    def _responder_morada(self, q):
        # q=<texto da morada> -> lista de candidatos {nome, lat, lon}
        termo = (q.get("q", [""])[0]).strip()
        if not termo:
            return self._json(400, {"erro": "Falta q. Ex: /morada?q=Rua Augusta, Lisboa"})
        if len(termo) > 120:
            return self._json(400, {"erro": "q demasiado longo (max 120 caracteres)."})
        if not _MORADA_SEM.acquire(timeout=_MORADA_ESPERA_FILA):
            return self._json(503, {"erro": "Servidor ocupado, tenta novamente daqui a pouco."})
        try:
            return self._json(200, {"resultados": geocodificar.procurar(termo)})
        finally:
            _MORADA_SEM.release()

    def _responder_zonas(self, q):
        # bbox=minlon,minlat,maxlon,maxlat (+ z=<zoom> opcional para a tolerancia)
        try:
            minlon, minlat, maxlon, maxlat = (float(x) for x in q["bbox"][0].split(","))
        except (KeyError, ValueError, IndexError):
            return self._json(400, {"erro": "bbox invalido. Ex: bbox=minlon,minlat,maxlon,maxlat"})
        if not (-180 <= minlon <= maxlon <= 180 and -90 <= minlat <= maxlat <= 90):
            return self._json(400, {"erro": "bbox fora do intervalo valido."})
        if (maxlon - minlon) > 1.0 or (maxlat - minlat) > 1.0:
            return self._json(400, {"erro": "bbox demasiado grande."})
        try:
            z = int(float(q.get("z", ["18"])[0]))
        except (ValueError, IndexError, OverflowError):
            z = 18  # OverflowError: z=inf/1e400 -> int(inf) rebenta
        if not _ZONA_SEM.acquire(timeout=_ZONA_ESPERA_FILA):
            return self._json(503, {"erro": "Servidor ocupado, tenta novamente daqui a pouco."})
        try:
            fc = localizar.zonas_em_bbox(minlon, minlat, maxlon, maxlat, _tol_zoom(z))
            return self._json(200, fc)
        finally:
            _ZONA_SEM.release()

    def _responder_zona(self, q):
        try:
            lat = float(q["lat"][0])
            lon = float(q["lon"][0])
        except (KeyError, ValueError, IndexError):
            return self._json(400, {"erro": "Faltam lat/lon. Ex: /zona?lat=38.71&lon=-9.14"})
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            return self._json(400, {"erro": "lat/lon fora do intervalo valido."})
        if not _ZONA_SEM.acquire(timeout=_ZONA_ESPERA_FILA):
            return self._json(503, {"erro": "Servidor ocupado, tenta novamente daqui a pouco."})
        try:
            return self._json(200, localizar.resposta(lat, lon))
        finally:
            _ZONA_SEM.release()

    def _json(self, codigo, obj):
        corpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")   # respostas dinamicas: nunca cachear
        self.end_headers()
        self.wfile.write(corpo)


if __name__ == "__main__":
    print(f"estaciona-pt a correr em http://localhost:{PORTA}")
    print(f"  exemplo de API: http://localhost:{PORTA}/zona?lat=38.7139&lon=-9.1394")
    ThreadingHTTPServer(("0.0.0.0", PORTA), Handler).serve_forever()
