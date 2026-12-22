# Zonas de estacionamento — Marinha Grande

Ficheiro gerado: `dados/zonas_marinha_grande.geojson`
Script: `dados/descarregar_marinha_grande.py`
Data desta recolha: 2026-06-25

## Resumo

| Métrica | Valor |
|---|---|
| Total de features | 253 |
| Categoria `pago` | 252 |
| Categoria `outro` (acesso privado) | 1 |
| Categoria `residentes` | 0 |
| — parques/bolsas reais (polígonos OSM) | 11 |
| — troços de "zona azul" de rua (eixo OSM + buffer) | 242 |
| Ruas centrais cobertas | 35 |
| Fonte | OpenStreetMap (Overpass) + operador TUMG/Telpark + Regulamento Municipal (Anexo I, 2011) |
| Sistema de coordenadas | WGS84 lon/lat (igual ao GPS) — sem conversão |
| Confiança | Média |

## O problema corrigido

A **v1** deste dataset só continha os 11 polígonos `amenity=parking` + `fee=yes`
do OSM (faixas *street_side* a poente da igreja + bolsas de superfície). **Não
cobria o estacionamento PAGO na RUA da zona azul central** (à volta da Igreja
Paroquial / Praça Guilherme Stephens), por isso ruas pagas — em particular **ao
pé da igreja** — apareciam como grátis na app, como foi reportado.

A **v2** acrescenta a zona azul central como troços de rua bufferizados (29
ruas). A **v3** (2026-06-25) adiciona 6 ruas do Anexo I do Regulamento Municipal
2011 que faltavam (35 ruas no total, +52 troços).

## Regulamento Municipal — Arruamentos Oficiais (Anexo I, 2011)

Fonte: PDF TUMG (julho 2011), obtido em 2026-06-25.
Total oficial: **573 lugares** em 16 arruamentos/locais.

| Arruamento (designação no regulamento) | Lugares | OSM | Coberto |
|---|---|---|---|
| Av. Victor Gallo | 90 | Avenida Vitor Gallo | ✓ |
| Av. Liberdade | 77 | Avenida da Liberdade | ✓ (v3) |
| Parque da Cerca | 132 | — (sem name= no OSM) | ⚠ provável nos 11 parques OSM |
| R. Marquês de Pombal | 53 | Rua Marquês de Pombal | ✓ |
| Tv. Marquês de Pombal (Café Cristal) | 27 | Travessa Marquês de Pombal | ✓ (v3) |
| Lg. DGCI | 52 | — (não mapeado no OSM) | ✗ |
| R. 9 de Abril | 23 | Rua 9 de Abril | ✓ |
| R. Dr. Rui Couceiro Neto Silva | 19 | Rua Rui Couceiro Neto da Silva | ✓ (v3) |
| Largo Ilídio de Carvalho | 18 | Largo Ilídio de Carvalho | ✓ |
| Av. D. Dinis | 16 | Avenida Dom Dinis | ✓ |
| R. Infante D. Henrique | 15 | Rua Infante Dom Henrique | ✓ (v3) |
| R. Joaquim Carvalho de Oliveira | 12 | Rua Joaquim Carvalho de Oliveira | ✓ (v3) |
| R. Joaquim Matias | 11 | — (não encontrada no OSM bbox) | ✗ |
| Lg. N.ª Sr.ª do Rosário da Marinha Grande | 10 | Largo Nossa Senhora do Rosário da Marinha | ✓ |
| R. Portas Verdes | 11 | — (não encontrada no OSM bbox) | ✗ |
| Tv. Joaquim Matias | 7 | Travessa Joaquim Matias Sobrinho | ✓ (v3) |
| **Total** | **573** | | |

