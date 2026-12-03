---
spec_id: SPEC-935-R1379
title: Portar o plugin local de voz Piper para a API TUI V2 do OpenCode
component: integrations.opencode_voice_tui; integrations.install_opencode_voice_tui
status: implemented
test_file: tests/test_r1379_opencode_voice_criteria.py
depends_on:
  - SPEC-935-R1377
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1379-C1:
      - tests/test_r1379_opencode_voice_criteria.py::test_c1_v2_export_shape
    R1379-C2:
      - tests/test_r1379_opencode_voice_criteria.py::test_c2_v2_setup_options_greeting_cleanup
    R1379-C3:
      - tests/test_r1379_opencode_voice_criteria.py::test_c3_v2_visible_progress_and_tool_announcements
    R1379-C4:
      - tests/test_r1379_opencode_voice_criteria.py::test_c4_v2_final_visible_text_and_current_idle_status
    R1379-C5:
      - tests/test_r1379_opencode_voice_criteria.py::test_c5_v2_failure_retry_and_tts_are_nonfatal
    R1379-C6:
      - tests/test_r1379_opencode_voice_criteria.py::test_c6_local_piper_subprocess_contract
    R1379-C7:
      - tests/test_r1379_opencode_voice_criteria.py::test_c7_v2_cli_config_merge_preserves_existing_settings
    R1379-C8:
      - tests/test_r1379_opencode_voice_criteria.py::test_c8_v2_raw_tool_output_stays_silent
    R1379-C9:
      - tests/test_r1379_opencode_voice_criteria.py::test_c9_v2_raw_terminal_output_stays_silent
    R1379-C10:
      - tests/test_r1379_opencode_voice_criteria.py::test_c10_v2_consolidated_final_speech
    R1379-C11:
      - tests/test_r1379_opencode_voice_criteria.py::test_c11_v2_voice_is_nonblocking_side_channel
---

# SPEC-935-R1379 — Compatibilidade do plugin de voz com TUI V2

## Objetivo

Eliminar `Invalid V2 TUI plugin module` portando o plugin Piper local para a
API TUI V2 usada pela configuração global `cli.json`, vocalizando apenas os
eventos autorizados da sessão visível e sem alterar arquivos globais durante
os testes.

## Escopo

- O módulo `./tui` deve exportar uma definição V2 estável com `id` e
  `setup(context)`. `Plugin.define` é opcional: a implementação oficial é um
  helper de identidade e não adiciona marcação de runtime.
- `setup` obtém opções de `context.options`, inscreve-se no fluxo V2 de eventos
  pela API TUI documentada, e retorna cleanup para desinscrição/cancelamento.
- Preservar saudação, anúncios de progresso limitados, filtro da sessão visível,
  e vocalizar somente uma resposta final consolidada do assistente; resultados
  brutos de ferramentas e terminal não são falados individualmente.
- Adaptar eventos para os nomes/payloads V2 documentados; não reutilizar
  `api.event.on`/`event.properties` da API V1.
- O instalador local passa a gerar configuração TUI V2 em `cli.json`, sob
  `plugins` com forma `{ package, options }`, preservando outras configurações.
- `session.tool.success`, `session.tool.failed` e `session.shell.ended` não são
  vocalizados nem copiados para uma fila de fala. O assistente já recebe esses
  resultados no contexto da conversa e é responsável por selecionar o que é
  relevante no texto final.
- A fala final começa com “Consolidado final” e usa somente o último texto
  visível do assistente. A resposta consolidada deve explicar, em português
  acessível a uma pessoa leiga, o que foi feito, os resultados relevantes, as
  particularidades e as limitações; preservar precisão técnica, distinguir
  observação de inferência e não inventar detalhes ausentes.
- O plugin não resume nem reinterpreta resultados por heurística ou por outro
  modelo: isso poderia omitir informação importante, distorcer dados ou expor
  conteúdo privado. A completude semântica depende do texto final produzido
  pelo assistente, não é validada pelo plugin.
- A voz é um canal auxiliar de melhor esforço: o plugin não chama outro modelo
  nem altera escalonamento, execução de ferramentas ou fluxo principal do Core;
  seus callbacks enfileiram a fala sem aguardá-la. Falhas e atrasos de TTS não
  devem bloquear a tarefa.
- `maxChars` limita o consolidado falado. Se for necessário truncá-lo, a fala
  avisa que o consolidado está parcial; o limite continua valendo e o texto
  visível permanece a fonte completa. Para limites pequenos demais para o
  rótulo parcial completo, usa-se “Parcial…” sem exceder o limite. Se o texto
  inteiro couber com o rótulo curto “Final:”, não se diz que houve truncamento.
  Um limite configurado inválido (< 8 ou não inteiro seguro) bloqueia a fala do
  consolidado e gera somente um aviso fixo, sem substituir silenciosamente o
  limite por 5000.
