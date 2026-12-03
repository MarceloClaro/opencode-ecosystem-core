---
spec_id: SPEC-935-R1377
title: Integração global de voz Piper no OpenCode CLI TUI
component: integrations.opencode_voice_tui; ~/.config/opencode/tui.json; SPEC-935-R1371
status: in_progress
test_file: tests/test_r1377_opencode_voice_delivery.py
depends_on:
  - SPEC-935-R1371
  - SPEC-935-R1374
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1377-C1:
      - tests/test_r1377_opencode_voice_delivery.py::test_c1_v1_tui_api_greeting_and_disposal
    R1377-C2:
      - tests/test_r1377_opencode_voice_delivery.py::test_c2_observed_progress_and_visible_session_filter
    R1377-C3:
      - tests/test_r1377_opencode_voice_delivery.py::test_c3_only_latest_final_assistant_text_is_spoken
    R1377-C4:
      - tests/test_r1377_opencode_voice_delivery.py::test_c4_failures_are_safe_and_nonfatal
    R1377-C5:
      - tests/test_r1377_opencode_voice_delivery.py::test_c5_local_piper_subprocess_and_serial_queue
    R1377-C6:
      - tests/test_r1377_opencode_voice_delivery.py::test_c6_tui_config_merge_preserves_existing_settings
    R1377-C7:
      - tests/test_r1377_opencode_voice_delivery.py::test_c7_opencode_1195_loads_tui_plugin_without_model_prompt
---

# SPEC-935-R1377 — Saudação, progresso e respostas faladas no OpenCode TUI

## Objetivo

Integrar a ponte Piper já instalada ao terminal interativo do OpenCode. A cada
abertura do TUI, reproduzir “Olá, professor Marcelo Claro!”. Em cada execução
iniciada pelo usuário, anunciar um estado fiel de trabalho, opcionalmente
anunciar mudanças de atividade derivadas de eventos reais de ferramenta e, ao
concluir, vocalizar somente o texto final do assistente.

## Escopo e limites

- Alvo observado: OpenCode CLI `1.19.5` em WSL2. A integração usa a API de
  plugin TUI V1 dessa versão (`default export { id, tui(api, options, meta) }`),
  eventos `api.event.on` com payload em `properties` e descarte por
  `api.lifecycle.onDispose`.
- Usar TTS Piper e voz `faber-medium` já instalados, sem download, pacote novo,
  serviço remoto ou execução de áudio em nuvem.
- Instalação global apenas para o TUI local, via `~/.config/opencode/tui.json`
  (`$XDG_CONFIG_HOME/opencode/tui.json` quando aplicável) e `plugin` com
  referência de caminho local mais opções. Preservar toda configuração preexistente;
  não alterar `~/.config/opencode/opencode.json`, projetos, servidor remoto,
  autenticação ou configurações do sistema.
- Não ler em voz alta prompt do usuário, raciocínio interno, argumentos de tools,
  saídas de tools, conteúdo de arquivos ou mensagens de agentes auxiliares. Ler
  apenas a resposta final de texto apresentada ao usuário, após limpeza pelo
  bridge existente.
- Processar somente o `sessionID` da rota de sessão atualmente visível no TUI;
  ignorar eventos de sessões em segundo plano ou de subagentes.
- Estados anunciados devem corresponder a eventos observados, sem afirmar que
  uma ação foi concluída antes do evento de conclusão.
- A fala é serializada e limitada para evitar sobreposição e excesso de
  anúncios; erros do TTS não podem travar o OpenCode.
- `opencode run`, editores/GUI e outros clientes não TUI ficam fora de escopo.

## Roadmap de interação aprovado pelo usuário

As opções selecionadas são interpretadas como fases sucessivas, não como
autorização para ativar todos os recursos de uma vez:

1. **Fase atual — somente voz de saída:** manter a fala local Piper desta spec,
   limitada à saudação, aos estados observados e à resposta final apresentada
   ao usuário.
2. **Fase futura — voz bidirecional por push-to-talk:** considerar entrada de
   voz apenas enquanto o usuário acionar explicitamente o controle. Não ativar
   wake word nem escuta ambiente contínua. Motor de reconhecimento, destino da
   transcrição, tratamento de erros e confirmação antes de enviar comandos
   exigem especificação e aprovação próprias; não fazem parte da implementação
   R1377.
