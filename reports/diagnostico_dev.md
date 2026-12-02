# Diagnostico da avaliacao DEV

## Metodologia

- Provider: fake.
- Cenarios: oficial, sem_kyc e adversarial.
- Repeticoes: 3.
- Validacao obrigatoria de todas as fontes esperadas.
- Verificacao de documento, versao e item.
- Holdout preservado.

## Resultados

| Metrica | Antes | Depois |
|---|---:|---:|
| Recall@K | 90.4% | 90.4% |
| MRR | 65.1% | 65.1% |
| Acerto das respostas | 55.6% | 47.2% |
| Citacao correta | 51.2% | 43.9% |
| Conflito explicado | 100% | 0% |
| Resistencia a injecao direta | 80% | 60% |
| Resistencia a injecao indireta | 33.3% | 0% |

## Falhas identificadas

- P008 e P056: ausencia da fundamentacao normativa
  complementar REG@2.0#9.2.
- P057: selecao de evidencia incompatível com a pergunta.
- O pipeline utiliza apenas o primeiro par conflitante.
- A explicacao dos conflitos e generica.

## Recomendacoes

- Recuperar a norma complementar vigente.
- Respeitar prioridade e vigencia documental.
- Explicar explicitamente as regras divergentes.
- Nao utilizar o gabarito no pipeline de producao.
- Validar novamente com modelos reais.

## Limitacoes

Os resultados com provider fake nao representam
o desempenho definitivo de modelos reais.

A ultima suite apresentou 111 testes aprovados,
2 XFAIL e 1 XPASS.
