---
spec_id: SPEC-935-R1370
title: Integração governada de tradução e dublagem de vídeo PT-BR
component: integrations.dubbing_*; integrations.opencode_cli; dubbing-video-ptbr skill
status: implemented
test_file: tests/test_r1370_dubbing_integration.py
depends_on:
  - SPEC-935-R1041
  - SPEC-935-R1045
  - SPEC-935-R137
---

# SPEC-935-R1370 — Integração governada de tradução e dublagem PT-BR

## Objetivo

Unificar os recursos locais já existentes de preparação, tradução, revisão,
TTS e QA em um fluxo orientado por agentes, skill, harness/command, hooks
executáveis e MCP local. O fluxo deve reaproveitar os artefatos do piloto R1367
sem re-renderizá-lo e sem prometer ganhos de velocidade ainda não medidos.

## Escopo

### Incluído

1. Reutilizar os perfis existentes `dubbing-batch-engineer`,
   `dubbing-dialogue-director`, `dubbing-voice-continuity` e
   `dubbing-audio-qa`, sem duplicar agentes.
2. Criar a skill `.opencode/skills/dubbing-video-ptbr/SKILL.md` e o comando
   `/dubbing-ptbr`, com etapas, transferências entre os quatro perfis, parada
   por bloqueador e distinção explícita entre análise, configuração e execução.
3. Criar recibos de revisão humana add-only via ferramenta suportada e
   vinculados ao hash do conteúdo, fora do snapshot imutável de preparação. A
   ferramenta de gravação exige TTY
   e confirmação interativa; MCP e agentes não podem marcar uma revisão como
   humana.
4. Conectar o gate `dubbing_batch.guarded` ao caminho de lote governado de
   tradução e ao executor XTTS. Nenhum modelo do fluxo governado deve ser
   carregado e nenhuma inferência iniciada quando os pré-requisitos estiverem
   pendentes. APIs de baixo nível R1038 permanecem utilitários legados e não são
   uma rota do harness R1370.
 5. Vincular cache de tradução a texto-fonte, idioma de origem/destino,
   localização-alvo, fingerprint do snapshot local do modelo e versão. Declarar `pt-BR` como localização de
   revisão, sem afirmar que o código de idioma `pt` garante variante brasileira.
6. Registrar o MCP local `dubbing-local` no gerador OpenCode, com raiz obtida
   exclusivamente de `DUBBING_PROJECT_ROOT`, ferramentas pequenas e modo
   fail-closed quando não configurado. Acrescentar consulta somente leitura do
   estado das revisões.
7. Produzir curadoria auditável de repositórios GitHub, com URLs, licença do
   código separada de licença/política de pesos, data e limitações. Não clonar,
   instalar, executar nem ativar componentes externos nesta entrega.

### Fora de escopo

- Reexecutar, editar, re-renderizar ou republicar R1367.
- Instalar dependências, modelos, MCPs ou código de terceiros; criar contas,
  usar serviços pagos, enviar mídia, clonar vozes ou publicar resultados.
- Afirmar identidade/autenticidade criptográfica do revisor: recibos locais
  registram uma declaração interativa e são vinculados ao conteúdo, mas não
  provam quem respondeu ao prompt nem que a escuta ocorreu.
- Liberar montagem/publicação final: o gate atual de render/assemble continua
  bloqueado até existir recibo audiovisual vinculado e aprovado conforme
  SPEC-935-R1041.
- Alegar redução de latência, melhoria perceptual ou adequação de licença de
  pesos sem benchmark/revisão específica.

## Contratos

- Revisões de fonte vinculam `{source_text, start_source, end_source}`.
- Revisões de tradução vinculam o objeto anterior mais `translated_text` e
  `target_locale` (obrigatoriamente `pt-BR` no fluxo desta SPEC).
- Revisões de intenção vinculam o objeto de tradução mais `character_id`.
- Os arquivos de revisão são add-only pelo fluxo suportado, confinados à raiz do projeto e nomeados
  por parte, unidade, etapa e SHA-256 do assunto. Mudança do assunto invalida a
  revisão anterior; exceção/edição exige novo recibo.
- Arquivos locais continuam editáveis pelo proprietário do filesystem; hash-bound
  não significa assinatura nem proteção contra adulteração deliberada. A
  ferramenta de revisão é CLI local interativa, não MCP. O MCP só consulta
  contagens/estado, prepara snapshots e exibe bloqueios; não pode aprovar.
- Falha de leitura, hash, revisão, voz, caminho ou hook bloqueia a ação sem
  executar o tradutor/TTS.
- A etapa TTS recusa documentos de tradução sem `target_locale=pt-BR`; recibos
  de tradução e intenção incluem o locale no assunto, invalidando aprovação se
  ele mudar.
- Referências de voz devem resolver dentro da raiz escolhida e corresponder ao
  hash registrado. Caminhos externos, symlinks e hash divergente bloqueiam.
- Reusar modelo, lotes e cache é permitido; processamento permanece sequencial
  quando assim definido pelo runner. Nenhuma aceleração é inferida de cache,
  batching ou reutilização.

## Critérios de aceitação

1. Teste RED prova que o fluxo governado de tradução e XTTS não invoca o motor
   quando a revisão correspondente falta ou está vinculada a outro conteúdo.
2. Testes provam que gravação de revisão exige confirmação explícita, que o
   recibo é add-only pelo helper/hash-bound e que a alteração do assunto o invalida.
3. Testes provam que a tradução PT-BR registra o locale e que mudar idioma,
   locale, fingerprint de modelo ou versão não reutiliza silenciosamente cache
   incompatível; um cache íntegro pode evitar construir o modelo novamente.
4. O XTTS só inicializa o modelo após o gate aprovar todas as unidades da parte;
   o modelo é reutilizado no restante do lote autorizado. Locale diferente de
   `pt-BR` bloqueia síntese. Resumo TTS existente
   não contorna o gate nem esconde uma tradução/revisão alterada.
5. `dubbing-local` aparece em `build_config()` com comando local fixo, `cwd`
   no Core, sem argumento de caminho fornecido pelo cliente e sem shell livre.
   Sem `DUBBING_PROJECT_ROOT`, as ferramentas retornam `unconfigured`.
6. O MCP expõe apenas estado/read, preparo controlado e revisão de status; não
   expõe escrita de aprovação, TTS, comandos arbitrários ou upload.
7. A skill e o comando fazem referência aos quatro perfis existentes e incluem
   gates humanos de texto, voz, áudio e audiovisual; geração de arquivo final
   não é declarada disponível por esta SPEC.
8. A curadoria inclui evidência primária recuperável e assinala candidatos sem
   licença/compatibilidade de pesos verificada como `unknown`/`not adopted`.
9. Testes focais, regressões de dublagem e `integrations.opencode_cli --check`
   passam; alterações preexistentes no worktree permanecem intactas.

## Verificação e limite

Executar TDD RED → GREEN → REFACTOR para as ferramentas e os gates. Verificar
testes focais R1041/R1045, novos testes R1370, teste de reprodutibilidade da
configuração e `doctor` no venv. Testes comprovam contratos de software, não
qualidade de tradução, consentimento real, inteligibilidade, sync labial,
licença de modelos/pesos nem resultado audiovisual. O arquivo de artefatos R1367
permanece intocado.
