---
spec_id: SPEC-935-R1395
title: Narração vocal discreta do Core (MetaBus para JSONL para TUI)
component: integrations.opencode_core_narrator; integrations.opencode_voice_tui
status: implemented
test_file: testsdepends_on:
  - SPEC-935-R1379
  - SPEC-935-R1377
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1395-C1:
      - tests/test_r1395_core_narrator.py::test_topic_mapping_is_deterministic_and_short
    R1395-C2:
      - tests/test_r1395_core_narrator.py::test_cooldown_and_dedupe_bound_writes
    R1395-C3:
      - tests/test_r1395_core_narrator.py::test_payload_sanitization_and_unknown_topics_ignored
    R1395-C4:
      - tests/test_r1395_core_narrator.py::test_default_on_opt_out_and_test_isolation
    R1395-C5:
      - tests/test_r1395_core_voice_narration_criteria.py::test_c5_watcher_cooldown_cap_and_truncation
    R1395-C6:
      - tests/test_r1395_core_voice_narration_criteria.py::test_c6_watcher_silent_and_robust_lifecycle
    R1395-C7:
      - tests/test_r1395_core_voice_narration_criteria.py::test_c7_plugin_default_on_opt_out
    R1395-C8:
      - tests/test_r1395_core_voice_narration_criteria.py::test_c8_r1379_r1377_regressions_green
---

# SPEC-935-R1395 — Narração vocal discreta do Core

## Objetivo

Permitir que o plugin de voz explique, em paralelo e de forma discreta, o que o
Core (orquestrador MarceloClaro) está fazendo durante uma sessão OpenCode.
O Core publica eventos no MetaBus; um narrador Python os converte em frases
curtas, sanitizadas e em português, gravadas num arquivo JSONL; o plugin TUI
observa esse arquivo e vocaliza novas linhas pela fila de voz existente.

## Decisões de projeto (consentimento do usuário)

- Canal: MetaBus → JSONL local, observado por polling; sem rede nem servidor.
- Densidade: discreta — cooldown de 8 s, máximo de 5 linhas por turno, frases
  curtas (máximo de 200 caracteres por linha).
- Ativação: ligada por padrão (opt-out). `OPENCODE_VOICE_CORE_NARRATOR=0`
  desliga o escritor; a opção `coreProgress.enabled=false` desliga o plugin;
  a ausência do arquivo é silêncio normal, nunca erro.

## Critérios de aceitação executáveis

- `R1395-C1`: o narrador mapeia cada tópico MetaBus conhecido para uma frase
  curta determinística em PT-BR, sem copiar payload; o texto nunca excede 200
  caracteres.
- `R1395-C2`: eventos dentro do cooldown (8 s) não geram linha; texto idêntico
  consecutivo é deduplicado; as linhas são JSONL válidas com sequência
  crescente.
- `R1395-C3`: nomes de agente só entram na frase quando casam o padrão seguro
  (`[A-Za-z0-9._-]{1,48}`); tópicos desconhecidos são ignorados; falha de
  escrita desativa o narrador sem levantar exceção.
- `R1395-C4`: a ativação padrão é ligada, com opt-out por
  `OPENCODE_VOICE_CORE_NARRATOR=0` e isolamento de teste via
  `PYTEST_CURRENT_TEST`; a instalação devolve um handle com unsubscribe.
- `R1395-C5`: o observador do plugin aplica cooldown, teto por turno e
  truncamento de linha; a fila permanece serial e não bloqueante.
- `R1395-C6`: o observador é silencioso quando o arquivo não existe, ignora
  linhas malformadas, trata recomeço de sequência e para de vez no dispose.
- `R1395-C7`: a opção `coreProgress` é habilitada por padrão e pode ser
  desligada por configuração; valores inválidos caem em padrões seguros.
- `R1395-C8`: as regressões R1379 (V2) e R1377 (V1) permanecem verdes com o
  novo comportamento padrão, usando fábrica de observador injetada nos testes.