**Não confirmados no OSM** (89 lugares em falta do mapa):
- **Lg. DGCI** (52 lugares): provavelmente área junto ao edifício da Autoridade Tributária; sem via mapeada com esse nome.
- **R. Joaquim Matias** (11 lugares): distinta da *Travessa* Joaquim Matias; não encontrada no OSM bbox.
- **R. Portas Verdes** (11 lugares): não encontrada no OSM bbox.
- **Parque da Cerca** (132 lugares): parque de superfície; possivelmente um dos 11 polígonos OSM sem `name=`.

## Tarifário oficial (Anexo III, Regulamento 2011 — confirmado TUMG/Telpark 2026)

| Fracção | Duração | Preço |
|---|---|---|
| 1.ª fracção | 15 min | 0,15 € |
| | 30 min | 0,20 € |
| | 45 min | 0,30 € |
| | 60 min | 0,40 € |
| 2.ª fracção | 75 min | 0,55 € |
| | 90 min | 0,70 € |
| | 105 min | 0,85 € |
| | 120 min | 1,00 € |
| 3.ª fracção | 135 min | 1,20 € |
| | 150 min | 1,40 € |
| | 165 min | 1,60 € |
| | 180 (máx.) | 1,80 € |

Tarifa média: ~0,60 €/h.

## Horário de funcionamento (confirmado Telpark 2026)

| Dia | Horário |
|---|---|
| Segunda a Sexta | 07:00–18:30 |
| Sábado | 08:00–13:00 |
| Domingo / Feriados | **gratuito** |

## Meios de pagamento

Parquímetro · Via Verde · Telpark (app).

## Fontes

### Regulamento Municipal (PDF obtido em 2026-06-25)

- TUMG PDF: `https://www.tumg.pt/wp-content/uploads/2024/06/REGULAMENTO-MUNICIPAL-ESTACIONAMENTO_v_01JUL2011.pdf`
- Aprovado em reunião de Câmara de 23-12-2010, sessão de Assembleia de 25-02-2011, em vigor desde 01-07-2011.
- **Regulamento inalterado desde 2011** (confirmado pela TUMG — ver `tumg.pt/servicos/estacionamento`).

### TUMG (operador)

- <https://www.tumg.pt/servicos/estacionamento/> — confirma 573 lugares, meios de pagamento.

### Telpark (app de pagamento)

- <https://www.telpark.com/en/cities/marinha-grande-2/> — confirma tarifa e horário.

### Fonte usada: OSM (Overpass) + buffer das vias centrais

**(1) Parques/bolsas pagos (11 polígonos reais).** Query no limite
administrativo, usados tal como estão (o `access=private` → `outro`):

```
area["name"="Marinha Grande"]["admin_level"~"7|8"];
way/relation["amenity"="parking"]["fee"="yes"](area);
out tags geom;
```

**(2) Zona azul de rua (242 troços bufferizados).** Como o OSM não mapeia as
~573 vagas como polígonos, vai-se buscar a **geometria das vias do centro** (por
*bbox* à volta da igreja, porque a *area-lookup* faz timeout), filtra-se por uma
**lista curada de 35 arruamentos** (v3: reconciliada com o Anexo I do
Regulamento) e aplica-se um **buffer de 22 m** a cada eixo de via.
Cada aresta só é bufferizada se o seu ponto médio cair no **CORE**
(caixa à volta da igreja + Av. da Liberdade a sul), para que a mancha paga
fique colada ao núcleo e não escorra para a periferia.

```
way["highway"]["name"](39.7460,-8.9360,39.7530,-8.9270);
out tags geom;
```

JSON cru guardado em `dados/raw/marinha_grande_overpass.json` (parques) e
`dados/raw/marinha_grande_vias_centro.json` (vias do centro).

### Ruas centrais cobertas (35)