3. **Fase futura — proatividade controlada:** avaliar avisos baseados em eventos
   observados do OpenCode somente como recurso opt-in, configurável e silenciável.
   Não executar ações ou comandos autonomamente. Fontes de eventos, limites de
   frequência e controles também exigem especificação própria.

O termo “JARVIS” é uma referência de experiência conversacional, não uma
alegação de autonomia, escuta permanente ou capacidade equivalente a um agente
ficcional. R1377 entrega apenas a fase atual.

## Critérios de aceitação executáveis

- `R1377-C1` O plugin exporta a interface V1 e emite uma saudação
  `Olá, professor Marcelo Claro!`
  por inicialização do TUI e limpa as assinaturas ao descarregar.
- `R1377-C2` `session.status` com status `busy` gera anúncio de início; eventos
  `session.next.tool.input.started` podem gerar status categorizado e
  deduplicado, com limite por interação, sem pronunciar argumentos ou resultados.
  Eventos de outra sessão que não seja a rota visível são ignorados.
- `R1377-C3` textos vindos de `session.next.text.ended` ficam em buffer durante o
  turno e são vocalizados após `session.idle`, uma vez, apenas para o último
  message ID de assistente; eventos de raciocínio/tools, prompts e respostas
  anteriores não são vocalizados.
- `R1377-C4` falha/interrupção são anunciadas com frases fixas e honestas. Falha de
  Piper é não fatal para o TUI e não imprime texto do usuário ou resposta em log.
- `R1377-C5` síntese usa executável e bridge locais configurados, engine `piper`,
  voz `faber-medium`, saída temporária em `/tmp/opencode`, sem shell e sem rede.
- `R1377-C6` configuração global registra o pacote local em `tui.json` sem perder
  chaves já existentes; plugin carrega automaticamente em TUI; `opencode.json`
  permanece byte a byte inalterado.
- `R1377-C7` testes unitários usam um runner de fala simulado e cobrem startup,
  progresso, deduplicação, filtragem do texto final, falha/interrupção,
  descarregamento, ausência de sobreposição e falha não fatal. Um smoke test
  carrega o plugin com a versão instalada, sem enviar prompt ao modelo. O smoke
  isola `HOME`, `XDG_CONFIG_HOME`, `XDG_DATA_HOME` e `XDG_STATE_HOME` em diretórios
  temporários; herda somente variáveis mínimas de ambiente e não deve ler
  configurações, sessão ou credenciais reais do usuário. O smoke espera até 30 s
  pelo marcador produzido após a conclusão do runner falso, sem enviar prompt ao
  modelo nem produzir áudio. Ao observar o marcador, encerra o TUI por Ctrl-C no
  pseudo-terminal; em falha/timeout, também encerra o processo com limpeza
  limitada. Verifica o marcador antes de ler o arquivo; ausência deve produzir
  uma asserção diagnóstica, não uma exceção de leitura não tratada.

## Verificação

- TDD RED/GREEN com teste de contrato V1 em Node.js e smoke de carregamento do
  plugin em OpenCode `1.19.5`, sem enviar prompt ao modelo.
- Reexecutar testes focalizados da ponte Piper e `git diff --check`.
- Comparar SHA-256 da configuração global `opencode.json` antes/depois; validar
  `tui.json` por JSON e observar prova de carregamento/invocação do plugin.
- Se o smoke real exigir áudio, a execução de teste pode tocar apenas a saudação
  definida nesta spec; isso não será descrito como avaliação perceptual humana.

## Registro de verificação local

- O escopo foi delimitado pelo usuário em 2026-11-29: fala de saída nesta fase,
  push-to-talk em fase futura e proatividade somente opt-in; escuta ambiente
  contínua está excluída.
- O histórico formal inicial foi rejeitado porque C7 terminava em
  `FileNotFoundError` ao ler o marcador ausente; o teste passou a verificar o
  marcador antes da leitura. Um RED posterior foi aceito (`tdd-3d1a268545294ef682a27a34cb4e35eb`),
  mas o GREEN não formou par: o manifesto de testes mudou entre as fases com a
  inclusão de `tests/test_r1378_opencode_go_free_fallback.py`.
