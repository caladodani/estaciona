# Sintra — estacionamento pago (slug `sintra`)

Ficheiro: `dados/zonas_sintra.geojson` · Gerador: `dados/descarregar_sintra.py`
(stdlib, reproduzivel) · Brutos: `dados/raw/sintra_overpass.json`,
`dados/raw/sintra_vias_centro.json`.

## Fonte

- **OpenStreetMap / Overpass** (ODbL) — geometria real e sinal primario:
  - parquimetros `vending=parking_tickets` (`operator=EMES`) — **~72 mapeados** no
    nucleo Vila de Sintra / Estefania / Portela;
  - parques/garagens `amenity=parking` + `fee=yes` (8) dentro do concelho;
  - eixos viarios (`highway` + `name`) do nucleo, usados como linha-base para o
    **buffer por eixo de rua** das zonas de duracao limitada.
- **Operador municipal EMES — Empresa Municipal de Estacionamento de Sintra**
  (<https://www.emes.pt>) — listas de ruas por zona, tarifa e horario:
  - Zona 1 - Portela (sub-zonas 11 vermelha / 12 amarela / 13 verde),
    <https://www.emes.pt/pages/406> e <https://www.emes.pt/pages/468>;
  - Zona 2 - Estefania, <https://www.emes.pt/pages/466>;
  - Zona 3 - Vila de Sintra, <https://www.emes.pt/pages/467>;
  - Zona 4 - Praia das Macas e Zona 5 - Praia Grande (SAZONAIS, Jun-Set).
  As listas EMES alimentam a lista curada de ruas tarifadas (reforco dos eixos).

## Licenca

- Geometria derivada de OpenStreetMap: **ODbL** (atribuicao "© OpenStreetMap
  contributors"). Tarifa/horario: informacao publica do operador municipal EMES.

## Porque nao ha poligonos oficiais

Investigou-se open data municipal primeiro:

- `dados.gov.pt`: a organizacao "Municipio de Sintra" **nao expoe datasets
  publicos** (0 via API).
- GeoPortal municipal ArcGIS REST (`https://sig.cm-sintra.pt/arcgis/rest/services`)
  publica **apenas** servicos de PDM/planeamento (pastas `PortalInternet`,
  `WMS_Inspire`) e utilitarios — **nenhum** servico de estacionamento/parquimetros.
- `geoportal.cm-sintra.pt` nao resolve (DNS).
- As zonas EMES existem **so por nome de rua** (texto/listas no site do operador),
  sem geometria publicada (GeoJSON/KML/WFS).

Logo, a melhor aproximacao reproduzivel e o **buffer por eixo de rua** sobre a
geometria OSM, ancorado nos parquimetros EMES mapeados e na lista de ruas EMES.

## Metodo (buffer por eixo de rua — banda ~26 m)

Identico a Leiria/Amadora (abordagem validada). **NAO** se usa o metodo antigo de
"quadrado a volta de cada parquimetro" (isotropico, pinta ruas perpendiculares
gratis). Em vez disso bufferiza-se o **eixo** (a polyline) das vias tarifadas com
semi-largura `BUFFER_M = 13 m` -> **banda total ~26 m** (medida: 26.0 m em todos
os 385 retangulos de eixo). Parametros: `SNAP_M = 28 m` (parquimetro -> via mais
proxima), `ALCANCE_M = 60 m` (troco ±este a volta de cada parquimetro),
`PRACA_PARQ_M = 80 m` (dupla prova para pracas de parque).

> **Correcao do calculo da abcissa (junho 2026):** o comprimento acumulado ao
> longo do eixo (`_comprimentos_cumulativos`) usava o `lon` do proprio ponto como
> referencia da projecao, anulando a componente E-O. Em ruas **E-O** o `cum`
> colapsava e a janela `± ALCANCE_M` pintava a **rua inteira** (over-claim).
> Corrigido para referencia de longitude fixa; baixou a contagem de 457 -> 393
> features (so se removeu pintura a mais em ruas E-O, nenhuma cobertura real).

1. **Parques/garagens** `amenity=parking fee=yes` — poligonos reais (8).
   `access=private/no` -> categoria `outro` (nenhum no resultado).
2. **Parquimetros** -> snap a via highway+name -> buffer do troco do eixo. Os 72
   parquimetros ligaram-se todos a uma via (0 orfaos >28 m).
3. **Lista curada EMES** -> buffer do eixo das ruas EMES casadas (substring, sem
   acentos) contra as vias OSM reais, **recortado ao CORE** do nucleo (18 ruas).
4. **Pracas de parque** com dupla prova (parking_aisle/entrance + parquimetro):
   nenhuma neste nucleo.
5. **Filtro de concelho**: descarta features cujo centroide nao caia em Sintra
   (ray-casting contra `dados/concelhos_pt.geojson`). Sintra confina com
   Cascais/Oeiras/Amadora/Lisboa/Mafra/Loures — **0 features fora** do concelho.

## Propriedades

Cada feature: `{id, tarifa, horario, tipo, produto, categoria}` com `categoria`
em `{pago, residentes, outro}`. Tarifa/horario do operador EMES por zona (Vila /
Estefania / Portela). WGS84 lon/lat 2D.

## Contagem

- **393 features**, todas `categoria = pago`:
  - 385 retangulos de eixo de rua (parquimetros OSM + lista curada EMES);
  - 8 parques `fee=yes`.
- 72 parquimetros OSM (todos ligados a rua), 30 ruas com parquimetro + 18 ruas da
  lista curada EMES.

## Validacao

- `python3 dados/validar.py sintra 38.79734 -9.39119` (Volta do Duche, centro da
  Vila de Sintra) -> **pago** (Zona 3/Vila, 08:00-20:00). OK.
- Ponto do pedido **38.76888, -9.49153** (oeste, costa/rural) -> **livre**.
- Praia das Macas, Cacem, Queluz, Rio de Mouro -> **livre** (ver caveats).
- Ruas perpendiculares sem parquimetro junto ao centro -> **livre** (a banda
  estreita nao escorre para as perpendiculares).
- Centroides fora do concelho de Sintra: **0**.
- Largura da banda: **26.0 m** (nao 76-270 m do metodo antigo).

## Confianca

**Media.** Os parquimetros EMES estao muito bem mapeados no nucleo Vila de
Sintra / Estefania / Portela (operator=EMES), o que da uma mancha fiavel ai,
reforcada pela lista curada de ruas EMES. A delimitacao rua-a-rua e a melhor
aproximacao possivel sem geometria oficial.

## Caveats

- **So o nucleo historico (Vila/Estefania/Portela)** esta coberto. As **novas
  zonas de duracao limitada aprovadas em abril/2026** noutras freguesias
  (Agualva-Mira Sintra, Algueirao-Mem Martins, Belas, Cacem-Sao Marcos,
  Massama-Monte Abraao, Rio de Mouro, Queluz) **ainda nao estao mapeadas no OSM**
  (so ~2 parquimetros em toda a banda oriental) e **nao** estao incluidas. Esses
  pontos dao "livre" — pode haver falsos negativos ate o OSM/uma fonte oficial as
  mapear.
- As **zonas sazonais de praia** (Zona 4 - Praia das Macas, Zona 5 - Praia
  Grande), pagas so de **Jun-Set** em parques/acessos, **nao** estao incluidas
  (sao sazonais e mapeadas como parques/acessos, nao como eixos de rua).
- O ponto do pedido do utilizador (oeste do concelho, costa/rural) e' realmente
  **livre** — o objetivo era cobrir o estacionamento pago real de Sintra, que
  esta no nucleo historico, nao naquele ponto.
- Tarifas/horarios sao por **zona** (texto do operador), nao por arruamento
  exato; perto da fronteira Estefania/Portela a etiqueta de tarifa de uma rua
  pode trocar entre essas duas zonas (a categoria `pago` mantem-se correta).
- Dados de voluntarios (OSM, ODbL) + site do operador; **nao** ha poligonos
  oficiais do municipio.
```
Band = ~26 m (semi-largura BUFFER_M=13 m -> banda total ~26 m).
```
