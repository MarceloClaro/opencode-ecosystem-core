---
spec_id: SPEC-935-R1371
title: Ponte de voz para OpenCode CLI em WSL2 com interpretação de mensagens
component: integrations.opencode_voice_bridge
status: implemented
test_file: tests/test_r1371_opencode_voice_bridge.py
depends_on:
  - SPEC-935-R1045
  - SPEC-935-R1370
---

# SPEC-935-R1371 — Ponte de voz para OpenCode CLI em WSL2

## Objetivo

Oferecer uma ponte local, auditável e opcional para que mensagens do OpenCode
CLI sejam convertidas em fala no WSL2. O núcleo resolve dois problemas: (1)
interpretar a mensagem antes de falar, removendo código, ferramentas e ruído de
Markdown; (2) sintetizar com um motor leve em CPU e reproduzir pelo áudio do
WSLg, com fallback explícito.

## Evidência de busca (Hugging Face Hub)

Consultas feitas em 2026-11-29 via `https://huggingface.co/api/models/...`:

- `rhasspy/piper-voices` — MIT, não gated. Vozes `pt/pt_BR/faber/medium`
  (ONNX 63.221.984 bytes, 22.050 Hz, MODEL_CARD com dataset CC0, requer
  Piper ≥ 1.5), `pt/pt_BR/edresson/low` (16.000 Hz, dataset CC BY 4.0),
  `pt/pt_BR/cadu/medium` e `pt/pt_BR/jeff/medium`.
- `piper-tts` no PyPI — versão 1.8.0, GPL-3.0-or-later, dependências de runtime
  `onnxruntime>=1,<2` e `pathvalidate>=3,<4`.
- Documentação oficial atual do projeto (`OHF-Voice/piper1-gpl`): instalação com
  `pip install piper-tts`, download com `python3 -m piper.download_voices <voz>
  --data-dir <DIR>` e aviso de que a CLI recarrega o modelo a cada chamada,
  recomendando o servidor web para uso repetido. A licença do mecanismo é
  GPL-3.0-or-later; o projeto não concede licença sobre os pesos de vozes.
  `pt_BR-faber-medium` consta da lista comercial oficial na cadeia
  `hifi_tts_92` (CC BY 4.0, com atribuição); `pt_BR-cadu-medium` e
  `pt_BR-jeff-medium` constam na cadeia `rdh` (CC0); `edresson-low` não consta
  da lista por derivar da voz Ryan. Fonte: `docs/LICENSING.md` e
  `docs/COMMERCIAL_USE.md`.
- `facebook/mms-tts-por` — VITS, 36.285.552 parâmetros, `model.safetensors`
  com 145.231.352 bytes, licença `cc-by-nc-4.0`, exige `torch` + `transformers`.
- `coqui/XTTS-v2` — licença `coqui-public-model-license`, dependência de
  `torch`/`TTS`; já existe integração parcial em `integrations/dubbing_xtts.py`.
- `hexgrad/Kokoro-82M` — Apache-2.0, porém o card declara `language: ["en"]`;
  não adotado para pt_BR sem evidência de voz portuguesa oficial.
- `myshell-ai/MeloTTS` — consulta à API retornou 401; sem evidência pública
  suficiente nesta sessão, registrado como `unknown`.

A recomendação é Piper: menor dependência, inferência ONNX em CPU, vozes
pt_BR explícitas no Hub e funcionamento offline após o download. Nenhum modelo
foi baixado, instalado ou executado nesta entrega.

## Escopo

### Incluído

1. Interpretador determinístico de texto: remove blocos de código, código
   inline, links Markdown, URLs nuas, marcadores de lista/título e tags HTML;
   preserva prosa; trunca em fronteira de sentença com hash SHA-256 do texto falado.
2. Motor `dry` sem dependências externas, que grava WAV válido (RIFF/PCM) para
   testes e inspeção; motor `piper` com import lazy e fallback controlado. A
   resolução de arquivos aceita tanto a árvore do Hub quanto o layout plano
   gravado por `python -m piper.download_voices`.
3. Seletor de player para WSL2 na ordem `paplay` → `ffplay` → PowerShell via
   interop do Windows, sempre sem `shell=True`; modo `--dry-run` nunca executa.
4. CLI `python -m integrations.opencode_voice_bridge` com `--message-file` ou
   `--stdin`, saída JSON e limites explícitos de caráteres.
5. Catálogo de vozes/modelos com origem, licença e status de adoção, separando
   licença de código de licença de weights/dataset.

