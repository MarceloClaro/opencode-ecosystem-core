# RELATORIO_R1371 — Voz local para OpenCode CLI em WSL2

Data: 2026-11-29  
Spec: `SPEC-935-R1371`  
Componente: `integrations/opencode_voice_bridge.py`  
Status: implementado localmente, sem instalação de modelo/pacote e sem validação externa.

## 1. Pergunta respondida

Qual solução de TTS do Hugging Face é mais adequada para o terminal OpenCode CLI
em WSL2 Ubuntu 24.04 e como interpretar as mensagens antes de vocalizá-las?

Resposta objetiva: **Piper (`piper-tts` + voz `rhasspy/piper-voices` pt_BR)** é a
opção mais adequada para este cenário entre as examinadas, porque roda ONNX em
CPU, funciona offline após o download, tem vozes pt_BR explícitas no Hub e exige
menos dependências que VITS/XTTS. A ponte implementada interpreta a mensagem,
gera um plano auditável e só reproduz áudio quando o operador autorizar.

Não foi medido desempenho real, não foi tocado áudio durante os testes e não
houve escuta humana. A recomendação é de arquitetura e proveniência, não de
qualidade perceptual.

## 2. Ambiente observado

- Kernel: `6.18.58.1-microsoft-standard-WSL2`; Ubuntu 24.04; Python 3.12.3;
  OpenCode CLI 1.19.5; FFmpeg presente.
- WSLg ativo: `PULSE_SERVER=unix:/mnt/wslg/PulseServer`, com sockets
  `/mnt/wslg/PulseServer`, `PulseAudioRDPSink` e `PulseAudioRDPSource`.
- `/dev/snd` contém apenas `timer`; áudio ALSA direto não está disponível.
- `paplay`, `pactl`, `ffplay`, `piper`, `onnxruntime`, `torch`, `transformers` e
  `TTS` não estavam instalados no ambiente de teste.
- `~/.config/opencode/opencode.json` não foi modificado.

Isso reforça duas decisões: saída WSLg via PulseAudio quando existir player, e
fallback para PowerShell/interop do Windows; e motor padrão `dry` para inspeção
sem depender de áudio.

## 3. Comparativo com fontes

| Candidato | Evidência verificada | Licença / restrição | Dependências | Offline após download | Decisão |
|---|---|---|---|---|---|
| `rhasspy/piper-voices` — `pt_BR/faber/medium` | Hub: ONNX de 63.221.984 bytes, 22.050 Hz, `MODEL_CARD` com dataset CC0 e Piper ≥ 1.5. Repo MIT, não gated. | Mecanismo GPL-3.0-or-later; repo de vozes MIT; projeto Piper não concede licença sobre pesos. `faber` está na lista comercial oficial, mas deriva de `hifi_tts_92` (CC BY 4.0): exige atribuição. | `piper-tts`, `onnxruntime`, `pathvalidate`; sem `torch`/`transformers`. | Sim. | **Adotado.** |
| `rhasspy/piper-voices` — `pt_BR/edresson/low` e demais pt_BR | Hub confirma `pt_BR/edresson/low` (16.000 Hz, dataset CC BY 4.0, base Ryan). | `edresson-low` não consta da lista comercial oficial por derivar de Ryan. | Mesmas de Piper. | Sim. | Alternativa listada; não padrão. |
| `facebook/mms-tts-por` | API HF: VITS, 36.285.552 parâmetros, `model.safetensors` de 145.231.352 bytes, não gated. | `cc-by-nc-4.0` (não comercial). | `torch` + `transformers`. | Sim. | **Não adotado**: mais pesado e restritivo. |
| `coqui/XTTS-v2` | API HF: `coqui-public-model-license`, amostra pt; já existe integração parcial em `integrations/dubbing_xtts.py`. | Licença pública da Coqui, restritiva. | `torch` + pacote `TTS`; pipeline pesado. | Sim. | **Não adotado** para resposta curta de terminal. |
| `hexgrad/Kokoro-82M` | API HF: Apache-2.0, mas `cardData.language = ["en"]`. | Apache-2.0. | dependências próprias. | Sim. | **Não adotado** para pt_BR sem voz oficial verificada. |
| `myshell-ai/MeloTTS` | Consulta à API HF retornou 401 nesta sessão. | Não determinada. | Não determinada. | Não determinado. | `unknown`; sem alegação. |

Latência não foi medida. A própria CLI do Piper documenta que cada chamada
recarrega o modelo e recomenda o servidor web para uso repetido
(`docs/CLI.md`). Portanto, para respostas frequentes do OpenCode, uma eventual
fase 2 poderia manter o servidor local; isso **não** foi implementado aqui.

Fontes consultadas:

- https://huggingface.co/api/models/rhasspy/piper-voices
- https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/faber/medium
- https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium/MODEL_CARD
- https://pypi.org/pypi/piper-tts/json
- https://github.com/OHF-Voice/piper1-gpl
- https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/CLI.md
- https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/VOICES.md
- https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md
- https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md
- https://huggingface.co/api/models/facebook/mms-tts-por
- https://huggingface.co/api/models/coqui/XTTS-v2
- https://huggingface.co/api/models/hexgrad/Kokoro-82M

## 4. O que foi implementado

Arquivos:

