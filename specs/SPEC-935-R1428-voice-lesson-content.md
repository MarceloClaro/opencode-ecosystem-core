---
spec_id: SPEC-935-R1428
title: Conteúdo da saída no escopo do explicador e correção do encadeamento
component: integrations.opencode_voice_tui
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1427
  - SPEC-935-R1423
  - SPEC-935-R1407
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1428-C1:
      - tests/test_r1428_voice_lesson_content_criteria.py::test_c1_excerpt
    R1428-C2:
      - tests/test_r1428_voice_lesson_content_criteria.py::test_c2_explainer_context
    R1428-C3:
      - tests/test_r1428_voice_lesson_content_criteria.py::test_c3_opt_in
    R1428-C4:
      - tests/test_r1428_voice_lesson_content_criteria.py::test_c4_trace_fix
    R1428-C5:
      - tests/test_r1428_voice_lesson_content_criteria.py::test_c5_e2e
    R1428-C6:
      - tests/test_r1428_voice_lesson_content_criteria.py::test_c6_regressions
---

# SPEC-935-R1428 — Conteúdo no escopo e correção do encadeamento

## Objetivo

Com `options.lessonContent: true` (além de `lessonLlm`), o explicador recebe
um **trecho seguro da saída** da ferramenta/terminal (texto plano, sem
caracteres de controle, limitado a 800 chars) para justificar didaticamente
a próxima etapa. O texto gerado é vocalizado com teto de 220 chars; o
payload completo **nunca** é vocalizado nem registrado.

## Correção

O encadeamento do turno (`turn_trace`) passa a usar **apenas as etapas de
início** (`phase === "started"`), eliminando a duplicação causada pelos
desfechos da mesma categoria.

## Regras invioláveis

- O trecho é extraído no adaptador V2→legado e limitado; nunca o conteúdo
  completo vai para o endpoint nem para a fala.
- `lessonContent` é opt-in; sem ele, o contexto do explicador permanece sem
  conteúdo (R1423).
- O prompt instrui a não repetir literalmente o conteúdo, comandos,
  caminhos ou valores sensíveis; não há garantia de remoção de segredos —
  o endpoint é local e do operador.
- O trecho nunca é logado nem aparece em aviso/toast.

## Critérios de aceitação executáveis

- `R1428-C1`: o adaptador extrai trecho de `tool.success`
  (`content[].text`/`output`), `tool.failed` (`error.message`) e
  `shell.ended` (`output.output`), sem controles, limitado a 800 chars.
- `R1428-C2`: com `lessonContent`, o contexto do explainer inclui o trecho;
  a fala usa a resposta do explainer; o payload completo não é vocalizado.
- `R1428-C3`: sem `lessonContent`, o contexto não tem trecho e o
  comportamento anterior permanece.
- `R1428-C4`: o encadeamento não repete categorias já concluídas (apenas
  etapas de início).
- `R1428-C5`: E2E com endpoint stub ativo: a explicação considera o trecho
  e é falada; sem vazar conteúdo bruto.
- `R1428-C6`: regressões R1427/R1423/R1422/R1420/R1416/R1414/R1410/R1407/
  R1402/R1401/R1399/R1395/R1379/R1377 e R886 verdes.

## Evidência

- RED observado: 3/5 testes Node falhando (excerpt ausente, trecho não
  limitado, E2E sem conteúdo); GREEN com 5/5.
- SpecVerifier 6/6 em escopo `criteria_only` (sem histórico RED selado nem
  validação externa). Recibo:
  `/tmp/opencode/r1428-voice-lesson-content/spec-verifier-result.json`,
  SHA-256
  `287511d17c1c25bf36044809c80e5a6c1f16ea00abc00be0074eabc762ddb02e`.
- E2E com endpoint stub ativo: `tool.success` com conteúdo real → o trecho
  chegou ao endpoint (log), a fala veio da explicação e o conteúdo não foi
  vocalizado. O stub não repetiu o trecho.
- Correção comprovada: o encadeamento usa apenas etapas de início, sem
  duplicar categorias concluídas.
- Limites: `lessonContent` é opt-in; o trecho é limitado a 800 chars e sem
  caracteres de controle; o prompt pede para não repetir literalmente, mas
  **não há garantia de remoção de segredos** — o endpoint é local e do
  operador; o trecho nunca é logado pelo plugin nem aparece em aviso.
