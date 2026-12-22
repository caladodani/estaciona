# Leiria — estacionamento pago (ZEDL)

`slug`: **leiria** · ficheiro: `dados/zonas_leiria.geojson` · gerador:
`dados/descarregar_leiria.py` · brutos: `dados/raw/leiria_overpass.json`,
`dados/raw/leiria_vias_centro.json`

## Resumo (investigacao 2026-06-26)

Leiria organiza o estacionamento pago de superficie em 4 **Zonas de Estacionamento
de Duracao Limitada (ZEDL)** — zonas A, B, C e Largo da Republica — no centro da
cidade, geridas pela **Camara Municipal de Leiria (gestao direta; pagamento movel
via paySimplex desde Nov 2019)**. Total: 555 lugares de superficie pagos (A=171,
B=143, C=174, Largo Republica=67) + 16 parques cobertos (3.653 lugares). SABA
opera o parque Fonte Luminosa (concessao privada). Parques municipais diretos:
Fonte Quente e Mercado de Sant'Ana.

Quadro legal: Regulamento Municipal RTT + **Edital n. 696/2025** + Anexo 319/25
(PDFs sao digitalizacoes; tarifas EUR/h nao extraiveis por OCR, sem valor
confirmado por fonte aberta).

Como **nao ha geometria oficial publicada** (ver "Fonte" abaixo), os poligonos
vem do **OpenStreetMap (Overpass)**, restritos ao **nucleo central** da cidade.

## PROBLEMA QUE ESTA VERSAO CORRIGE (quadrados -> eixo de rua)

A versao anterior desenhava um **QUADRADO** (semi-largura ~45-135 m) a volta de
cada parquimetro. O quadrado e **isotropico**: alastra na perpendicular e pinta
como "pago" ruas transversais **gratis**. Caso reportado pelo utilizador: a **Rua
Europa** (`39.749028, -8.803806`) aparecia **paga** so por estar a ~57 m de um
parquimetro situado **noutra rua**, embora a Rua Europa nao tenha qualquer
parquimetro e seja toda gratis.

A versao atual usa **BUFFER POR EIXO DE RUA** (estilo
`descarregar_marinha_grande.py`): bufferiza-se a *polyline* da via, nao um
quadrado. O poligono **segue a rua** e nao escorre para as perpendiculares.

## Metodo (OpenStreetMap / Overpass, so stdlib)

bbox central: `(39.730, -8.825, 39.755, -8.790)`. Centro de referencia:
`39.7436, -8.8071`.

1. **Parques/bolsas pagos** — `amenity=parking` + `fee=yes` (ways/relations) ->
   **30 poligonos reais**, usados tal como estao. `access=private/no` ->
   categoria `outro`.
2. **Parquimetros -> rua** — nodes `vending=parking_tickets` (+ variantes
   `amenity=vending_machine`, `man_made=parking_meter`): **17 parquimetros**.
   Para **cada** parquimetro encontra-se a via `highway`+`name` mais proxima
   dentro de **SNAP_M = 28 m** (distancia ponto-a-segmento). O conjunto de vias
   com >=1 parquimetro e a lista (derivada dos dados, **nao curada**) das ruas
   pagas — **11 ruas**. (1 parquimetro fica orfao a >28 m: e o do Largo da
   Republica, coberto pela praca em (4).)
3. **Buffer do eixo** — para cada rua paga bufferiza-se o eixo com **semi-largura
   BUFFER_M = 13 m** (largura total ~26 m: faixa de rodagem + estacionamento de
   um lado), mas **so o troco a <= ALCANCE_M = 60 m** ao longo da via de algum
   dos seus parquimetros (nao se pinta a rua inteira se for comprida). Cada
   aresta vira um retangulo estreito (`Polygon`); a app faz ponto-em-poligono por
   feature, por isso varios retangulos chegam (sem uniao geometrica).
4. **Pracas de parque** — algumas zonas pagas do nucleo sao **pracas abertas
   pavimentadas** (ex. **Praca Goa, Damao e Diu** / Fonte Luminosa, ZEDL
   concessionada) que o OSM mapeia como `place=square` / `highway=pedestrian`
   (poligono) **sem eixo de rua que as atravesse** — um buffer de eixo nunca as
   cobria. Inclui-se o **poligono REAL** dessas pracas, mas **so com dupla
   prova**: >=1 `parking_entrance`/`parking_aisle` **dentro** do poligono **E**
   um parquimetro a <= **PRACA_PARQ_M = 80 m**. Sem isso, a praca fica de fora.
   -> **5 pracas**: Praca Goa Damao e Diu, Largo Comendador Armando Lopes, Largo
   do Tribunal, Largo Capitao Salgueiro Maia, Largo da Republica.

