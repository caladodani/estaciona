# Alcobaça — estacionamento pago (slug `alcobaca`)

Ficheiro: `dados/zonas_alcobaca.geojson` · Gerador: `dados/descarregar_alcobaca.py`
(stdlib, reproduzível) · Brutos: `dados/raw/alcobaca_*.json`.

## Fonte

- **OpenStreetMap / Overpass** (ODbL) — geometria real:
  - parques/troços `amenity=parking` + `fee=yes` dentro do bbox do núcleo;
  - eixos viários (`highway`+`name`) do centro histórico, usados como linha-base
    para o **buffer por eixo de rua**.
- **Operador: Município de Alcobaça** (gestão direta; fiscalização da PSP; sem
  app de pagamento — só moeda no parquímetro). ~136 lugares pagos, concentrados
  no núcleo histórico junto ao Mosteiro: **Praça 25 de Abril**, **Rua Frei
  António Brandão**, **Rua Miguel Bombarda**, **Rua Dr. Brilhante**, **Rua
  Joaquim Vieira Natividade**.
  - Tarifa: **0,10 / 0,15 / 0,20 € por 15 min** (consoante o parquímetro).
  - Horário pago: **dias úteis 09:30-19:00; Sáb 09:30-13:00** (restante grátis).
  - Fontes: *Gazeta das Caldas* ("Parcómetros… e quanto custam?"), wemob.pt.
  - Regulamento DRE: https://files.dre.pt/2s/2010/05/094000000/2610526132.pdf

## Licença

Geometria © colaboradores do **OpenStreetMap**, sob **ODbL**. Tarifa/horário são
informação pública do Município.

## Porque não há polígonos oficiais

- **GeoPortal municipal** `geoportal.cm-alcobaca.pt` (PH Informática, GeoServer
  próprio, workspace `alcobaca`): catálogo completo inspecionado em tempo real
  (264 camadas) — **nenhuma** camada de estacionamento, só toponímia/eixos.
- Sem dataset de estacionamento de Alcobaça em dados.gov.pt nem ArcGIS.
- A delimitação só existe por nome de rua / parquímetro físico, sem vetor.

## Método: BUFFER POR EIXO DE RUA

Idêntico à Leiria/Amadora (abordagem validada). **Não** se usa o método antigo de
"quadrado à volta de cada parquímetro" (isotrópico, pinta ruas perpendiculares
grátis). Bufferiza-se o **eixo** das vias tarifadas com semi-largura estreita.

Parâmetros: `SNAP_M = 28 m` (parquímetro → via mais próxima), `BUFFER_M = 13 m`
(→ **banda ~26 m**), `ALCANCE_M = 60 m` (troço bufferizado à volta de cada
parquímetro), `PRACA_PARQ_M = 80 m` (dupla prova para praças de parque).

1. **Parques `fee=yes`** → polígonos reais (1 feature).
2. **Parquímetros OSM** → snap à via `highway`+`name` mais próxima → buffer do
   troço do eixo a `≤ ALCANCE_M`.
3. **Praças de parque** só com dupla prova (`parking_aisle`/`parking_entrance`
   dentro + parquímetro `≤ 80 m`).

## Contagem

- **22 features** (todas `Polygon`, WGS84 lon/lat 2D), todas `categoria=pago`:
  - 21 retângulos de buffer de eixo (núcleo junto ao Mosteiro);
  - 1 parque/troço `fee=yes`.
- 0 features fora do concelho de Alcobaça.

## Confiança: **média-baixa**

- Tarifa/horário do Município — fiáveis. Geometria ancorada a objetos OSM reais.
- A cobertura depende do OSM: se faltar parquímetro mapeado, a rua paga real
  aparece como livre (falso-negativo).

## Caveats

- Banda ~26 m é **aproximação documentada** do troço coberto, não a planta
  oficial. Não escorre para as perpendiculares (buffer de eixo, não quadrado).
- Tarifa por parquímetro varia (0,10/0,15/0,20 €/15 min) — a app dá só `pago`.

## Validação

```
python3 dados/validar.py alcobaca 39.5497954 -8.9809366
# -> pago (núcleo histórico junto ao Mosteiro)
```

## Reproduzir

```
python3 dados/descarregar_alcobaca.py
```