Núcleo cívico imediato à igreja matriz e eixos centrais do Regulamento 2011:
Praça Guilherme Stephens, Largo Nossa Senhora do Rosário da Marinha,
Largo 5 de Outubro, Largo Ilídio de Carvalho, Largo do Albuquerque,
Largo da Alegria, Rua da Alegria, Avenida 1º de Maio, Avenida José Gregório,
Avenida Dom Dinis, Avenida Vitor Gallo, Avenida da Liberdade,
Rua Diogo Stephens, Rua Doutor Pedro Viana, Rua Vieira de Leiria,
Rua Marquês de Pombal, Travessa Marquês de Pombal,
Rua Alexandre Herculano, Rua Luís de Camões, Rua Comendador Santos Barosa,
Rua da Restauração, Rua das Flores, Rua de Santo António, Rua Pereira Crespo,
Rua Dom João Pereira Venâncio, Rua Professor Doutor Virgílio de Morais,
Rua 25 de Abril, Rua 9 de Abril, Rua António Lopes de Almeida,
Rua Machado dos Santos, Rua José Ferreira Custódio Júnior,
Rua Infante Dom Henrique, Rua Rui Couceiro Neto da Silva,
Rua Joaquim Carvalho de Oliveira, Travessa Joaquim Matias Sobrinho.

## Mapeamento para o esquema da app

| Campo | Parques (OSM) | Troços zona azul (buffer) |
|---|---|---|
| `id` | `osm-<tipo>-<id>` | `osm-way-<id>-buf<k>` |
| `tarifa` | `charge`/`fee:amount` (≈null) | tarifa oficial TUMG/Telpark |
| `horario` | `opening_hours` (≈null) | horário oficial TUMG/Telpark |
| `tipo` | `street_side`/`surface` | "zona azul (estacionamento de rua)" |
| `produto` | `name` do parque | nome da rua |
| `categoria` | `pago` / `private→outro` | `pago` |

Tarifa (Telpark): 15 min 0,15 € … 3 h (máx.) 1,80 € (~0,60 €/h).
Horário (Telpark): Seg–Sex 07:00–18:30; Sáb 08:00–13:00; Dom/feriados grátis.

## Validação

```
python3 dados/validar.py marinha_grande 39.7507548 -8.9309734   # igreja → pago
python3 dados/validar.py marinha_grande 39.7467 -8.9316         # Av. da Liberdade → pago
```

| Ponto | Resultado |
|---|---|
| Igreja Paroquial (39.7507548, -8.9309734) | **pago** ✓ |
| Praça Guilherme Stephens (39.7505, -8.9298) | **pago** ✓ |
| Rua Marquês de Pombal junto à igreja (39.75045, -8.9306) | **pago** ✓ |
| Avenida da Liberdade (39.7467, -8.9316) | **pago** ✓ |
| Periferia norte (39.7600, -8.9100) | livre ✓ |
| Periferia sul (39.7420, -8.9300) | livre ✓ |

Extensão total da mancha paga: ~760 m (N-S) × ~650 m (E-O), centrada na igreja,
com extensão sul para cobrir a Av. da Liberdade.

## Caveats / limitações

- **89 lugares do Regulamento não mapeados no OSM.** Lg. DGCI (52), R. Portas Verdes (11),
  R. Joaquim Matias (11), mais Parque da Cerca (132 — provavelmente nos 11 parques OSM).
  Para fechar: obter o mapa da planta (Anexo II do Regulamento) ou contactar TUMG.
- **Buffer ≠ lugares reais.** O buffer de 22 m à volta do eixo da via aproxima a
  faixa de estacionamento; não distingue lados com/sem lugares nem trechos sem vagas.
- **Tarifa/horário** são do operador (TUMG/Telpark), fiáveis, confirmados em 2026-06-25.
  O Regulamento de 2011 não foi alterado desde então.
- **1 zona `outro`** (`access=private`, parque do "Anibal", 45 €/mês) incluída
  mas marcada como não-pública.
- **0 zonas `residentes`** identificadas.
- Dados OSM sob licença **ODbL**; mantidos por voluntários, podem estar incompletos.

## Reproduzir

```bash
python3 dados/descarregar_marinha_grande.py
```

(Script usa cache `dados/raw/` se existir. Para forçar re-fetch, apagar os ficheiros raw.)
