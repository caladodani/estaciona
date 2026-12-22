# Oeiras — fonte de dados de estacionamento pago

## Fonte
- **Portal**: Dados Abertos de Oeiras ("Oeiras Interativa"), CKAN do Município de
  Oeiras — https://oeirasinterativa.oeiras.pt/dadosabertos/
- **Dataset**: "Mobilidade: Parquímetros"
  https://oeirasinterativa.oeiras.pt/dadosabertos/dataset/mobilidade-parquimetros
- **Descoberta do recurso (em runtime)**, API CKAN:
  `https://oeirasinterativa.oeiras.pt/dadosabertos/api/3/action/package_search?q=parquimetros`
- **Recurso GeoJSON** (o nome muda; o script descobre-o pela API):
  `.../resource/28d5f710-cafa-44c8-a88b-eb04f6c77b7e/download/mobilidade_parquimetros.geojson`
- **Responsável**: Município de Oeiras / Gabinete de Inteligência Territorial.
  O estacionamento tarifado de superfície é gerido pela *Parques Tejo, E.M.*

## Licença
- **Creative Commons Attribution (CC-BY)** (`license_id: cc-by` no CKAN).
  Atribuição ao Município de Oeiras.

## Contagem de zonas
- **974 polígonos** no `zonas_oeiras.geojson` (1 por parquímetro ou ponto sintético).
- Por tarifário: Verde 552, Vermelha 255, Castanha 74, Laranja–Interface 51,
  Azul 21, Sem informação 21.
- Dataset base: 448 parquímetros do levantamento municipal 2021/2022.
  Enriquecido por `descarregar_oeiras_patch.py` — ver secção Patches abaixo.

## Como foi produzido
`descarregar_oeiras.py` (stdlib `urllib` apenas):
1. Descobre o GeoJSON dos parquímetros via API CKAN (`package_search`).
2. Os dados originais são **PONTOS** (localização de cada parquímetro) em
   **EPSG:3763** (ETRS89 / Portugal TM06, metros) — não em WGS84 e não polígonos.
   O script converte cada ponto para **WGS84 lon/lat** com o inverso da projeção
   Transverse Mercator (GRS80, série USGS) em Python puro.
3. Desenha um **quadrado de ~30 m de raio** à volta de cada parquímetro,
   gerando um polígono `categoria: "pago"` no esquema da app, com `tarifa`
   (cor do tarifário), `tipo` (arruamento) e extras (`zona`, `sub_zona`,
   `freguesia`). Coordenadas 2D, sem Z.

Verificação do CRS: os 448 pontos convertidos caem em lat 38.676–38.729,
lon −9.328…−9.223 (área do concelho de Oeiras; centro ≈ 38.69, −9.31). ✔

## Patches (descarregar_oeiras_patch.py)

Aplicado depois do script principal para incorporar alterações não refletidas
no dataset municipal (que data de 2021/2022):

### 1. Taxa Castanha — Regulamento Parques Tejo (04/12/2023, vigor 11/06/2024)
74 parquímetros atualizados de Tarifa Vermelha → Tarifa Castanha (1,50 €/h)
em 26 ruas das ZEDL de Algés, Miraflores, Linda-a-Velha, Carnaxide e Paço de Arcos.
Fonte: https://www.parquestejo.pt/inicio-de-vigencia-de-novas-taxas-em-zedl-2/

### 2. Expansão ZEDL Santo Amaro (junho 2024)
Novas ruas com estacionamento regulado: Rua Gonçalo Mendes da Maia,
Rua Elias Garcia, Rua Doutor José Joaquim de Almeida (todas Tarifa Verde).
Fonte: https://www.parquestejo.pt/alargamento-da-zedl-de-oeiras-a-santo-amaro/

### 3. Oeiras Nascente + alargamentos (16/03/2026)
Novas ruas: Rua Inês de Castro, Rua da Torre (Tarifa Verde),
Rua Piedade Franco Rodrigues (Tarifa Vermelha), Avenida Salvador Allende (Tarifa Verde),
Calçada do Rio — troço norte, Algés (Tarifa Vermelha).
Fonte: https://www.parquestejo.pt/estacionamento-regulado-chega-a-mais-ruas-do-concelho-de-oeiras/

