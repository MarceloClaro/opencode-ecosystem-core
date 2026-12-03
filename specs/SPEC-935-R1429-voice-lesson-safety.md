---
spec_id: SPEC-935-R1429
title: Mitigações do conteúdo no escopo — gate anti-repetição, máscara de segredos, fontes selecionáveis e modelo automático
component: integrations.opencode_voice_tui
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1428
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1429-C1:
      - tests/test_r1429_voice_lesson_safety_criteria.py::test_c1_repeat_gate
    R1429-C2:
      - tests/test_r1429_voice_lesson_safety_criteria.py::test_c2_secret_mask
    R1429-C3:
      - tests/test_r1429_voice_lesson_safety_criteria.py::test_c3_sources
    R1429-C4:
      - tests/test_r1429_voice_lesson_safety_criteria.py::test_c4_model_autoselect
    R1429-C5:
      - tests/test_r1429_voice_lesson_safety_criteria.py::test_c5_e2e
    R1429-C6:
      - tests/test_r1429_voice_lesson_safety_criteria.py::test_c6_regressions
---

# SPEC-935-R1429 — Mitigações do conteúdo no escopo

## Mitigações

1. **Gate anti-repetição (pós-LLM)**: antes de vocalizar, a resposta da LLM
   é comparada com o trecho; se qualquer 6-grama do trecho (≥ 12 chars)
   aparecer na resposta, ela é descartada e o template de aula é usado.
   Repetição literal do trecho fica impossível, independentemente do prompt.
2. **Máscara de segredos (pré-envio)**: o trecho é mascarado antes do
   endpoint — valores de `password|passwd|secret|token|api_key|apikey|
   authorization|bearer`, emails e blocos `-----BEGIN …-----` viram `***`.
3. **Fontes selecionáveis**: `lessonContentSources` (whitelist de
   `tool_success`, `shell`, `tool_failed`) limita quais saídas chegam ao
   explicador; fontes fora da lista ficam sem trecho. Default: todas.
4. **Modelo automático**: sem `lessonModel`, o bootstrap lê
   `GET /v1/models` e usa o primeiro `id` disponível; a escolha é registrada
   em memória e não é alegada como execução real do modelo.

## Regras invioláveis

- A máscara é melhor esforço: não garante remoção de todos os segredos; o
  gate anti-repetição é a garantia determinística de não vocalizar o trecho.
- O trecho (mesmo mascarado) nunca é logado pelo plugin.
- Nada de rede além do endpoint local; sem shell; sem dependência nova.

## Critérios de aceitação executáveis

- `R1429-C1`: resposta que repete trecho (6-grama comum) é rejeitada e cai
  no template; resposta sem sobreposição é aceita.
- `R1429-C2`: trecho com segredos é mascarado antes do envio; o body do
  endpoint não contém os valores originais.
- `R1429-C3`: fontes fora de `lessonContentSources` não geram trecho no
  contexto; default inclui todas.
- `R1429-C4`: sem `lessonModel`, o modelo vem do `GET /v1/models` (primeiro
  id) e é usado no request.
- `R1429-C5`: E2E com stub: segredo mascarado no log do endpoint; resposta
  que repete o trecho cai no template; resposta limpa é falada.
- `R1429-C6`: regressões R1428/R1427/R1423/R1422/R1420/R1416/R1414/R1410/
  R1407/R1402/R1401/R1399/R1395/R1379/R1377 e R886 verdes.

## Evidência

- RED observado: `maskSecrets`/`repeatsExcerpt` ausentes; GREEN com 5/5
  testes Node (gate, máscara, fontes, modelo automático, E2E).
- SpecVerifier 6/6 em escopo `criteria_only` (sem histórico RED selado nem
  validação externa). Recibo:
  `/tmp/opencode/r1429-voice-lesson-safety/spec-verifier-result.json`,
  SHA-256
  `ad63e31af8d9ea34777fc3c0b58cabe5ce4201ad94a6a2f106988a1d634c8c2c`.
- E2E: segredo `password=supersecreto-987` foi mascarado e **não apareceu**
  no log do endpoint stub; resposta que repetiu o trecho caiu no template
  determinístico; resposta limpa foi falada.
- Limites: a máscara é melhor esforço (padrões comuns); o gate
  anti-repetição é a garantia determinística de não vocalizar o trecho; o
  modelo automático do `GET /v1/models` não prova execução real do modelo.
