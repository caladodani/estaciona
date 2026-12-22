# dados/ — recolha de dados

Scripts em Python (stdlib) que **vão buscar** as zonas de estacionamento de cada
cidade e as normalizam para um ficheiro `zonas_<cidade>.geojson`. Não há base de
dados: a app (`api/localizar.py`) lê estes ficheiros direto para memória.

## Esquema de cada zona (igual para todas as cidades)

GeoJSON `FeatureCollection`; cada *feature* tem geometria `Polygon`/`MultiPolygon`
em WGS84 (lon/lat) e `properties`:
`{id, tarifa, horario, tipo, produto, categoria}` com `categoria` ∈
`pago` | `residentes` | `outro`.

Basta largar um `zonas_<cidade>.geojson` novo — a app passa a cobrir essa cidade
automaticamente (glob em `localizar.carregar()` + `cidades()`).

## Scripts (um por fonte)

| Script | Cidade | Fonte |
|--------|--------|-------|
| `descarregar_zonas.py` | Lisboa | EMEL (dados abertos, CC) |
| `descarregar_cascais.py` | Cascais | CKAN dadosabertos.cascais.pt |
| `descarregar_oeiras.py` | Oeiras | CKAN Oeiras (parquímetros, EPSG:3763→WGS84) |
| `descarregar_marinha_grande.py` | Marinha Grande | OpenStreetMap (Overpass) |
| `descarregar_concelhos.py` | — | E-REDES (limites dos 308 concelhos, p/ reverse-geocode) |

Correr, por ex.: `python3 dados/descarregar_cascais.py`.

## Cidades pedidas pelos utilizadores

Quando alguém consulta um ponto num concelho não coberto, fica um pedido em
`estado/pedidos.jsonl`. `processar_fila.py` faz a gestão da fila
(dedup/cap/falhados) e `validar.py` valida o ficheiro de uma cidade nova.

> Os `*.geojson` estão versionados; `dados/raw/` é ignorado pelo git.
> Licenças dos dados: ver o README na raiz.