### 4. Carnaxide expansão (desde ~2024)
Avenida Tomás Ribeiro, Rua José Afonso (Tarifa Verde).

### 5. Bolsas Orla Ribeirinha (junho 2024) — Tarifa Azul
Praia de Caxias e eixo Paço de Arcos–Avenida Miratejo.
Fonte: https://www.oeiras.pt/-/parques-tejo-alargamento-zedl-oeiras

Método dos patches: geometrias OSM (Overpass API) amostradas a cada 35 m;
quadrado sintético de ~30 m de raio por ponto. Cache em `raw/oeiras_new_ways.geojson`.

## Confiança
- **Média-alta** na *localização* e no *tarifário*: são dados municipais oficiais
  (parquímetros reais, com cor de tarifa, zona e rua), CC-BY, e a conversão de
  CRS foi validada contra a bounding box do concelho.
- **Limitada na *forma* das zonas**: Oeiras **não publica os polígonos das
  zonas tarifadas (ZEDL)**. Os polígonos aqui são uma **aproximação documentada**
  — um quadrado de ~30 m centrado em cada parquímetro real (o troço típico que um
  parquímetro de rua serve). **Não são zonas inventadas**: cada polígono está
  ancorado a um parquímetro municipal existente ou a geometria OSM de uma rua
  com regulamento publicado.
- **Patches atualizados em 2026-06-25** com base em comunicados Parques Tejo e
  Oeiras Município.

## Caveats
- **Sem horário**: o dataset não inclui horário de funcionamento → `horario: null`
  (a app mostra "sem tarifa/horário conhecidos" quando aplicável). O horário das
  zonas tarifadas de Oeiras consta de regulamento/tabelas da Parques Tejo, não
  georreferenciado.
- **Cobertura por pontos, não contínua**: ruas longas com poucos parquímetros
  ficam com "buracos" entre quadrados. Os patches sintéticos amostraram cada rua
  a cada 35 m com buffers de 30 m, garantindo sobreposição contínua ao longo das
  vias novas. Ruas antigas do dataset base podem ainda ter lacunas.
- **Fontes alternativas avaliadas e descartadas**:
  - WFS GeoServer de Oeiras (`/gis/services/dados_abertos/wfs`, 239 camadas):
    confirmado que **não há camada de polígonos de zonas tarifadas** — só
    `w_parquimetros` (pontos).
  - OpenStreetMap / Overpass (`amenity=parking` + `fee=yes` no limite de Oeiras):
    apenas **13 polígonos** (parques fora-de-via, sem tarifa) — muito incompleto
    face aos 448 parquímetros oficiais. Por isso usámos a fonte municipal.
- Reproduzir: `python3 dados/descarregar_oeiras.py && python3 dados/descarregar_oeiras_patch.py`.
  O raw fica em `dados/raw/oeiras_parquimetros.geojson` e `dados/raw/oeiras_new_ways.geojson`.

## Verificação na app
Ponto de teste = centroide do 1.º polígono (parquímetro gid 356, Praceta
Dionísio Matias): **lat 38.695626, lon −9.294046**.
`localizar.resposta(38.695626, -9.294046)` →
`{"pago": true, "categoria": "pago", "tarifa": "Tarifa Vermelha",
  "tipo": "Parquimetro - Praceta Dionísio Matias", ...}` ✔

Pontos verificados após patch (2026-06-25):
- OER-00169 (38.6839783, −9.3164136): Tarifa Verde (Rua Inês de Castro) ✔
- Rua Piedade Franco Rodrigues (38.68300, −9.31592): Tarifa Vermelha ✔
- Rua Gonçalo Mendes da Maia (38.68666, −9.31047): Tarifa Verde ✔
- Alameda António Sérgio, Linda-a-Velha (38.71490, −9.23380): Tarifa Castanha ✔
