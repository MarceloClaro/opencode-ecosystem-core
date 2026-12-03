# rea-video no Core — R1326

> **Estado documental:** 03/12/2026, base `16a046ca`. Retrato do checkout em
> [ESTADO_ATUAL_CORE_R1430.md](ESTADO_ATUAL_CORE_R1430.md).

O adaptador R1116 foi ligado ao primário MarceloClaro, à CLI e ao gateway MCP.
Não se confunde com o REA de binários/JavaScript (`marceloclaro rea`).

## Uso

```bash
.venv/bin/python -m marceloclaro.cli rea-video status
.venv/bin/python -m marceloclaro.cli rea-video doctor
.venv/bin/python -m marceloclaro.cli rea-video summary out/ref/breakdown.json
.venv/bin/python -m marceloclaro.cli rea-video decompose /caminho/video.mp4 --out out/ref --dry-run
# Somente após revisar o plano e autorizar o processamento local:
.venv/bin/python -m marceloclaro.cli rea-video decompose /caminho/video.mp4 --out out/ref --yes
```

`status` e `doctor` conferem presença, sem iniciar upstream. `summary` lê JSON
local, inclusive o schema `shots[].base.label/confidence` e o legado plano;
conta incertezas/disputas separadamente. Rótulos são inferências do upstream,
não uma certificação da origem de um vídeo.

A API Python `MarceloClaroOrchestrator.rea_video_action(config)` é a entrada
canônica. No MCP `ecosystem-network`, `ecosystem_rea_video` recebe, por exemplo:

```json
{"config": {"operation": "decompose", "video": "/caminho/video.mp4", "out": "out/ref", "dry_run": true}}
```

O processo do servidor MCP precisa ser reiniciado/reconectado para carregar a
nova ferramenta. O contrato está no código; não foi adicionado servidor externo.
Na fronteira do túnel, `ecosystem_rea_video` é ferramenta de execução local:
exige autorização explícita do operador, como `ecosystem_rea`; não é leitura
implícita nem operação isenta de concessão.

Operações: `status`, `doctor`, `summary` (`breakdown`) e `decompose` (`video`,
`out`, `dry_run`, `yes`, `overwrite`, `lang` en/zh, `timeout_seconds` até 1800).
Não há `extra_args`, `cli`, raízes alternativas ou passthrough de ambiente no
MCP. CLI retorna 0 em sucesso/plano, 1 em ausência/falha e 2 em pedido inválido
ou bloqueado. Dry-run ainda exige um CLI localizado e um vídeo local existente.

## Instalação externa pendente

Esta entrega implementa o Core, **não instala nem executa o rea-video real**.
O operador pode apontar `REA_VIDEO_BIN` para um CLI já instalado e confiável,
ou disponibilizá-lo no PATH. Python e ffmpeg/ffprobe são requisitos upstream;
o `doctor` não instala nada. Instalação isolada e fixada exige autorização
separada, revisão das dependências e dos termos dos modelos/mídias.

Fonte Apache-2.0 inspecionada em
`c7162340f94b0b6fc61d0bfeb3c6f0fbe8a4f166`; URLs e hashes estão em
`integrations/rea_video_source.json`. Esse commit identifica a inspeção, não
atesta o executável encontrado em qualquer instalação futura.

## Fronteiras de segurança

- Análise real exige `--yes`; dry-run não cria saída. A entrada não pode estar
  dentro da saída; diretório não vazio exige `--overwrite`.
- Saída padrão: `out/` do diretório corrente ou `/tmp/opencode`. Não é permitido
  redirecionar saída por argumentos extras. O inventário não segue symlinks.
- Perfil conservador inclui `--no-vlm --no-whole --no-stems --no-asr --no-ocr
  --no-speakers --no-survey --no-moments --no-packaging`. Não há envio de mídia
  autorizado. Recursos dependentes de modelos, legendas e stems ficam ausentes.
- Ambiente do processo é mínimo: HOME/preferências/cache/TMP e cwd temporários
  dentro da saída, sem credenciais, PYTHONPATH ou preferências herdadas. O grupo
  POSIX é encerrado em timeout/cancelamento; logs são limitados.
- **O perfil não é sandbox** de rede ou filesystem. Código adulterado pode
  ignorar flags. Upstream pode ler o `.env` da própria instalação; mantenha a
  instalação confiável e sem credenciais. Para isolamento forte use mecanismos
  do sistema operacional. Não há promessa de impedir toda escrita externa.
- `status(run_help=True)` da API legada é uma sonda opt-in que executa código;
  não é usada pela CLI canônica/MCP. O status padrão não a executa.
- `remake-run`, geração, provedores pagos, instalação e download de modelos não
  são expostos. A licença do projeto não licencia automaticamente os vídeos,
  as músicas, as imagens ou os pesos; use apenas mídia autorizada.

## Evidência e limites

As suítes `tests/test_r1326_rea_video_core.py` e `tests/test_rea_video_cli.py`
usam executáveis herméticos escritos para os testes. Não medem precisão,
desempenho, qualidade estética ou compatibilidade real de todas as versões.
Exit code 0 sem `VIDEO.md` e `breakdown.json` válido é pacote incompleto, não
sucesso. MetaBus recebe apenas status/operação e hash do resultado; não recebe
o texto dos relatórios. Não há promoção de confiança ou validação externa.
