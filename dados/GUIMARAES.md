# Guimarães — Estacionamento Pago

## Fonte e Licença

- **OSM/Overpass** (`overpass-api.de`) — licença [ODbL 1.0](https://opendatacommons.org/licenses/odbl/)
- **GeoJSON oficial off-street** (pontos, NÃO cobre zonas ZEDL):
  https://minhoaccesspoint.eu/dataset/466321b1-52fe-4d85-9de9-deaa0d7187ff/resource/700f9a4e-e4be-46bb-91da-fdc9c2287e7f/download/parques-de-estacionamento-guimaraes.geojson
- Portal municipal: https://sig.cm-guimaraes.pt/dadosabertos
- Regulamento ZEDL (PDF escaneado, não extraível):
  https://www.cm-guimaraes.pt/cmguimaraes/uploads/document/file/16280/0036900380.pdf

## Operador

**VITRUS Ambiente, EM, SA** (empresa municipal de Guimarães)
Sistema ZEDL com 3 zonas cromáticas: verde, vermelha, cinzenta.

## Horário

- Segunda a sexta: **08:30–19:30**
- Sábado: **08:30–12:30**
- Domingos e feriados: **gratuito sem limite de tempo**

## Tarifas

### Via pública (ZEDL — zonas cromáticas)

| Zona     | Tarifa      |
|----------|-------------|
| Verde    | €0.60/hora  |
| Vermelha | €0.80/hora  |
| Cinzenta | €1.00/hora  |

### Parques subterrâneos/superfície (6 parques, 1157 lugares)

| Tarifa   | Parques                                         | Preço                                    |
|----------|-------------------------------------------------|------------------------------------------|
| Tarifa 1 | Plataforma das Artes, Condessa Mumadona, Vila Flor | €0.20 primeiros 15 min + €0.15/15 min |
| Tarifa 2 | Central Estádio, Mercado Municipal, Camões      | €0.20 primeiros 15 min + €0.10/15 min   |

Parque Camões: **primeiras 2 horas gratuitas**.

Via Verde Estacionar disponível.

## Confiança dos Dados

**Média-baixa.** Dados de voluntários (OSM, ODbL), não oficiais.

- 14 parquímetros mapeados no OSM, todos no centro histórico (bbox apertada)
- 6 parques off-street com amenity=parking fee=yes
- Zonas cromáticas (verde/vermelha/cinzenta) por rua **não** constam de forma
  estruturada no OSM — todos os parquímetros ficaram com zona=desconhecida
- O centro histórico de Guimarães é Património Mundial UNESCO; a densidade de
  estacionamento pago é alta, mas pode faltar cobertura nas bordas do ZEDL

## Features Geradas

| Tipo                          | Quantidade |
|-------------------------------|------------|
| Parques fee=yes (OSM polygon) | 6          |
| Troços ZEDL (buffer eixo rua) | 43         |
| **Total**                     | **49**     |

### Ruas com parquímetro detetadas via OSM

| Rua                                         | Parquímetros |
|---------------------------------------------|:------------:|
| Avenida Alberto Sampaio                     | 2            |
| Avenida dos Combatentes da Grande Guerra    | 2            |
| Largo António Leite de Carvalho             | 1            |
| Largo Condessa do Juncal                    | 1            |
| Largo Martins Sarmento                      | 1            |
| Largo da Misericórdia                       | 1            |
| Rua Abade de Tagilde                        | 2            |
| Rua Doutor José Sampaio                     | 2            |
| Rua da Rainha Dona Maria II                 | 1            |
| Rua de São Francisco                        | 1            |

## Ficheiros

- Script: `dados/descarregar_guimaraes.py`
- GeoJSON: `dados/zonas_guimaraes.geojson`
- Raw OSM: `dados/raw/guimaraes_overpass.json` (95 KB)
- Raw vias: `dados/raw/guimaraes_vias_centro.json` (591 KB)

## Método

Buffer por eixo de rua (BUFFER_M=13 m, SNAP_M=28 m, ALCANCE_M=60 m).
Cada parquímetro associa-se à via highway+name mais próxima dentro de 28 m.
O eixo da via é bufferizado com semi-largura 13 m apenas no troço a 60 m
do parquímetro, evitando pintar ruas inteiras e não escorrendo para as
perpendiculares. Polígonos reais dos parques off-street usados como estão.
