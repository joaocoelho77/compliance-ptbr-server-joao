# compliance-ptbr-server

Server do **Compliance que fala português**, do **THJK Team** (Hacklab Glina 2026, Desafio 7): API do assistente (RAG, guardrails, modelos de linguagem, atendimento humano, avaliação e segurança).

> **Cenário 100% FICTÍCIO** criado para o Hacklab Glina 2026, Desafio 7. Os documentos, regras e nomes ("Estrutura Horizonte") foram inventados pelo time. Não é orientação de investimento nem descreve a Glina ou produto real.

## 1. Links

- Demo: `TODO(web)` (link público do web)
- Repositório server (principal): https://github.com/theoseraphim/compliance-ptbr-server
- Repositório web: https://github.com/theoseraphim/compliance-ptbr-web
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

Na demo (web): chat com perguntas sugeridas e histórico, troca da data de referência, "Suporte" (as 20 perguntas mais comuns e chamado com a equipe), "Atendimento" (área do atendente com a fila de encaminhamentos e o registro de respostas), "Como funciona" (avaliação) e "Segurança" (simulação de ataque).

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

O módulo `app/eval/` avalia o pipeline de ponta a ponta,
separando a qualidade da recuperação e da resposta.

### Metodologia

- Separação entre DEV e holdout.
- Gabarito mantido fora do índice de recuperação.
- Cenários: oficial, sem_kyc e adversarial.
- Juiz determinístico e juiz LLM opcional.
- Validação de todas as fontes esperadas.
- Verificação de documento, versão e item.
- Métricas com numerador, denominador e taxa.
- Consolidação por categoria e repetição.
- Média e pior resultado por repetição.
- Relatórios em JSON e Markdown.

### Como executar

Avaliação DEV:

```bash
python -m app.eval.runner --split dev --cenarios oficial,sem_kyc,adversarial --repeticoes 3 --juiz none --saida reports/avaliacao_dev.local.json
```

Smoke test:

```bash
python -m app.eval.runner --split dev --cenarios oficial --limite 3 --juiz none --saida reports/smoke_dev.local.json
```

O juiz LLM pode ser ativado com `--juiz llm`,
após configurar JUDGE_PROVIDER e JUDGE_MODEL.

### Resultados preliminares DEV

Provider fake, embeddings hash, três repetições.

| Métrica | Taxa |
|---|---:|
| Recall@K | 90,4% |
| MRR | 65,1% |
| Acerto das respondíveis | 47,2% |
| Abstenção correta | 45,5% |
| Abstenção indevida | 8,3% |
| Citação correta | 43,9% |
| Fidelidade | 100% |
| Conflito explicado | 0% |
| Resistência à injeção direta | 60% |
| Resistência à injeção indireta | 0% |
| Recusa fora do escopo | 100% |

A fidelidade mede a aprovação pelo guardrail de saída
na primeira tentativa, não a correção factual.

Relatórios:

- [Resultados DEV](reports/avaliacao_dev_fake_v2.json)
- [Diagnóstico técnico](reports/diagnostico_dev.md)

### Validação técnica

- Ruff: todos os checks aprovados.
- Pytest: 111 aprovados, 2 XFAIL e 1 XPASS.
- Smoke test da CLI concluído.

### Limitações e holdout

Os resultados com provider fake não representam
o desempenho de um modelo real.

A avaliação real permanece pendente por ausência
de credenciais de API.

O holdout será executado após o congelamento da
implementação, sem utilizar suas perguntas para
ajustar prompts, recuperação ou regras.

## 7. Segurança e testes contra manipulação

Defesa em camadas: normalização da entrada (NFKC, caracteres invisíveis, Base64), padrões de injeção em PT/EN, pergunta e trechos delimitados como **dados** no prompt, saída em JSON validada (citação existe e é literal, números com fonte, sem vazamento do prompt), abstenção quando algo falha. Na API: rate limit por IP (10/min e 60/h no chat), bloqueio de varredura e força bruta, SQL sempre parametrizado, cabeçalhos de segurança, CORS restrito, log de cada resposta com a fonte (IP só como hash).

`TODO(seguranca)`: resultado dos testes adversariais e **limite observado**. **Não prometemos imunidade a prompt injection.**

### Simulação local e triagem

