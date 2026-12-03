---
spec_id: SPEC-935-R1397
title: Estilo JARVIS padrão na voz do Core (saudação temporal, variação e prioridade)
component: integrations.opencode_core_narrator; integrations.opencode_voice_tui
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1395
  - SPEC-935-R1379
  - SPEC-935-R1377
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1397-C1:
      - tests/test_r1397_jarvis_voice_style.py::test_narrator_jarvis_variation_and_discreta_compat
    R1397-C2:
      - tests/test_r1397_jarvis_voice_style.py::test_narrator_critical_priority_floor
    R1397-C3:
      - tests/test_r1397_jarvis_voice_style_criteria.py::test_c3_time_aware_greeting
    R1397-C4:
      - tests/test_r1397_jarvis_voice_style_criteria.py::test_c4_varied_cues_and_discreta_canon
    R1397-C5:
      - tests/test_r1397_jarvis_voice_style_criteria.py::test_c5_default_style_and_safe_fallback
    R1397-C6:
      - tests/test_r1397_jarvis_voice_style_criteria.py::test_c6_regressions_green
---

# SPEC-935-R1397 — Estilo JARVIS padrão na voz do Core

## Objetivo

Aproximar a voz do plugin do comportamento de um assistente proativo: fraseado
variado e determinístico, saudação temporal ("Bom dia/Boa tarde/Boa noite,
professor…") e prioridade de fala para eventos críticos. O estilo JARVIS passa
a ser o padrão; o estilo anterior ("discreta", com frases fixas) permanece
disponível por `voiceStyle: "discreta"`.

## Decisões de projeto (consentimento do usuário)

- JARVIS é o novo padrão (`voiceStyle: "jarvis"` quando ausente).
- Eventos críticos (executor falhou, gate científico bloqueado, supervisão
  exigida) falam com cooldown reduzido de 3 s; rotina mantém 8 s.
- Saudação temporal apenas no estilo JARVIS; o modo discreto conserva a
  saudação canônica atual.

## Critérios de aceitação executáveis

- `R1397-C1`: no estilo JARVIS, o narrador varia o fraseado de forma
  determinística (rotação por contador) e o estilo `discreta` mantém
  exatamente os textos fixos anteriores.
- `R1397-C2`: tópicos críticos usam cooldown de 3 s e falam antes dos
  rotineiros; dedupe e teto de caracteres continuam valendo.
- `R1397-C3`: a saudação JARVIS varia por hora local (bom dia/boa tarde/boa
  noite) com relógio injetável; a saudação discreta permanece canônica.
- `R1397-C4`: pistas de início/falha/interrupção/nova tentativa/vazio variam
  de forma determinística no JARVIS; no modo discreto permanecem os textos
  canônicos.
- `R1397-C5`: o estilo padrão é `jarvis`; valor inválido cai no padrão sem
  erro; a opção `voiceStyle` é lida da configuração do plugin.
- `R1397-C6`: as regressões R1379/R1377/R1395 permanecem verdes (com o modo
  discreto fixado explicitamente nos testes históricos).

## Regras invioláveis

- Nenhuma frase nova vocaliza payload bruto; variação é sempre por pool
  fechado de frases fixas, nunca por conteúdo gerado.
- A determinação da variação usa contadores internos (sequência de eventos ou
  turnos); nada depende de aleatoriedade.
- Densidade discreta continua: cooldown de 8 s para rotina e teto de 5 linhas
  por turno no observador do plugin.

## Arquitetura

1. `integrations/opencode_core_narrator.py` — o narrador ganhou:
   - `resolve_style(style)`: `"discreta"` ou `"jarvis"` (padrão); inválido cai
     no JARVIS.
   - `JARVIS_POOLS`: 3 frases fixas por tópico com rotação por contador por
     tópico; `JARVIS_ATTRIBUTIONS` varia a atribuição de nome seguro.
   - `CRITICAL_TOPICS` (`task.supervision_required`,
     `scientific_pipeline.gate.blocked`, `autonomous.executor_failed`): no
     JARVIS usam cooldown de `critical_min_interval_s` (3 s) e marcador de
     tempo próprio, falando antes dos rotineiros; na discreta o cooldown é
     uniforme (8 s).
   - Cada linha JSONL declara `"style"`; o estilo vem da variável
     `OPENCODE_VOICE_CORE_STYLE` (padrão `jarvis`).
2. `integrations/opencode_voice_tui/tui.js` — opção `voiceStyle` (padrão
   `jarvis`; `"discreta"` preserva textos canônicos; inválido cai no padrão):
   - `timeAwareGreeting(now)`: saudação temporal local (bom dia 5h–11h59, boa
     tarde 12h–17h59, boa noite caso contrário), só no JARVIS.
   - `JARVIS_CUE_POOLS` com rotação determinística por pool (start, failure,
     interrupted, retry, empty); `GREETING` e os cinco textos canônicos
     continuam exportados para o modo discreta.
3. `integrations/opencode_voice_tui/core-progress.js` — parâmetro opcional
   `styleFilter`: quando o plugin está em `discreta`, linhas do narrador
   marcadas como `jarvis` são ignoradas; linhas sem estilo (legado) passam.
   O JARVIS aceita todas as linhas.

## Evidência de execução observada

- Smoke real (2026-12-01): `CoreVoiceNarrator` padrão assinado no MetaBus
  singleton; dois `task.post` seguidos produziram frases diferentes por
  rotação (`"Nova tarefa publicada no Blackboard."` → `"O orquestrador
  registrou uma tarefa."`), cada linha com `"style": "jarvis"`, e
  `task.complete` anexou `"Responsável: code-reviewer."`.
- SpecVerifier R1397: 6/6 critérios aprovados em escopo `criteria_only`;
  `red_history_valid=false` e `external_validation=false`. Recibo:
  `/tmp/opencode/r1397-voice-jarvis/spec-verifier-result.json`, SHA-256
  `929ecad911d3254fc312de72b8ba7602ff0f939cb4737e17fceb165de0d44efa`.
- Regressões observadas na mesma rodada: R1379 V2 Node 10/10, R1377 V1 Node
  8/8, R1395 Node 5/5, pytest agregado 47/47 (R1397, R1395, R1379, R1377).
- Os testes usam falantes, relógios e observadores injetados; nenhum teste
  produz áudio nem executa Piper.

## Limites

- O estilo muda apenas o texto das pistas; a síntese continua Piper local com
  a voz configurada, fora do escopo destes testes.
- Personalidade aqui é fraseado determinístico e prioridade; não há geração de
  linguagem, memória de conversa ou escuta por microfone.
- O `voiceStyle` do plugin controla as pistas da TUI e o filtro de linhas do
  narrador; o narrador (processo do orquestrador) usa
  `OPENCODE_VOICE_CORE_STYLE` para o mesmo efeito nas frases gravadas.
  Configurações conflitantes não geram erro: o JARVIS aceita todas as linhas
  e a discreta filtra apenas as marcadas como JARVIS.