- Testes usam fala simulada e diretórios temporários. Nenhum prompt é submetido,
  áudio real é produzido, dependência é instalada ou credencial é lida.
- Não editar `~/.config/opencode/cli.json` nem `~/.config/opencode/tui.json`
  automaticamente nesta alteração.

## Critérios de aceitação executáveis

- `R1379-C1`: `package.json` aponta `./tui` para módulo que exporta uma
  definição V2 estrutural com `id` e `setup`; o objeto também pode expor `tui`
  para preservar compatibilidade legada, mas não exporta apenas `{ id, tui }`.
- `R1379-C2`: `setup` usa opções V2, agenda uma saudação por carga, devolve
  cleanup que remove a assinatura e aborta falas pendentes, e ignora com
  segurança uma notificação sem payload.
- `R1379-C3`: eventos `session.execution.started`,
  `session.tool.input.started`, `session.retry.scheduled` e o estado
  `session.status` de retry só afetam a sessão atualmente visível; anúncios de
  ferramentas permanecem categorizados e limitados, usando tokens para evitar
  classificar substrings em nomes de ferramentas sem relação (por exemplo,
  `thread`).
- `R1379-C4`: `session.text.ended` é agrupado por ID de mensagem/ordinal e
  somente o último texto visível é enfileirado, com o prefixo “Consolidado
  final”, quando a sessão fica ociosa.
  Aceitar `session.status` com `status.type === "idle"` e o evento legado
  `session.idle`. Eventos de reasoning, invocação de ferramentas e sessões em
  segundo plano não são lidos; resultados de ferramenta/terminal permanecem
  silenciosos conforme C8/C9; sinais duplicados não repetem a resposta e um ID
  reutilizado em um turno posterior não suprime a resposta nova.
- `R1379-C5`: `session.execution.failed` e
  `session.execution.interrupted` anunciam mensagens fixas; falha do Piper não
  trava o TUI nem registra exceções/texto bruto.
- `R1379-C6`: Piper continua usando subprocesso local sem shell, com os caminhos
  e voz recebidos por opções; síntese não é chamada durante os testes unitários.
- `R1379-C7`: o instalador gera entrada V2 idempotente em `cli.json`, preserva
  plugins e chaves preexistentes, e não usa o formato legado `tui.json`.
- `R1379-C8`: eventos `session.tool.success` e `session.tool.failed` não geram
  chamadas de fala nem leitura de `content`, `error`, `metadata` ou URI; os
  resultados permanecem fora do mecanismo de TTS até o assistente emitir sua
  resposta final.
- `R1379-C9`: `session.shell.ended` não gera chamada de fala nem leitura de
  `output`, `shell.command`, `shell.cwd` ou `truncated`.
- `R1379-C10`: quando o turno fica ocioso, somente a resposta final visível do
  assistente é vocalizada uma vez, precedida por “Consolidado final”; ela cabe
  em `maxChars` e, se truncada, o prefixo informa que o consolidado está parcial
  (ou usa “Parcial…” se o limite for curto demais para o rótulo completo). Se o
  conteúdo couber com o rótulo curto “Final:”, permanece completo e não recebe
  um aviso de truncamento falso; limites inválidos não são trocados por 5000 e
  bloqueiam o consolidado com diagnóstico fixo. O plugin não faz resumo
  semântico dos resultados; o teste usa uma resposta consolidada didática que
  inclui ação, resultado e limitação, e confere que nenhum texto bruto de
  ferramenta/terminal é falado.
- `R1379-C11`: com a síntese de voz deliberadamente pendente, o callback de
  eventos V2 retorna sincronicamente para início, texto e ociosidade; após
  liberar a fala simulada, o teste confirma que os anúncios e o consolidado
  desses eventos foram enfileirados na ordem esperada. Isso verifica o listener
  local, não mede a latência do Core em um host V2 real.

## Verificação e limites

- Nomes dos eventos e campos (`session.tool.success`, `session.shell.ended`)
  foram
  conferidos no OpenAPI público do OpenCode em
  `https://opencode.ai/docs/openapi.json` em 2026-11-30; isso valida a forma
  documentada, não a emissão pelo runtime local.
- RED deve demonstrar falha dos testes de consolidação/supressão de saídas
  brutas antes da mudança; GREEN deve passar os testes novos e as regressões
  focadas do bridge e da API V1.
- Executar smoke isolado sem credenciais ou prompt apenas se o runtime disponível
  aceitar a API V2. OpenCode `1.19.5` com `tui.json` testa somente a API legada e
  não conta como validação V2.
- Se não houver runtime V2 executável, registrar essa limitação; testes de
  contrato/ciclo local não serão descritos como prova de carregamento real no
  host V2 nem como medição de produtividade/latência do host.
- Não alegar validação externa. Alterações preexistentes no checkout devem ser
  preservadas.
