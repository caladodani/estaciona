# Nazaré — estacionamento pago (slug `nazare`)

Ficheiro: `dados/zonas_nazare.geojson` · Gerador: `dados/descarregar_nazare.py`
(stdlib, reproduzível) · Brutos: `dados/raw/nazare_*.json`.

## Fonte

- **OpenStreetMap / Overpass** (ODbL) — geometria real (parques `fee=yes` +
  eixos `highway`+`name`; parquímetros Flowbird, `operator="Nazaré Qualifica,
  E.M."`).
- **Operador: Nazaré Qualifica, E.M.** (delegação do Município; fiscalização
  desde 01-04-2019). Zonas de Estacionamento de Duração Limitada na marginal e no
  núcleo da Praia. Ruas abrangidas: **Av. Manuel Remígio, Av. da República, Rua
  Mouzinho de Albuquerque, Av. Vieira Guimarães, Rua Alves Redol, Largo Cândido
  dos Reis, Rua do Mercado, Rua Sub-Vila**.
  - Tarifa: marginal ~**1,20 €/h** (época alta) / **0,60 €/h** (baixa); restantes
    ~**0,80 €/h** (alta) / **0,60 €/h** (baixa); máx. 3h (Sub-Vila 1h).
  - Horário pago: **todos os dias 08:00-20:00** (restante grátis).

## Licença

Geometria © colaboradores do **OpenStreetMap**, sob **ODbL**. Tarifa/horário são
informação pública do operador (Nazaré Qualifica).

## Porque não há polígonos oficiais

- **GeoPortal municipal** `websig.oestedigital.pt/nazare/` (Oestedigital / PH
  Informática, sobre Autodesk MapGuide): **não** expõe FeatureServer/WFS público
  — o mapagent responde 404 a clientes externos e os endpoints MVC são internos.
- Sem dataset de estacionamento da Nazaré em dados.gov.pt / ArcGIS.

## Método: BUFFER POR EIXO DE RUA

Abordagem validada. Bufferiza-se o **eixo** das vias com parquímetro, não
quadrados.

Parâmetros: `SNAP_M = 28 m`, `BUFFER_M = 13 m` (→ **banda ~26 m**),
`ALCANCE_M = 45 m`, `PRACA_PARQ_M = 80 m`.

1. **Parques `fee=yes`** → polígonos reais.
2. **Parquímetros OSM** → snap à via mais próxima → buffer do troço.
3. **Praças de parque** só com dupla prova.
4. **Filtro de concelho** por centroide — **0 features fora** da Nazaré.

## Contagem

- **100 features** (todas `Polygon`, WGS84 lon/lat 2D), todas `categoria=pago`:
  - 98 retângulos de buffer de eixo (marginal + núcleo da Praia);
  - 2 parques `fee=yes`.
- 0 features fora do concelho da Nazaré.

## Confiança: **média**

- Tarifa/horário do operador — fiáveis. Parquímetros Flowbird bem mapeados no
  núcleo da Praia; geometria ancorada a objetos OSM reais.

## Caveats

- Tarifa **sazonal** (época alta/baixa) — a app dá só `pago`, sem distinguir
  época nem limite de permanência (máx. 3h / Sub-Vila 1h).
- Cobertura depende do OSM (parquímetro em falta → falso-negativo).
- Banda ~26 m é aproximação documentada do troço, não a planta oficial.

## Validação

```
python3 dados/validar.py nazare 39.597402 -9.070766
# -> pago (Largo Cândido dos Reis, núcleo da Praia)
```

## Reproduzir

```
python3 dados/descarregar_nazare.py
```