O ponto do centro (`39.7436, -8.8071`) cai **dentro da Praca Goa** -> **pago**.
A Rua Europa nao tem parquimetro nem praca -> **livre**.

## Largura do buffer

| parametro | valor | significado |
|---|---|---|
| `BUFFER_M` | **13 m** (semi-largura; ~26 m total) | buffer do eixo de rua |
| `SNAP_M` | 28 m | raio de snap parquimetro -> via |
| `ALCANCE_M` | 60 m | troco bufferizado a volta de cada parquimetro |
| `PRACA_PARQ_M` | 80 m | distancia max. parquimetro -> praca de parque |

## Fonte e por que NAO ha dados oficiais

- **dados.gov.pt** — a organizacao *Municipio de Leiria* tem **0 datasets**
  (`/api/1/organizations/?q=leiria`). Pesquisa por "estacionamento leiria" -> 0.
- **GeoPortal municipal** `https://geoportal.cm-leiria.pt/` (ArcGIS + Geocortex)
  — os endpoints REST **nao respondem a clientes nao-browser** deste ambiente
  (timeout / corpo vazio). Sem camada publica de ZEDL exportavel como GeoJSON.
- As ZEDL existem so em **texto/regulamento** e em listas de ruas por zona
  (CM-Leiria, Jornal de Leiria), **sem coordenadas/geometria**.

## Licenca

Dados derivados do **OpenStreetMap** © contribuidores do OpenStreetMap, sob
**Open Database License (ODbL)**. https://www.openstreetmap.org/copyright

## Contagem

| origem | features | categoria |
|---|---|---|
| `amenity=parking fee=yes` (poligonos reais) | 30 | pago |
| eixo de rua + buffer 13 m (11 ruas) | 52 | pago |
| pracas de parque (poligono real, 5) | 5 | pago |
| **total** | **87** | pago |

> *Correcao (junho 2026):* `_comprimentos_cumulativos` ignorava a componente E-O
> da projecao -> em ruas E-O a janela `± ALCANCE_M` pintava a rua inteira
> (over-claim). Corrigido para referencia de longitude fixa: 90 -> 87 features
> (so se removeu pintura a mais em ruas E-O; a Rua Europa continua livre).

Ruas com parquimetro (11): Avenida Cidade de Maringa, Avenida Combatentes da
Grande Guerra, Avenida Herois de Angola, Avenida Marques de Pombal, Largo do
Tribunal, Rua Comandante Almeida Henriques, Rua Doutor Americo Cortez Pinto, Rua
Engenheiro Duarte Pacheco, Rua Joao Cabral, Rua Machado dos Santos, Rua Vasco da
Gama.

## Confianca: **media-baixa**

- Dados de **voluntarios (OSM)**, nao oficiais. A delimitacao das ZEDL nao e
  rua-a-rua oficial: e a uniao das vagas pagas reais (parques + pracas) com o
  eixo das ruas que tem parquimetro mapeado.
- **Tarifa por arruamento**: `null` — nao consta do OSM nem de fonte estruturada.
- **Horario**: referencia publica do Municipio
  (`Seg-Sex 08:00-19:00; Sab 08:00-13:00`; zona B ate 20:00/Sab 15:00;
  Domingos e feriados gratuito). Indicativo, nao por-zona-exato.

## Caveats

- **Cobertura depende do OSM.** So as ruas com parquimetro **mapeado** ficam
  pagas; se faltar um parquimetro no OSM, a rua paga real aparece como livre
  (falso-negativo). Inversamente, o `BUFFER_M = 13 m` foi escolhido estreito de
  proposito: cobre o estacionamento de um lado da via sem alcancar as ruas
  perpendiculares (e por isso que a **Rua Europa** fica livre, como deve).
- As **pracas** (passo 4) so entram com dupla prova (parking interno + parquimetro
  perto) — uma praca civica sem estacionamento pago **nao** e pintada.
- O buffer e uma **aproximacao documentada**, nao a geometria legal da ZEDL. Se o
  Municipio publicar os poligonos oficiais, substituir esta recolha.
- Nao se inventam zonas: cada feature esta ancorada a um objeto **REAL** do OSM
  (parque `fee=yes`, eixo de rua com parquimetro, ou praca de parque com prova).

## Validacao

```
python3 dados/validar.py leiria 39.7436 -8.8071
# -> OK: leiria tem 87 zonas; ponto (39.7436,-8.8071) -> pago

# Rua Europa deve ficar LIVRE:
python3 -c "import sys; sys.path.insert(0,'api'); \
import localizar; localizar._ZONAS=None; \
print(localizar.resposta(39.749028,-8.803806)['categoria'])"
# -> livre
```

## Reproduzir

```
python3 dados/descarregar_leiria.py
```
So biblioteca-padrao (urllib). Brutos em `dados/raw/leiria_overpass.json` e
`dados/raw/leiria_vias_centro.json`.
