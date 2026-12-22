# Amadora — estacionamento pago (slug `amadora`)

Ficheiro: `dados/zonas_amadora.geojson` · Gerador: `dados/descarregar_amadora.py`
(stdlib, reproduzivel) · Brutos: `dados/raw/amadora_overpass.json`,
`dados/raw/amadora_vias_centro.json`, `dados/raw/amadora_dr_344_2026.pdf`.

## Fonte

- **OpenStreetMap / Overpass** (ODbL) — geometria real:
  - parques/garagens `amenity=parking` + `fee=yes` dentro do concelho da Amadora;
  - parquimetros (`vending=parking_tickets` / `man_made=parking_meter`);
  - eixos viarios (`highway` + `name`) do nucleo central, usados como linha-base
    para o **buffer por eixo de rua** da zona azul/verde.
- **Operador municipal Amadora Mobility** (ex-gestao Telpark) — tarifa e horario
  da ZEDL (Zonas de Estacionamento de Duracao Limitada): zona 1/azul e zona
  2/verde, Seg-Sex 09:00-19:00. <https://amadoramobility.pt/onde-estacionar/>,
  <https://www.telpark.com/en/cities/amadora/>.
- **Regulamento Municipal n.o 344/2026** (DR, 2.a serie, n.o 65, 02-04-2026) —
  quadro legal da ZEDL. PDF guardado em bruto mas com fontes CID, sem texto
  extraivel neste ambiente (sem poppler/pdftotext), logo a lista oficial de
  arruamentos nao pode ser lida programaticamente aqui.
  <https://files.diariodarepublica.pt/2s/2026/04/065000000/0035800381.pdf>

## Licenca

