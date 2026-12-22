# Braga — fonte de dados de estacionamento pago

## Resumo
Braga **não publica polígonos oficiais** das zonas de estacionamento de duração
limitada (ZEDL / zona "azul"). Foi usado o **fallback OpenStreetMap (Overpass)**,
restrito ao núcleo central. Confiança **média-baixa** (dados de voluntários).

## Investigação de fontes oficiais (sem geodados)
Procurou-se, sem sucesso, um FeatureServer/dataset oficial com os polígonos:

- **dados.gov.pt**
  - Organização *"Câmara Municipal de Braga"* — **0 datasets**.
  - Organização *"Transportes Urbanos de Braga, E.M." (TUB)* — só publica o
    **GTFS** dos transportes; **nenhum** dataset de estacionamento / parquímetros
    / ZEDL.
  - O dataset genérico *"Estacionamento"* em dados.gov.pt **não pertence a Braga**.
  - Pesquisas API (`/api/1/datasets/?q=...`) por "estacionamento braga",
    "ZEDL", "duração limitada braga", "parquímetros braga": **0 resultados**.
- **GeoPortal municipal** — https://sigportal.cm-braga.pt/websigbraga/
  corre sobre **Intergraph / Hexagon GeoMedia WebSIG** (v16.6.42), **não ArcGIS
  Server**. Não expõe um `/rest/services/.../FeatureServer` público para exportar
  GeoJSON com `/query?where=1=1&outFields=*&outSR=4326&f=geojson`.
  Endpoints ArcGIS REST testados deram 404 / NXDOMAIN:
  `sig.cm-braga.pt`, `ide.cm-braga.pt`, `geo.cm-braga.pt`,
  `sigportal.cm-braga.pt/server|/arcgis /rest/services`.
