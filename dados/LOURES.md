# Loures — estacionamento pago (slug `loures`)

Ficheiro: `dados/zonas_loures.geojson` · Gerador: `dados/descarregar_loures.py`
(stdlib, reproduzível) · Brutos: `dados/raw/loures_*.json`.

## Fonte

- **OpenStreetMap / Overpass** (ODbL) — geometria real (parques `fee=yes` +
  eixos `highway`+`name`).
- **Operador: Loures Parque, E.M.** — Zonas de Estacionamento de Duração
  Limitada (**ZEDL**), numeradas por núcleo urbano:
  - Loures (cidade) 101-117 / 17x-18x; Portela 201/202; Moscavide 301/311/321;
    Prior Velho 501; Bucelas 601 (+ Sacavém, no cluster sul).
  - Quadro legal: *Regulamento Geral das ZEDL* (Regulamento 001/LP/20).
  - Horário: dias úteis, horário diurno; Domingos e feriados grátis (confirmar
    por zona).

## Licença

Geometria © colaboradores do **OpenStreetMap**, sob **ODbL**. Tarifa/horário são
informação pública do operador (Loures Parque).

## Porque não há polígonos oficiais utilizáveis

- **SIG municipal** (ArcGIS Server, `geoweb1.cm-loures.pt`): a camada
  "Áreas de Estacionamento" (213) **existe** e é polígono (EPSG:3763, 2635
  features), **mas sem qualquer atributo de tarifa/zona/fee** — mapeia *todas* as
  áreas de estacionamento do concelho (pagas, grátis e privadas) sem as
  distinguir. Usá-la marcaria estacionamento grátis como pago (over-claim) →
  **rejeitada**.
- Sem dataset distintivo das ZEDL com tarifa em dados.gov.pt / CKAN.

## Método: BUFFER POR EIXO DE RUA

Abordagem validada (Leiria/Amadora/Sintra). Bufferiza-se o **eixo** das vias com
parquímetro, não quadrados.

Parâmetros: `SNAP_M = 28 m`, `BUFFER_M = 13 m` (→ **banda ~26 m**),
`ALCANCE_M = 45 m`, `PRACA_PARQ_M = 80 m`.

1. **Parques `fee=yes`** → polígonos reais.
2. **Parquímetros OSM** → snap à via mais próxima → buffer do troço a `≤ 45 m`.
3. **Praças de parque** só com dupla prova.
4. **Filtro de concelho** por centroide — **0 features fora** de Loures.

## Contagem

- **506 features** (todas `Polygon`, WGS84 lon/lat 2D), todas `categoria=pago`:
  - 501 retângulos de buffer de eixo (núcleos ZEDL: Loures cidade, Moscavide,
    Portela, Prior Velho, Sacavém, Bucelas);
  - 5 parques `fee=yes`.
- 0 features fora do concelho de Loures.

## Confiança: **média**

- ZEDL real do operador; geometria ancorada a parquímetros/parques OSM reais.
- A camada SIG oficial não distingue pago/grátis, por isso a delimitação assenta
  no OSM, não na planta municipal.

## Caveats

- Cobertura depende do OSM: ZEDL sem parquímetro mapeado pode aparecer como livre
  (falso-negativo). Não se usou a camada SIG (não distingue pago).
- Banda ~26 m é aproximação documentada do troço, não o limite legal da ZEDL.
- Tarifa/horário variam por zona — a app dá só `pago`.

## Validação

```
python3 dados/validar.py loures 38.77925 -9.10435
# -> pago (núcleo ZEDL)
python3 dados/validar.py loures 38.79177 -9.10458
# -> livre (fora de zona com parquímetro mapeado)
```

## Reproduzir

```
python3 dados/descarregar_loures.py
```