- Uma nova tentativa RED (`tdd-d656052874c942d5a263cec6d243130e`) foi rejeitada
  porque `integrations/opencode_cli.py` mudou durante a execução. Esses arquivos
  pertencem a trabalho preexistente/concomitante e foram preservados, sem
  reversão ou edição nesta tarefa.
- Diagnóstico do C7: a especificação do runner e a configuração `tui.json` são
  compatíveis com OpenCode `1.19.5`: o código dessa versão inclui `plugin` em
  `packages/tui/src/config/index.tsx`, resolve plugins TUI em
  `packages/opencode/src/config/tui.ts` e inicializa o host em
  `packages/opencode/src/plugin/tui/runtime.ts`. O smoke mínimo com o plugin real
  confirmou carregamento e uma invocação, mas levou 15,68 s até o marcador; o
  limite fixo anterior de 8 s encerrava o TUI durante o cold start. Portanto, a
  ausência do marcador era também um falso negativo temporal, não evidência de
  incompatibilidade da API. Uma tentativa anterior ainda revelou leitura de
  configuração fora do diretório XDG quando apenas XDG era isolado; C7 agora
  também define `HOME` temporário e precisa manter essa proteção.
- O C7 anterior falhou com 8 s (`1 failed, 6 deselected`, asserção de marcador
  ausente). O teste agora aguarda o marcador por até 30 s, herda apenas ambiente
  mínimo e encerra o TUI por Ctrl-C no pseudo-terminal após a conclusão do runner
  falso. A execução focal corrigida passou: `1 passed, 6 deselected` em 18,41 s.
- Regressões locais: `.venv/bin/python -m pytest -q
  tests/test_r1377_opencode_voice_delivery.py
  tests/test_r1377_opencode_voice_install.py` passou (`14 passed`, 22,61 s);
  `.venv/bin/python -m pytest -q tests/test_r1371_opencode_voice_bridge.py`
  passou (`12 passed`, 1,66 s). `git diff --check`, `node --check` do plugin e
  `py_compile` da ponte/instalador também passaram.
- Os recibos históricos anteriores continuam inválidos por manifesto mutável ou
  alterações concorrentes. O gate final foi executado em snapshot imutável de
  fontes/testes, com RED, GREEN, par TDD válido e `SpecVerifier` aprovado em
  escopo `software_delivery_gate` (7/7 critérios). A execução e os recibos são
  locais, não têm validação externa e não certificam o restante do checkout
  ativo; hashes do spec, teste, plugin, instalador e ponte foram comparados com
  o checkout no momento da captura.

- Contrato V1.19.5 coberto por 8 testes Node.js; instalador e regressão da ponte
  tiveram conjuntos anteriores de 19 testes pytest. Esses números não substituem
  as execuções focais atuais acima.
- O smoke antigo com timeout fixo retornava 124, mas não produzia o marcador; não
  é evidência de carregamento/invocação. O smoke corrigido com o plugin real
  produziu exatamente uma linha `voice-process-invoked`, confirmou a leitura do
  `tui.json` temporário e encerrou normalmente (código 0) após Ctrl-C. Nenhum
  prompt foi enviado e nenhum áudio real foi produzido.
- `doctor` pelo `.venv` retornou 16 aprovações, 6 avisos e 0 falhas; os avisos
  são de provedores/CLIs externos indisponíveis, não do plugin Piper.
- O `opencode.json` do checkout manteve o SHA-256 previamente registrado
  `230ac44232a049ecb783b2ae1c647dc9c6f3be4adca14e55846f6e07344e4289`; C7 só
  cria configuração no diretório temporário. A configuração real do usuário não
  foi lida nem alterada durante o smoke isolado.
- Piper real e reprodução do WAV têm evidência anterior em R1374; retorno zero
  do player não equivale a confirmação perceptual por ouvinte humano.

## Reversão

Remover a entrada adicionada em `~/.config/opencode/tui.json` (preservando outras
chaves) ou excluir o diretório local do plugin. A ponte R1371 e seus arquivos
permanecem intocados.
