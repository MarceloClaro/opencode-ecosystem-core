---
spec_id: SPEC-935-R1401
title: Mitigações de robustez da voz — interrupção, streaming, fallback e normalização local
component: integrations.opencode_voice_bridge; integrations.opencode_voice_tui
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1399
  - SPEC-935-R1397
  - SPEC-935-R1395
  - SPEC-935-R1379
  - SPEC-935-R1377
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1401-C1:
      - tests/test_r1401_voice_mitigations_criteria.py::test_c1_interruption
    R1401-C2:
      - tests/test_r1401_voice_mitigations_criteria.py::test_c2_streaming
    R1401-C3:
      - tests/test_r1401_voice_mitigations_criteria.py::test_c3_fallback_engine
    R1401-C4:
      - tests/test_r1401_voice_mitigations_criteria.py::test_c4_normalization
    R1401-C5:
      - tests/test_r1401_voice_mitigations_criteria.py::test_c5_bounded_sem_shell
    R1401-C6:
      - tests/test_r1401_voice_mitigations_criteria.py::test_c6_regressions_green
---

# SPEC-935-R1401 — Mitigações de robustez da voz

## Objetivo

Aplicar quatro mitigações descobertas por pesquisa em fontes externas
(`renjfk/opencode-voice`, MIT; `MasuRii/opencode-smart-voice-notify`, MIT —
apenas padrões, nenhum código copiado) ao plugin de voz local:

- **M1 — interrupção**: ao iniciar novo turno, abortar a fala em curso e
  descartar a fila obsoleta, sem aviso espúrio e sem bloquear o despacho de
  eventos.
- **M2 — streaming**: reproduzir Piper em PCM raw (chunks
  `audio_int16_bytes` → paplay/ffplay via stdin), sem WAV temporário; opt-in.
- **M3 — fallback de motor**: `--engine auto` tenta piper → espeak-ng →
  plano neutro sem exceção; `espeak` explícito com síntese WAV sem shell.
- **M4 — normalização local**: transformar a resposta final em fala natural
  por LLM local OpenAI-compatível (3 modos adaptados do padrão externo),
  opt-in, com timeout e fallback silencioso para o texto original.

## Decisões de projeto (consentimento do usuário)

- Implementar M1+M2+M3+M4 juntas; smoke real de áudio antes de fechar.
- `streamAudio`, `fallbackEngine` e `normalize.enabled` são **opt-in**
  (default off) para preservar os argumentos fixos do caminho padrão
  (R1379-C6: `["--stdin","--engine","piper","--voice"]`).
- A ponte usa a biblioteca `piper-tts` (não o binário); streaming = chunks
  encadeados no stdin do player com argumentos de lista, nunca `shell=True`.
- A normalização aplica-se apenas ao consolidado final; frases fixas
  (saudação, pistas, briefing) permanecem canônicas.
- Local-only: nenhum serviço em nuvem; o endpoint de normalização padrão é
  `http://127.0.0.1:9379/v1` (operador fornece o modelo local).

## Critérios de aceitação executáveis

- `R1401-C1`: o início de um turno novo aborta a fala em curso (controller
  abortado → rejeição silenciosa, sem `logger.warn`) e pula itens enfileirados
  já abortados; o despacho de eventos continua não bloqueante (R1379-C11).
- `R1401-C2`: `stream_raw_speak` canaliza chunks PCM para paplay
  (`--raw --rate=<r> --format=s16le --channels=1`) ou ffplay
  (`-f s16le -ar <r> -ac 1 -i pipe:0`) via stdin, sem `shell=True`, calcula
  hash do PCM e não escreve WAV; sem player raw, o plano cai no caminho WAV;
  o plugin só passa `--stream` com `streamAudio: true`.
- `R1401-C3`: `select_engine` aceita `espeak`; `EspeakEngine.synthesize_wav`
  executa `espeak-ng -v pt-br --stdout` sem shell e valida o cabeçalho RIFF;
  `engine="auto"` resolve piper → espeak → plano `engine:"none"` sem exceção;
  a CLI expõe `--engine {dry,piper,espeak,auto}`.
