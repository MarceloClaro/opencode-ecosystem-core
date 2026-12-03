---
spec_id: SPEC-935-R1420
title: Dossiê falado ampliado — especificação, artefatos e contagens no fechamento
component: marceloclaro.orchestrator; integrations.voice_session_link; integrations.opencode_core_narrator; integrations.opencode_voice_tui
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1416
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1420-C1:
      - tests/test_r1420_voice_dossier_plus_criteria.py::test_c1_payload
    R1420-C2:
      - tests/test_r1420_voice_dossier_plus_criteria.py::test_c2_orchestrator
    R1420-C3:
      - tests/test_r1420_voice_dossier_plus_criteria.py::test_c3_narrator
    R1420-C4:
      - tests/test_r1420_voice_dossier_plus_criteria.py::test_c4_closing
    R1420-C5:
      - tests/test_r1420_voice_dossier_plus_criteria.py::test_c5_plugin
    R1420-C6:
      - tests/test_r1420_voice_dossier_plus_criteria.py::test_c6_regressions
---

# SPEC-935-R1420 — Dossiê falado ampliado

## Objetivo

Quando `didactic.dossier: true`, falar o dossiê com **especificação
verificada**, **contagens SDD**, **artefatos declarados** (até 3 nomes
seguros), **limite**, **memória** e remissão aos hashes/detalhes escritos.
Sem payload, sem resultado bruto, sem hashes falados.

## Desenho

- `task.dossier` ganha `spec_id` (whitelisted) e `artifacts`:
  `{count, names[≤3]}` — nomes são basenames seguros; contagem 0–99.
- O orquestrador extrai `spec_id` de `task_specs` e artefatos de
  `result["artifacts"]` (lista/dict de itens com `name`/`path`), sem copiar
  conteúdo.
- O narrador valida e propaga `spec_id`, `artifacts_count`,
  `artifact_names`.
- O fechamento com dossier fala, nesta ordem: desfecho + agente;
  especificação/SDD; artefatos (se houver); limite; memória; remissão.
  Sem `spec_id`/artefatos, mantém as 5 frases da R1416.
- Sem opt-in, permanece o fechamento de 3 frases da R1410.

## Frases novas

- Com spec: *"A especificação SPEC-X foi verificada: aprovou/reprovou X de Y
  critérios."* Sem spec, mantém a frase SDD atual.
- Com artefatos: *"O dossiê registra N artefatos: a, b e c."* (até 3 nomes;
  N pode ser maior). Sem artefatos: nenhuma frase extra.
- Remissão final: *"O dossiê completo, com hashes e detalhes, está na
  resposta escrita."*

## Regras invioláveis

- Nenhum texto de resultado/descrição/erro; apenas ids/nomes whitelisted e
  contagens 0–9999 (artefatos 0–99).
- Hashes não são vocalizados; ficam na resposta escrita.
- O dossiê não promove confiança nem substitui validação externa.
- Nada de rede, shell, instalação ou dependência nova.

## Critérios de aceitação executáveis

- `R1420-C1`: payload aceita spec/artefatos válidos; rejeita/omite nomes
  inseguros; contagem 0–99; sem conteúdo bruto.
- `R1420-C2`: `report_completion` publica spec e artefatos declarados no
  `task.dossier`, sem alterar o restante.
- `R1420-C3`: narrador propaga spec/artefatos validados; nomes inseguros não
  entram; lista é limitada a 3.
- `R1420-C4`: fechamento fala 6 frases com spec+artefatos; 5 sem eles; nomes
  separados por vírgula e "e"; sem payload.
- `R1420-C5`: plugin só amplia com `dossier: true`; sem opt-in, 3 frases.
- `R1420-C6`: regressões R1416/R1414/R1410/R1407/R1402/R1401/R1399/R1395/
  R1379/R1377 e R886 verdes.

## Evidência

- RED observado: Python 3/3 falhando (payload sem spec/artefatos, report sem
  evento enriquecido, guide sem campos) e Node 3/3 falhando (5 frases, sem
  spec/artefatos). GREEN após implementação.
- SpecVerifier 6/6 em escopo `criteria_only` (sem histórico RED selado nem
  validação externa). Recibo:
  `/tmp/opencode/r1420-voice-dossier-plus/spec-verifier-result.json`,
  SHA-256
  `48a057bc82459db9e8573ef608b8a12526152a5e7c566a7f4fcd42902f80e006`.
- 58 testes pytest focais/regressões verdes; 60 testes Node em 11 suítes
  verdes (R1377/R1379/R1395/R1397/R1399/R1401/R1402/R1407/R1410/R1414/
  R1416/R1420).
- Smoke E2E (2026-12-01): 9 falas — saudação, início, consolidado e **6
  frases do dossiê**: desfecho + agente; *"A especificação SPEC-935-R1420
  foi verificada: aprovou 6 de 6 critérios."*; *"O dossiê registra 2
  artefatos: dossie.wav e relatorio.md."*; limite; memória; remissão.
  Relatório: `/tmp/opencode/r1420-smoke/flow.json`.
- Áudio físico: 6 WAVs Piper reais audíveis (6,91 s / 7,76 s / 4,62 s /
  6,69 s / 7,23 s / 4,89 s; hashes `6db5ad62…`, `0f815723…`, `d1c2d0d1…`,
  `2e894159…`, `9851412d…`, `073f0904…`) em
  `/tmp/opencode/r1420-smoke/audio/`. Síntese observada; audição não alegada.
- Ajustes contratuais: snapshot ganhou `spec_id`, `artifacts_count`,
  `artifact_names`; testes R1410/R1414/R1416 atualizados para o shape.
- Limites: nomes de artefato limitados a 3 e a basenames whitelisted;
  hashes não são falados; o dossiê não promove confiança nem substitui
  validação externa; nada testado num TUI real nem áudio ouvido.
