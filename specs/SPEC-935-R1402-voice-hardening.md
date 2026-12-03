---
spec_id: SPEC-935-R1402
title: Endurecimento da voz — aborto de normalização, diagnóstico de ponte, aviso visível e fallback spd-say
component: integrations.opencode_voice_bridge; integrations.opencode_voice_tui
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1401
  - SPEC-935-R1399
  - SPEC-935-R1397
  - SPEC-935-R1395
  - SPEC-935-R1379
  - SPEC-935-R1377
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1402-C1:
      - tests/test_r1402_voice_hardening_criteria.py::test_c1_abort_normalization
    R1402-C2:
      - tests/test_r1402_voice_hardening_criteria.py::test_c2_bridge_stderr_diagnostic
    R1402-C3:
      - tests/test_r1402_voice_hardening_criteria.py::test_c3_visible_toast
    R1402-C4:
      - tests/test_r1402_voice_hardening_criteria.py::test_c4_spd_say_fallback
    R1402-C5:
      - tests/test_r1402_voice_hardening_criteria.py::test_c5_bounded_sem_shell
    R1402-C6:
      - tests/test_r1402_voice_hardening_criteria.py::test_c6_regressions_green
---

# SPEC-935-R1402 — Endurecimento da voz (segunda passada de pesquisa)

## Objetivo

Aplicar quatro mitigações adicionais descobertas na segunda passada de
pesquisa em fontes externas (padrões de `renjfk/opencode-voice`,
`MasuRii/opencode-smart-voice-notify` e `iamandroiduser/tts-companion`,
todos MIT; nenhum código copiado):

- **M5 — aborto da normalização**: o signal do controller de fala propaga-se
  ao fetch do normalizador; um turno novo aborta a normalização em curso
  (hoje ela pode segurar a fala por até o timeout de 5 s).
- **M8 — diagnóstico da ponte**: o stderr do subprocesso da ponte é capturado
  e sanitizado (teto 180 chars, sem caracteres de controle, sem payload);
  falhas reais carregam o diagnóstico no aviso.
- **M6 — aviso visível**: falha real de síntese dispara toast no canal
  `api.ui` (mensagem fixa); abortos não disparam; sem canal visível, o
  comportamento atual é preservado.
- **M10 — spd-say**: fallback de motor `spd-say` (speech-dispatcher) com fala
  direta sem WAV e sem shell; cadeia `auto` vira piper → espeak → spd-say →
  plano neutro.

## Decisões de projeto (consentimento do usuário)

- Implementar M5+M8+M6+M10 juntas, com rodada disciplinada (SDD/TDD,
  SpecVerifier, smoke real, ciclo evolutivo).
- Local-only: spd-say é binário local (speech-dispatcher); nada de nuvem.
- O diagnóstico (M8) só transporta stderr da ponte — mensagens fixas em
  PT-BR da nossa própria ponte, nunca conteúdo da resposta; teto e
  sanitização são aplicados na origem.
- O aviso visível (M6) é melhor esforço: sem `api.ui.toast`, nada muda.

## Critérios de aceitação executáveis

- `R1402-C1`: `defaultNormalizer` aceita `config.signal` (e `fetchImpl`
  injetável) combinando-o com o timeout via `AbortSignal.any` quando
  disponível; o aborto do controller de fala cancela o fetch em curso e a
  fala obsoleta é pulada sem aviso; a cadeia re-verifica o aborto após a
  normalização antes de falar.
- `R1402-C2`: o `createBridgeSpeaker` captura stderr da ponte; falha com
  código ≠ 0 rejeita com `error.voiceDiagnostic` sanitizado (≤ 180 chars,
  sem caracteres de controle, sem o texto da mensagem); o aviso do `enqueue`
  anexa o diagnóstico apenas quando presente.
- `R1402-C3`: falha real de síntese dispara `api.ui.toast` com mensagem fixa
  (`VOICE_FAILURE_TOAST`), uma vez por falha; aborto não dispara; sem
  `api.ui`, o fluxo atual (só `logger.warn`) permanece.
