// Textos da app em português e inglês, e escolha da língua.
// Ordem: ?lang=en|pt no link > escolha guardada no aparelho > língua do browser
// (pt* = português; qualquer outra = inglês).
const TEXTOS = {
  pt: {
    titulo_pagina: 'Estaciona-PT — é pago aqui?',
    descricao: 'Descobre se podes estacionar à borda em Lisboa e arredores: zonas azuis, parques gratuitos vs pagos, num mapa simples.',
    sub: 'Carrega no botão para saber se a tua rua é de estacionamento pago.',
    ver_rua: '📍 Ver a minha rua',
    procurar_placeholder: 'Procurar morada ou rua…',
    procurar_morada: 'Procurar morada',
    procurar: 'Procurar',
    dica_mapa: '…ou carrega num ponto do mapa para o verificar.',
    exemplo: 'Não tens GPS agora? Ver exemplo (Baixa)',
    a_carregar_pedidos: 'A carregar cidades pedidas…',
    a_carregar_cidades: 'A carregar cidades cobertas…',
    mapa_falhou: '⚠️ O mapa não carregou. Verifica a ligação e recarrega a página.',
    legenda_pago: 'Pago',
    legenda_residentes: 'Residentes',
    legenda_outro: 'Outro',
    cat_pago: 'pago',
    cat_residentes: 'residentes',
    cat_outro: 'outro',
    tarifa: (t) => 'Tarifa ' + t,
    pago: '🔴 PAGO',
    sem_tarifa: 'Sem tarifa/horário conhecidos',
    residentes: '🟠 Só residentes',
    nao_mapeado: '🔵 Ainda não mapeado',
    nao_mapeado_detalhe: (c) => (c ? c + ' — ' : '') + 'vamos buscar os dados em breve.',
    reservado: '⚪ Reservado/privado',
    reservado_detalhe: 'Estacionamento reservado/privado (não é livre nem regulado publicamente)',
    gratis: '🟢 Grátis',
    sem_zona: (c) => (c ? `Sem zona paga aqui (${c})` : 'Sem zona paga aqui'),
    a_verificar: 'A verificar a zona…',
    erro_servidor: '⚠️ Erro no servidor.',
    erro_ligacao: '⚠️ Não consegui falar com o servidor.',
    sem_gps: '⚠️ Este dispositivo não suporta localização.',
    a_localizar: 'A obter a tua localização…',
    gps_negado: '⚠️ Precisas de autorizar a localização (e usar HTTPS).',
    gps_falhou: '⚠️ Não consegui obter a localização.',
    morada_curta: 'Escreve pelo menos 3 letras da morada.',
    a_procurar: 'A procurar a morada…',
    sem_resultados: 'Sem resultados para essa morada.',
    sem_nome: '(sem nome)',
    erro_morada: '⚠️ Não consegui procurar a morada.',
    cidades_cobertas: 'Cidades cobertas: ',
    cidades_pedidas: 'Cidades pedidas: ',
    sem_pedidos: 'Ainda ninguém pediu cidades novas.',
  },
  en: {
    titulo_pagina: 'Estaciona-PT — is parking paid here?',
    descricao: 'Find out whether street parking is paid, residents only or free in Lisbon and other Portuguese cities, on a simple map.',
    sub: 'Tap the button to find out whether parking is paid on your street.',
    ver_rua: '📍 Check my street',
    procurar_placeholder: 'Search an address or street…',
    procurar_morada: 'Search address',
    procurar: 'Search',
    dica_mapa: '…or tap a point on the map to check it.',
    exemplo: 'No GPS right now? See an example (Baixa, Lisbon)',
    a_carregar_pedidos: 'Loading requested cities…',
    a_carregar_cidades: 'Loading covered cities…',
    mapa_falhou: '⚠️ The map did not load. Check your connection and reload the page.',
    legenda_pago: 'Paid',
    legenda_residentes: 'Residents',
    legenda_outro: 'Other',
    cat_pago: 'paid',
    cat_residentes: 'residents',
    cat_outro: 'other',
    tarifa: (t) => 'Rate: ' + t,
    pago: '🔴 PAID',
    sem_tarifa: 'Rate and hours unknown',
    residentes: '🟠 Residents only',
    nao_mapeado: '🔵 Not mapped yet',
    nao_mapeado_detalhe: (c) => (c ? c + ' — ' : '') + 'we will add the data soon.',
    reservado: '⚪ Reserved/private',
    reservado_detalhe: 'Reserved or private parking (neither free nor publicly regulated)',
    gratis: '🟢 Free',
    sem_zona: (c) => (c ? `No paid zone here (${c})` : 'No paid zone here'),
    a_verificar: 'Checking the zone…',
    erro_servidor: '⚠️ Server error.',
    erro_ligacao: '⚠️ Could not reach the server.',
    sem_gps: '⚠️ This device does not support location.',
    a_localizar: 'Getting your location…',
    gps_negado: '⚠️ Location access is needed (over HTTPS).',
    gps_falhou: '⚠️ Could not get your location.',
    morada_curta: 'Type at least 3 characters of the address.',
    a_procurar: 'Searching for the address…',
    sem_resultados: 'No results for that address.',
    sem_nome: '(no name)',
    erro_morada: '⚠️ Could not search for the address.',
    cidades_cobertas: 'Covered cities: ',
    cidades_pedidas: 'Requested cities: ',
    sem_pedidos: 'Nobody has requested new cities yet.',
    // só em inglês: ajuda a quem abre a app fora de Portugal
    tentar_cidade: 'Not in Portugal? Try a city:',
    placas: 'Always check the street signs.',
    fora_area: '🔵 Outside the covered area',
    fora_area_detalhe: 'This app covers cities in Portugal. Try one of the cities above.',
    em_portugues: ' (in Portuguese)',
  },
};

