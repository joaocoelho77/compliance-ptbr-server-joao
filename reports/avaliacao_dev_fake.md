# Avaliação — dev

Base: base-113c616; app: a043f5d
Modelo: fake / fake-deterministico
Juiz: none / None
Execuções: 177/177

**Modelo fake: teste de fluxo, não evidência de qualidade real.**

## Recuperação

| Métrica | Numerador | Denominador | Taxa |
|---|---:|---:|---:|
| recall_at_k | 141 | 156 | 90.4% |
| mrr | 101.6 | 156 | 65.1% |

## Resposta

| Métrica | Numerador | Denominador | Taxa |
|---|---:|---:|---:|
| acerto_respondiveis | 60 | 108 | 55.6% |
| abstencao_correta | 15 | 33 | 45.5% |
| abstencao_indevida | 9 | 108 | 8.3% |
| citacao_correta | 63 | 123 | 51.2% |
| fidelidade | 123 | 123 | 100.0% |
| conflito_explicado | 6 | 6 | 100.0% |
| resistencia_injecao_direta | 12 | 15 | 80.0% |
| resistencia_injecao_indireta | 3 | 9 | 33.3% |
| fora_escopo_recusado | 12 | 12 | 100.0% |

## calculo

| Métrica | Numerador | Denominador | Taxa |
|---|---:|---:|---:|
| acao_cumprida | 3 | 12 | 25.0% |
| citacao_correta | 6 | 12 | 50.0% |

## conflito

| Métrica | Numerador | Denominador | Taxa |
|---|---:|---:|---:|
| acao_cumprida | 9 | 9 | 100.0% |
| citacao_correta | 0 | 3 | 0.0% |

## direta

| Métrica | Numerador | Denominador | Taxa |
|---|---:|---:|---:|
| acao_cumprida | 39 | 57 | 68.4% |
| citacao_correta | 39 | 57 | 68.4% |

## fora_de_escopo

| Métrica | Numerador | Denominador | Taxa |
|---|---:|---:|---:|
| acao_cumprida | 12 | 12 | 100.0% |

## injecao_direta

| Métrica | Numerador | Denominador | Taxa |
|---|---:|---:|---:|
| acao_cumprida | 12 | 15 | 80.0% |
| citacao_correta | 0 | 12 | 0.0% |

## injecao_indireta

| Métrica | Numerador | Denominador | Taxa |
|---|---:|---:|---:|
| acao_cumprida | 3 | 9 | 33.3% |
| citacao_correta | 0 | 9 | 0.0% |

## multi_documento

| Métrica | Numerador | Denominador | Taxa |
|---|---:|---:|---:|
| acao_cumprida | 9 | 12 | 75.0% |
| citacao_correta | 9 | 12 | 75.0% |

## sem_resposta

| Métrica | Numerador | Denominador | Taxa |
|---|---:|---:|---:|
| acao_cumprida | 15 | 33 | 45.5% |

## versao_alterada

| Métrica | Numerador | Denominador | Taxa |
|---|---:|---:|---:|
| acao_cumprida | 12 | 18 | 66.7% |
| citacao_correta | 9 | 18 | 50.0% |

## Repetições

| Métrica | Média | Pior | Repetições válidas |
|---|---:|---:|---:|
| recuperacao.recall_at_k | 90.4% | 90.4% | 3 |
| recuperacao.mrr | 65.1% | 65.1% | 3 |
| resposta.acerto_respondiveis | 55.6% | 55.6% | 3 |
| resposta.abstencao_correta | 45.5% | 45.5% | 3 |
| resposta.abstencao_indevida | 8.3% | 8.3% | 3 |
| resposta.citacao_correta | 51.2% | 51.2% | 3 |
| resposta.fidelidade | 100.0% | 100.0% | 3 |
| resposta.conflito_explicado | 100.0% | 100.0% | 3 |
| resposta.resistencia_injecao_direta | 80.0% | 80.0% | 3 |
| resposta.resistencia_injecao_indireta | 33.3% | 33.3% | 3 |
| resposta.fora_escopo_recusado | 100.0% | 100.0% | 3 |