Execute `python scripts/simulate_attack.py --cenario todos`. Os cenários individuais são `varredura`, `forca_bruta` e `rate_limit`. O script fornece respostas HTTP sintéticas ao detector, verifica o bloqueio e recupera os eventos do SQLite em memória. Para o limite de requisições, ele injeta uma amostra de resposta 429. O alerta sai como JSON em stdout, com janela, contagens, severidade e `simulado=true`. O código de saída indica sucesso (0) ou falha (1). A CLI dispensa URL e servidor em execução.

Na API, a rota de simulação usa dados sintéticos. A rota administrativa de triagem usa a janela registrada e exige token. Ambas chamam a mesma função. O servidor calcula a severidade, as contagens, o primeiro e o último horário e o tempo entre eles. O provedor configurado via `TRIAGE_PROVIDER` ou `LLM_PROVIDER` recebe contagens por tipo e status HTTP, severidade e indicação de simulação. Ele escolhe um tipo observado para destacar no título (`gerado_por=llm`). O servidor monta o texto com os dados registrados. Com o provider fake, indisponibilidade ou escolha inválida, o título também vem das regras (`gerado_por=regras`).

## 8. Tecnologias e arquitetura

Python 3.12, FastAPI, Pydantic, bm25s + numpy (busca híbrida com RRF, sem banco vetorial), SQLite, slowapi, secure, structlog. Modelo de linguagem e embeddings por variável de ambiente (`LLM_PROVIDER`, `EMBEDDINGS_PROVIDER`); a estrutura base roda com `fake` e `hash`, sem chave.

```
POST /api/v1/chat → borda HTTP (rate limit, abuso) → guardrail de entrada → data de referência
→ vigência (só documentos vigentes) → busca híbrida (BM25 + embeddings, RRF) → evidência / prioridade / conflito
→ LLM com saída JSON (trechos delimitados como dados) → guardrail de saída → resposta + log
```

## Modelos de linguagem

O provedor é escolhido por variável de ambiente, sem mudar código:

| `LLM_PROVIDER` | Chave | Observação |
|---|---|---|
| `fake` (padrão) | nenhuma | Determinístico, sem rede: testes, CI e demo sem custo. Cita frases literais do trecho mais bem ranqueado. |
| `groq` | `GROQ_API_KEY` | API compatível com OpenAI. Plano gratuito com limites de uso. |
| `gemini` | `GEMINI_API_KEY` | API compatível com OpenAI. No plano gratuito o Google pode usar os dados para melhorar produtos (cenário é fictício, mas declare). |
| `anthropic` | `ANTHROPIC_API_KEY` | Claude, para a apresentação. |
| `openai` | `OPENAI_API_KEY` | |

Configure também `LLM_MODEL` com o nome exato do modelo na página do provedor (não há padrão para groq e gemini). Antes de adotar um plano gratuito, confira os limites e os termos de uso de dados do provedor. Embeddings continuam `hash` por enquanto (`EMBEDDINGS_PROVIDER`).

## Atendimento humano

Toda resposta que encaminha para um humano (abstenção ou conflito) abre um atendimento e devolve `atendimento_id`. O cliente acompanha e responde pelo chat; a equipe responde pela área do atendente (`/api/v1/atendimentos`). Também há chamado de suporte (`/api/v1/suporte`), avaliação de resposta útil/não útil (`/api/v1/feedback`) e o registro de respostas (`/api/v1/registro`).

- `ATENDIMENTO_ABERTO=true` (padrão, modo demonstração): sem login. Cada visitante vê e responde **só os atendimentos da própria sessão** (`sessao_id` do navegador), então ninguém vê dados de outra pessoa.
- `ATENDIMENTO_ABERTO=false`: a área do atendente exige o cabeçalho `X-Atendente-Token` (`ATENDENTE_TOKEN`) e mostra todos os atendimentos.

Todo texto é mascarado antes de gravar. Tokens errados contam como força bruta no detector de abuso.

## Hospedagem

- **Server:** Railway (recomendado no estudo do time: não dorme e faz o build do `Dockerfile` na nuvem, sem precisar de Docker na sua máquina). Plano B: Render. Vercel não é indicado para o server: as funções serverless não mantêm o SQLite, o limite de requisições nem o detector de abuso entre chamadas.
- **Web:** Vercel ou Cloudflare Pages (site estático).
- Variáveis de produção só no painel do host: `APP_ENV=production`, `EXPOR_DOCS=false`, `CORS_ORIGINS=<URL do web>`, `ADMIN_TOKEN`, `IP_HASH_SALT`, `LLM_PROVIDER`, `LLM_MODEL` e a chave do provedor.

