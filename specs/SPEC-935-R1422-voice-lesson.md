---
spec_id: SPEC-935-R1422
title: Modo aula — justificativa didática de cada ferramenta e do encadeamento do turno
component: integrations.opencode_voice_tui
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1420
  - SPEC-935-R1407
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1422-C1:
      - tests/test_r1422_voice_lesson_criteria.py::test_c1_start_justification
    R1422-C2:
      - tests/test_r1422_voice_lesson_criteria.py::test_c2_outcome_justification
    R1422-C3:
      - tests/test_r1422_voice_lesson_criteria.py::test_c3_turn_trace
    R1422-C4:
      - tests/test_r1422_voice_lesson_criteria.py::test_c4_default_and_privacy
    R1422-C5:
      - tests/test_r1422_voice_lesson_criteria.py::test_c5_regressions
---

# SPEC-935-R1422 — Modo aula (explicar processo e justificativa)

## Objetivo

Com `options.lesson: true`, o assistente explica ao usuário, em português,
o **porquê** de cada ferramenta e o **significado** da saída dela no
processo, além de narrar o **encadeamento** do turno. Tudo com frases fixas
por categoria; nunca com o conteúdo bruto da saída.

## Justificativas por categoria

- **Início**: "Vou consultar arquivos para entender o que já existe antes de
  alterar qualquer coisa." / "Vou atualizar arquivos para aplicar a
  alteração planejada." / "Vou executar um comando no terminal para
  verificar o comportamento do sistema." / "Vou pesquisar informações
  externas para embasar a decisão." / "Vou usar uma ferramenta auxiliar
  para avançar na tarefa."
- **Sucesso**: "A consulta terminou; agora posso avaliar o conteúdo
  encontrado e decidir a próxima etapa." / "A atualização foi concluída; o
  próximo passo é verificar se a mudança atende ao pedido." / "O comando
  terminou; o resultado do processo está na saída do terminal, que não leio
  em voz alta por segurança." / "A pesquisa terminou; os dados encontrados
  serão usados para justificar a próxima decisão." / "A ferramenta
  terminou; sigo com a etapa seguinte."
- **Falha**: "A etapa falhou; vou ajustar a abordagem e conferir a causa no
  terminal."

## Encadeamento do turno

O turno registra `toolTrace` (categoria e fase). No fechamento, com
`lesson`, enfileira uma frase antes do briefing: *"Como processamos:
primeiro X; depois Y; por fim Z. As saídas detalhadas ficam no terminal;
falo o papel de cada etapa, não o conteúdo."* — até 4 etapas.

## Regras invioláveis

- Nunca vocalizar saída, comando, argumento ou conteúdo da ferramenta;
  a justificativa é por categoria e pela ordem das etapas, não pelo texto.
- `lesson` é opt-in; o padrão preserva exatamente os textos atuais.
- Nada de rede, shell, LLM ou dependência nova nesta rodada.
- O encadeamento não substitui o briefing didático/dossiê; é uma frase a
  mais antes dele (se houver traço).

## Critérios de aceitação executáveis

- `R1422-C1`: com `lesson`, o início de cada categoria fala a justificativa
  correspondente; sem `lesson`, o texto atual permanece.
- `R1422-C2`: com `lesson`, sucesso e falha de cada categoria falam a
  justificativa correspondente, inclusive a saída do terminal sem conteúdo.
- `R1422-C3`: o turno registra o traço e o fechamento fala o encadeamento
  na ordem observada, com no máximo 4 etapas.
- `R1422-C4`: padrão sem opt-in inalterado; nenhum payload aparece nas
  falas; justificativas não inventam conteúdo.
- `R1422-C5`: regressões R1420/R1416/R1414/R1410/R1407/R1402/R1401/R1399/
  R1395/R1379/R1377 e R886 verdes.

## Evidência

- RED observado: 3/3 testes Node falhando (sem `lesson`, sem justificativas
  e sem encadeamento); GREEN após implementação.
- SpecVerifier 5/5 em escopo `criteria_only` (sem histórico RED selado nem
  validação externa). Recibo:
  `/tmp/opencode/r1422-voice-lesson/spec-verifier-result.json`, SHA-256
  `b9773422b54e5d60f50e00356a1e27a667e46a1ee2fe98d6e5ae371af06f58c5`.
- O encadeamento respeita o teto de anúncios: o teste inicial com 3
  ferramentas e teto 2 produziu apenas 2 etapas; com
  `toolAnnouncementsPerTurn: 3`, a frase cobriu as 3.
- Limites declarados: a justificativa é por categoria e pela ordem das
  etapas; explicar o conteúdo específico da saída fica fora desta rodada
  (a R1423 usa LLM local apenas com contexto estruturado).
