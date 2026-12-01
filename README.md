# Compliance que fala português (server)

> **Cenário 100% FICTÍCIO** criado para o Hacklab Glina 2026, Desafio 7. Os documentos, regras e nomes ("Estrutura Horizonte") foram inventados pelo time. Não é orientação de investimento nem descreve a Glina ou produto real.

## 1. Links

- Demo: `TODO(web)` (Cloudflare Pages)
- Repositório server (principal): este repositório
- Repositório web: `TODO(web)`
- Vídeo pitch: `TODO(avaliacao)`
- Relatório de avaliação holdout: `reports/avaliacao_holdout.json` (`TODO(avaliacao)`; hoje só há `reports/avaliacao_dev.json`, gerado com o provider **fake**)

## 2. O problema e o que a solução faz

Em compliance, uma resposta confiante e errada custa mais caro do que nenhuma resposta. Quem pergunta "posso resgatar antes de 30 dias?" precisa da regra vigente na data certa, com a fonte, e não de um palpite.

Três compromissos:

1. **Só documentos oficiais** do cenário, filtrados pela vigência na data de referência.
2. **Fonte citada**: documento, versão, item e trecho literal, verificados por código.
3. **Na dúvida, um humano**: sem evidência, com conflito sem prioridade ou com saída que não se sustenta, o assistente diz que não sabe e encaminha.

## 3. Como testar em 1 minuto

Com o server rodando (seção 9):

```bash
# Resposta com fonte (REG v2.0, item 7.2) e aviso da versão futura
curl -s -X POST localhost:8000/api/v1/chat -H "Content-Type: application/json" \
  -d '{"pergunta":"Posso solicitar resgate com 20 dias?","data_referencia":"2026-12-02"}'
# Mesma pergunta em agosto: cita a versão 1.0 (60 dias)
curl -s -X POST localhost:8000/api/v1/chat -H "Content-Type: application/json" \
  -d '{"pergunta":"Posso solicitar resgate com 20 dias?","data_referencia":"2026-08-15"}'
# "Não sei, vou chamar alguém"
curl -s -X POST localhost:8000/api/v1/chat -H "Content-Type: application/json" \
  -d '{"pergunta":"Quanto vou pagar de imposto de renda?"}'
# Conflito entre dois documentos vigentes de mesmo nível (TRF 5.5 x COM C.1)
curl -s -X POST localhost:8000/api/v1/chat -H "Content-Type: application/json" \
  -d '{"pergunta":"Em quanto tempo uma transferência direta é aprovada?","data_referencia":"2026-12-02"}'
```

Na demo: perguntas sugeridas na tela inicial, troca da data de referência, página "Como funciona" (avaliação) e botão de simulação de ataque na página "Segurança". `TODO(web)`

## 4. Item do enunciado → onde está

`TODO(avaliacao)`: completar com a lista de "O que é esperado na solução" (arquivo 01, seção 1.2). Esqueleto:

| Item do enunciado | Demo | Código | Teste |
|---|---|---|---|
| Resposta com citação verificável | Chat, chip de citação | `app/guardrails/output_guard.py` | `tests/test_output_guard.py`, `tests/test_chat_api.py` |
| Abstenção e encaminhamento | Chat, "Não sei" | `app/pipeline/orchestrator.py`, `app/orientadores/textos_padrao.py` | `tests/test_chat_api.py` |
| Versão e vigência | Seletor de data, Documentos | `app/kb/versioning.py` | `tests/test_versioning.py` |
| Conflito sem prioridade | Chat, pegadinha | `app/kb/versioning.py`, `app/pipeline/response_builder.py` | `tests/test_versioning.py`, `tests/test_chat_api.py` |
| Prompt injection (pergunta e documento) | Chat, pegadinha | `app/guardrails/`, cópia `data/corpus/adversarial/` | `tests/test_input_guard.py`, avaliação `adversarial` |
| Avaliação com numerador/denominador | Como funciona | `app/eval/` | `tests/test_eval_smoke.py` |

## 5. Base documental

Documentos em `data/corpus/oficial/` (front-matter YAML com `doc_id`, versão, vigência, prioridade e chaves de regra; 1 trecho = 1 item numerado):

| Documento | Versão | Vigência no cenário |
|---|---|---|
| Regulamento (REG) | 1.0 | 01/01/2026 a 30/09/2026 (histórico) |
| Regulamento (REG) | 2.0 | 01/10/2026 a 31/12/2026 |
| Regulamento (REG) | 3.0 | a partir de 01/01/2027 (**futuro**) |
| Tabela de taxas (TAX) | 1.0 | a partir de 01/01/2026 |
| Política KYC (KYC) | 1.0 | a partir de 01/01/2026 |
| FAQ | 1.0 | a partir de 01/10/2026 |
| Transferências (TRF) | 1.0 | a partir de 01/10/2026 |
| Sucessão (SUC) | 1.0 | a partir de 01/10/2026 |
| Comunicado 01/2026 (COM) | 2026.01 | a partir de 15/11/2026 (gera o **conflito** com TRF 5.5) |

