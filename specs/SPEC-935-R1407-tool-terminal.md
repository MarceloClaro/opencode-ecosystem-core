---
spec_id: SPEC-935-R1407
title: Vocalização de conclusão/falha de ferramenta e terminal, teto configurável e nome seguro da ferramenta
component: integrations.opencode_voice_tui
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1402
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
    R1407-C1:
      - tests/test_r1407_tool_terminal_criteria.py::test_c1_outcome_speech
    R1407-C2:
      - tests/test_r1407_tool_terminal_criteria.py::test_c2_configurable_cap
    R1407-C3:
      - tests/test_r1407_tool_terminal_criteria.py::test_c3_tool_names
    R1407-C4:
      - tests/test_r1407_tool_terminal_criteria.py::test_c4_malformed_safety
    R1407-C5:
      - tests/test_r1407_tool_terminal_criteria.py::test_c5_regressions_green
---

# SPEC-935-R1407 — Vocalização de ferramenta e terminal (extensão)

## Diagnóstico de partida (documentado no MetaBus, obs `2435cbda…`)

Hoje o plugin anuncia o **início** das ferramentas em frases fixas por
categoria (files/edit/terminal/web/other), com dedup por categoria e teto
fixo de 2 anúncios por turno. O **resultado** das ferramentas e a **saída do
terminal** são silenciados por contrato (`SILENT_RAW_OUTPUT_EVENT_TYPES`
descarta `session.tool.success`, `session.tool.failed` e
`session.shell.ended`), para nunca vocalizar payload. O nome da ferramenta
nunca é falado. A narração do Core (R1395) cobre o progresso interno, não o
conteúdo do terminal.

## Objetivo

Estender a vocalização, mantendo o contrato inviolável (nunca vocalizar
payload):

- **M11 — conclusão e falha**: frases fixas por categoria ao terminar/falhar
  cada ferramenta e comando de terminal; conclusão só é falada para
  categorias anunciadas no início do turno; falha é falada mesmo sem
  anúncio prévio; dedup por categoria por turno; saída/erro/comando jamais
  transportados.
- **M12 — teto configurável**: `toolAnnouncementsPerTurn` opt-in (padrão 2,
  mínimo 1, máximo 6; valores inválidos caem no padrão).
- **M13 — nome da ferramenta**: opt-in `toolNames`; apenas nomes que casam
  com `^[a-z0-9][a-z0-9._-]{0,31}$` (case-insensitive) entram em frases
  fixas por categoria; qualquer outro nome cai na frase canônica.

## Decisões de projeto (consentimento do usuário)

- Implementar M11+M12+M13 juntas, com rodada disciplinada (SDD/TDD,
  SpecVerifier, smoke real, ciclo evolutivo) e o diagnóstico acima
  registrado no MetaBus.
- Conclusão de shell só é falada se a categoria terminal foi anunciada;
  falha de shell exige evidência explícita (exit code ≠ 0 ou status fora de
  exited/completed/success/ok); sem evidência, é conclusão. Isso preserva
  R1379-C9 (silêncio para shells concluídos sem anúncio prévio).
- `session.tool.failed` é, por si, evidência de falha: fala-se a falha fixa
  mesmo sem anúncio prévio. O teste histórico R1379-C8 é atualizado para as
  falas fixas, preservando todas as asserções anti-vazamento.
- Eventos malformados (incluindo proxies que lançam em qualquer leitura)
  são descartados em silêncio: o adaptador V2→legado passa a ser protegido
  por try/catch e o conjunto de tipos silenciados na origem deixa de
  existir — o anti-vazamento mora agora nos mapeamentos (que só transportam
  sessionID e metadados mínimos, nunca output/stdout/stderr/error/command).

## Critérios de aceitação executáveis

- `R1407-C1`: conclusão de ferramenta é falada apenas para categorias
  anunciadas no turno; falha é falada mesmo sem anúncio; dedup por categoria
  por turno; nenhuma fala contém payload (output, conteúdo, metadados,
  comando).
- `R1407-C2`: `toolAnnouncementsPerTurn` configurável com teto mínimo 1 e
  máximo 6; valor inválido cai no padrão 2; o padrão preserva as frases
  canônicas e o teto de R1377/R1379.
- `R1407-C3`: com `toolNames` ligado, nomes da whitelist aparecem em frases
  fixas por categoria; nomes fora da whitelist caem na frase canônica; com
  `toolNames` desligado (padrão), as frases canônicas permanecem idênticas.
- `R1407-C4`: eventos malformados ou com propriedades que lançam são
  descartados sem interromper a TUI; o plugin continua funcionando nos
  eventos seguintes.
- `R1407-C5`: regressões R1377/R1379/R1395/R1397/R1399/R1401/R1402
  permanecem verdes (com o ajuste contratual documentado em R1379-C8).

## Regras invioláveis

- Nenhum trecho de output/resultado/comando/erro é vocalizado, registrado
  ou transportado; apenas frases fixas e o nome whitelisted.
- Nenhuma execução externa nova; nenhuma dependência nova; nenhum download.
- O padrão (sem opt-in) preserva exatamente o comportamento atual.

## Evidência de execução observada

- SpecVerifier R1407: 5/5 critérios aprovados em escopo `criteria_only`;
  `red_history_valid=false` e `external_validation=false`. Recibo:
  `/tmp/opencode/r1407-tool-terminal/spec-verifier-result.json`, SHA-256
  `31129b1f26307b512b0243671d6c9318836af0b2178b75d633585063e42f4f5f`.
- Suíte nova Node R1407 7/7; ponte de critérios 5/5 (inclui as regressões
  R1377/R1379/R1395/R1397/R1399/R1401/R1402, Node e pytest).
- Smoke real (2026-12-01):
  - Sequência determinística do plugin (speaker imediato): read/bash →
    conclusões "Concluí a consulta dos arquivos." e "Concluí o comando no
    terminal." com outputs "SEGREDO" injetados nos eventos — zero payload
    vocalizado; hash da sequência `c1ca5dd4…` em
    `/tmp/opencode/r1407-tool-terminal/smoke-sequence.json`.
  - Áudio físico: as duas frases novas sintetizadas com Piper real e a voz
    local `pt_BR-faber-medium` produziram WAVs RIFF/PCM audíveis —
    "Concluí o comando no terminal." (43008 frames, 1,95 s, hash
    `910755f3…`) e "A consulta dos arquivos falhou; confira o terminal."
    (64768 frames, 2,937 s, hash `7d5fe215…`).
- Ajustes contratuais documentados nos testes históricos: R1379-C8 e
  R1379-C10 agora esperam a frase fixa de falha de ferramenta
  ("A ferramenta falhou; confira o terminal."), preservando todas as
  asserções anti-vazamento; R1379-C9 permaneceu intacto (conclusão de shell
  só fala se a categoria foi anunciada e a falha exige evidência).
- Diagnóstico de partida registrado no MetaBus (observação
  `2435cbda-4219-42ba-b5dc-223e9c931c04`).

## Limites

- A conclusão só existe para categorias anunciadas; ferramentas cortadas
  pelo teto não têm conclusão falada (mas a falha sempre fala).
- A detecção de falha de shell depende dos campos disponíveis no evento
  (exit code ou status); shells com falha silenciosa não detectável são
  tratados como conclusão.
- O nome da ferramenta é opt-in e whitelisted; nomes desconhecidos ou
  estranhos nunca são falados.
