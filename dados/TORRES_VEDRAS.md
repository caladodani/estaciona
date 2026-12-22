# Torres Vedras — estacionamento pago

Slug: `torres_vedras` · Ficheiro: `dados/zonas_torres_vedras.geojson` · Script:
`dados/descarregar_torres_vedras.py`

## Fonte

Não há polígonos oficiais georreferenciados publicados. Usou-se o **fallback
OpenStreetMap (Overpass API)**, restrito ao núcleo central de Torres Vedras, com
a tarifa/horário do operador oficial.

- **Geometria**: OpenStreetMap via Overpass API
  (`https://overpass-api.de/api/interpreter`, com espelhos).
  - Parcómetros `amenity=vending_machine` + `vending=parking_tickets`, todos
    `operator=Promotorres`, marca Parkeon Strada (2013), cada um com a sua tag
    `zone=A..J`.
  - 1 parque pago `amenity=parking` + `fee=yes` (parque subterrâneo do
    *Unisana Hospital do Oeste*, `access=yes`).
  - Geometria das vias (`way["highway"]["name"]`) do núcleo central, para
    bufferizar o **eixo** das ruas que têm parcómetro.
- **Tarifa/horário**: operador **Promotorres — Promoção e Desenvolvimento de
  Torres Vedras, E.M.**
  (`https://www.mobilidade-tvedras.pt/`,
  `https://promotorres.pt/mobilidade-index/estacionamento-a-superficie/`).
  - Horário pago: **Seg-Sex 09:00-19:00; Sáb 09:00-13:00** (fora disto é
    gratuito e sem limite de permanência).
  - Tarifa bolsas mistas: **1.ª hora 0,30 €; 2.ª hora 0,50 €; 3.ª e 4.ª hora
    1,00 € cada**.
- **Delimitação oficial só em raster**: ANEXO I — "Mapa das Zonas e Bolsas de
  Estacionamento" (outubro 2020),
  `https://www.mobilidade-tvedras.pt/wp-content/uploads/zonas-estacionamentos/ANEXO-I-MAPA-DAS-ZONAS-E-BOLSAS-DE-ESTACIONAMENTO.pdf`
  — é um mapa/desenho, sem geometria vetorial exportável.

### Fontes oficiais procuradas (sem geometria utilizável)

- **GeoPortal municipal** `https://portalgeo.cm-tvedras.pt/PortalEPL/` corre
  sobre **Intergraph/Hexagon** (GeoMedia WebSIG), **não** ArcGIS Server; não
  expõe `/rest/services/.../FeatureServer` público (`f=geojson`). Mesma
  situação que Braga.
- **dados.gov.pt** e portais nativos: sem dataset de estacionamento de Torres
  Vedras com polígonos.
- Regulamentos municipais descrevem as zonas A–J por texto, sem coordenadas.

## Licença