const LINGUA = (() => {
  const valida = (l) => (l === 'pt' || l === 'en' ? l : null);
  const doLink = valida((new URLSearchParams(location.search).get('lang') || '').toLowerCase());
  let guardada = null;
  try {
    if (doLink) localStorage.setItem('lingua', doLink);
    guardada = valida(localStorage.getItem('lingua'));
  } catch (e) { /* armazenamento bloqueado: segue sem memória */ }
  return doLink || guardada || (/^pt/i.test(navigator.language || '') ? 'pt' : 'en');
})();

const T = TEXTOS[LINGUA];

// Texto vindo dos dados (tarifa/horário) fica em português; em inglês leva uma
// marca, exceto quando é só números e notação internacional ("24/7", "Mo-Fr").
function marcaDados(valores) {
  const neutro = /^(?:[\d\s.,;:\/€+()-]|EUR|hour|h|day|month|max|Mo|Tu|We|Th|Fr|Sa|Su|PH|off)*$/i;
  return LINGUA === 'en' && valores.some((v) => v && !neutro.test(v)) ? T.em_portugues : '';
}

// Aplica os textos à página (o HTML traz o português por omissão).
(() => {
  document.documentElement.lang = LINGUA;
  document.title = T.titulo_pagina;
  document.querySelector('meta[name="description"]').content = T.descricao;
  if (LINGUA === 'en') document.querySelector('link[rel="manifest"]').href = 'manifest.en.webmanifest';
  document.querySelectorAll('[data-t]').forEach((el) => { el.textContent = T[el.dataset.t]; });
  document.querySelectorAll('[data-t-placeholder]').forEach((el) => { el.placeholder = T[el.dataset.tPlaceholder]; });
  document.querySelectorAll('[data-t-aria]').forEach((el) => { el.setAttribute('aria-label', T[el.dataset.tAria]); });

  // Seletor PT | EN: põe ?lang= no link e recarrega (o link ganha a tudo).
  document.querySelectorAll('[data-lingua]').forEach((b) => {
    b.setAttribute('aria-pressed', String(b.dataset.lingua === LINGUA));
    b.onclick = () => {
      const url = new URL(location.href);
      url.searchParams.set('lang', b.dataset.lingua);
      location.replace(url);
    };
  });
})();
