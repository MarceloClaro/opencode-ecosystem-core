---
spec_id: SPEC-935-R1410
title: Briefing didático por tarefa com autoria, desfecho, limites e memória persistida
component: integrations.opencode_core_narrator; integrations.opencode_voice_tui; mci.metacognitive_loop
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1407
  - SPEC-935-R1399
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1410-C1:
      - tests/test_r1410_voice_didactic_criteria.py::test_c1_source_events
    R1410-C2:
      - tests/test_r1410_voice_didactic_criteria.py::test_c2_memory_evidence
    R1410-C3:
      - tests/test_r1410_voice_didactic_criteria.py::test_c3_reader_boundaries
    R1410-C4:
      - tests/test_r1410_voice_didactic_criteria.py::test_c4_end_to_end
    R1410-C5:
      - tests/test_r1410_voice_didactic_criteria.py::test_c5_regressions
---

# SPEC-935-R1410 — Acompanhamento didático, com origem conferível

## Objetivo e escopo

Para cada tarefa **explicitamente vinculada** ao turno visível do OpenCode,
emitir no máximo pequenas frases de contexto (designação, etapa, desfecho,
limite e orientação persistida) e um fechamento didático após o consolidado.
Sem vínculo `coreProgress.didactic.taskId`, não narrar eventos didáticos
globais; os anúncios canônicos existentes continuam como antes.

O modo é ativado em duas pontas: no Core, `OPENCODE_VOICE_CORE_DIDACTIC=1`
habilita o narrador a emitir registros estruturados; no plugin,
`coreProgress.didactic: { enabled: true, taskId: "..." }` filtra o feed pela
tarefa e pela sessão visível ativa. Nenhuma correspondência entre sessão e
tarefa é inferida por heurística. Outras tarefas nunca entram no briefing.

## Evidência, linguagem e limites

- `task.post`/`task.cfp` indicam criação/seleção, não execução;
  `task.assigned` confirma **designação**, não que o agente trabalhou;
  `task.complete.status` informa conclusão reportada ou falha, não prova
  externa. Nunca resumir `result`, `description`, `error`, `command` ou saída.
- `metacognition.reflected` **somente com** `status=recorded`, `reflection_id`
  válido, `reused=false` e código fechado derivado do `next_action` da
  observação já persistida permite enunciar uma orientação concreta:
  `revisar_criterios`, `corrigir_bloqueio_sdd` ou `investigar_falha`.
  O recibo UUID acompanha o registro estruturado mas não é lido em voz alta.
  É orientação registrada (não descoberta comprovada, nem memória semântica).
  Falha de persistência (`metacognition.failed`) não anuncia aprendizagem.
- O narrador escreve registros `guide_only` com metadados tipados e texto
  canônico; o plugin ignora seu texto e recria a fala exclusivamente a partir
  de enums/identificadores validados. Sem descrição/título bruto, sem
  truncamento que descontextualize a atribuição. Linha desconhecida é silêncio.
- Limites genéricos registrados por bloqueio/supervisão/falha e limite de
  inferência de resultados são falados como limites, nunca inventados como
  causa raiz ou solução particular. Sem evidência, dizer que não há recibo;
  não afirmar memória, validação ou executor por dedução.
- O resumo didático substitui o briefing numérico anterior **apenas no modo
  opt-in**, com no máximo 3 frases depois do consolidado. Cooldown 8 s e
  teto 5 falas/turno do observador continuam; todos os registros do taskId
  contam para o resumo mesmo quando uma fala ao vivo é suprimida.
- O modo didático não narra saída de ferramenta/terminal; explicações de
  ferramentas permanecem categóricas e não são atribuídas a agentes sem um
  vínculo por ferramenta. Fechamento sem dados diz explicitamente que não há
  evidência vinculada à sessão. Nada de nuvem, instalação ou shell.

## Ativação explícita (sem modificar configurações do operador)

1. No **processo do Core**, definir `OPENCODE_VOICE_CORE_DIDACTIC=1` antes de
   instalar o narrador MetaBus; sem isso, nenhuma linha `guide_only` é escrita.