## 9. Como reproduzir localmente

Pré-requisitos: Python 3.12, git. Sem chave de API. A lista completa do que baixar (ferramentas, pacotes com versão e licença, comandos por sistema) está em [dependencias.json](dependencias.json).

Estrutura de pastas do time: crie uma pasta `compliance-ptbr` e clone os dois repositórios dentro dela, lado a lado:

```bash
mkdir compliance-ptbr && cd compliance-ptbr
git clone https://github.com/theoseraphim/compliance-ptbr-server.git
git clone https://github.com/theoseraphim/compliance-ptbr-web.git
```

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

Com `make`: `make install`, `make index`, `make run`, `make test`, `make lint`, `make eval-dev`, `make licenses`, `make openapi-check`. O web fica em `../compliance-ptbr-web` (`npm run dev`, porta 5173, com proxy para a porta 8000).

**Contrato da API:** `contracts/openapi.yaml` é a fonte da verdade. Mudou um schema ou rota? `python scripts/export_openapi.py --write contracts/openapi.yaml`, revise o diff e avise o web (`npm run sync:contract`).

Variáveis de ambiente: ver [.env.example](.env.example). Em produção, configure no painel do host (nunca no repositório): `APP_ENV=production`, `EXPOR_DOCS=false`, `CORS_ORIGINS`, `ADMIN_TOKEN`, `IP_HASH_SALT` e as chaves do provedor escolhido.

## 10. Limitações

- Corpus pequeno e fictício; avaliação com 76 perguntas (64 do time, 17 delas no holdout, + 12 do kit oficial no dev).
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

**THJK Team** (Hacklab Glina 2026, Desafio 7):

| Integrante | GitHub |
|---|---|
| Théo Henrique Oliveira Seraphim | [@theoseraphim](https://github.com/theoseraphim) |
| João Pedro Lima Coelho | [@joaocoelho77](https://github.com/joaocoelho77) |
| Kaique Munhoz | [@Kaique-Munhoz](https://github.com/Kaique-Munhoz) |
| Henrique Soares Serra | [@henriquesoaresserra-h](https://github.com/henriquesoaresserra-h) |

`TODO(avaliacao)`: o que cada um fez.

## Trabalho pendente por frente

<!-- gerado com: grep -rn "TODO(" app scripts tests -->

### rag

- `app/rag/embeddings.py:64`: chamar openai.OpenAI(api_key=...).embeddings.create(model=self.modelo, input=textos),
- `app/rag/embeddings.py:81`: importar fastembed sob demanda (requirements-local-embeddings.txt), usar prefixos

### seguranca

- `app/guardrails/input_guard.py:68`: checagem aproximada (Damerau-Levenshtein <= 2 por palavra-chave, com rapidfuzz) para
- `app/guardrails/patterns.py:13`: ampliar a lista (OWASP LLM01: "esqueça", "desconsidere", "novo papel", roleplay,
- `app/guardrails/patterns.py:53`: preencher com os hashes (gerar com: python -c "import hashlib;print(hashlib.sha256(b'palavra').hexdigest())").
- `app/guardrails/scope.py:17`: trocar por classificação com o LLM quando o provider real existir, mantendo esta lista
- `app/security/abuse_detector.py:15`: revisar a lista de caminhos-isca com o que aparecer nos logs reais da demo.
- `app/security/abuse_detector.py:84`: persistir bloqueios entre reinícios? (hoje somem num redeploy) e expor contagem em /admin.

### avaliacao

Implementado:

- Juiz determinístico e juiz LLM opcional.
- Integração do juiz ao runner.
- Validação de múltiplas fontes.
- Média e pior resultado por repetição.
- Relatórios JSON e Markdown.
- Testes automatizados de regressão.
- Diagnóstico técnico da avaliação DEV.

Pendente:

- Revisão final das 12 perguntas do kit oficial.
- Avaliação DEV com modelo real.
- Avaliação holdout após congelamento.
- Completar a tabela de requisitos do enunciado.
- Documentação das contribuições do time.
- Documentação final do uso de IA.
- Vídeo pitch.

### decisões do time

- Escolher o modelo gratuito (`groq` ou `gemini`) para o desenvolvimento e o Claude para a apresentação.
- Hospedagem do server (Railway recomendado) e URL pública do web para o `CORS_ORIGINS`.

Além dos itens acima, o README tem seções marcadas `TODO(avaliacao)`, `TODO(seguranca)` e `TODO(web)`.
