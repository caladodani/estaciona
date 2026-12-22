# Odivelas — estacionamento pago (slug `odivelas`)

Ficheiro: `dados/zonas_odivelas.geojson` · Gerador: `dados/descarregar_odivelas.py`
(stdlib, reproduzível) · Brutos: `dados/raw/odivelas_*.json`.

## Resumo (cobertura mínima — honesta)

Odivelas (AML) tem **quadro legal** (*Regulamento Municipal de Estacionamento na
Via Pública*, aprovado em 13-04-2023), **mas não há estacionamento PAGO de
superfície (zona azul / parquímetros) operacional no concelho** — confirmado por
investigação em 2026-06-25.

O único estacionamento pago é o parque **subterrâneo "Estacionamento Público
Egas Moniz"** (Rua Prof. Dr. Egas Moniz, Odivelas), operado pela CM Odivelas.
**Não se inventaram zonas de via paga.**

## Parque Subterrâneo Egas Moniz

- **Localização**: Rua Prof. Dr. Egas Moniz, Odivelas (OSM way 384226942)
- **Operador**: Câmara Municipal de Odivelas
- **Capacidade**: 150 lugares (automóveis + motociclos)
- **Horário**: 24h/dia, todos os dias
- **Regimes**: rotatividade (máx 24h/estada) + avenças

### Tarifário de Avenças 2026 (Tabela de Taxas Municipais 2026)

| Tipo | Automóvel | Motociclo |
|------|-----------|-----------|
| Mensal 24h | 81,55 € | 40,78 € |
| Mensal noturna | 49,14 € | 24,04 € |
| Mensal diurna | 49,14 € | 24,04 € |
| Trimestral 24h | 203,87 € | 101,94 € |
| Semestral 24h | 407,75 € | 203,87 € |
| Anual 24h | 733,95 € | 366,97 € |

Noturna: 19h30–08h30 · Diurna: 08h30–19h30 (conforme regulamento).
Cartão de acesso: emissão 8,16 € · segunda via 16,20 €.

Tarifa de rotatividade (uso pontual): histórico €0,30/15 min. Novo regulamento
aprovado pela Assembleia Municipal em **10-04-2025** — tarifário actualizado não
publicado online de forma legível/extraível à data de 2026-06-26.
Apenas 26 dos 146 lugares estão disponíveis para uso pontual; os restantes são
avenças.

### Novos Parques Gratuitos (2025–2026)

CM Odivelas inaugurou **2 novos parques de superfície gratuitos** (87 lugares,
investimento ~300k€) — sem tarifa, não incluídos no dataset.

**Parque Navegante Pontinha** (near Amadora/Odivelas border):
387 lugares, gratuito para portadores de passe Navegante válido (07h30–21h00),
operado por EMEL/Lisboa. Fica fora do limite administrativo de Odivelas.

## Fonte

- **OpenStreetMap / Overpass** (ODbL): único parque `fee=yes` dentro do concelho
  (recortado ao limite administrativo de Odivelas por ray-casting).

## Licença

Geometria © colaboradores do **OpenStreetMap**, sob **ODbL**.

## Porque não há polígonos oficiais (nem zona azul)

- **dados.gov.pt**: o Município de Odivelas tem 2 datasets, nenhum de
  estacionamento; procura "odivelas estacionamento" → 0 resultados.
- Sem CKAN próprio nem ArcGIS REST de mobilidade/estacionamento em
  `cm-odivelas.pt`.
- Regulamento (2023) só em PDF (sem texto extraível); a FAQ municipal refere
  apenas limites de duração, não pagamento.
- **TML "Estacionamento amL"** (OGC API, AML): só **pontos** de parques
  (OffStreetParking), não polígonos de via paga → descartado .

## Contagem (geração 2026-06-26)

- **1 feature** (`Polygon`, WGS84 lon/lat 2D), `categoria=pago`:
  - 1 parque subterrâneo `fee=yes` (*Estacionamento Público Egas Moniz*,
    OSM way-384226942).
- 0 features fora do concelho de Odivelas.
- 0 parquímetros dentro do concelho (108 no bbox, todos em Lisboa/Loures).
- 19 parques `fee=yes` fora do limite (EMEL/Lisboa — excluídos pelo recorte).

## Confiança: **média (o que afirma), baixa (cobertura)**

- O parque Egas Moniz é geometria real do OSM — fiável.
- A **ausência** de zona azul de superfície é confirmada por múltiplas fontes
  (Tabela de Taxas 2026, regulamento 2023, OSM, pesquisa 2026-06-25).
- Tarifa de avenças documentada a partir da Tabela de Taxas Municipais 2026
  (CM Odivelas). Tarifa horária de rotatividade não extraída.

## Verificação 2026-06-26

Pesquisa em 2026-06-25/26 confirmou: **sem ZEDL nem parquímetros de via
pública no concelho de Odivelas**.

- Tabela de Taxas Municipais 2026 (CM Odivelas) lista apenas o parque subterrâneo
  Egas Moniz e taxas de mercado municipal; não há tarifas de estacionamento de rua.
- Pesquisa de "ZEDL Odivelas" não retorna nenhum resultado municipal relevante.
- O novo "Parque das Romeiras" mencionado em 2026 fica em **Algés (Oeiras)**,
  gerido pela Parques Tejo, não em Odivelas.
- Edital n.º 45/2025 (DR): atualização de taxas — apenas reflete ajuste do parque
  Egas Moniz; sem criação de ZEDL.
- Novo regulamento aprovado em **10-04-2025** pela Assembleia Municipal: tarifário
  actualizado não publicado online de forma extraível. Uso pontual disponível em
  26 dos 146 lugares; uso histórico: €0,30/15 min.

## Caveats

- Se Odivelas vier a ter zona azul de superfície operacional e mapeada no OSM, o
  gerador passa a cobri-la (mesmo método de eixo das outras cidades).
- Pontos de via no concelho devolvem **livre** (exceto dentro do parque Egas
  Moniz) — esperado, dada a ausência de estacionamento pago de via.

## Validação

```
python3 dados/validar.py odivelas 38.792352 -9.176553
# -> pago (parque Egas Moniz)
```

## Reproduzir

```
python3 dados/descarregar_odivelas.py
```
