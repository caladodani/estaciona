# Proença-a-Nova — Estacionamento pago (slug `proenca-a-nova`)

Ficheiro: `dados/zonas_proenca_a_nova.geojson` · Gerador: `dados/descarregar_proenca_a_nova.py`
(stdlib, reproduzível) · Brutos: `dados/raw/proenca_a_nova_overpass.json`.

## Resumo

| Métrica | Valor |
|---|---|
| Estacionamento pago organizado | **Não** (sem operador, sem parquímetros, sem zonas azuis) |
| Parques/parquímetros pagos dentro do concelho (OSM) | **0** |
| Total de features no GeoJSON | **0** (ficheiro vazio) |
| Fonte | OSM / Overpass API |
| Investigação | Junho 2026 |
| Confiança | **Alta** (0 confirmado por 3 métodos independentes) |

## Conclusão

Proença-a-Nova **não tem estacionamento pago** (sem operador conhecido, sem
parquímetros, sem zonas de duração limitada / zonas azuis). Município rural
pequeno (~10 000 hab., sede de vila), consistente com municípios portugueses
desta dimensão. O GeoJSON é uma `FeatureCollection` **vazia**.

### Ressalva: way 1052813562 está em Mação, não em Proença-a-Nova

Uma versão anterior incluía **1 parque** (`amenity=parking`, `fee=yes`,
`access=yes`, `parking=surface`, `surface=fine_gravel`, sem nome/operador) —
**OSM way 1052813562**, perto de ~39.619, -7.989. Confirmou-se (junho 2026) que
essa feature **NÃO pertence a Proença-a-Nova**: fica no **concelho vizinho de
Mação**. A captura era um **falso positivo da bounding box retangular**, que se
sobrepõe a Mação. Verificação por três métodos independentes:

1. **Overpass `is_in(39.6190,-7.9887)`** → `admin_level=7` **Mação** (ref:ine
   1413), freguesia *Mação, Penhascoso e Aboboreira*.
2. **Query Overpass restrita à área administrativa real** de Proença-a-Nova
   (relation 5396189 / `area(3605396189)`) → **0 features** (0 `fee=yes`, 0
   parquímetros).
3. **Point-in-polygon** contra `concelhos_pt.geojson` → centróide da way em
   `macao`, fora de `proenca-a-nova`.

O gerador passou a aplicar um **filtro geográfico** (point-in-polygon contra o
polígono do concelho em `concelhos_pt.geojson`), descartando features cujo
centróide cai fora de Proença-a-Nova. Resultado: GeoJSON vazio (0 features),
coerente com a realidade do concelho.

## Evidências da investigação

### 1. Website municipal

`cm-proencanova.pt` é uma React SPA (CMS em `api.cm-proencanova.pt`). A secção
**Mobilidade** cobre apenas Transporte Público; não existe nenhuma página sobre
estacionamento ou parquímetros.

### 2. dados.gov.pt

Apenas 1 dataset para o município (Carta Uso do Solo, DGT); nenhum sobre
estacionamento.

### 3. ArcGIS / CityHub (Municípia)

`cityhub.cm-proencanova.pt` existe mas redireciona para um IP interno — não acessível publicamente.

### 4. OSM / Overpass

Dentro da **fronteira administrativa real** do concelho (relation 5396189,
`area(3605396189)`):

- **0 parquímetros** (`vending=parking_tickets` / `man_made=parking_meter`)
- **0 parques pagos** (`fee=yes`)

A query por **bbox retangular** (39.5658, -8.0358, 39.8706, -7.7397) captura
1 way `fee=yes` (way 1052813562), mas essa feature fica em **Mação** (concelho
vizinho) — ver ressalva acima. O filtro geográfico do gerador remove-a.

### 5. Diário da República

Sem regulamentos de zonas de estacionamento pago para este município.

## Contagem de features por categoria

| Categoria | Quantidade |
|---|---|
| `pago` | 0 |
| `residentes` | 0 |
| `outro` | 0 |

## Limitações conhecidas

- **Bbox vs. fronteira real**: a query Overpass usa uma bounding box retangular
  que se sobrepõe a concelhos vizinhos (Mação). O gerador corrige isto com um
  filtro point-in-polygon contra `concelhos_pt.geojson`; se esse ficheiro
  faltar, o filtro é desativado e features de concelhos vizinhos voltariam a
  entrar.
- A cobertura depende do OSM; parques pagos não mapeados ficariam de fora.

## Licença

Dados de base: **OpenStreetMap** © colaboradores, sob **ODbL**.

## Reproduzir

```bash
python3 dados/descarregar_proenca_a_nova.py
```