Dados de geometria © colaboradores do **OpenStreetMap**, sob **ODbL**
(<https://www.openstreetmap.org/copyright>). Tarifa/horário são informação
pública do operador municipal (Promotorres). O ANEXO I é material da Câmara
Municipal / Promotorres (consultado apenas como referência; não foi
digitalizado nem incorporado).

## Método — BUFFER POR EIXO DE RUA

> **Correção:** a versão anterior desenhava um **quadrado** (semi-largura ~80 m)
> à volta de cada parcómetro. Esse quadrado é **isotrópico**: alastrava na
> perpendicular e pintava como paga ruas transversais **gratuitas** — o mesmo
> bug que a Leiria tinha na "Rua Europa". Esta versão aplica o método já
> validado na **Leiria** e na **Marinha Grande**: bufferiza-se o **eixo** das
> ruas que de facto têm parcómetro, não um quadrado à volta do ponto.

Python puro (metros→graus com `cos(lat)`), espelhando `descarregar_leiria.py`:

1. **Parque pago real (OSM)**: o polígono `fee=yes` é usado tal como está.
   `access=private`/`no` → `outro`; caso contrário → `pago`. (Aqui: 1 parque,
   *Unisana Hospital do Oeste*, `pago`.)
2. **Parcómetros Promotorres (OSM)**: para **cada** parcómetro, encontra-se a
   **via `highway`+`name` mais próxima** dentro de `SNAP_M = 28 m`
   (distância ponto-a-segmento). O conjunto de vias com ≥1 parcómetro é a lista
   (derivada dos dados, **não curada**) das ruas pagas.
3. **Buffer do eixo**: cada rua paga é bufferizada com **semi-largura
   `BUFFER_M = 13,5 m` → banda ~27 m**, mas **só o troço a `≤ ALCANCE_M = 45 m`**
   ao longo da via de algum dos seus parcómetros (não se pinta a rua inteira se
   for comprida). Cada aresta vira um retângulo estreito (feature `Polygon`); a
   app faz ponto-em-polígono por feature, por isso vários retângulos chegam (sem
   união geométrica). A **zona** (`A..J`) gravada em `tipo` é a do parcómetro
   mais próximo desse troço.
   - **Correção do cálculo da abcissa (junho 2026):** o comprimento acumulado ao
     longo do eixo (`_comprimentos_cumulativos`) usava o `lon` do próprio ponto
     como referência da projeção, anulando a componente E-O → o `cum` colapsava
     em ruas **E-O** e a janela `± ALCANCE_M` passava a pintar a **rua inteira**
     (over-claim). Corrigido para uma referência de longitude fixa (`pts[0]`); o
     mesmo bug existia em todos os geradores por eixo e foi corrigido em todos.
2b. **Âncora curada do centro cívico**: o parcómetro OSM mais próximo do centro
   está a **~78 m** ao longo da **Avenida 5 de Outubro** (fora da janela de
   45 m). Em vez de alargar `ALCANCE_M` para a cidade toda (que voltaria a meter
   bleed), bufferiza-se o **eixo inteiro** de uma curta **lista curada**
   (`RUAS_PAGAS_CENTRO`, hoje só a Av. 5 de Outubro), recortada a uma caixa
   `CORE` apertada à volta do núcleo — o mesmo padrão da **Amadora**. Mantém o
   centro **pago** sem alargar a janela do resto. Continua buffer de eixo (banda
   ~27 m), não escorre para as perpendiculares.
4. **Praças/largos de parque** (`place=square` / `highway=pedestrian` area):
   incluídos **só com dupla prova** — uma `parking_entrance`/`parking_aisle`
   **dentro** do polígono **e** um parcómetro a `≤ PRACA_PARQ_M = 80 m`. Sem
   isso, a praça fica de fora. (Aqui: **0** praças cumprem a dupla prova.)

### Parâmetros

| Parâmetro | Valor | Papel |
|---|---|---|
| `SNAP_M` | 28 m | parcómetro → rua mais próxima |
| `BUFFER_M` | 13,5 m | semi-largura do eixo → banda **~27 m** |
| `ALCANCE_M` | 45 m | troço da via bufferizado à volta de cada parcómetro |
| `PRACA_PARQ_M` | 80 m | parcómetro ↔ praça (dupla prova) |
| `RUAS_PAGAS_CENTRO` | Av. 5 de Outubro | lista curada (eixo inteiro) do centro cívico |
| `CORE` | caixa central | recorte da lista curada ao núcleo |

> **Aperto da banda + correção do cálculo (junho 2026) — menos bleed.** A versão
> antiga usava `BUFFER_M = 14 m` (banda ~28 m) e `ALCANCE_M = 60 m`, e o cálculo
> da abcissa estava errado (ver passo 3): em ruas E-O a janela pintava a rua
> **inteira**. Apertou-se para **`BUFFER_M = 13,5 m` (banda ~27 m)** e
> **`ALCANCE_M = 45 m`**, e corrigiu-se a abcissa. O alvo eram os 13 m da
> Leiria/Amadora (banda ~26 m), **mas** o centro cívico assenta na **Avenida 5
> de Outubro** (paga) com o eixo OSM a **13,25 m** do ponto de referência — a
> 13,0 m a banda deixava o centro **de fora** (passava a *livre*). **13,5 m é a
> banda mais estreita que mantém o centro PAGO** (perpendicularmente), e o seu
> **comprimento** é garantido pela âncora curada (2b), não por uma janela larga.

**Redução de bleed medida (antigo 14 m/60 m com bug → novo 13,5 m/45 m corrigido
+ âncora curada)**, sobre os mesmos dados OSM crus (métrica: ruas nomeadas SEM
parcómetro com ≥1 vértice pintado):

| Métrica | Antes (14/60, bug) | Depois (13,5/45 + curada) |
|---|---|---|
| Features | 377 | 326 |
| Ruas livres falsamente pintadas (≥1 vértice coberto) | 55 | **44** |
| Largura da banda de eixo | ~28 m | ~27 m |

A correção da abcissa sozinha (13,5/45, **sem** âncora) baixava para **43** ruas
falsas, mas deixava o centro *livre*; a âncora curada da Av. 5 de Outubro
recupera o centro **pago** ao custo de **+1** rua falsa. O centro
(39.0913, −9.2586) fica **pago** e um ponto periférico (≈39.11, −9.22) fica
**livre**.

## Contagem

- **326 features** (todas `Polygon`, WGS84 lon/lat, 2D, anel fechado), todas
  `categoria=pago`:
  - retângulos de buffer de **eixo por parcómetro** (troço `≤ 45 m`);
  - retângulos do **eixo curado** da Av. 5 de Outubro (centro cívico, recortado
    ao `CORE`);
  - **1** parque pago subterrâneo (*Unisana Hospital do Oeste*);
  - **0** praças de parque (nenhuma cumpriu a dupla prova).
- Parcómetros OSM no núcleo (ligados a uma rua dentro de `28 m`; órfãos `> 28 m`
  sem via nomeada próxima não geram zona). Distribuição por zona `A..J` impressa
  pelo gerador.

## Confiança: **média**

- **A favor**: a localização dos parcómetros é real e bem mapeada no OSM (todos
  `Promotorres`, com `zone=A..J`); tarifa e horário são **oficiais** do
  operador. O buffer por eixo de rua **já não escorre** para as transversais.
- **Ressalvas / caveats**:
  - O **contorno exato bolsa-a-bolsa não é público em vetor**. O buffer por
    eixo (banda ~27 m, troço ≤ 45 m) é uma **aproximação** documentada do troço
    de rua coberto por cada parcómetro, não o limite oficial do ANEXO I.
  - **8 parcómetros órfãos** (`> 28 m` de qualquer via nomeada) **não** geram
    zona — pode faltar troço onde o OSM não tenha a via mapeada/nomeada.
  - Pode **faltar** cobertura onde o OSM não tenha o parcómetro mapeado, ou
    **sobrar** ligeiramente nos cruzamentos (junção de bandas).
  - A app só responde `pago`/`livre` por ponto; o **limite de permanência** das
    bolsas mistas e as bolsas só-residentes não estão modelados (não há
    geometria oficial). Não se fabricaram zonas: tudo está ancorado a um
    parcómetro/parque real do OSM.
  - O parque do Hospital do Oeste tem `fee=yes`/`access=yes` no OSM → `pago`;
    é um parque privado de hospital, a tarifa não consta (`null`).

## Validação

```
python3 dados/validar.py torres_vedras 39.0913 -9.2586
# -> pago: Pago — tarifa 1a h 0,30 EUR; 2a h 0,50 EUR; 3a/4a h 1,00 EUR cada
#    · Seg-Sex 09:00-19:00; Sab 09:00-13:00; restante gratis
```

## Reproduzir

```
python3 dados/descarregar_torres_vedras.py
```

Brutos guardados em `dados/raw/torres_vedras_overpass.json` (parques +
parcómetros + provas de praça) e `dados/raw/torres_vedras_vias_centro.json`
(eixos das vias). Só biblioteca-padrão (urllib).