- `integrations/opencode_voice_bridge.py`
- `tests/test_r1371_opencode_voice_bridge.py`
- `specs/SPEC-935-R1371-voz-opencode-wsl.md`

Fluxo:

1. `interpret_message()` remove blocos de código, marcações de ferramentas,
   tokens especiais, código inline, links Markdown, URLs nuas, HTML e ruído de
   Markdown; preserva a prosa; trunca em fronteira de sentença e calcula
   SHA-256 do texto efetivamente falado.
2. `build_plan()` produz um plano JSON com texto interpretado, remoções, motor,
   voz, caminho do WAV, sample rate, duração, hashes e resultado da reprodução.
3. `DryEngine` grava WAV RIFF/PCM determinístico, sem dependência externa.
   `PiperEngine` importa `piper` de forma lazy e aceita
   `PIPER_MODEL_PATH`/`PIPER_CONFIG_PATH` ou `PIPER_VOICES_ROOT`.
4. `voice_files()` aceita o layout aninhado do Hub e o layout plano gravado por
   `python -m piper.download_voices`; não baixa nada automaticamente.
5. `play_wav()` tenta `paplay` → `ffplay` → PowerShell, sempre sem `shell=True`.
   `--dry-run`/`--no-play` não executam player.
6. CLI: saída JSON, código `2` para entrada/voz inválida e `3` para motor
   indisponível.

Nenhum hook, comando global, plugin ou arquivo de configuração do OpenCode foi
criado ou alterado. A ponte é uma utilidade explícita, não uma injeção
automática na resposta do assistente.

## 5. Uso sugerido ao operador

Os comandos abaixo **não foram executados nesta entrega**; eles instalam
pacote/voz e, portanto, dependem de decisão do operador.

```bash
# Demonstração imediata, sem instalar nada e sem tocar áudio:
printf 'Olá. Tudo bem?' > /tmp/opencode-resposta.txt
.venv/bin/python -m integrations.opencode_voice_bridge \
  --message-file /tmp/opencode-resposta.txt \
  --engine dry --voice faber-medium \
  --out /tmp/opencode-resposta.wav --no-play
```

Para usar a voz real:

```bash
# 1) Instalar motor (revisar licença GPL-3.0-or-later antes):
.venv/bin/python -m pip install 'piper-tts>=1.8,<2'

# 2) Baixar voz oficial para o cache local:
.venv/bin/python -m piper.download_voices pt_BR-faber-medium \
  --data-dir "$HOME/.cache/piper-voices"

# 3) Sintetizar sem reproduzir (seguro para verificar WAV e JSON):
.venv/bin/python -m integrations.opencode_voice_bridge \
  --message-file /tmp/opencode-resposta.txt \
  --engine piper --voice faber-medium \
  --out /tmp/opencode-resposta.wav --no-play
```

Se o operador autorizar reprodução e houver `paplay`/`ffplay` instalado:

```bash
PULSE_SERVER=unix:/mnt/wslg/PulseServer \
.venv/bin/python -m integrations.opencode_voice_bridge \
  --message-file /tmp/opencode-resposta.txt \
  --engine piper --voice faber-medium \
  --out /tmp/opencode-resposta.wav
```

Também é possível definir explicitamente os arquivos:

```bash
PIPER_MODEL_PATH=/caminho/pt_BR-faber-medium.onnx \
PIPER_CONFIG_PATH=/caminho/pt_BR-faber-medium.onnx.json \
.venv/bin/python -m integrations.opencode_voice_bridge \
  --stdin --engine piper --voice faber-medium --no-play < /tmp/opencode-resposta.txt
```

A Voice CLI oficial recomenda servidor web para síntese repetida; essa opção
não foi implementada e não deve ser confundida com a ponte local atual.

## 6. Verificação e recibos

- RED aceito: `tdd-4a72029c2fc542a9af5e642bca116885`.
- GREEN aceito: `tdd-25d56dbcbebe42d2878acec7dd4e018c`.
- Runner de entrega: `tdd-adb209e2e2bf4fbc8639c7dfec0ebfc3` — 12 testes,
  `returncode: 0`, `external_validation: false`.
- SpecVerifier: `verified: true`, `status: green`, `6/6` critérios,
  `red_history_valid: true`, `verification_scope: software_delivery_gate`.
- Regressões focadas: suíte R1371 + Hugging Face + R1045 + R1370 — 30 passed,
  1 warning.
- `doctor`: 22 checagens, 16 pass, 6 warn, 0 fail.

## 7. Limites anti-overclaim

- Nenhum modelo, pacote Piper, `onnxruntime`, `torch` ou `transformers` foi
  instalado; nenhum peso foi baixado.
- Nenhum WAV foi tocado ou ouvido; o motor `dry` produz silêncio determinístico
  apenas para contrato de arquivo.
- Não há medição de latência, inteligibilidade, naturalidade ou qualidade
  perceptual.
- A lista comercial oficial do Piper não é parecer jurídico. Para
  `pt_BR-faber-medium`, a cadeia `hifi_tts_92` (CC BY 4.0) exige atribuição;
  analisar uso comercial concreto continua sendo responsabilidade do operador.
- Os recibos TDD/SpecVerifier são locais; não constituem validação externa.
- O OpenCode CLI permanece sem alteração de configuração; acionar a voz exige
  chamada explícita ou autorização posterior para criar hook/comando.
