---
spec_id: SPEC-935-R1427
title: Endpoint LLM ligado junto com o OpenCode — health check e autoinicialização com cleanup
component: integrations.opencode_voice_tui
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1423
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1427-C1:
      - tests/test_r1427_llm_autostart_criteria.py::test_c1_health_check
    R1427-C2:
      - tests/test_r1427_llm_autostart_criteria.py::test_c2_autostart
    R1427-C3:
      - tests/test_r1427_llm_autostart_criteria.py::test_c3_no_start_fallback
    R1427-C4:
      - tests/test_r1427_llm_autostart_criteria.py::test_c4_cleanup
    R1427-C5:
      - tests/test_r1427_llm_autostart_criteria.py::test_c5_e2e
    R1427-C6:
      - tests/test_r1427_llm_autostart_criteria.py::test_c6_regressions
---

# SPEC-935-R1427 — Endpoint ligado junto com o OpenCode

## Objetivo

Com `lessonLlm: true`, o plugin faz **health check** do endpoint no setup e,
se estiver desligado e `lessonLlmAutoStart: true` com
`lessonLlmCommand` (argv fornecido pelo operador), **inicia o processo
local** e aguarda o health check. Se subir, a explicação usa a LLM desde o
início; se não, usa o template de aula. O `cleanup` encerra o processo.

## Desenho

- `ensureLlmEndpoint()`:
  1. `GET {endpoint}/models` com timeout de 800 ms → pronto se `ok`.
  2. Se off e `lessonLlmAutoStart` e `lessonLlmCommand` (array argv não
     vazio): `spawn(argv[0], argv.slice(1), {shell: false, stdio: "ignore"})`
     e poll do health check a cada 250 ms até `startTimeoutMs` (default
     8000). Se subir → pronto; se estourar → mata o processo → fallback.
  3. Sem comando → fallback imediato, sem atrasar o setup.
- A promessa de prontidão é compartilhada: a primeira explicação aguarda o
  health check; falha vira fallback, nunca erro na TUI.
- `cleanup` mata o processo iniciado pelo plugin (se houver), sem matar
  processos de terceiros.

## Regras invioláveis

- O comando vem do operador (argv, sem shell); o plugin não baixa modelo
  nem escolhe binário arbitrário.
- Sem `lessonLlm` nada muda; o setup nunca é bloqueado por erro de endpoint.
- Health check não lê payload; apenas disponibilidade do endpoint.
- O processo iniciado é encerrado no cleanup; nenhum processo fica órfão.

## Critérios de aceitação executáveis

- `R1427-C1`: health check responde pronto para endpoint ativo e falso para
  inativo, com timeout.
- `R1427-C2`: com comando e endpoint off, o plugin inicia o processo e fica
  pronto quando o health check passa.
- `R1427-C3`: sem comando ou com timeout, usa fallback e não inicia nada.
- `R1427-C4`: cleanup encerra o processo iniciado; sem processo, cleanup é
  no-op seguro.
- `R1427-C5`: E2E com stub: setup inicia o endpoint, a explicação usa a LLM
  e o cleanup encerra o processo.
- `R1427-C6`: regressões R1423/R1422/R1420/R1416/R1414/R1410/R1407/R1402/
  R1401/R1399/R1395/R1379/R1377 e R886 verdes.

## Evidência

- RED observado: `createLlmBootstrap` ausente; GREEN com 5/5 testes Node
  (health check, autoinício, fallback, cleanup, E2E com stub).
- SpecVerifier 6/6 em escopo `criteria_only` (sem histórico RED selado nem
  validação externa). Recibo:
  `/tmp/opencode/r1427-llm-autostart/spec-verifier-result.json`, SHA-256
  `161b49738354d079612891162f1714fc2f9ca9db1e388ae955790b405f8b0f12`.
- Ajuste de design: explainers injetados dispensam o health check; o
  `defaultExplainer` usa o bootstrap do endpoint. A spec foi renumerada de
  R1424 para R1427 por conflito com `SPEC-935-R1424-memoria-usuario…` e
  `SPEC-935-R1425-skill-artigo-alto-impacto…`.
- E2E com stub real: o plugin iniciou o endpoint (`python3 server.py`),
  falou a explicação da LLM e encerrou o processo no cleanup. O stub ganhou
  `GET /v1/models` para o health check.
- Limites: o comando vem do operador (argv, sem shell); o plugin não baixa
  modelo; health check apenas disponibilidade; o endpoint real do modelo
  não foi executado nesta máquina.
