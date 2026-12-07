#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# O OpenCode roda como serviço daemonizado (PPid=1, cgroup /non-systemd) e não
# carrega ~/.bashrc; portanto GEMINI_API_KEY pode não estar no ambiente herdado
# pelos MCPs filhos. Carrega a chave de um arquivo gitignored, sem usar `source`
# (evita execução de código) e sem imprimir o valor. Se já veio do ambiente,
# este bloco é ignorado (compatível com o lançamento via terminal interativo).
if [ -z "${GEMINI_API_KEY:-}" ]; then
  for f in "${GEMINI_ENV_FILE:-}" "$PROJECT_ROOT/.env" "$HOME/.config/opencode/gemini.env"; do
    [ -n "$f" ] && [ -r "$f" ] || continue
    v="$(sed -nE 's/^[[:space:]]*(export[[:space:]]+)?GEMINI_API_KEY[[:space:]]*=[[:space:]]*"?([^"]*)"?[[:space:]]*$/\2/p' "$f" | head -n1)"
    [ -n "$v" ] && { export GEMINI_API_KEY="$v"; break; }
  done
fi

# Caminhos absolutos: o daemon pode ter um PATH mínimo sem `node`.
NODE_BIN="${NODE_BIN:-/home/marceloclaro/.local/share/opencode-core/node-v24.22.3-linux-x64/bin/node}"
GEMINI_MCP_ENTRY="${GEMINI_MCP_ENTRY:-/home/marceloclaro/.local/share/opencode-core/node-v24.22.3-linux-x64/lib/node_modules/gemini-mcp/dist/index.js}"

exec "$NODE_BIN" "$GEMINI_MCP_ENTRY" \
  --api-key "${GEMINI_API_KEY:?GEMINI_API_KEY not set (export it or add it to .env / ~/.config/opencode/gemini.env)}"
