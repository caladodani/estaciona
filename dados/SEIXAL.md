# Seixal — estacionamento pago (slug `seixal`)

Ficheiro: `dados/zonas_seixal.geojson` · Gerador: `dados/descarregar_seixal.py`
(stdlib, reproduzível) · Brutos: `dados/raw/seixal_*.json`.

## Resumo (parques tarifados — sem buffer de eixo)

No Seixal (AML), a investigação **não** encontrou geometria oficial das zonas
pagas de **via pública** (ZEA) e o OSM quase não mapeia parquímetros de rua. Por
isso este ficheiro cobre apenas **parques tarifados reais** (`amenity=parking` +
`fee=yes`), tipicamente **park-and-ride / terminais** (ex.: estações Fertagus).
**Não se aplica buffer por eixo de rua** (não há parquímetros de via mapeados) —
só **polígonos reais** de parques.

## Fonte

- **OpenStreetMap / Overpass** (ODbL): parques `amenity=parking` + `fee=yes`
  (ways e relations) dentro do bbox do concelho. `access` em
  `private/no/permit/customers/military` → `categoria=outro` (não conta como
  pago de uso geral).

## Licença

Geometria © colaboradores do **OpenStreetMap**, sob **ODbL**.

## Porque não há polígonos oficiais utilizáveis

- **dados.gov.pt**: 0 datasets de estacionamento do Município do Seixal.
- **SIG municipal ArcGIS** (`sig.cm-seixal.pt`): a camada "Estacionamento Seixal"
  (157 polígonos, EPSG:3763) é um **inventário de intervenções/obras** (campos
  LOCAL, N_LUGARES, MOTIVO_INTERVENÇÃO, TITULARIDADE Público/Privado) — **não
  distingue pago/grátis** e inclui bolsas privadas. Usá-la marcaria muito
  estacionamento grátis como pago (over-claim) → **rejeitada**. A camada
  "Estacionamento Especial" são **pontos** de sinalização (deficientes, cargas),
  não zonas pagas.
- **TML "Estacionamento amL"** (OGC API): pontos de parques, não polígonos de via
  paga → descartado .

## Método: SÓ POLÍGONOS REAIS DE PARQUE

Não há passo de buffer de eixo (sem parquímetros de via mapeados). Cada parque
`fee=yes` entra como o seu **polígono real** do OSM; `access` restrito → `outro`.

## Contagem

- **10 features** (todas `Polygon`/`MultiPolygon`, WGS84 lon/lat 2D):
  - **9 `pago`** (parques tarifados, ex.: park-and-ride Fertagus F4);
  - **1 `outro`** (parque com `access` restrito).
- 0 features fora do concelho do Seixal.

## Confiança: **média (o que afirma), baixa (cobertura de via)**

- Os parques `fee=yes` são geometria real do OSM — fiáveis.
- **Não cobre** estacionamento pago de **via pública** (ZEA): o OSM não o mapeia
  e a fonte oficial não distingue pago de grátis. Prefere-se não marcar via paga
  sem prova (evita over-claim) — pontos de rua devolvem **livre**.

## Caveats

- Cobertura de via paga **em falta** por ausência de dados fiáveis — falso-
  negativo assumido e documentado, não over-claim.
- Tarifa/horário dos parques nem sempre constam do OSM (`null`/`24/7` conforme a
  tag); a app dá só `pago`/`outro`.

## Validação

```
python3 dados/validar.py seixal 38.609413 -9.102445
# -> pago (parque tarifado F4 / Fertagus)
```

## Reproduzir

```
python3 dados/descarregar_seixal.py
```
