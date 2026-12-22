# Guarda — Estacionamento Pago

## Resumo

| Campo | Valor |
|---|---|
| Operador | Município da Guarda (gestão direta) |
| Pagamento móvel | EasyPark (protocolo CM Guarda × EasyPark) |
| Regulamento em vigor | Reg. n.º 159/2015 (DR 2.ª série, 01-04-2015) |
| Regulamento em consulta | Novo Reg. Municipal de Trânsito 2026 (consulta pública aprovada em 25-05-2026, **não em vigor**) |
| Features geradas | 78 (0 parques OSM + 78 segmentos de rua) |
| Ruas cobertas | 19 |

---

## Horário da ZDL (Art. 17.º, Reg. 159/2015)

| Período | Seg–Sex | Sábado | Dom / Feriados |
|---|---|---|---|
| Manhã | 08:30 – 12:30 | 08:30 – 12:30 | **Gratuito** |
| Tarde | 14:00 – 19:00 | — | **Gratuito** |
| Fora do horário | Gratuito | Gratuito | Gratuito |

**Permanência máxima:** 200 minutos (Art. 17.º n.º 2).

---

## Tarifa

Os montantes constam do **Regulamento de Taxas e Outras Receitas do Município da Guarda** (Art. 20.º n.º 1 do Reg. 159/2015). Esse regulamento não foi localizado em fonte estruturada acessível — **tarifa exacta desconhecida**.

---

## Delimitação do Centro Histórico / ZDL

**Fonte:** Art. 3.º b) do Regulamento n.º 159/2015.

> "Zona interior à delimitada pela **Rua Comandante Salvador do Nascimento**, **Avenida Monsenhor Mendes do Carmo**, **Avenida dos Bombeiros Voluntários Egitanienses**, **Rua Alves Roçadas**, **Rua Dr. Vasco Borges**, **Rua Soeiro Viegas**, **Rua Dona Maria Luísa Godinho**."

As zonas de duração limitada (ZDL) dentro deste perímetro são "as assinaladas de acordo com o Regulamento de Sinalização de Trânsito" — definidas por sinalização horizontal e vertical, **sem lista de ruas publicada** (Art. 17.º n.º 1).

---

## Ruas cobertas no GeoJSON

Método: buffer de 20 m sobre eixo de via OSM, recortado ao CORE (40.533–40.543 N, 7.264–7.277 W).

### Ruas do perímetro ZDL (Reg. 159/2015)

| Rua | Presença OSM | Nota |
|---|---|---|
| Rua Comandante Salvador de Nascimento | ✓ | Limite oeste |
| Avenida Monsenhor Mendes do Carmo | ✓ | Limite norte |
| Avenida dos Bombeiros Voluntários Egitanienses | ✓ | Limite nordeste |
| Rua Alves Roçadas | ✓ | Limite este |
| Rua Dr. Vasco Borges | ✗ | Não mapeada em OSM |
| Rua Soeiro Viegas | ✓ | Limite sul; entrada Parque da Cerca |
| Rua Dona Maria Luísa Godinho | ✓ | Limite sudoeste |

### Ruas internas confirmadas / principais

| Rua | Fonte | Nota |
|---|---|---|
| Rua Marquês de Pombal | Instagram CM Guarda 2026 | Confirmada paga |
| Praça Luís de Camões | Centro cívico | Largo da Sé (referência) |
| Praça do Município | Centro cívico | Câmara Municipal |
| Rua Dom Miguel de Alarcão | Centro histórico | Junto à Sé |
| Rua Infante Dom Henrique | Centro histórico | — |
| Rua do Comércio | Centro comercial | — |
| Rua Alexandre Herculano | Centro | — |
| Rua Dom Sancho I | Centro | — |
| Rua Dom Dinis | Centro | — |
| Largo de São Vicente | Centro | — |
| Rua da Liberdade | Centro | — |
| Rua Mouzinho de Albuquerque | Centro | — |
| Rua Serpa Pinto | Centro | — |

**Nota:** Avenida Arrais Batista Cera mencionada na mesma publicação Instagram mas **não existe em OSM** com esse nome — omitida.

---

## Parques Cobertos

O Parque da Cerca (parque coberto municipal) tem entrada pela Rua Soeiro Viegas (Art. 30.º do Reg. 159/2015). Sem features OSM `amenity=parking fee=yes` mapeadas — não incluído no GeoJSON (0 parques OSM encontrados).

---

## Situação OSM

- `amenity=parking fee=yes`: 0 no bbox do centro
- `vending=parking_tickets` / `man_made=parking_meter`: 0 no bbox
- Causa provável: mapeamento voluntário esparso, não ausência de estacionamento pago

---

## Confiança

**Média-baixa.** O perímetro da ZDL (Centro Histórico) é confirmado pelo Reg. 159/2015 publicado em DR. As ruas internas são uma aproximação baseada em:
- 1 rua confirmada diretamente (Rua Marquês de Pombal, Instagram)
- Ruas cívicas/comerciais principais do Centro Histórico (presença provável de parquímetros, não verificada individualmente)

A lista exacta de ruas com parquímetros não consta de fonte oficial publicada. Se o Município publicar dados estruturados ou o OSM mapear os parquímetros, re-correr o script captura-os automaticamente.

---

## Fontes

- Regulamento n.º 159/2015: https://dre.pt/dre/detalhe/regulamento/159-2015-66699765 (DR 2.ª série, n.º 65, 01-04-2015)
- Deliberação 25-05-2026: consulta pública do novo regulamento aprovada (não em vigor)
- Instagram CM Guarda (2026): Rua Marquês de Pombal confirmada paga
- EasyPark: protocolo de pagamento móvel CM Guarda × EasyPark
- OSM / Overpass API (ODbL)