- **Regulamento** — as zonas A e B existem em texto no Código Regulamentar /
  PDM do Município (https://www.cm-braga.pt/), **sem coordenadas**.
- O estacionamento pago de superfície é operado pela **TUB — Transportes
  Urbanos de Braga, E.M.** (parquímetros Parkeon, zonas A/B).

## Método: BUFFER POR EIXO DE RUA (corrige o bug dos "quadrados")
A **versão anterior** desenhava um **quadrado** (semi-largura ~125 m) à volta de
cada parquímetro. Esse quadrado é **isotrópico**: alastra na perpendicular e
pinta como "pago" ruas transversais que são **grátis** — o mesmo bug que a Leiria
tinha na "Rua Europa" (uma rua sem parquímetro aparecia paga só por estar perto
de um parquímetro situado **noutra** rua).

Esta versão aplica o método já validado na **Leiria** e na **Marinha Grande**:
em vez de quadrados, bufferiza-se o **eixo (a polyline) das vias** que de facto
têm parquímetro, com uma **semi-largura estreita (BUFFER_M = 13 m → banda ~26 m)**.
O polígono **segue a rua** e **não escorre** para as perpendiculares.

Parâmetros (iguais aos da Leiria):
- **SNAP_M = 28 m** — raio de associação parquímetro → via `highway+name` mais
  próxima (distância ponto-a-segmento). Aqui **todos os 82 parquímetros**
  ligaram-se a uma rua (0 órfãos).
- **BUFFER_M = 13 m** — semi-largura do buffer de eixo → **banda ~26 m**.
- **ALCANCE_M = 60 m** — só se bufferiza o **troço** da via a ≤ 60 m (ao longo do
  eixo) de algum dos seus parquímetros, para não pintar a rua inteira se for longa.
- **PRACA_PARQ_M = 80 m** — praças de parque só entram com **dupla prova**
  (`parking_aisle`/`parking_entrance` **dentro** do polígono **e** um parquímetro
  a ≤ 80 m).

## Fonte usada (fallback)
- **OpenStreetMap**, via **Overpass API**
  (https://overpass-api.de/api/interpreter), num **bbox do núcleo central**
  (`41.530,-8.445,41.560,-8.410`). Recolheu-se:
  1. **Parques/troços pagos** — `amenity=parking` + `fee=yes` (ways e relations:
     surface, street_side, multi-storey, underground, lane). Polígonos reais,
     usados tal como estão (`access=private/no` → categoria `outro`).
  2. **Parquímetros TUB** — `node vending=parking_tickets`
     (operator=TUB, marca Parkeon, com `zone=A/B`). Snap à rua → buffer de eixo.
  3. **Geometria das vias** — `way[highway][name]` no bbox (eixos a bufferizar).
  4. **Praças/largos de parque** — `place=square` / `highway=pedestrian[area=yes]`
     com prova de uso pago lá dentro + parquímetro perto (dupla prova).
- Dados já em **WGS84 lon/lat** (sem reprojeção).
- Brutos guardados em `dados/raw/braga_overpass.json` e
  `dados/raw/braga_vias_centro.json`.

## Licença
- **OpenStreetMap — ODbL (Open Database License)**. Uso exige atribuição
  "© OpenStreetMap contributors" e partilha nos mesmos termos de derivados da BD.

## Contagem
- **293 features** em `zonas_braga.geojson` (todas Polygon, WGS84, 2D):
  - por categoria: **291 `pago`**, **2 `outro`** (parques com acesso privado);
  - por origem: **259 retângulos de eixo de rua** (buffer 13 m sobre 48 ruas com
    parquímetro) + **32 polígonos** de parques/troços `fee=yes` + **2 praças**
    de parque (Praça da Galiza, Largo Paulo Orósio).
- **82 parquímetros TUB** mapeados, **todos ligados a uma rua** (0 órfãos > 28 m);
  zonas dos parquímetros: **A = 46**, **B = 36**.
- **48 ruas** com ≥1 parquímetro (lista derivada dos dados, não curada) — ex.:
  Rua do Caires, Rua do Raio, Rua 25 de Abril, Rua Doutor Francisco Duarte, Praça
  do Comércio, Rua de Sá de Miranda, Rua Dom Frei Caetano Brandão, etc.

## Como foi produzido
`descarregar_braga.py` (stdlib `urllib` apenas):
1. Overpass devolve parques pagos (polígonos), parquímetros (pontos), geometria
   das vias com nome e candidatos a praça (+ provas de uso pago).
2. **Parques/troços** (`amenity=parking fee=yes`): polígonos reais, tal como estão.
3. **Parquímetros** (`vending=parking_tickets`): cada um liga-se à via
   `highway+name` mais próxima a ≤ **SNAP_M (28 m)**; o conjunto de vias com ≥1
   parquímetro é a lista (derivada) das ruas pagas.
4. **Buffer de eixo**: para cada rua paga, bufferiza-se o eixo com semi-largura
   **BUFFER_M (13 m)**, só no troço a ≤ **ALCANCE_M (60 m)** de algum dos seus
   parquímetros. Cada aresta → um retângulo estreito (feature Polygon). A `tarifa`
   e o `tipo` recebem a **zona** (A/B) do parquímetro mais próximo desse troço.
   - *Correção (junho 2026):* o comprimento acumulado ao longo do eixo
     (`_comprimentos_cumulativos`) ignorava a componente E-O da projeção, pelo que
     em ruas E-O a janela `± ALCANCE_M` pintava a rua inteira (over-claim).
     Corrigido para referência de longitude fixa; baixou 337 → 293 features
     (só pintura a mais em ruas E-O, sem perder cobertura real).
5. **Praças de parque**: incluídas só com **dupla prova** (parking_aisle/entrance
   dentro + parquímetro a ≤ 80 m).

**Não se fabricam zonas:** cada polígono está ancorado a um objeto OSM real (parque
pago mapeado, ou eixo de rua com parquímetro TUB com a sua zona). A banda de 26 m é
uma **aproximação documentada** do troço coberto, não um limite oficial — mas, ao
contrário do quadrado, **não escorre para as ruas perpendiculares grátis**.

## Validação
```
python3 dados/validar.py braga 41.5454 -8.4265
# -> OK: braga tem 293 zonas
#    ponto (41.5454,-8.4265) -> livre: Sem zona paga aqui (Braga)
```
**Nota importante:** o ponto de referência `41.5454,-8.4265` é o **núcleo
pedonal** junto à Sé/Arcada; o parquímetro pago mais próximo (Avenida Central,
zona A) está a **~120 m**, e a rua mais próxima desse ponto (Rua de São Geraldo)
**não tem parquímetro**. Com o método antigo dos **quadrados de 125 m** este ponto
caía artificialmente em `pago`; com o **buffer por eixo de rua** fica
corretamente **`livre`** (é exatamente o comportamento do bug-fix — análogo à
"Rua Europa" de Leiria deixar de aparecer paga).

A confirmação de que o método funciona faz-se **sobre uma via paga real**:
```
python3 dados/validar.py braga 41.5455 -8.42793
# -> ponto (41.5455,-8.42793) -> pago: Pago — tarifa Zona A
```
(coordenadas de um parquímetro TUB real da Avenida Central / Zona A → `pago`).

## Ressalvas / confiança
- **Confiança média-baixa.** Dados de voluntários (OSM), **não oficiais**.
- A cobertura de parquímetros no centro parece boa (zonas A/B mapeadas com
  `zone`/`source:zone` a apontar para o PDM), mas pode **faltar ou sobrar troço**
  nas bordas. A banda de eixo (~26 m) **já não pinta as perpendiculares grátis**,
  mas pode não cobrir um lugar tarifado encostado a uma rua não mapeada com
  parquímetro.
- **Tarifas (€/h) e horários exatos** por zona **não constam do OSM** → `horario`
  fica a `null` e a `tarifa` indica apenas a **zona (A/B)**, não o preço.
- Reexecutar `descarregar_braga.py` reflete o estado atual do OSM (pode mudar).
- **Melhoria futura:** se a CM Braga / TUB publicarem os polígonos oficiais das
  ZEDL (ex.: via dados.gov.pt ou um FeatureServer), substituir este fallback.
