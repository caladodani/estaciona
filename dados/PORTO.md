# Porto (slug `porto`)

## Fonte
Portal de Dados Abertos do Porto (CKAN) — **opendata.porto.digital**, operado
pela Porto Digital / Camara Municipal do Porto. URLs de download **nativos** do
portal (nao o espelho dados.gov.pt), descobertos em tempo real pela API CKAN
`package_show`.

Dois datasets combinados:

| Dataset CKAN | Conteudo | Categoria | N |
|---|---|---|---|
| `zonas-de-estacionamento-de-duracao-limitada-zedl` | Zonas de Estacionamento de Duracao Limitada (ZEDL) — zonas pagas/parquimetro | `pago` | 6 |
| `zonas-de-avencas-de-residentes` | Zonas de Avencas de Residentes | `residentes` | 87 |

**Total: 93 zonas.**

## Licenca
**Creative Commons CCZero (CC0)** — dominio publico. Ambos os datasets.

## Coordenadas
WGS84 (lon/lat, 2D) na origem — nao foi preciso reprojeccao nem remocao de Z.
Geometrias: `Polygon` e `MultiPolygon`.

## Mapeamento de propriedades
ZEDL (pago):
- `id` = `porto-zedl-<objectid>`
- `tarifa` = `"<valor_taxa> €/h"` (ex.: `1.2 €/h`)
- `tipo` = `"ZEDL - Zona <zona>"` (zonas I–IV)
- `categoria` = `pago`
- extras: `zona`, `valor_taxa`

Avencas de residentes:
- `id` = `porto-avenca-<objectid>`
- `tipo` = `"Avenca de residentes - <nom_zona>"`
- `categoria` = `residentes`
- extras: `num_zona`, `nom_zona`

`horario` fica `null` em ambos: os datasets nao publicam o periodo tarifado.
As ZEDL no Porto operam tipicamente em dias uteis ~9h–19h e sabado de manha,
mas como o valor exato nao vem na fonte, nao o inventamos.

## Ordem das features
As features ZEDL (pago) sao escritas ANTES das de residentes. Assim, num
eventual sobreposicao geometrica, o ray-casting da app devolve `pago` antes de
`residentes` para o mesmo ponto (mais conservador para o utilizador).

## Confianca
**Alta.** Fonte oficial municipal, CC0, poligonos reais georreferenciados em
WGS84, sem reprojeccao caseira. O ponto central pedido (41.1496, -8.6109) cai
na ZEDL Zona I (`pago`, 1.2 €/h), confirmado por `dados/validar.py`.

## Caveats
- Apenas 6 poligonos ZEDL (zonas agregadas I–IV), nao um poligono por
  arruamento; a cobertura paga e portanto grosseira mas oficial.
- Sem horarios (campo nao publicado na fonte).
- `valor_taxa` interpretado como €/hora (unidade nao explicitada na fonte, mas
  coerente com o tarifario ZEDL do Porto: 0.4–1.2 €/h por zona).
- O dataset "Eixos Tarifados" e "Lugares de estacionamento (zonas de
  estacionamento pago) - Zona Ocidental" existem no portal e poderiam refinar a
  cobertura paga no futuro; nao incluidos nesta versao.

## Reproduzir
```
python3 dados/descarregar_porto.py
python3 dados/validar.py porto 41.1496 -8.6109   # -> pago
```
Brutos guardados em `dados/raw/porto_zedl.geojson` e
`dados/raw/porto_avenca.geojson`.
