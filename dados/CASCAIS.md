# Cascais — Zonas de Estacionamento Tarifado

## Fonte

- **Portal Dados Abertos de Cascais (CKAN)** — dataset "Zonas de Parqueamento Tarifado"
  - Licença: CC Zero
  - Maintainer: `ver o portal`
  - GeoJSON URL descoberto dinamicamente via API CKAN (`package_search`)
  - Script: `dados/descarregar_cascais.py`
- **Regulamento**: Regulamento n.º 777/2018 (DR 2ª série, 16 nov 2018), atualizado por
  regulamento publicado em nov/2023 (2s/2023/217)
- **Operador**: Cascais Próxima / MobiCascais

## Confiança: **alta**

- GeoJSON oficial municipal, CC0, polígonos reais georreferenciados em WGS84.
- Última atualização no portal: 2026-06-24 (verificado em 2026-06-25).
- Dados locais (raw) confirmados idênticos ao portal nessa data.
- Tarifas confirmadas via regulamento publicado no Diário da República.

## Estrutura das Zonas

70 zonas tarifadas divididas por 5 eixos:

| Eixo | Zonas | Procura | Tipologia |
|------|-------|---------|-----------|
| Vermelho | 22 | Muito elevada | Núcleo histórico / máx. 4h |
| Amarelo | 20 | Média | Máx. 11–17h (longa duração) |
| Laranja | 18 | Elevada | Máx. 4h |
| Azul | 8 | Sazonal | Praias — ver nota |
| Verde | 2 | Moderada | Máx. 4h |

## Tarifário (por 15 min / hora)

Fonte: Regulamento Específico (2023), tabela de taxas.

| Período | Eixo Vermelho | Eixo Laranja | Eixo Amarelo | Eixo Verde/Azul |
|---------|--------------|-------------|-------------|-----------------|
| 15 min | 0,60 € | 0,45 € | 0,40 € | 0,10 € |
| 1h | 1,80 € | 1,00 € | 0,90 € | 0,40 € |
| 2h | 3,60 € | 2,00 € | 1,80 € | 0,80 € |
| 4h (máx. VM/L/VD) | 7,20 € | 4,00 € | 3,60 € | 1,00 €* |

*Eixo Azul: valor máximo diário (época alta).

## Eixo Azul — Regime Sazonal

- **Maio–Outubro (época alta)**: aplica tarifa de Eixo Laranja.
- **Novembro–Abril (época baixa)**: aplica tarifa de Eixo Verde (gratuito para residentes com Cartão Viver Cascais).

## Horários de Cobrança

| Eixo | Horário típico |
|------|---------------|
| Vermelho | Todos os dias 09h–22h, máx. 4h |
| Laranja | 2ª–Sáb 09h–20h ou todos os dias 09h–22h, máx. 4h |
| Amarelo | Todos os dias 09h–20h ou 09h–22h, máx. 11–17h |
| Azul | Todos os dias 09h–20h (época alta) |
| Verde | 2ª–6ª 09h–20h, máx. 4h |

Alguns eixos Laranja/Amarelo junto a restauração: `todos os dias 09h–02h, máx. 4h`.

## Benefícios Residentes — Cartão Viver Cascais

A partir de 2025-01-01 (Resolução CM Cascais):
- **180 min/dia gratuitos** em ZEDL (exceto Eixo Vermelho) — anteriormente eram 100 min.
- **Eixo Azul época baixa (Nov–Abr)**: gratuito todo o dia (bilhete diário cumulativo).
- **Eixo Vermelho**: pago para residentes (sem isenção).
- Ativação via app MobiCascais; veículo deve estar registado em nome do beneficiário.
- Subscrição em viver.cascais.pt; requer comprovativo de domicílio fiscal.

## Taxa de Excesso de Tempo

- Pagamento pontual: **8,80 €** (taxa, não coima — arquiva o processo).
- Incumprimento do prazo: contra-ordenação de **30 €**.

## Mensalidades para Trabalhadores (2025)

| Modalidade | Eixo Verde | Eixo Amarelo | Eixo Laranja |
|-----------|-----------|-------------|-------------|
| Dias úteis | 20 € | 40 € | 60 € |
| Todos os dias | 25 € | 45 € | 70 € |

*Eixo Vermelho não disponível para título mensal de trabalhador.*

## Parques Cobertos Municipais (MobiCascais)

| Parque | Morada | Horário |
|--------|--------|---------|
| Carcavelos | Av. Ten. Cor. Melo Antunes, 2775-806 | 24h/7 |
| Cascais Center | R. D. Francisco de Avilez, 2750-141 | Jun–Set: 2ª–5ª 08h–22h, 6ª–Dom 08h–02h |
| Parque Marechal Carmona | Av. da República 389, 2750-475 | 24h/7 |
| Hipódromo Manoel Possolo | Av. da República, Cascais | 24h/7 |

Aceitam numerário, multibanco e avenças.
Os parques cobertos **não estão incluídos** nos 180 min gratuitos de residentes.

## Ressalvas

- GeoJSON contém apenas polígonos de zonas tarifadas de rua; não inclui parques cobertos.
- Algumas zonas têm `description` vazia no GeoJSON — horário inferido pelo eixo.
- Tarifas sem aumento previsto em 2025 (confirmado por comunicado CM Cascais jan/2025).
- Zona 12 tem eixos mistos (Vermelho, Laranja, Azul, Amarelo): cada polígono no GeoJSON é uma subzona independente com o seu eixo e tarifa próprios.
