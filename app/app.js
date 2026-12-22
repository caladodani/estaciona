const btn = document.getElementById('btn');
const estado = document.getElementById('estado');
const cartao = document.getElementById('cartao');
const titulo = document.getElementById('titulo');
const detalhe = document.getElementById('detalhe');

function dizer(msg) { estado.textContent = msg; }

// --- Mapa (Leaflet) — carregar num ponto verifica esse ponto ---
let mapa, marcador, camadaZonas;
const CORES_ZONA = { pago: '#ef4444', residentes: '#f59e0b', outro: '#9aa0a6' };

function iniciarMapa() {
  if (typeof L === 'undefined') {
    // Leaflet nao carregou — avisa em vez de deixar um buraco silencioso
    const div = document.getElementById('mapa');
    div.style.display = 'flex'; div.style.alignItems = 'center'; div.style.justifyContent = 'center';
    div.textContent = '⚠️ O mapa não carregou. Verifica a ligação e recarrega a página.';
    return;
  }
  mapa = L.map('mapa', { zoomControl: true }).setView([38.7223, -9.1393], 13); // Lisboa
  // Tiles via proxy nosso (/tiles): ha' redes que bloqueiam o OSM no cliente
  // e o mapa ficava preto; assim o browser so' fala com o nosso dominio.
  L.tileLayer('tiles/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; OpenStreetMap'
  }).addTo(mapa);
  mapa.on('click', (e) => escolherPonto(e.latlng.lat, e.latlng.lng));

  // Camada das zonas desenhadas (poligonos coloridos por categoria)
  camadaZonas = L.geoJSON(null, {
    style: (f) => {
      const c = CORES_ZONA[f.properties && f.properties.categoria] || CORES_ZONA.outro;
      return { color: c, weight: 1, fillColor: c, fillOpacity: 0.25 };
    },
    onEachFeature: (f, layer) => {
      const p = f.properties || {};
      const partes = [];
      if (p.tarifa) partes.push('Tarifa ' + p.tarifa);
      if (p.horario) partes.push(p.horario);
      layer.bindTooltip(partes.length ? esc(partes.join(' · ')) : esc(p.categoria || ''), { sticky: true });
    }
  }).addTo(mapa);

  // Legenda
  const legenda = L.control({ position: 'bottomright' });
  legenda.onAdd = () => {
    const d = L.DomUtil.create('div', 'legenda-zonas');
    d.innerHTML = '<i class="cor-pago"></i>Pago<br>'
                + '<i class="cor-residentes"></i>Residentes<br>'
                + '<i class="cor-outro"></i>Outro';
    return d;
  };
  legenda.addTo(mapa);

  // Atualizar as zonas quando o mapa para de se mexer (com debounce)
  let tZonas;
  mapa.on('moveend', () => { clearTimeout(tZonas); tZonas = setTimeout(carregarZonas, 300); });
  carregarZonas();
}

async function carregarZonas() {
  if (!mapa || !camadaZonas) return;
  if (mapa.getZoom() < 14) { camadaZonas.clearLayers(); return; } // longe demais: nao desenha
  const b = mapa.getBounds();
  const bbox = [b.getWest(), b.getSouth(), b.getEast(), b.getNorth()].join(',');
  try {
    const r = await fetch('zonas?bbox=' + bbox + '&z=' + mapa.getZoom());
    if (!r.ok) return;   // erro no servidor: deixa o que estiver desenhado
    const fc = await r.json();
    camadaZonas.clearLayers();
    camadaZonas.addData(fc);
  } catch (e) { /* sem rede / erro: deixa o que estiver */ }
}

function escolherPonto(lat, lon, centrar) {
  if (mapa) {
    if (marcador) marcador.setLatLng([lat, lon]);
    else marcador = L.marker([lat, lon]).addTo(mapa);
    if (centrar) mapa.setView([lat, lon], Math.max(mapa.getZoom(), 16));
  }
  consultar(lat, lon);
}

function mostrar(d) {
  cartao.style.display = 'block';
  cartao.className = d.categoria || 'livre';
  if (d.categoria === 'pago') {
    titulo.textContent = '🔴 PAGO';
    const partes = [];
    if (d.tarifa) partes.push(`Tarifa ${d.tarifa}`);
    if (d.horario) partes.push(d.horario);
    detalhe.textContent = partes.length ? partes.join(' · ') : 'Sem tarifa/horário conhecidos';
  } else if (d.categoria === 'residentes') {
    titulo.textContent = '🟠 Só residentes';
    detalhe.textContent = d.horario || '';
  } else if (d.categoria === 'nao_mapeado') {
    titulo.textContent = '🔵 Ainda não mapeado';
    detalhe.textContent = (d.concelho ? d.concelho + ' — ' : '') + 'vamos buscar os dados em breve.';
  } else if (d.categoria === 'outro') {
    titulo.textContent = '⚪ Reservado/privado';
    detalhe.textContent = 'Estacionamento reservado/privado (não é livre nem regulado publicamente)';
  } else {
    titulo.textContent = '🟢 Grátis';
    detalhe.textContent = d.concelho ? `Sem zona paga aqui (${d.concelho})` : 'Sem zona paga aqui';
  }
}

