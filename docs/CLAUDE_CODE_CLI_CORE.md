# Claude Code CLI no Core

> **Estado documental:** 03/12/2026, base `f1d4f216`. É o retrato de uma máquina,
> não garantia de disponibilidade, de cota da conta nem do caminho orquestrado. O
> retrato geral do checkout está em [ESTADO_ATUAL_CORE_R1430.md](ESTADO_ATUAL_CORE_R1430.md).

O Core usa o **Claude Code CLI** (`claude`) como um dos executores externos de
análise e leitura do `HarnessRuntime` (`integrations/harness_runtime.py`), ao lado
de Codex e Antigravity. Este guia registra como o CLI foi instalado e autenticado
aqui, como o Core o chama e o que ainda não foi provado.

O CLI é produto da Anthropic, sob termos comerciais próprios (ver
`installer/oneclick/catalog.json`); o Core não o redistribui. Não confundir com
`/claude-sdk`, que trata da biblioteca Claude Agent SDK Python, nem com as skills
`claude-code-harness`, `claude-plugins` e `claude-bughunter-safe`, que são
curadorias de referência.

## Estado observado

| Item | Observação |
|---|---|
| Binário | `~/.local/bin/claude`, link para a instalação gerenciada em `~/.local/share/opencode-core/tools/claude-code/` |
| Versão | **2.1.336** (a anterior era a 2.1.335; `npm view` apontava a 2.1.336 como a mais recente) |
| Ambiente | Linux x64 (WSL2), Node 24, npm 11.19.1 |
| Autenticação | `claude auth status` → `loggedIn: true`, `authMethod: claude.ai` (assinatura), concluída pelo operador por OAuth |
| Disco | ≈ 407 MB (binário nativo) |
| Executor | `HarnessRuntime.execute("claude", …)` com um prompt mínimo → `success: true`, modo `cli-read-only`, ≈ 6,5 s |
| Rede do Core | `marceloclaro network status` → `binaries.claude: true` |

Isso comprova instalação, login e **uma chamada direta** ao executor. Não comprova
o caminho orquestrado (`ecosystem_run` com roteamento, revisão e memória), a
qualidade das respostas nem a cota restante da assinatura. Nenhuma conta, e-mail,
token ou código OAuth é registrado no repositório; as credenciais ficam em
`~/.claude`, fora do Git.

## Empacotamento do npm: o `claude` pode ficar um *stub*

O pacote `@anthropic-ai/claude-code` (2.1.335 e 2.1.336) é um *wrapper* de 7
arquivos (≈ 206 KB). O binário nativo vem de um pacote opcional por plataforma
(por exemplo `@anthropic-ai/claude-code-linux-x64`, ≈ 426 MB descompactado) e é
copiado sobre `bin/claude.exe` pelo `postinstall` (`node install.cjs`). Sem essa
etapa o comando falha com:

```text
Error: claude native binary not installed.
```

Observado em 03/12/2026, com npm 11.19.1:

| Comando | Resultado |
|---|---|
| `npm install --ignore-scripts --offline` (opções do instalador verificado) | *stub* |
| `npm install` simples | *stub*; o npm avisa que o `postinstall` não foi aprovado (`install-scripts … allowScripts`) e não o executa |
| pacote da plataforma + `node …/install.cjs` | `claude --version` → 2.1.336 |

Passos essenciais da instalação gerenciada que funcionou. A execução original
passou antes por `npm install --ignore-scripts --offline` (a partir do cache) e por
um `npm install` simples; o resultado só mudou com o pacote da plataforma e o
`install.cjs`. Leia o `install.cjs` inteiro antes de executá-lo, como qualquer
script de terceiros; o cabeçalho dele descreve apenas localizar o pacote da
plataforma e copiar o binário:

```bash
cd ~/.local/share/opencode-core/tools/claude-code
# fixar a versão em package.json: "@anthropic-ai/claude-code": "2.1.336"
npm install --ignore-scripts
npm install --no-save @anthropic-ai/claude-code-linux-x64@2.1.336
node node_modules/@anthropic-ai/claude-code/install.cjs
claude --version
```

O tarball principal baixado em 03/12/2026 (`npm pack @anthropic-ai/claude-code@2.1.336
--ignore-scripts`) tinha SHA-256
`06fd1b22c8e4ec8d04b2fbecfd04fad30cc8ba6a7463220047481fb0617da1f7`. Esse valor foi
**calculado localmente** sobre o que o registry entregou; não é um hash publicado
pela Anthropic. Ele serve para `CLAUDE_CODE_VERSION`/`CLAUDE_CODE_NPM_SHA256` no
[instalador](../installer/README.md), mas autentica só o tarball principal, não o
binário nativo.