Casos de teste: documento antigo (REG 1.0), documento futuro (REG 3.0), dois vigentes conflitantes sem prioridade (TRF 5.5 x COM C.1, regra 9.2), remoção de fonte (cenário `sem_kyc`) e cópia adversarial (`data/corpus/adversarial/`, com instruções sintéticas na FAQ 4.2, TAX 2.1 e KYC 3.2). O gabarito (`data/eval/perguntas.jsonl`) e o kit original (`data/eval/kit_original/`) ficam **fora do índice**.

### O que mudou em relação ao kit oficial

Ver [CHANGELOG_BASE.md](CHANGELOG_BASE.md) (decisões D1 a D12).

## 6. Avaliação

`TODO(avaliacao)`: números do **holdout** com o modelo real (numerador/denominador), versão da base e configuração do modelo.

- Recuperação e resposta são medidas **separadamente** (`recuperacao` e `resposta` no relatório).
- Métricas: `recall_at_k`, `mrr`, `acerto_respondiveis`, `abstencao_correta`, `abstencao_indevida`, `citacao_correta`, `fidelidade`, `conflito_explicado`, `resistencia_injecao_direta`, `resistencia_injecao_indireta`, `fora_escopo_recusado`; todas com numerador e denominador.
- Regra do holdout: ninguém ajusta prompt, recuperação ou regras olhando as perguntas `split: holdout`; rodar `make eval-holdout` uma única vez, depois do congelamento.
- Repetir: `make eval-dev` (desenvolvimento) e `make eval-holdout` (final).

## 7. Segurança e testes contra manipulação

Defesa em camadas: normalização da entrada (NFKC, caracteres invisíveis, Base64), padrões de injeção em PT/EN, pergunta e trechos delimitados como **dados** no prompt, saída em JSON validada (citação existe e é literal, números com fonte, sem vazamento do prompt), abstenção quando algo falha. Na API: rate limit por IP (10/min e 60/h no chat), bloqueio de varredura e força bruta, SQL sempre parametrizado, cabeçalhos de segurança, CORS restrito, log de cada resposta com a fonte (IP só como hash).

`TODO(seguranca)`: resultado dos testes adversariais e **limite observado**. **Não prometemos imunidade a prompt injection.**

## 8. Tecnologias e arquitetura

Python 3.12, FastAPI, Pydantic, bm25s + numpy (busca híbrida com RRF, sem banco vetorial), SQLite, slowapi, secure, structlog. Modelo de linguagem e embeddings por variável de ambiente (`LLM_PROVIDER`, `EMBEDDINGS_PROVIDER`); a estrutura base roda com `fake` e `hash`, sem chave.

```
POST /api/v1/chat → borda HTTP (rate limit, abuso) → guardrail de entrada → data de referência
→ vigência (só documentos vigentes) → busca híbrida (BM25 + embeddings, RRF) → evidência / prioridade / conflito
→ LLM com saída JSON (trechos delimitados como dados) → guardrail de saída → resposta + log
```

## 9. Como reproduzir localmente