async function consultar(lat, lon) {
  dizer('A verificar a zona…');
  try {
    const r = await fetch(`zona?lat=${lat}&lon=${lon}`);
    if (!r.ok) { dizer('⚠️ Erro no servidor.'); return; }
    const d = await r.json();
    dizer('');
    mostrar(d);
    // Concelho novo entrou na fila -> refresca a lista de pedidos em tempo real
    if (d.categoria === 'nao_mapeado') carregarPedidos();
  } catch (e) {
    dizer('⚠️ Não consegui falar com o servidor.');
  }
}

function verMinhaRua() {
  cartao.style.display = 'none';
  if (!navigator.geolocation) {
    dizer('⚠️ Este dispositivo não suporta localização.');
    return;
  }
  dizer('A obter a tua localização…');
  navigator.geolocation.getCurrentPosition(
    (pos) => escolherPonto(pos.coords.latitude, pos.coords.longitude, true),
    (err) => {
      if (err.code === 1) dizer('⚠️ Precisas de autorizar a localização (e usar HTTPS).');
      else dizer('⚠️ Não consegui obter a localização.');
    },
    { enableHighAccuracy: true, timeout: 10000 }
  );
}
btn.onclick = verMinhaRua;

document.getElementById('exemplo').onclick = (e) => {
  e.preventDefault();
  escolherPonto(38.7139, -9.1394, true); // Baixa / Rossio
};

// --- Pesquisa de morada: texto -> coordenadas (Nominatim, via /morada) ---
const formMorada = document.getElementById('form-morada');
const inputMorada = document.getElementById('morada');
const listaResultados = document.getElementById('resultados-morada');

function irParaMorada(m) {
  listaResultados.innerHTML = '';
  escolherPonto(m.lat, m.lon, true); // reutiliza: centra o mapa + consulta a zona
}

formMorada.onsubmit = async (e) => {
  e.preventDefault();
  const q = inputMorada.value.trim();
  listaResultados.innerHTML = '';
  cartao.style.display = 'none';
  if (q.length < 3) { dizer('Escreve pelo menos 3 letras da morada.'); return; }
  dizer('A procurar a morada…');
  try {
    const r = await fetch('morada?q=' + encodeURIComponent(q));
    const { resultados } = await r.json();
    if (!resultados || !resultados.length) { dizer('Sem resultados para essa morada.'); return; }
    dizer('');
    if (resultados.length === 1) { irParaMorada(resultados[0]); return; }
    // varios candidatos: lista clicavel (texto escapado — defesa XSS)
    listaResultados.innerHTML = resultados
      .map((m, i) => '<li data-i="' + i + '">' + esc(m.nome || '(sem nome)') + '</li>')
      .join('');
    listaResultados.querySelectorAll('li').forEach((li) => {
      li.onclick = () => irParaMorada(resultados[+li.dataset.i]);
    });
  } catch (err) {
    dizer('⚠️ Não consegui procurar a morada.');
  }
};

iniciarMapa();
verMinhaRua();   // ao entrar, verifica logo a minha rua (= carregar no botao)

// Escapa texto antes de o meter em innerHTML (defesa, mesmo vindo da nossa API)
function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
  ));
}

// Lista de cidades cobertas (vem da API /cidades — atualiza-se sozinha)
(async () => {
  const el = document.getElementById('cidades');
  try {
    const r = await fetch('cidades');
    const { cidades } = await r.json();
    el.innerHTML = cidades && cidades.length
      ? 'Cidades cobertas: ' + cidades.map((c) => '<b>' + esc(c) + '</b>').join(' · ')
      : '';
  } catch (e) { el.textContent = ''; }
})();

// Lista de cidades pedidas mas ainda nao cobertas (vem da API /pedidos).
// Funcao nomeada para podermos refrescar em tempo real apos um 'nao_mapeado'.
async function carregarPedidos() {
  const el = document.getElementById('pedidos');
  try {
    const r = await fetch('pedidos');
    const { pedidos } = await r.json();
    el.innerHTML = pedidos && pedidos.length
      ? 'Cidades pedidas: '
        + pedidos.map((p) => '<b>' + esc(p.concelho) + '</b> (' + esc(p.count) + ')').join(' · ')
      : 'Ainda ninguém pediu cidades novas.';
  } catch (e) { el.textContent = ''; }
}
carregarPedidos();

// PWA (so funciona em localhost ou HTTPS)
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('sw.js').catch(() => {});
}