### Fora de escopo

- Instalar `piper-tts`, `onnxruntime`, vozes, pacotes apt ou modelos.
- Alterar `~/.config/opencode/opencode.json`, `cli.json`, hooks ou plugins do
  OpenCode; nenhuma configuração global é modificada.
- Baixar weights, clonar voz, enviar texto para serviço pago, tocar áudio
  durante os testes ou alegar que a síntese foi ouvida por humano.
- Garantir qualidade perceptual, latência real, licença comercial ou
  inteligibilidade; isso exige medição e revisão do operador.

## Contratos

- `interpret_message(text, max_chars=...)` retorna `spoken_text`,contagens de remoção, `truncated`, `raw_chars`, `spoken_chars` e `sha256`.
- O truncamento prefere a última sentença que caiba em `max_chars`; se não
  houver sentença, corta em fronteira de palavra e acrescenta ellipsis.
- `select_engine(name, importer=..., allow_missing=...)` nunca importa
  dependência no caminho `dry`; ausência de Piper gera erro com instrução de
  instalação, salvo se `allow_missing=True`, quando retorna `dry` com razão.
- `voice_files(voice, root=...)` não baixa arquivos: honra `PIPER_MODEL_PATH` e
  `PIPER_CONFIG_PATH`, depois procura o layout aninhado do Hub e, por fim, o
  layout plano do downloader oficial.
- `play_wav(path, dry_run=...)` retorna um registro com `player`, `executed`,
  `returncode`/`reason`; falha de um player tenta o seguinte, sem exceção
  não tratada.
- A CLI imprime JSON com `ensure_ascii=False` e códigos de saída distintos para
  entrada ausente (2) e motor indisponível (3).

## Critérios de aceitação executáveis

- `C1` O interpretador remove blocos de código, código inline, links Markdown e URLs nuas, preservando a prosa e registrando as remoções.
- `C2` O interpretador trunca em fronteira de sentença, sinaliza `truncated` e produz SHA-256 estável do texto falado.
- `C3` O motor `dry` grava WAV RIFF/PCM válido com metadados de sample rate e duração; a seleção `piper` sem dependência falha com instrução ou faz fallback explícito.
- `C4` O player em modo `dry-run` nunca chama subprocess; com `paplay` disponível ele é escolhido antes de `ffplay`, que só é usado como fallback.
- `C5` A CLI de ponta a ponta lê arquivo, interpreta, sintetiza em `dry`, opcionalmente não toca e imprime JSON com caminho do WAV e hash.
- `C6` O catálogo registra caminhos/licenças verificados do Hub e marca Kokoro como `not_adopted` para pt_BR e MeloTTS como `unknown`.

## Verificação executada e limite

Ciclo final executado localmente no `.venv`:

- RED aceito: `tdd-4a72029c2fc542a9af5e642bca116885` (12 testes, incluindo o
  layout plano do downloader oficial e os metadados de licenciamento).
- GREEN aceito: `tdd-25d56dbcbebe42d2878acec7dd4e018c`, com par RED→GREEN
  verificado pelo histórico TDD.
- Runner de entrega: `tdd-adb209e2e2bf4fbc8639c7dfec0ebfc3`, `12 passed`,
  `returncode: 0`, `external_validation: false`.
- SpecVerifier: `verified: true`, `status: green`, `passed_count: 6`,
  `total_count: 6`, `red_history_valid: true`,
  `verification_scope: software_delivery_gate`,
  `evidence_contract_mode: legacy`.
- Regressões focadas: `tests/test_r1371_opencode_voice_bridge.py`,
  `tests/test_huggingface_co.py`, `tests/test_r1045_tts_batch.py` e
  `tests/test_r1370_dubbing_integration.py` — 30 passed, 1 warning.
- `doctor`: 22 checagens, 16 pass, 6 warn, 0 fail.

Registros anteriores preservados no ledger: RED `tdd-276dc654a1c14ad8abdea16dcd68f5f6`,
GREEN `tdd-aab50f4d9bdb4859967d72a206d88449` e entrega
`tdd-0c2ec5cc17e04ffbb347829d591c9ad5` (11 testes). O ciclo final os sucede
após a ampliação da cobertura e da proveniência de licenças.

Testes provam apenas contratos locais de software e proveniência declarada; não
provam que o áudio foi ouvido, que a voz é inteligível, que a licença permite
qualquer uso específico ou que a latência é aceitável. Nenhum modelo, pacote,
player apt ou configuração externa foi instalado por esta spec.
