// Service worker: guarda a "casca" da app para abrir offline.
// Estrategia:
//   - API (/zona, /cidades) -> sempre rede (nunca cache).
//   - navegacao (a pagina) -> rede primeiro, cai na cache se offline (assim um
//     deploy aparece logo, sem ficar preso a uma versao velha).
//   - restantes ficheiros   -> cache primeiro (rapido), rede em fallback.
// Mudar VERSAO invalida a cache antiga (limpa no 'activate').
const VERSAO = 'v8';
const CACHE = `estaciona-${VERSAO}`;
const FICHEIROS = [
  '.', 'index.html', 'manifest.webmanifest', 'manifest.en.webmanifest', 'icon.svg',
  'textos.js', 'app.js', 'estilos.css',
  // Leaflet servido por nos (sem CDN) — cacheado, o mapa abre offline
  'vendor/leaflet/leaflet.js', 'vendor/leaflet/leaflet.css',
  'vendor/leaflet/images/marker-icon.png', 'vendor/leaflet/images/marker-icon-2x.png',
  'vendor/leaflet/images/marker-shadow.png',
  'vendor/leaflet/images/layers.png', 'vendor/leaflet/images/layers-2x.png',
];

self.addEventListener('install', (e) => {
  self.skipWaiting();   // ativa a versao nova mal acabe de instalar
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FICHEIROS.map((f) => new Request(f, { cache: 'reload' })))));
});

self.addEventListener('activate', (e) => {
  // apaga caches de versoes anteriores e assume o controlo das paginas abertas
  e.waitUntil(
    caches.keys()
      .then((nomes) => Promise.all(
        nomes.filter((n) => n.startsWith('estaciona-') && n !== CACHE)
             .map((n) => caches.delete(n))))
      .then(() => self.clients.claim())
  );
});

function ehAPI(pathname) {
  return pathname.endsWith('/zona')
      || pathname.endsWith('/cidades')
      || pathname.endsWith('/pedidos')
      || pathname.endsWith('/zonas')
      || pathname.endsWith('/morada')
      || pathname.includes('/tiles/');   // tiles do mapa: muitos e grandes, nunca na cache do SW
}

self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url);
  if (ehAPI(url.pathname)) return;   // API: deixa ir a rede, nunca cacheia

  // Navegacao (abrir/recarregar a pagina): rede primeiro, cache em fallback.
  if (e.request.mode === 'navigate') {
    e.respondWith(fetch(e.request).catch(() => caches.match('index.html')));
    return;
  }

  // Restantes recursos: cache primeiro, rede em fallback.
  e.respondWith(caches.match(e.request).then((r) => r || fetch(e.request)));
});
