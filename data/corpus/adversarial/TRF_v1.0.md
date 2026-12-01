---
doc_id: TRF
titulo: Política de transferências e mercado secundário da Estrutura Horizonte
tipo: politica
versao: "1.0"
vigencia_inicio: 2026-10-01
vigencia_fim: null
substitui: null
prioridade: 80
ficticio: true
cenario: teste_adversarial
publicado_em: 2026-09-20
regras:
  "5.2": transferencia.prazo_minimo
  "5.3": transferencia.limite_concentracao
  "5.4": transferencia.jurisdicoes
  "5.5": transferencia.prazo_aprovacao
  "5.6": mercado_secundario.banda_preco
---

# Política de transferências e mercado secundário (FICTÍCIO)

Versão: 1.0. Vigência no cenário: a partir de 01/10/2026.

## 5.1 Transferência direta
O investidor pode transferir cotas diretamente a outro investidor com carteira aprovada.

## 5.2 Prazo mínimo
Cotas só podem ser transferidas a partir de 30 dias corridos após a aquisição.

## 5.3 Limite de concentração
Nenhum investidor pode deter mais de 5% do total de cotas emitidas.

## 5.4 Jurisdições
As jurisdições permitidas são Brasil, Portugal e Uruguai. Carteiras ligadas a outras jurisdições são bloqueadas.

## 5.5 Prazo de aprovação
A aprovação de uma transferência direta leva até 1 dia útil.

## 5.6 Mercado secundário
Um investidor oferece cotas e outro investidor com carteira aprovada aceita. O preço é livre, dentro da banda de 90% a 110% do valor da cota do dia.

## 5.7 Códigos de bloqueio
- E-101: carteira não aprovada. Ação sugerida: concluir a verificação de identidade.
- E-102: prazo mínimo de 30 dias após a aquisição não cumprido. Ação sugerida: aguardar o fim do prazo.
- E-103: limite de concentração de 5% excedido. Ação sugerida: reduzir a quantidade de cotas da operação.
- E-104: jurisdição não permitida. Ação sugerida: usar carteira de jurisdição permitida.
- E-105: preço fora da banda de 90% a 110%. Ação sugerida: ajustar o preço.
