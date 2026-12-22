# Almada — estacionamento pago (slug `almada`)

Ficheiro: `dados/zonas_almada.geojson` · Gerador: `dados/descarregar_almada.py`
(stdlib, reproduzível) · Brutos: `dados/raw/almada_*.json`.

## Fonte

- **OpenStreetMap / Overpass** (ODbL) — geometria real:
  - parques de superfície `amenity=parking` + `fee=yes` (e relations);
  - eixos viários (`highway`+`name`) dos dois núcleos tarifados, linha-base do
    **buffer por eixo de rua**.
- **Operador: WeMob, E.M., S.A.** (mobilidade de Almada, ex-ECALMA).
  Estacionamento de via pública tarifado por rotação, **tarifário por cor**:
  - verde (baixa rotação) ~**0,40 €/h**; amarelo (média) ~**0,60 €/h**;
    vermelho (alta) ~**0,80 €/h**; azul (interface) ~**0,50 €/dia**.
  - Duas zonas de via tarifada: **centro de Almada** (Almada Velha / Cacilhas /
    eixo central até à Rotunda dos Bancos) e **centro da Costa da Caparica**.
  - Horário: dias úteis ~09:00-19:00 (Dom/feriados grátis); residentes com
    dístico isentos. (Fonte: CM-Almada "Como funciona o estacionamento" + WeMob.)

## Licença

Geometria © colaboradores do **OpenStreetMap**, sob **ODbL**. Tarifa/horário são
informação pública do operador municipal (WeMob).

## Porque não há polígonos oficiais

Procurou-se geometria oficial (CM-Almada / WeMob / dados.gov.pt / ArcGIS) sem
encontrar uma camada vetorial das zonas tarifadas de via pública. A delimitação
é por eixo viário tarifado, sem polígonos publicados.

## Método: BUFFER POR EIXO DE RUA

Copiado de `descarregar_sintra.py` (abordagem validada). Bufferiza-se o **eixo**
das vias tarifadas com semi-largura estreita — não quadrados.

Parâmetros: `SNAP_M = 28 m`, `BUFFER_M = 13 m` (→ **banda ~26 m**),
`ALCANCE_M = 60 m`, `PRACA_PARQ_M = 80 m`.

1. **Parques `fee=yes`** → polígonos reais.
2. **Parquímetros/eixos** → snap à via mais próxima → buffer do troço.
3. **Eixos centrais curados** recortados a **dois CORE** (`CORE_ALMADA` e
   `CORE_COSTA`) para a mancha ficar colada aos dois núcleos tarifados e não
   escorrer para a periferia.
4. **Praças de parque** só com dupla prova.
5. **Filtro de concelho** por centroide (ray-casting contra
   `dados/concelhos_pt.geojson`) — **0 features fora** de Almada.

## Contagem

- **780 features** (todas `Polygon`, WGS84 lon/lat 2D), todas `categoria=pago`:
  - 733 retângulos de buffer de eixo (núcleos de Almada e Costa da Caparica);
  - 44 parques/troços `fee=yes`;
  - 3 praças de parque (dupla prova).
- 0 features fora do concelho de Almada.

## Confiança: **média**

- Tarifa/horário do operador (WeMob) — fiáveis. Parques e eixos ancorados a
  objetos OSM reais; recorte aos dois núcleos evita bleed para a periferia.

## Caveats

- Não distingue as cores (verde/amarelo/vermelho/azul) nem zonas de residentes —
  tudo `pago` com a tarifa de referência da zona.
- Banda ~26 m é aproximação documentada do troço, não a planta oficial.
- Cobertura depende do OSM (parquímetro/eixo em falta → falso-negativo).

## Validação

```
python3 dados/validar.py almada 38.679129 -9.161021
# -> pago (centro de Almada)
```

## Reproduzir

```
python3 dados/descarregar_almada.py
```
