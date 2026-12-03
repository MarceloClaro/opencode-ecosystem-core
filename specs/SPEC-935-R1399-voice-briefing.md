---
spec_id: SPEC-935-R1399
title: Briefing JARVIS de processo — contagens seguras e resumo de turno
component: integrations.opencode_core_narrator; integrations.opencode_voice_tui
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1395
  - SPEC-935-R1397
  - SPEC-935-R1379
  - SPEC-935-R1377
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1399-C1:
      - tests/test_r1399_voice_briefing.py::test_narrator_spec_created_safe_counts
    R1399-C2:
      - tests/test_r1399_voice_briefing.py::test_narrator_spec_verified_counts_and_ok_flag
    R1399-C3:
      - tests/test_r1399_voice_briefing.py::test_narrator_critical_flag_on_lines
      - tests/test_r1399_voice_briefing_criteria.py::test_c3_watcher_turn_counts
    R1399-C4:
      - tests/test_r1399_voice_briefing_criteria.py::test_c4_jarvis_briefing_after_consolidated
    R1399-C5:
      - tests/test_r1399_voice_briefing_criteria.py::test_c5_discreta_silence_and_no_activity_silence
    R1399-C6:
      - tests/test_r1399_voice_briefing_criteria.py::test_c6_regressions_green
---

# SPEC-935-R1399 — Briefing JARVIS de processo

## Objetivo

Fazer a voz explicar ao usuário, em frases curtas e auditáveis: (a) o processo
— novos eventos do SDD (`sdd.spec.created`, `sdd.spec.verified`) com contagens
seguras; (b) o que foi feito — balanço de fim de turno com números validados;
(c) o que precisa — pontos de atenção (eventos críticos e verificação
reprovada), falados após o consolidado final e limitados a 2 linhas.

## Decisões de projeto (consentimento do usuário)

- Briefing completo: novos tópicos com contagens + resumo de fim de turno com
  balanço e pontos de atenção.
- Momento: após o consolidado final no `session.idle`; sem atividade do Core,
  silêncio.
- Densidade: até 2 linhas por turno (1 balanço + 1 atenção, quando houver).
- O briefing só existe no estilo JARVIS; o modo discreta permanece silencioso
  nesse ponto (contratos históricos preservados).

## Critérios de aceitação executáveis

- `R1399-C1`: o narrador converte `sdd.spec.created` em frase curta com
  `criteria_count` validado (0–9999); contagem inválida cai em frase neutra;
  JARVIS varia por rotação, discreta usa texto canônico; nada do payload
  (títulos, ids) é copiado.
- `R1399-C2`: o narrador converte `sdd.spec.verified` em frase com
  `passed_count`/`total_count` e declara `ok` (bool) na linha; verificação
  reprovada é marcada `ok:false`; contagens inválidas caem em frase neutra.
- `R1399-C3`: linhas de tópicos críticos declaram `critical: true`; o
  observador do plugin conta por turno tópicos, aprovações, reprovações e
  críticos, e limpa os contadores no `resetTurn`.
- `R1399-C4`: no JARVIS, após o consolidado final, o plugin fala 1 linha de
  balanço (pluralização correta) e até 1 linha de atenção por rotação
  determinística; a ordem é consolidado → balanço → atenção.
- `R1399-C5`: no modo discreta o briefing nunca fala; sem atividade narrada,
  nenhuma linha extra; o total do briefing nunca excede 2 linhas por turno.
- `R1399-C6`: as regressões R1377/R1379/R1395/R1397 permanecem verdes.

## Regras invioláveis

- Nenhuma frase vocaliza payload bruto: só números validados
  (`int`, 0–9999) e flags booleanas entram em templates fixos.
- Variação apenas por pools fechados e contadores determinísticos; nada de
  aleatoriedade nem texto gerado.
- A densidade discreta (cooldown 8 s, teto 5 linhas/turno do observador)
  continua; o briefing é um enfileiramento extra do plugin, não do observador.

## Evidência de execução observada

- Smoke real (2026-12-01): narrador padrão assinado no MetaBus singleton;
  `sdd.spec.created` via `publish_subsystem_event` virou
  `"Nova especificação criada com 6 critérios."`, `sdd.spec.verified` virou
  `"SpecVerifier aprovou 6 de 6 critérios."` com `"ok": true`, e
  `task.supervision_required` saiu com `"critical": true`; nenhum id/título
  do payload apareceu nas frases.
- SpecVerifier R1399: 6/6 critérios aprovados em escopo `criteria_only`;
  `red_history_valid=false` e `external_validation=false`. Recibo:
  `/tmp/opencode/r1399-voice-briefing/spec-verifier-result.json`, SHA-256
  `02416d512867c7a39a40e64391780f06e7a7cbfd3898493ec9a97d8f0be6943f`.
- Regressões observadas na mesma rodada: R1399 Python 3/3, R1399 Node 3/3,
  pytest agregado 54/54 (R1399, R1397, R1395, R1379, R1377).
- Os testes usam falantes, relógios, observadores e watchers injetados;
  nenhum teste produz áudio nem executa Piper.

## Limites

- O briefing só relata o que passou pela narração do Core; atividade não
  publicada no MetaBus não aparece.
- A síntese continua Piper local com a voz configurada; nenhum teste produz
  áudio.
- O balanço conta apenas linhas efetivamente faladas pelo observador
  (cooldown/teto descartam linhas; elas não entram no resumo).