## Arquitetura

1. `integrations/opencode_core_narrator.py` — narrador Python:
   - `TOPIC_NARRATIONS`: mapa tópico → (frase, campo_opcional). Tópicos
     cobertos: `task.post`, `task.cfp`, `task.volunteer`, `task.assigned`,
     `task.complete`, `task.supervision_required`, `agent.register`,
     `memory.query`, `memory.retrieved`, `sdd.spec.loaded`,
     `scientific_pipeline.gate.blocked`, `metacognition.reflect_request`,
     `autonomous.executor_failed`. Demais tópicos são ignorados.
   - `default_progress_path(env)`: `OPENCODE_VOICE_CORE_PROGRESS` ou
     `$XDG_STATE_HOME|~/.local/state/opencode-ecosystem-core/voice-core-progress.jsonl`.
   - `narration_enabled(env)`: falso com `OPENCODE_VOICE_CORE_NARRATOR=0` ou
     `PYTEST_CURRENT_TEST` presente; verdadeiro caso contrário.
   - `install_default_narrator(metabus)`: assina `"*"` com identidade lógica
     `opencode_core_narrator` e devolve `{narrator, unsubscribe}` (ou `None`).
   - `CoreVoiceNarrator`: cooldown, dedupe, sanitização, escrita com falha
     desativante (uma única advertência, nunca exceção).
2. `integrations/opencode_voice_tui/core-progress.js` — observador Node com
   dependências injetáveis (timers, leitura, existência, enqueue): polling de
   2 s com `unref`, marcador por índice de linha (recomeço de arquivo aceito),
   `resetTurn()` no início de turno, `stop()` no cleanup.
3. `integrations/opencode_voice_tui/tui.js` — opção `coreProgress` resolvida
   em `configFrom` com padrões seguros; observador criado via fábrica injetável
   (`coreProgressFactory`) e conectado à mesma `enqueue`; reset no
   `session.status busy`; stop no dispose.
4. `marceloclaro/orchestrator.py` — instala o narrador padrão no `__init__`
   quando habilitado; o processo encerra a assinatura ao sair.

## Regras invioláveis

- A narração jamais vocaliza payload bruto de ferramenta, terminal, erro ou
  conteúdo de resposta; apenas frases fixas com campos seguros validados.
- A voz continua não bloqueante: o observador usa timers `unref` e a mesma fila
  serial; nenhuma exceção do narrador pode interromper o Core ou a TUI.
- Sem arquivo, silêncio. Sem evento mapeado, silêncio. Sem sobreposição com o
  consolidado final: linhas do Core são complemento, não substituição.

## Evidência de execução observada

- Smoke de integração real (2026-12-01): `install_default_narrator` sobre o
  MetaBus singleton recebeu `task.post` e gravou uma linha JSONL com a frase
  fixa esperada; um segundo evento dentro do cooldown de 8 s foi silenciado
  pelo próprio narrador.
- SpecVerifier R1395: 8/8 critérios aprovados em escopo `criteria_only`;
  `red_history_valid=false` e `external_validation=false`. Recibo:
  `/tmp/opencode/r1395-voice-narration/spec-verifier-result.json`, SHA-256
  `3578d7d99e7eedf1a2fb6bf7fd9b2e4ac8cc39c87865ecb0b7f315584b2f3ec9`.
- Regressões observadas na mesma execução: V2 Node 10/10, V1 Node 8/8,
  Pytest R1379/R1377 32/32, narrador 5/5, ponte de critérios 9/9.
- Os testes de narração usam falantes e observadores injetados; nenhum teste
  produz áudio nem executa Piper.

## Limites

- A fala resultante depende de Piper real fora do escopo destes testes; os
  testes usam falantes injetados e não produzem áudio.
- A narração cobre apenas os tópicos listados; atividade não publicada no
  MetaBus não é narrada.
- Este mecanismo não cria rede, não lê credenciais e não altera o
  comportamento das regressões R1379/R1377 (observador injetado nos testes).
