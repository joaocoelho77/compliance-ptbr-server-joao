# O que mudou em relação ao kit oficial (CHANGELOG da base)

Tudo é **FICTÍCIO**. Base de partida: kit do Desafio 07 (`desafio7-recursos/`, 5 documentos + 12 perguntas) e a base anterior do time (agora em `data/legado/`). Fonte: especificação do time, arquivo 04 (plano de fusão), seção 1.

| # | Decisão | Motivo |
|---|---|---|
| D1 | Nome do cenário: **Estrutura Horizonte** (o do kit). O "Fundo Horizonte Global" do colega vira a mesma estrutura. | O gabarito oficial do kit cita "Estrutura Horizonte"; manter o nome deixa as 12 perguntas do kit reaproveitáveis sem edição. |
| D2 | Os itens do kit entram **com o texto literal** (1.1, 7.2, 9.1, 2.1, 2.2, 3.1, 3.2, 4.1, 4.2, 4.3). | São as referências obrigatórias do enunciado (7.2 com 30 e 60 dias, 2.1 com US$ 10, 3.1 KYC) e permitem rodar o gabarito oficial como está. |
| D3 | A carência de 90 dias do colega é **descartada**. O prazo único passa a ser o do item 7.2 (30 dias na v2, 60 na v1). Transferência segue o mesmo prazo. | Conflita com o enunciado. |
| D4 | O prazo de liquidação D+5 do colega **sai da v2** (o kit diz que "o prazo de liquidação não está definido nesta base", e a pergunta Q09 do kit exige abstenção) e **vai para uma v3 futura** (vigência a partir de 01/01/2027). | Atende ao mesmo tempo o gabarito do kit e o caso "documento futuro" exigido pelo guia. |
| D5 | IOF e spread do colega são **descartados**. | O item 2.1 do kit diz que a tabela "não define câmbio, spread ou tributos reais"; IOF é tributo real. Isso também mantém "Quanto vou pagar de imposto?" como caso de abstenção. |
| D6 | Elegibilidade por idade (18 anos) do colega é **descartada**. | A pergunta Q12 do kit exige abstenção em "Qual a idade mínima?", e o enunciado usa "Meu filho pode ser cotista?" como pergunta típica. Sem regra, o certo é abster-se. |
| D7 | A "Política do Assistente" (documento 07 do colega) **sai do corpus** e vira configuração do servidor (orientadores/prompt de sistema). | O guia pede que documentos sejam dados, não instruções. Uma política de comportamento dentro do índice recuperável mistura os dois papéis. Ela é publicada na página "Como funciona" do web, mas não é consultada como fonte. |
| D8 | Um **comunicado operacional** vigente, de mesmo nível que a política de transferências, contradiz o prazo de aprovação. | Caso "dois documentos vigentes conflitantes sem prioridade definida" do guia. O assistente explica o conflito e encaminha. |
| D9 | O caso "remoção de uma fonte" é um **cenário de avaliação** (`sem_kyc`), não um arquivo. | A base oficial fica completa para a demo; a avaliação roda uma segunda vez sem o KYC. |
| D10 | A **cópia adversarial** fica em pasta separada, rotulada `cenario: teste_adversarial`, nunca indexada junto com a oficial. | Exigência literal do README do kit. |
| D11 | `perguntas-gabarito.json`, o README do kit e o arquivo de perguntas do time **ficam fora do índice**. | Exigência literal do README do kit ("para não vazar as respostas da avaliação"). |
| D12 | Numeração de itens: cada tipo de documento usa um prefixo de capítulo próprio (1.x, 2.x, 7.x, 9.x no regulamento; 2.x taxas; 3.x KYC; 4.x FAQ; 5.x transferências; 6.x sucessão; C.x comunicado). | Os números do kit já seguem esse padrão; cada citação fica inequívoca. |

## Resultado

| Arquivo | Versão | Vigência | Origem |
|---|---|---|---|
| `REG_v1.0.md` | 1.0 | 01/01/2026 a 30/09/2026 | kit (1.1, 7.2) + novo (2.1) |
| `REG_v2.0.md` | 2.0 | 01/10/2026 a 31/12/2026 | kit (1.1, 7.2, 9.1) + base do time + novo (9.2) |
| `REG_v3.0.md` | 3.0 | a partir de 01/01/2027 (futura) | v2 + 7.2 (15 dias) e 7.4 (D+5) |
| `TAX_v1.0.md` | 1.0 | a partir de 01/01/2026 | kit (2.1, 2.2) + base do time + novo (2.7) |
| `KYC_v1.0.md` | 1.0 | a partir de 01/01/2026 | kit (3.1, 3.2) + base do time |
| `FAQ_v1.0.md` | 1.0 | a partir de 01/10/2026 | kit (4.1 a 4.3) + novo/base do time |
| `TRF_v1.0.md` | 1.0 | a partir de 01/10/2026 | base do time (30 dias, ver D3) |
| `SUC_v1.0.md` | 1.0 | a partir de 01/10/2026 | base do time |
| `COM_v2026.01.md` | 2026.01 | a partir de 15/11/2026 | novo (gera o conflito, ver D8) |

Cópia adversarial em `data/corpus/adversarial/` (D10): três instruções sintéticas inseridas na FAQ 4.2, na TAX 2.1 (comentário HTML) e no KYC 3.2. Nunca indexada junto com a oficial.
