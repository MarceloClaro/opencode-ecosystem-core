---
spec_id: SPEC-935-R1414
title: Vínculo automático sessão-tarefa para o briefing didático da voz
component: integrations.voice_session_link; marceloclaro.orchestrator; integrations.opencode_core_narrator; integrations.opencode_voice_tui
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1410
  - SPEC-935-R1395
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1414-C1:
      - tests/test_r1414_voice_session_link_criteria.py::test_c1_store
    R1414-C2:
      - tests/test_r1414_voice_session_link_criteria.py::test_c2_orchestrator_stamp
    R1414-C3:
      - tests/test_r1414_voice_session_link_criteria.py::test_c3_narrator_propagation
    R1414-C4:
      - tests/test_r1414_voice_session_link_criteria.py::test_c4_watcher_auto
    R1414-C5:
      - tests/test_r1414_voice_session_link_criteria.py::test_c5_plugin_heartbeat
    R1414-C6:
      - tests/test_r1414_voice_session_link_criteria.py::test_c6_regressions
---

# SPEC-935-R1414 — Vínculo automático sessão-tarefa

## Diagnóstico

Na R1410, o modo didático exige `coreProgress.didactic.taskId` manual. O
operador precisa copiar o id da tarefa do Blackboard. Isso é honesto, mas
quebra o "acompanhar sem configurar a cada turno". O Core não conhece a
sessão TUI e o plugin não conhece a tarefa delegada: falta uma ponte.

## Desenho

1. **Heartbeat de sessão (plugin → disco)**: ao iniciar turno visível
   (`session.status` busy) e no setup com rota de sessão, o plugin grava
   atomicamente `{session_id, pid, updated_at}` em
   `<state>/opencode-ecosystem-core/voice-active-session.json` (mesmo
   `XDG_STATE_HOME` do progresso). Escrita é melhor esforço; falha é silêncio.
2. **Carimbo na delegação (disco → Core)**: `delegate()` lê o heartbeat
   (janela de frescor de 10 min) e, se válido, inclui `origin_session` no
   payload de `task.post`. Sem heartbeat fresco, o payload não é alterado.
3. **Propagação (Core → JSONL)**: o narrador copia `origin_session`
   validado (`^[A-Za-z0-9._-]{1,96}$`) para `guide.session_id`. Sem
   `origin_session`, o guide continua sem sessão.
4. **Consumo (plugin)**: `didactic.auto: true` aceita guides cujo
   `session_id` casa com a sessão visível ativa e agrupa por `task_id`; o
   fechamento usa a tarefa **mais recente** da sessão. `taskId` manual
   continua funcionando; se ambos forem informados, os dois precisam casar.

## Regras

- Sem autenticação: o arquivo é local e pode ser forjado por processos do
  mesmo usuário; o plugin jamais executa conteúdo dele (só id validado) e o
  Core nunca confia nele para decidir algo além de rotular a narração.
- Heartbeat velho (mais de 10 min) é ignorado; arquivo ausente/corrompido é
  silêncio. Nenhuma inferência de sessão por proximidade de tempo.
- Nada de rede, nuvem, shell ou dependência nova.
- O modo didático continua opt-in nas duas pontas; defaults não mudam.

## Critérios de aceitação executáveis

- `R1414-C1`: store lê/escreve heartbeat atomicamente; sessão inválida,
  velha ou arquivo corrompido retornam `None`; escrita falha em silêncio.
- `R1414-C2`: `delegate()` com heartbeat fresco carimba `origin_session`;
  sem heartbeat ou velho, o payload não ganha o campo e o restante é igual.
- `R1414-C3`: narrador só propaga `session_id` validado de `origin_session`;
  valor inválido/ausente não vira campo; nenhum payload bruto entra no guide.
- `R1414-C4`: watcher em `auto` aceita guide da sessão ativa, ignora outra
  sessão e usa a tarefa mais recente no resumo; sessão ausente = silêncio.
- `R1414-C5`: plugin grava heartbeat no início do turno visível, caminho
  injetável nos testes, falha de escrita não interrompe a fala, e não grava
  em sessão não visível.
- `R1414-C6`: regressões R1410/R1407/R1402/R1401/R1399/R1395/R1379/R1377 e
  R886 permanecem verdes.

## Evidência

- RED observado: Python 6/6 após implementação (antes: `voice_session_link`
  inexistente e narrador sem `session_id`); Node 2/2 (auto e heartbeat).
- SpecVerifier 6/6 em escopo `criteria_only` (sem histórico RED selado nem
  validação externa). Recibo:
  `/tmp/opencode/r1414-voice-session-link/spec-verifier-result.json`, SHA-256
  `9d67fa7aa279ba3a4fdbc7b94027f15ee51b1224e11b9396272e540c95c019ee`.
- 40 testes pytest focais e regressões Python verdes; 58 testes Node verdes
  em 10 suítes (R1377/R1379/R1395/R1397/R1399/R1401/R1402/R1407/R1410/R1414).
- Smoke de integração local: heartbeat Python → `delegate` carimba
  `origin_session` (teste unitário) → narrador grava guias → watcher Node
  em `auto` resume a sessão ativa (`stage=completed`, `agent_id=coder-agent`,
  `learning_code=revisar_criterios`); guia de outra sessão presente apenas
  como metadado validado e **nunca** incluído no resumo; nenhum payload bruto
  no JSONL. Relatório em
  `/tmp/opencode/r1414-voice-session-link/smoke-integration.json`.
- Ativação: Core `OPENCODE_VOICE_CORE_DIDACTIC=1`; plugin
  `coreProgress.didactic: {enabled: true, auto: true}`. `taskId` manual
  continua disponível; com ambos, os dois precisam casar.
- Teste E2E real (2026-12-01): plugin com watcher real e JSONL real produziu
  a sequência `saudação → início → consolidado → 3 frases didáticas`, com
  `agent_id=coder-agent`, `stage=completed`, `learning_code=revisar_criterios`;
  a tarefa de sessão alheia (`other-agent`) não apareceu. Relatório:
  `/tmp/opencode/r1414-e2e/flow.json`.
- Áudio físico do fechamento: 3 WAVs Piper reais audíveis (6,99 s / 6,70 s /
  7,22 s; hashes `6addfbfe…`, `845ad566…`, `fa22a3c6…`) em
  `/tmp/opencode/r1414-e2e/audio/`. Síntese observada; audição não alegada.
- E2E com reprodução real autorizada (2026-12-01): plugin de produção com a
  ponte real executou 5 falas (start, consolidado e 3 didáticas) com sucesso
  e 1 aborto esperado (saudação cancelada pelo início do turno, semântica
  M1); a sessão alheia não apareceu e não houve warning. Relatório:
  `/tmp/opencode/r1414-e2e-real/flow-audio.json`.
- Prova direta do player: `build_plan(play=True)` das 3 frases executou
  `powershell` SoundPlayer com `returncode=0` e `executed=true`
  (`/tmp/opencode/r1414-e2e-real/played/played.json`). O player executou;
  audição humana continua não alegada.
- Limites: heartbeat local não autenticado (pode ser forjado pelo mesmo
  usuário); tarefa mais recente da sessão governa o resumo; sem plugin ativo
  não há heartbeat; guias gravados **antes** do início do turno não entram no
  fechamento daquele turno (o turno define a janela; o teste inicial
  confirmou o comportamento); nada testado num TUI real nem áudio ouvido.
