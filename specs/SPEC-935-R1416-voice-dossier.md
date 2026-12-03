---
spec_id: SPEC-935-R1416
title: Dossiê falado do trabalho finalizado a partir de evento estruturado do Core
component: marceloclaro.orchestrator; integrations.voice_session_link; integrations.opencode_core_narrator; integrations.opencode_voice_tui
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1414
  - SPEC-935-R1410
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1416-C1:
      - tests/test_r1416_voice_dossier_criteria.py::test_c1_dossier_payload
    R1416-C2:
      - tests/test_r1416_voice_dossier_criteria.py::test_c2_orchestrator_publish
    R1416-C3:
      - tests/test_r1416_voice_dossier_criteria.py::test_c3_narrator_guide
    R1416-C4:
      - tests/test_r1416_voice_dossier_criteria.py::test_c4_watcher_and_closing
    R1416-C5:
      - tests/test_r1416_voice_dossier_criteria.py::test_c5_plugin_opt_in
    R1416-C6:
      - tests/test_r1416_voice_dossier_criteria.py::test_c6_regressions
---

# SPEC-935-R1416 — Dossiê falado do trabalho finalizado

## Objetivo

Fechar o turno com um dossiê falado curto e verificável quando
`coreProgress.didactic.dossier: true`: desfecho e agente designado,
verificação SDD (contagens validadas), limite, memória persistida e remissão
ao dossiê escrito. O dossiê completo (artefatos, hashes, ciclo, lições
extensas) permanece na resposta escrita; a voz só fala o que o Core registrou.

## Desenho

1. **Core** publica `task.dossier` após `task.complete`, com payload
   estruturado e sem texto livre: `task_id`, `agent_id`, `status`,
   `sdd` (`verified`, `passed_count`, `total_count` quando consistentes) e
   `origin_session` validado. `result`/`description`/erro nunca entram.
2. **Narrador** converte `task.dossier` em `guide_only` com `stage=dossier` e
   campos planos validados (`sdd_verified`, `sdd_passed`, `sdd_total`).
   Contagens inconsistentes (passado > total, não inteiro) são omitidas.
3. **Leitor** aceita `dossier` no modo manual/auto, mantém o snapshot e
   produz fechamento de **5 frases** quando o opt-in está ligado; sem o
   opt-in, o fechamento de 3 frases da R1410 permanece.
4. **Plugin** ativa `didactic.dossier` e chama `didacticClosing(summary,
   {dossier})` após o consolidado; processamento não bloqueante.

## Frases do dossiê (ordem fixa)

1. Desfecho + agente designado (designação não comprova execução).
2. SDD: "A verificação SDD aprovou X de Y critérios." / "reprovou a entrega:
   X de Y critérios." / "Não há verificação SDD registrada para esta tarefa."
3. Limite genérico (bloqueio/supervisão ou ausência de validação externa).
4. Memória: orientação persistida ou "não há recibo".
5. "O dossiê completo, com evidências e artefatos, está na resposta escrita."

## Regras invioláveis

- Nenhum texto livre do resultado, descrição ou erro é vocalizado; só
  enums, ids whitelisted e contagens 0–9999.
- O dossiê não promove confiança nem substitui validação externa.
- Sem heartbeat/`origin_session`, o dossiê continua válido para a tarefa
  manual; com `auto`, a sessão visível filtra como na R1414.
- Nada de rede, shell, instalação ou dependência nova.

## Critérios de aceitação executáveis

- `R1416-C1`: `build_dossier_payload` monta payload seguro; rejeita
  `task_id` inválido; omite contagens inconsistentes; não copia resultado.
- `R1416-C2`: `report_completion` publica `task.dossier` uma vez, após
  `task.complete`, com `sdd` e `origin_session` quando disponíveis.
- `R1416-C3`: narrador propaga dossier validado; contagens inválidas não
  viram campos; `sdd_verified` é booleano.
- `R1416-C4`: leitor aceita dossier, snapshot inclui SDD e o fechamento de
  5 frases é honesto com e sem verificação.
- `R1416-C5`: plugin só usa o dossiê com opt-in; sem opt-in mantém 3 frases;
  a fala é não bloqueante e não contém payload.
- `R1416-C6`: regressões R1414/R1410/R1407/R1402/R1401/R1399/R1395/R1379/
  R1377 e R886 permanecem verdes.

## Evidência

- RED observado: Python 3/3 falhando (`build_dossier_payload` ausente, sem
  evento `task.dossier`, sem guide) e Node 2/3 falhando (sem dossier/5
  frases); GREEN após implementação.
- SpecVerifier 6/6 em escopo `criteria_only` (sem histórico RED selado nem
  validação externa). Recibo:
  `/tmp/opencode/r1416-voice-dossier/spec-verifier-result.json`, SHA-256
  `c4c75f8aecc65d0c8ed2819ee77fe3a092cce72ddaf44c136bcb61225a988d0e`.
- 49 testes pytest focais/regressões verdes; 61 testes Node em 11 suítes
  verdes (R1377/R1379/R1395/R1397/R1399/R1401/R1402/R1407/R1410/R1414/R1416).
- Smoke E2E (2026-12-01): a sequência falada foi saudação → início →
  consolidado → **5 frases do dossiê** (desfecho + agente; "A verificação SDD
  aprovou 6 de 6 critérios."; limite; memória; remissão ao dossiê escrito);
  a tarefa de sessão alheia (`other-agent`) não apareceu. Relatório:
  `/tmp/opencode/r1416-smoke/flow.json`.
- Áudio físico: 5 WAVs Piper reais audíveis (7,01 s / 3,34 s / 6,76 s /
  7,26 s / 4,56 s; hashes `e3238549…`, `a8977689…`, `39645cff…`,
  `8ec76294…`, `ebce0c1d…`) em `/tmp/opencode/r1416-smoke/audio/`.
  Síntese observada; audição não alegada.
- E2E com reprodução real (2026-12-01): plugin de produção com a ponte real
  executou 7 falas (início, consolidado e 5 do dossiê) e 1 aborto esperado
  (saudação cancelada pelo turno); a sessão alheia não apareceu; nenhum
  warning. Relatório: `/tmp/opencode/r1416-e2e-real/flow-audio.json`.
- Prova do player: `build_plan(play=True)` das 5 frases executou `powershell`
  SoundPlayer com `returncode=0` e `executed=true`
  (`/tmp/opencode/r1416-e2e-real/played/played.json`). O player executou;
  audição humana continua não alegada.
- Ajustes contratuais: o snapshot didático ganhou `sdd_verified`,
  `sdd_passed`, `sdd_total` (null sem dossier); testes R1410/R1414
  atualizados para o shape novo.
- Limites: contagens SDD só entram se passado ≤ total e 0–9999; artefatos,
  hashes e lições extensas continuam apenas na resposta escrita; o dossiê
  não promove confiança nem substitui validação externa; nada testado num
  TUI real nem áudio ouvido.