- Geometria derivada de OpenStreetMap: **ODbL** (atribuicao "© OpenStreetMap
  contributors"). Tarifa/horario: informacao publica do operador municipal.

## Porque nao ha poligonos oficiais

Investigou-se open data municipal primeiro:

- `geoportal.cm-amadora.pt` expoe um ArcGIS REST (`/arcgis/rest/services`), mas a
  unica pasta publica (`Aberto`) esta **vazia** e nao ha FeatureServer de
  estacionamento.
- Nao existe dataset de estacionamento da Amadora em `arcgis.com` nem em
  `hub.arcgis.com` (org `amadora-uji` sem datasets).
- A delimitacao oficial das ZEDL existe **apenas por nome de rua**, em PDF
  (Regulamento 344/2026 e Regulamento da Venteira), sem geometria publicada
  (GeoJSON/KML/WFS).
- O OSM quase nao mapeia o estacionamento de rua pago da Amadora: a consulta
  Overpass devolve **so 1 equipamento** `amenity=parking`+`fee=yes` com geometria
  utilizavel e **apenas 2 parquimetros** (`vending=parking_tickets`, no extremo
  NO/Reboleira), e **zero trocos de rua** com tag de tarifa.

## Metodo: BUFFER POR EIXO DE RUA

A versao anterior desenhava **quadrados** (buffer isotropico de semi-largura
~45-135 m) a volta de cada eixo/parquimetro. Um quadrado alastra na perpendicular
e pinta como pago ruas transversais **gratis** — o mesmo bug que a Leiria tinha na
"Rua Europa". Esta versao **copia o metodo validado de
`dados/descarregar_leiria.py`**: bufferiza o **EIXO** (a polyline) das vias pagas
com semi-largura estreita, pelo que o poligono segue a rua e **nao** escorre para
as perpendiculares.

Parametros (iguais aos da Leiria): `SNAP_M=28 m` (parquimetro -> rua mais
proxima), `BUFFER_M=13 m` (semi-largura -> **banda ~26 m**), `ALCANCE_M=60 m`
(troco da via bufferizado a volta de cada parquimetro), pracas so com **dupla
prova** (`parking_aisle`/`parking_entrance` dentro + parquimetro <= 80 m).

1. **Parques/garagens reais** (OSM `amenity=parking fee=yes`) -> poligonos tal
   como estao (1 feature).
2. **Parquimetros OSM** (`vending=parking_tickets`): cada parquimetro liga-se a
   via `highway`+`name` mais proxima (<= 28 m) e bufferiza-se o troco a <= 60 m
   ao longo do eixo. Os 2 parquimetros mapeados ligam-se a **Av. Gago Coutinho**.
3. **Lista curada da ZEDL central** (Venteira + nucleo da Mina de Agua, a volta da
   Camara / Av. Miguel Bombarda / Praca 25 de Abril): como o OSM nao mapeia
   parquimetros no centro, bufferiza-se TAMBEM o **eixo** dos arruamentos
   estruturantes tarifados pelo operador, recortando a um `CORE` apertado a volta
   do centro civico para a mancha **nao** escorregar para a periferia. Continua a
   ser buffer de eixo (banda 26 m), nao quadrado. Cada poligono esta ancorado a
   uma via REAL do OSM cujo nome consta dos eixos centrais da ZEDL.
4. **Pracas de parque** (dupla prova): nenhuma no centro da Amadora satisfez a
   prova (`parking_aisle`/`parking_entrance` dentro + parquimetro <= 80 m) -> 0.
5. **Filtro de concelho:** toda a feature cujo **centroide** nao caia no concelho
   da Amadora (ray-casting contra `dados/concelhos_pt.geojson`, com o mesmo
   `_ponto_no_anel` de `api/localizar.py`) e descartada. Isto remove o antigo
   *stray* (parque EMEL na Pontinha/Lisboa, fora do concelho).

20 arruamentos centrais usados: Av. Miguel Bombarda, Av. da Republica, Av.
Combatentes da Grande Guerra, Av. Cardoso Lopes, Av. Gago Coutinho, Av. Dom Jose
I, Av. Doutor Jose Pontes, Av. Conde Castro Guimaraes, Av. Dom Carlos I, Praca 25
de Abril, Praca Dona Maria II, Praca Jose Cardoso Pires, Largo Dr. Dario Gandra
Nunes, Rua 5 de Outubro, Rua 9 de Abril, Rua Afonso de Albuquerque, Rua Antero de
Quental, Rua Dom Dinis, Rua Dona Maria I, Rua Elias Garcia.

## Contagem

- **443 features** (todas `Polygon`, WGS84 lon/lat 2D), todas `categoria=pago`:
  - 442 trocos de zona azul/verde (buffer do **eixo** das vias — banda 26 m), dos
    quais 2 arestas vindas dos parquimetros OSM (Av. Gago Coutinho) e as restantes
    da lista curada da ZEDL central;
  - 1 parque/garagem real OSM `fee=yes`;
  - 0 pracas de parque (nenhuma com dupla prova).
- **0 features fora do concelho** (filtro de centroide ativo).
- Cobertura geografica: centro da Amadora (lon ~-9.240..-9.219, lat ~38.751..38.766).

## Confianca

**Media-baixa.**

- Tarifa/horario do operador (Amadora Mobility/Telpark) — fiaveis.
- O parque `fee=yes` e os 2 parquimetros sao geometria real do OSM — fiaveis.
- A delimitacao rua-a-rua da zona azul/verde e uma **aproximacao curada** (eixos
  centrais ancorados ao OSM), nao a planta oficial: o Regulamento 344/2026 so da
  os limites por nome de rua num PDF inacessivel a script neste ambiente.

## Caveats

- **Buffer por eixo (banda ~26 m), nao quadrado:** a mancha segue o eixo das ruas
  pagas e nao escorre para as perpendiculares gratis (corrigido o bug de
  "quadrados" que a versao anterior tinha, analogo a "Rua Europa" de Leiria).
- O OSM quase nao mapeia parquimetros na Amadora (so 2, ambos a NO); a cobertura
  do centro assenta sobretudo na **lista curada** da ZEDL, nao em parquimetros
  mapeados. Se/quando o OSM ganhar mais parquimetros, a parte (2) cobre-os
  automaticamente.
- Nao distingue zona 1/azul de zona 2/verde nem a zona de residentes — tudo
  `pago` com a tarifa combinada das duas zonas.
- A mancha esta limitada ao nucleo central (CORE); ruas tarifadas na periferia da
  ZEDL que nao constam da lista curada podem aparecer como gratis.
- O buffer (banda ~26 m) pode marginalmente exceder/encurtar a faixa real de
  estacionamento de cada eixo.
- Para subir a confianca: ler a lista de arruamentos do Regulamento 344/2026
  (PDF) e/ou obter geometria oficial (ArcGIS/WFS) da Camara/Amadora Mobility.

## Validacao

```
python3 dados/validar.py amadora 38.7597 -9.2299
# -> ponto (38.7597,-9.2299) -> pago   (Av. Miguel Bombarda, centro)
```