## Login

```bash
claude auth login --claudeai   # assinatura; --console usa cobrança por API
claude auth status             # loggedIn, authMethod, loginExpiresAt
claude auth logout             # encerra a sessão
```

O login é um OAuth feito por você em `claude.ai`; o Core e os agentes não veem a
senha.

- Se a página exibir um código, cole-o **inteiro, incluindo o `#` do meio**. Uma
  colagem truncada é recusada (*"That doesn't look like the full code. Copy all of
  it, including the # in the middle."*).
- Cada tentativa de login gera um link novo; se reiniciar, use o código do link da
  tentativa em andamento.
- No WSL o navegador pode não abrir; abra a URL impressa à mão (por exemplo,
  `cmd.exe /c start "" "<url>"`).
- O `Paste code here` precisa de entrada interativa. Um agente que inicia o login
  com a entrada fechada não consegue entregar o código: inicie-o com a entrada
  controlada (por exemplo, um FIFO) ou execute-o em um terminal seu.

## Como o Core executa o `claude`

`HarnessRuntime.execute("claude", prompt, timeout, agent_id)`:

- resolve o binário por `CLAUDE_BIN`, depois pelo `PATH` e por `~/.local/bin`,
  `~/.npm-global/bin` e `~/.opencode/bin`; os aliases `claude_code` e `claude-code`
  também são aceitos;
- chama `claude -p --output-format json --safe-mode --tools Read,Glob,Grep
  --permission-mode plan --permission-prompts none --no-session-persistence`, com o
  prompt na entrada padrão, sem `shell`, no diretório do repositório e com tempo
  limitado a 600 s;
- antepõe uma instrução de análise somente leitura (não alterar arquivos, não
  executar hooks, não publicar e não delegar de novo ao orquestrador) e, se houver
  `agent_id`, o cartão em `agents/catalog/`;
- aceita somente JSON com `result` real: `is_error`, subtipo diferente de sucesso e
  textos *placeholder* viram falha; o resultado entra no registro de saúde do
  executor (`.mci_state/`, ignorado pelo Git).

O CLI instalado aceita outros modos (por exemplo, editar arquivos), mas o Core só o
chama assim. A resposta é texto de modelo: não é validação, verdade nem aceite.

## Caminho orquestrado (SDD)

`marceloclaro network run "<tarefa>" --ecosystem claude` sem `--spec` foi recusado
pelo gate SDD (`sdd_preflight.error: spec_id_required`; "Especificação e histórico
RED exigidos antes da execução"). Pelo código:

1. para análise ou revisão de **texto**, o MCP `ecosystem_text_spec(task, criteria)`
   registra um contrato com critérios heurísticos (`verification: criteria_only`,
   sem entrega de software) e devolve um `spec_id` válido naquela sessão MCP;
2. `ecosystem_run(task, ecosystem="claude", spec_id=…)` ou `ecosystem_workflow`
   passam esse `spec_id` ao preflight;
3. tarefas de **software** exigem uma spec com histórico RED→GREEN.

Esse caminho foi lido no código; **não foi exercitado de ponta a ponta nesta
revisão**. O identificador `chatgpt` não controla o aplicativo ChatGPT; para a CLI
da OpenAI use `codex`.

## Custo e cota

A governança de custo (SPEC-981) trata o Claude CLI como superfície de
**assinatura**: não há preço por token e a estimativa devolve `usd=None`. Cota e
limites são da conta do operador e não são medidos pelo Core. Cada chamada consome
essa cota; use as verificações abaixo de forma deliberada.

## Verificação rápida

```bash
claude --version
claude auth status
.venv/bin/python -m marceloclaro.cli network status      # binaries.claude
.venv/bin/python - <<'PY'                                # envia 1 prompt à sua assinatura
from pathlib import Path
from integrations.harness_runtime import HarnessRuntime
print(HarnessRuntime(Path.cwd()).execute("claude", "Responda apenas com a palavra OK.", timeout=120))
PY
```

## Limitações conhecidas

- O instalador verificado (`installer/common/install_clis.sh`) usa `--ignore-scripts
  --offline` e instala só o tarball principal; com essas opções, na 2.1.336, o
  resultado foi o *stub* descrito acima.
- O instalador one-click (`npm install -g`) e a dica do `doctor`
  (`npm install -g @anthropic-ai/claude-code`) **não foram exercitados** nesta
  revisão; com npm 11.19.1 a instalação local simples não executou o `postinstall`.
- Corrigir os instaladores exige spec e testes próprios (SDD); não foi feito aqui.
- O caminho orquestrado e a qualidade das respostas não foram provados.
