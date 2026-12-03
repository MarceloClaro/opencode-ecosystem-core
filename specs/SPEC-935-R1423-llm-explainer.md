---
spec_id: SPEC-935-R1423
title: Explicação didática gerada por LLM local e vocalizada pelo TUI com fallback seguro
component: integrations.opencode_voice_tui
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1422
  - SPEC-935-R1401
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1423-C1:
      - tests/test_r1423_llm_explainer_criteria.py::test_c1_explainer
    R1423-C2:
      - tests/test_r1423_llm_explainer_criteria.py::test_c2_tool_start
    R1423-C3:
      - tests/test_r1423_llm_explainer_criteria.py::test_c3_tool_outcome
    R1423-C4:
      - tests/test_r1423_llm_explainer_criteria.py::test_c4_turn_lesson
    R1423-C5:
      - tests/test_r1423_llm_explainer_criteria.py::test_c5_fallback_privacy
    R1423-C6:
      - tests/test_r1423_llm_explainer_criteria.py::test_c6_regressions
    R1423-C7:
      - tests/test_r1423_llm_explainer_criteria.py::test_c7_lesson_model
---

# SPEC-935-R1423 — LLM produz a explicação, TUI vocaliza

## Objetivo

Com `options.lessonLlm: true` (além de `lesson: true`), o assistente chama
um **endpoint local OpenAI-compatível** para produzir a explicação didática
a partir de um **contexto estruturado** (categoria, fase, desfecho, spec,
artefatos, memória). O TUI vocaliza a resposta. Se o endpoint falhar, o
texto volta ao template da R1422. Dinâmico, sem inventar conteúdo.

## Desenho

- `defaultExplainer(context, config, signal)` chama `/chat/completions`
  com prompt fixo de professor PT-BR e o contexto JSON (sem saída bruta).
  Timeout (default 5000 ms) combinado com o aborto do turno; `fetchImpl`
  injetável para testes. Retorna texto sanitizado (teto 220 chars, sem
  markdown) ou `null`.
- `createVoicePlugin` aceita `explainer` injetável; padrão `defaultExplainer`.
- `enqueue` recebe `explain: {kind, ...}`; com `lessonLlm` ligado, chama o
  explainer e usa a resposta se válida; senão usa o texto template.
- Contextos: `tool_start` (categoria), `tool_outcome` (categoria, failed),
  `turn_trace` (etapas observadas). **Nenhum output/erro/comando é enviado.**
- Aborto do turno propaga o signal ao fetch (mesma técnica da R1401-M5).
- Opt-in explícito: `lesson: true` + `lessonLlm: true`. Sem `lessonLlm`,
  o comportamento da R1422 permanece.

## Regras invioláveis

- O payload da saída/erro/comando **nunca** vai para o endpoint nem para a
  fala; o contexto é só enums, contagens e ids whitelisted.
- O texto da LLM é truncado em 220 chars e não substitui evidência; sem
  endpoint, fallback determinístico.
- Nada de nuvem; apenas endpoint local fornecido pelo operador.
- Nenhuma execução com shell; nenhuma dependência nova.

## Critérios de aceitação executáveis

- `R1423-C1`: `defaultExplainer` usa o endpoint com prompt fixo, sanitiza
  e respeita timeout/aborto; falha/endpoint off retorna `null`.
- `R1423-C2`: com `lessonLlm`, o início de ferramenta fala a resposta do
  explainer; contexto não contém output.
- `R1423-C3`: conclusão/falha usa a resposta do explainer; o aborto do
  turno cancela o fetch e não fala texto obsoleto.
- `R1423-C4`: o fechamento de aula usa o explainer com o encadeamento
  observado.
- `R1423-C5`: sem explainer ou com falha, o template da R1422 é usado;
  nenhum payload é enviado ao endpoint; sem opt-in nada muda.
- `R1423-C6`: regressões R1422/R1420/R1416/R1414/R1410/R1407/R1402/R1401/
  R1399/R1395/R1379/R1377 e R886 verdes.
- `R1423-C7`: `lessonModel` (ex.: `Big PickleDefault / OpenCode`) é enviado
  ao endpoint local; o plugin propaga o modelo ao explainer.

## Evidência

- RED observado: `defaultExplainer` ausente; GREEN com 6/6 testes Node
  (explainer, tool start, aborto, turn trace, fallback, modelo).
- SpecVerifier 7/7 em escopo `criteria_only` (sem histórico RED selado nem
  validação externa). Recibo:
  `/tmp/opencode/r1423-llm-explainer/spec-verifier-result.json`, SHA-256
  `c87b1ca982ffbddcc37a3c91f3a07ff75dd9bc72e0ff3b661ecd3e546eaacee3`.
- Modelo configurado: `Big PickleDefault / OpenCode` é enviado no body do
  endpoint local e propagado pelo plugin (teste C7).
- Smoke: stub do endpoint retorna explicação didática para `files`
  ("O assistente consulta arquivos para entender a base antes de alterar o
  código."); endpoint real `127.0.0.1:9379` desligado → `null` e fallback
  silencioso. **Nenhuma execução real do modelo** foi alegada. Relatório:
  `/tmp/opencode/r1423-smoke/explainer.json`.
- Ativação local de teste (2026-12-03): stub OpenAI-compatível em
  `127.0.0.1:9379` (`/tmp/opencode/r1423-activation/server.py`) ativado e
  E2E com `lessonLlm: true` e `lessonModel: "Big PickleDefault / OpenCode"`.
  O plugin chamou o endpoint ativo e falou 8 frases: saudação, início,
  explicação de `files`, `edit`, `terminal`, justificativa de sucesso,
  consolidado e aula do turno com o encadeamento observado — sem payload.
  Log do servidor confirma o modelo configurado. Áudio físico da explicação
  (4,145 s, hash `9805a6a0…`) em
  `/tmp/opencode/r1423-activation/audio/llm-explanation.wav`. O stub foi
  encerrado após o teste. **A ativação usou stub determinístico, não o
  modelo real; prova a integração, não a qualidade da LLM.**
- Limites: a explicação é por contexto estruturado (categoria, fase, etapas),
  não pelo conteúdo da saída; o aborto do turno cancela o fetch e pula a fala
  obsoleta; sem `lessonLlm`, o comportamento da R1422 permanece.