2. Na entrada local do plugin TUI V2 em `~/.config/opencode/cli.json`, preservar
   as demais opções existentes e acrescentar a `options.coreProgress`:

   ```json
   {"didactic": {"enabled": true, "taskId": "ID_REAL_DA_TAREFA_NO_BLACKBOARD"}}
   ```

   O campo `taskId` precisa ser o mesmo que veio dos eventos `task.post` e
   `task.assigned` do Core. O operador tem de fazer o vínculo para a sessão
   visível; o plugin não descobre automaticamente qual tarefa pertence a um
   turno de conversa. Sem esse vínculo, permanece silencioso quanto a autoria
   ou aprendizagem didática. Opção `coreProgress.enabled: false` prevalece.

O resumo só usa eventos recebidos até o encerramento do turno. Uma reflexão
persistida **depois** do `session.idle` não aparece no fechamento daquele turno
e deve ser consultada explicitamente; ele diz “até agora, não há recibo”.
O barramento é local e não autentica produtores internos de eventos; a
atribuição ao `reflexion_engine` é evidência de origem lógica, não prova
criptográfica nem validação independente do conteúdo aprendido.

## Critérios de aceitação executáveis

- `R1410-C1`: feed estruturado apenas quando habilitado, taskId e estado seguros,
  comportamento anterior preservado quando desligado; sem payload bruto.
- `R1410-C2`: orientação do recibo de memória tem exatamente o código do próximo
  passo persistido; replay sem duplicar; falha de persistência sem recibo.
- `R1410-C3`: leitor ignora texto bruto e outros taskIds; filtra sessão ativa;
  enum/tópico/agente inválido descartado; cap/cooldown não perdem o balanço.
- `R1410-C4`: sequências completas e incompletas encerram com frases honestas
  ordenadas após consolidado; processamento não bloqueante; o diagnóstico
  visível legado funciona também na API V2 documentada (`ui.toast.show`).
- `R1410-C5`: regressões de voz R1377/R1379/R1395/R1399/R1407 e de memória R886.

## Evidência

- RED observado: Python 3 falhas/1 sucesso (construtor sem `didactic` e
  ausência de `learning_code`); Node 2 falhas no fechamento do modo novo.
  Correção adicional: teste RED para a API real `ui.toast.show` (0 toasts
  antes da alteração), seguido de GREEN.
- SpecVerifier 5/5 em escopo `criteria_only` (sem histórico RED selado nem
  validação externa). Recibo:
  `/tmp/opencode/r1410-didactic-voice/spec-verifier-result.json`, SHA-256
  `31819333fbb5f9a7eb5890fb4ea24a2455cea315bc71130cb9b01b998918470a`.
- 28 testes pytest focais e regressões Python verdes; 7 testes Node novos
  verdes, além de R1377/R1379/R1395/R1397/R1399/R1401/R1402/R1407
  executados em regressão (sem falhas). Python→JSONL real→Node foi exercido
  sem reproduzir voz nem iniciar um host OpenCode real.
- Smoke físico Piper local com frase fixa: WAV 107776 frames, 22050 Hz,
  188736 bytes PCM não nulos, SHA-256 `26597e25…` em
  `/tmp/opencode/r1410-didactic-voice/audio-smoke.json`. `play=false`:
  síntese observada, áudio **não ouvido** no host.
- `doctor` 22 verificações: 17 pass, 5 warn (credenciais opcionais), 0 fail;
  `node --check`, `py_compile` e `git diff --check` sem erro.
- Revisão independente via Blackboard (`r1410-didactic-voice-readonly`):
  tarefa postada e **blocked sem voluntário** (observação MetaBus
  `cd574ad8…`); nenhuma aprovação externa é alegada.
- Limites residuais: vinculação manual da tarefa; agentes designados não
  implicam execução; resultado detalhado apenas na resposta escrita; uma
  reflexão que chegar após o idle fica para consulta posterior. Nenhum teste
  comprova notificação num TUI real nem identidade criptográfica do produtor
  do evento MetaBus.