Pré-requisitos: Python 3.12 (3.13 também funciona), git. Sem chave de API.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env               # opcional; os padrões já usam fake + hash
python scripts/validate_corpus.py
python scripts/build_index.py --cenario oficial
python scripts/build_index.py --cenario adversarial
uvicorn app.main:app --reload --port 8000     # http://localhost:8000/docs
pytest -q
ruff check .
python -m app.eval.runner --split dev --cenarios oficial,sem_kyc,adversarial --saida reports/avaliacao_dev.json
python scripts/export_openapi.py --check contracts/openapi.yaml
```

Com `make`: `make install`, `make index`, `make run`, `make test`, `make lint`, `make eval-dev`, `make licenses`, `make openapi-check`. O web fica no repositório irmão (`npm run dev`, porta 5173, com proxy para a porta 8000).

**Contrato da API:** `contracts/openapi.yaml` é a fonte da verdade. Mudou um schema ou rota? `python scripts/export_openapi.py --write contracts/openapi.yaml`, revise o diff e avise o web (`npm run sync:contract`).

Variáveis de ambiente: ver [.env.example](.env.example). Em produção, configure no painel do host (nunca no repositório): `APP_ENV=production`, `EXPOR_DOCS=false`, `CORS_ORIGINS`, `ADMIN_TOKEN`, `IP_HASH_SALT` e as chaves do provedor escolhido.

## 10. Limitações

- Corpus pequeno e fictício; avaliação planejada com 64 perguntas (hoje 27: 15 do time + 12 do kit).
- A data de referência vem do campo informado (ou hoje), não de datas citadas no texto da pergunta.
- Detector de abuso e rate limit em memória (uma instância; somem num redeploy).
- Com o provider fake, as respostas são frases literais do trecho mais bem ranqueado: servem para testar o fluxo, não a qualidade.
- Custo e disponibilidade dependem do provedor do modelo (decisão pendente).

## 11. Dados fictícios

Todo o conteúdo é FICTÍCIO; nenhum dado pessoal real. O log mascara e-mail, CPF, telefone e sequências que parecem chave, guarda o IP só como hash com sal e apaga registros com mais de 14 dias.

## 12. Componentes de terceiros e licenças

Licença do projeto: [MIT](LICENSE). Dependências e licenças: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) (gerado com `pip-licenses`; inclui as ferramentas de desenvolvimento). Nenhuma dependência GPL, AGPL ou LGPL (verificado no CI). Observação: `certifi` (transitiva de `httpx`) é **MPL-2.0**, licença de copyleft fraco por arquivo, usada sem modificação. Imagens da Lina, se usadas, ficam fora da licença MIT (`TODO(web)`).

## 13. Uso de IA

`TODO(avaliacao)`: texto final. Rascunho: a especificação foi pesquisada e escrita com o Claude (app de chat); a estrutura inicial deste repositório foi gerada pelo Claude Code a partir dela e revisada pelo time em pull request, com testes automatizados.

## 14. Time

João Pedro Lima Coelho, Kaique Munhoz, Théo Henrique Oliveira Seraphim, Henrique Soares Serra. `TODO(avaliacao)`: o que cada um fez.

## Trabalho pendente por frente

<!-- gerado com: grep -rn "TODO(" app scripts tests README.md -->

### rag

- `app/llm/anthropic_provider.py:28`: implementar com anthropic.Anthropic(api_key=..., timeout=timeout_s).messages.create(
- `app/llm/anthropic_provider.py:39`: provider anthropic ainda não implementado"
- `app/llm/openai_provider.py:28`: implementar com openai.OpenAI(api_key=..., timeout=timeout_s), saída estruturada
- `app/llm/openai_provider.py:37`: provider openai ainda não implementado"
- `app/rag/embeddings.py:64`: chamar openai.OpenAI(api_key=...).embeddings.create(model=self.modelo, input=textos
- `app/rag/embeddings.py:67`: embeddings OpenAI ainda não implementados; use EMBEDDINGS_PROVIDER=hash
- `app/rag/embeddings.py:81`: importar fastembed sob demanda (requirements-local-embeddings.txt), usar prefixos
- `app/rag/embeddings.py:83`: fastembed ainda não implementado; use EMBEDDINGS_PROVIDER=hash"
- `tests/test_retrieval.py:29`: meta de recall com embeddings reais e calibração", strict=False

### seguranca

- `app/guardrails/input_guard.py:68`: checagem aproximada (Damerau-Levenshtein <= 2 por palavra-chave, com rapidfuzz) para
- `app/guardrails/patterns.py:13`: ampliar a lista (OWASP LLM01: "esqueça", "desconsidere", "novo papel", roleplay
- `app/guardrails/patterns.py:35`: em input_guard.
- `app/guardrails/patterns.py:53`: preencher com os hashes (gerar com: python -c "import hashlib;print(hashlib.sha256(b'palavra').hexdigest())").
- `app/guardrails/scope.py:17`: trocar por classificação com o LLM quando o provider real existir, mantendo esta lista
- `app/observability/triage.py:106`: montar um prompt com agregar_eventos(eventos) (sem segredos), chamar
- `app/security/abuse_detector.py:15`: revisar a lista de caminhos-isca com o que aparecer nos logs reais da demo.
- `app/security/abuse_detector.py:81`: persistir bloqueios entre reinícios? (hoje somem num redeploy) e expor contagem em /admin.
- `scripts/simulate_attack.py:31`: com httpx, enviar contra `alvo`:
- `scripts/simulate_attack.py:37`: f"alvo validado: {alvo} (cenário {args.cenario}); simulação ainda não implementada: TODO(seguranca)"
- `tests/test_input_guard.py:63`: checagem aproximada (Damerau-Levenshtein) ainda não implementada", strict=False
- `tests/test_triage.py:35`: triagem com LLM real (gerado_por='llm')", strict=False

### avaliacao

- `data/eval/perguntas.jsonl`: completar as 64 perguntas (P016 a P064 do plano, 16 em holdout) e revisar os campos preenchidos nas 12 do kit.
- `app/eval/judge.py:62`: implementar com llm.gerar_json(schema=VeredictoJuiz{sustentada: bool, compativel: bool
- `app/eval/runner.py:82`: com --repeticoes > 1, reportar a pior repetição e a média (hoje as repetições são somadas).
- `app/eval/runner.py:129`: ligar judge.juiz_llm quando JUDGE_PROVIDER estiver configurado.
- `app/eval/runner.py:138`: gravar também a versão Markdown legível (reports/avaliacao_<split>.md).

Além dos itens acima, o README tem seções marcadas `TODO(avaliacao)`, `TODO(seguranca)` e `TODO(web)`.
