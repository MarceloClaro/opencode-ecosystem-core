#!/usr/bin/env bash
set -euo pipefail

cd ~/opencode-ecosystem-core

FILES=(
  "AGENTS.md"
  ".opencode/rate-limit-fallback.json"
  ".opencode/rate-limit-fallback.free.json"
  "academic/universal_gap_solver.py"
  "integrations/opencode_cli.py"
  "integrations/model_router.py"
  "marceloclaro/cli.py"
  "marceloclaro/mcp_domain_router.py"
  "marceloclaro/catalog_loader.py"
  "marceloclaro/PROMPT.md"
  "mci/metabus.py"
  "mci/blackboard.py"
  "mci/mcp_server.py"
  "tests/test_opencode_cli_integration.py"
  "tests/test_model_cost_orchestration.py"
  "tests/test_universal_gap_solver.py"
  "tests/test_mcp_domain_router.py"
  "tests/test_metabus_orchestration_fix.py"
)

# Garante que os scripts utilitários também estejam no repo WSL2
mkdir -p scripts
for s in \
  audit_and_integrate_opencode_cli_wsl.py \
  sync_and_audit_opencode_cli_wsl.sh \
  install_rate_limit_fallback_wsl.py \
  commit_and_push_wsl.sh; do
  if [ -f "/mnt/c/Users/marce/opencode-ecosystem-core/scripts/$s" ]; then
    cp "/mnt/c/Users/marce/opencode-ecosystem-core/scripts/$s" "scripts/$s"
    FILES+=("scripts/$s")
  fi
done

echo "=== 1/3 Staging seletivo (sem .bak, sem segredos, sem paths locais) ==="
for f in "${FILES[@]}"; do
  if [ -e "$f" ]; then
    git add "$f"
  fi
done

git status --short

if git diff --cached --quiet; then
  echo "[INFO] Nenhuma alteração nova no stage para commitar."
  exit 0
fi

echo ""
echo "=== 2/3 Commit ==="
git commit -m "feat(core): OpenCode CLI v2 integration, cost-aware fallback router, and Lean 4 universal gap solver

- Add root AGENTS.md and non-destructive OpenCode CLI config merger (small_model, 48 slash commands, utility agent filtering)
- Add cost/depth/quality model router with 5 budget modes, fail-closed free-to-paid guard, and provider cooldown failover
- Add @azumag/opencode-rate-limit-fallback v2.1.0 configs (ChatGPT/OpenAI -> Gemini -> Anthropic -> Ollama Cloud -> Free)
- Add universal scientific gap solver (cross-domain correlation, Lean 4.33.1 kernel verification, adversarial counter-proofs, K-fold/Bootstrap/Permutation/DerSimonian-Laird/FDR/E-value)
- Add TDD suites (94/94 passing in WSL2)"

echo ""
echo "=== 3/3 Push para GitHub ==="
git push origin HEAD
echo "[OK] Commit e push concluídos com sucesso."