- `R1402-C4`: `SpdSayEngine.speak_direct` executa `spd-say -w -l pt -e
  <texto>` sem shell e propaga falhas; `select_engine("spd-say")` e a cadeia
  `auto` piper → espeak → spd-say → `engine:"none"` sem exceção; a CLI
  aceita `--engine spd-say`.
- `R1402-C5`: nenhuma execução externa usa shell; nenhum log/aviso/toast
  carrega payload; o texto do usuário nunca aparece no diagnóstico.
- `R1402-C6`: as regressões R1377/R1379/R1395/R1397/R1399/R1401 permanecem
  verdes.

## Regras invioláveis

- Nenhum trecho de payload vocalizado, registrado em log ou exibido em
  toast; apenas frases fixas e o stderr sanitizado da ponte.
- Nenhuma execução com shell interpretado.
- Nenhum modelo ou binário é baixado por este módulo; espeak-ng, spd-say e o
  endpoint de normalização são responsabilidade do operador.
- Mitigações novas são opt-in ou melhor esforço; o comportamento padrão
  existente não muda.

## Evidência de execução observada

- SpecVerifier R1402: 6/6 critérios aprovados em escopo `criteria_only`;
  `red_history_valid=false` e `external_validation=false`. Recibo:
  `/tmp/opencode/r1402-voice-hardening/spec-verifier-result.json`, SHA-256
  `1e73e6ce06e4f6c8bcd57d3d0967ad192a4c54bd5e4745147d3cab28ea918ea8`.
- Suítes novas: Node R1402 6/6 e pytest R1402 7/7; ponte de critérios 6/6
  (inclui as regressões R1377/R1379/R1395/R1397/R1399/R1401).
- Smoke real (2026-12-01, bridge e binários reais da máquina):
  - M5: `defaultNormalizer` com signal pré-abortado retornou o texto
    original em 36 ms, sem rede (endpoint local desligado).
  - M8: `createBridgeSpeaker` real com `voice: "bogus"` rejeitou com
    `A ponte local de voz terminou com código 2.` e `voiceDiagnostic`
    `"voz piper desconhecida: bogus"` (29 chars, sanitizado, sem payload).
  - M6: plugin real falhando disparou exatamente 1 toast com
    `VOICE_FAILURE_TOAST` e variante `warning`; o `logger.warn` carregou o
    diagnóstico sanitizado.
  - M10: `--engine spd-say` sem speech-dispatcher retornou exit 3 com a
    mensagem fixa; `--engine auto` venceu com piper real (WAV 71168 frames).
  - Relatório: `/tmp/opencode/r1402-voice-hardening/smoke-real-node.json`.
- Regressões verdes na mesma rodada (via ponte C6): Node R1377 8/8, R1379
  10/10, R1395 5/5, R1397 4/4, R1399 3/3, R1401 6/6; pytest agregado
  R1395/R1397/R1399/R1401 73/73.
- Correção de desenho capturada pelos testes: a disponibilidade do spd-say
  é verificada mesmo sem `play` — a cadeia `auto` só vence com o binário
  presente (o teste R1401 `test_build_plan_auto_falls_back_to_none` pegou a
  primeira versão que vencia com `not_requested` sem checar o binário).

## Limites

- O aborto da normalização só alcança fetches iniciados pelo plugin com o
  signal propagado; um LLM local que ignore o sinal continua no timeout.
- O diagnóstico cobre apenas o que a ponte escreve em stderr; falhas de
  importação silenciosas do lado JS permanecem genéricas.
- O toast depende do host expor `api.ui`; em hosts V1 não há canal visível.
- spd-say depende do speech-dispatcher instalado; nesta máquina ele está
  ausente, então só o caminho de indisponibilidade (exit 3) e o `auto`
  caindo no piper foram observados; a fala efetiva via spd-say não foi
  provada fisicamente (não alegada).