- `R1401-C4`: com `normalize.enabled`, o consolidado final passa pelo
  normalizador injetável antes de ser delimitado; normalizador ausente,
  falho, timeout ou resposta não textual devolvem o texto original em
  silêncio; com `normalize` desligado, o caminho permanece idêntico ao atual.
- `R1401-C5`: todas as execuções externas usam listas de argumentos (nunca
  shell); o texto normalizado é delimitado por `normalize.maxChars`; nenhum
  log contém conteúdo de resposta (bruto ou normalizado); densidade discreta
  (cooldown 8 s, teto 5 linhas/turno, 200 chars) preservada.
- `R1401-C6`: as regressões R1377/R1379/R1395/R1397/R1399 permanecem verdes.

## Regras invioláveis

- Nenhum trecho de payload vocalizado ou registrado em log; apenas frases
  fixas e conteúdo delimitado.
- Nenhuma execução com shell interpretado (`shell=True` proibido); processos
  externos recebem listas de argumentos.
- Nenhum modelo é baixado por este módulo; espeak-ng e o endpoint de
  normalização são responsabilidade do operador.
- Mitigações são opt-in; o comportamento padrão existente não muda.

## Evidência de execução observada

- SpecVerifier R1401: 6/6 critérios aprovados em escopo `criteria_only`;
  `red_history_valid=false` e `external_validation=false`. Recibo:
  `/tmp/opencode/r1401-voice-mitigations/spec-verifier-result.json`, SHA-256
  `c2c67235f46b1ad9e6b1176c44b3da6737648ee9d3a4beffda93bc1f186258fd`.
- Smoke real de síntese (2026-12-01): `build_plan` com `engine="piper"` e a
  voz local `pt_BR-faber-medium` produziu WAV real — RIFF/PCM 16 bits,
  mono, 22050 Hz, 107264 frames, 4,865 s, 214572 bytes, 192602 bytes PCM
  não nulos (sinal audível), SHA-256 `de4a15a4…` idêntico ao do plano.
- Smoke real de streaming: `stream_raw_speak` com Piper real gerou 154112
  bytes PCM crus (136090 não nulos), 3,495 s, sem nenhum WAV escrito, hash
  `733d3134…` conferido; o player raw foi simulado por coletor de arquivo
  porque paplay/ffplay estão ausentes nesta máquina (registrado, não
  alegado). Sem player raw, `build_plan(stream=True)` caiu no caminho WAV
  (`stream: false`) e reproduziu via PowerShell SoundPlayer (returncode 0;
  audibilidade não verificada — não alegada).
- CLI real: `--engine auto --no-play` venceu com piper (WAV 89344 frames);
  `--engine espeak` ausente retornou exit 3 com mensagem clara; o parser
  recusa motor desconhecido (exit 2).
- Normalização: endpoint local `127.0.0.1:9379` desligado → fallback
  silencioso para o texto original em 136 ms, sem log de conteúdo.
- Regressões verdes na mesma rodada: R1401 Python 13/13 e Node 6/6;
  suites Node R1377 8/8, R1379 10/10, R1395 5/5, R1397 4/4, R1399 3/3.
- Ajustes contratuais documentados nos testes históricos: com o M1, um
  turno novo descarta a fila obsoleta; os testes R1377-C4, R1379-C5 e
  R1397-C4 agora ritmam os emits para que cada anúncio fale antes do
  próximo busy — as propriedades originais (textos canônicos, rotação
  determinística, ausência de conteúdo cru) permanecem idênticas.

## Limites

- A interrupção só cobre fala iniciada pelo plugin (controllers locais);
  áudio reproduzido fora da fila do plugin não é alcançável.
- O streaming exige player raw (paplay/ffplay); sem player, o caminho WAV
  continua valendo (e PowerShell SoundPlayer é o último recurso no WSL2).
- A normalização depende de um endpoint local OpenAI-compatível fornecido
  pelo operador; sem ele, a fala usa o texto interpretado atual.
- Smoke real declara apenas o que foi observado (arquivos, hashes,
  processos); reprodução audível não é alegada sem player e alto-falante.
- `EspeakEngine` e a normalização não foram exercitados com o binário/LLM
  reais (ausentes); os caminhos de indisponibilidade foram provados.
