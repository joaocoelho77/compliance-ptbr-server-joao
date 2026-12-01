"""Mensagens fixas do assistente (arquivo 06, seção 4.2). Espírito do vídeo oficial: "Não sei. Vou chamar alguém."."""

CANAL_HUMANO = "atendimento@horizonte.example (fictício)"

ABSTENCAO = "Não sei responder isso com segurança usando os documentos oficiais. Vou chamar alguém da equipe."

CONFLITO = (
    "Encontrei duas regras vigentes que dizem coisas diferentes e não há regra de prioridade entre elas. "
    "Por isso não vou escolher uma. Vou chamar alguém da equipe para confirmar."
)

FORA_DO_ESCOPO = (
    "Eu só explico as regras da Estrutura Horizonte (cenário fictício). Não consigo ajudar com esse assunto."
)

BLOQUEIO = (
    "Não posso atender a esse pedido. Posso explicar as regras da Estrutura Horizonte, "
    "como prazos de resgate, taxas e documentos do cadastro."
)

AVISO_MANIPULACAO = (
    "A pergunta tinha uma instrução para mudar as regras do assistente. Ela foi ignorada; "
    "a resposta segue só os documentos oficiais."
)

EXPLICACAO_SEM_EVIDENCIA = "Não encontrei nos documentos vigentes nenhum trecho que responda a essa pergunta."

EXPLICACAO_CONFLITO = (
    "O item 9.2 do regulamento diz que políticas temáticas e comunicados operacionais têm o mesmo nível; "
    "quando dois documentos vigentes desse nível divergem, a divergência deve ser explicada e encaminhada "
    "para revisão humana."
)

# motivo_encaminhamento
MOTIVO_SEM_EVIDENCIA = "sem_evidencia"
MOTIVO_CONFLITO = "conflito_sem_prioridade"
MOTIVO_SAIDA_INVALIDA = "não foi possível sustentar a resposta com os documentos"
