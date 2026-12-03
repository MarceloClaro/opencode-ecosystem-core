# Curadoria GitHub — tradução e dublagem PT-BR

**Consulta:** API pública do GitHub e arquivos upstream, observados em
2026-11-29. URLs de branch principal são mutáveis. `pushed_at` é sinal de
atividade do repositório, não qualidade, segurança nem compatibilidade. Nenhum
projeto abaixo foi clonado, instalado ou executado nesta tarefa.

## Candidatos com melhor aderência

| Projeto | Evidência upstream observada | Uso possível | Decisão Core |
|---|---|---|---|
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | API GitHub declarou licença MIT e `pushed_at=2026-11-25`; README descreve Whisper com CTranslate2. | Alternativa de ASR local em CPU/GPU, benchmarking contra o fluxo existente e cache por áudio/modelo/parâmetros. | **Prototipar somente após spec/benchmark.** Pesos/modelo Whisper têm termos próprios; não inferir licença dos pesos pela MIT do código. |
| [whisper.cpp](https://github.com/ggml-org/whisper.cpp) | API declarou MIT e `pushed_at=2026-11-26`; repositório descreve port C/C++ de Whisper. | ASR CPU/Metal/CUDA e opção de runtime portátil. | **Candidato de benchmark**, sem speedup presumido; verificar pesos, build e resultados no host. |
| [WhisperX](https://github.com/m-bain/whisperX) | API declarou BSD-2-Clause e `pushed_at=2026-11-21`; descrição upstream: ASR, timestamps por palavra e diarização. | Alinhamento/diarização opcional após comparar com o pipeline local; potencialmente útil para timing de dublagem. | **Prototipar sob flag.** Dependências e modelos de alinhamento/diarização são licenças separadas; pyannote pode exigir acesso/termos próprios. |
| [pyannote.audio](https://github.com/pyannote/pyannote-audio) | API declarou MIT e `pushed_at=2026-11-24`; README descreve blocos de diarização. | Comparar diarização e detecção de sobreposição em corpus consentido. | **Não adotar pesos sem auditoria** de cartão, licença, acesso e consentimento de voz. Diarização não identifica pessoa. |
| [VideoLingo](https://github.com/Huanshere/VideoLingo) | API declarou Apache-2.0, `pushed_at=2026-11-13`; README descreve combinação de ASR, tradução, segmentação, dublagem e UI. | Referência de fluxo/produto e comparação de etapas; usa provedores/modelos selecionáveis. | **Referência, não integrar código ainda.** Auditar API keys, caminho de mídia, subprocessos e licenças de cada modelo/TTS antes de qualquer uso. |
| [pyvideotrans](https://github.com/jianchang512/pyvideotrans) | API declarou GPL-3.0 e `pushed_at=2026-11-29`; descrição: tradução de vídeo com dublagem e legendas. | Referência de funcionalidades e candidatos de backends. | **Não incorporar ao Core** sem decisão de compatibilidade GPL e auditoria de dependências/pesos. Não baixar/instalar nesta tarefa. |

## Candidatos com ressalvas fortes ou sem adoção

| Projeto | Fonte/observação | Risco ou lacuna | Decisão |
|---|---|---|---|
| [stable-ts](https://github.com/jianfch/stable-ts) | API declarou MIT, mas `archived=true`; último `pushed_at` observado em 2026-05-30. | Repositório arquivado, mesmo que recursos de alinhamento sejam pertinentes. | Não priorizar frente a alternativas mantidas. |
| [Demucs](https://github.com/facebookresearch/demucs) | API declarou MIT, `archived=true`, `pushed_at=2024-04-24`. | Código arquivado; separação de fonte pode ajudar a escuta, mas acrescenta custo e nunca valida fala isolada. | Não adotar no fluxo principal; benchmark e licença dos checkpoints seriam necessários. |
| [OpenVoice](https://github.com/myshell-ai/OpenVoice) | API declarou MIT; atividade observada em 2025-04-19. | A licença do código não determina termos dos pesos/vozes; compatibilidade PT-BR e qualidade não foram testadas neste host. | Não adotar antes de auditar cada checkpoint e autorização de voz. |
| [CosyVoice](https://github.com/QwenAudio/CosyVoice) | API declarou Apache-2.0, atividade observada em 2026-05-25. README examinado lista nove idiomas, sem português naquela lista. | Não há evidência no levantamento de suporte PT-BR para o checkpoint considerado; licença de checkpoints deve ser verificada separadamente. | **Baixa prioridade para PT-BR** até prova específica de idioma/modelo. |
| [Fish Speech](https://github.com/fishaudio/fish-speech) | O arquivo [`LICENSE`](https://github.com/fishaudio/fish-speech/blob/main/LICENSE) observado estava sob Fish Audio Community License, versão datada de 2026-10-13. | Termos comerciais condicionais e serviço hospedado sujeito a acordo escrito; não é MIT/Apache. Pesos podem ter termos próprios. | **Bloqueado para adoção** até revisão jurídica e da versão exata de código/pesos. |
| [MuseTalk](https://github.com/TMElyralab/MuseTalk) | README upstream afirma 30 fps+ em Tesla V100. | Alegação upstream, não medição local; licenças de pesos, custo de VRAM e qualidade PT-BR não foram fechados pelo levantamento. | Não recomendar como acelerador sem benchmark e auditoria de pesos. |
| [Wav2Lip](https://github.com/Rudrabha/Wav2Lip) | Repositório upstream contém restrições de uso de pesquisa/não comercial. | Compatibilidade comercial e direitos de rosto/voz; pesos requerem auditoria própria. | Não adotar em produto/comercial sem liberação jurídica. |
| [LatentSync](https://github.com/bytedance/LatentSync) | Repositório examinado como candidato de lip-sync; não se fechou nesta rodada a evidência de licença de código, pesos e custo no host. | Licença e benchmark local permanecem desconhecidos. | `not adopted`; buscar LICENSE e card exatos antes de qualquer protótipo. |

## MCPs e harnesses de vídeo

- [kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill): API GitHub
  declarou MIT e atualização observada em 2026-11-29. Descrição upstream fala
  em skill/MCP local de FFmpeg. É somente candidato: não foi instalado, e os
  comandos de mídia, path handling e permissões devem ser auditados antes de
  ativação.
- [KyaniteLabs/kinocut](https://github.com/KyaniteLabs/kinocut): API declarou
  Apache-2.0 e atividade observada em 2026-11-28; descrição apresenta MCP de
  edição com FFmpeg/Hyperframes. Não foi instalado nem ativado; revisar
  subprocessos, isolamento e limites de escrita primeiro.
- Referência metodológica de harness [Claude Code Harness](https://github.com/Chachamaru127/claude-code-harness)
  permanece apenas metodologia Plan→Work→Review→Release local do Core; não
  clonar, instalar hooks ou executar scripts upstream.

## Conclusão operacional

O Core integra nesta SPEC apenas componentes first-party já presentes:
perfis de dublagem, `dubbing_batch`, tradução M2M100 local, executor XTTS
injetado, MCP `dubbing-local`, hooks executáveis, skill e comando/harness.
`faster-whisper`, WhisperX e whisper.cpp são os candidatos mais justificáveis
para uma etapa posterior de **benchmark com dados autorizados**; não existe
resultado de benchmark ou speedup neste relatório. O licenciamento de modelo,
peso, dataset, voz e serviço é independente da licença do repositório e precisa
ser resolvido para a versão e uso pretendidos.

## Trilha de evidência

- Metadados de repositório: `https://api.github.com/repos/{owner}/{repo}`.
- Evidência de função e requisitos: README de cada URL acima.
- Evidência de licença: arquivo `LICENSE` no branch upstream citado; para
  status SPDX, metadado do endpoint GitHub. A consulta registra o que foi
  observado e não substitui revisão da licença integral ou de terceiros.
- Busca Web retornou HTTP 402/429 nesta sessão; as conclusões aqui se limitam
  às fontes primárias que responderam via API/arquivos GitHub.
