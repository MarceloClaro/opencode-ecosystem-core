#!/usr/bin/env bash
set -euo pipefail

cd ~/opencode-ecosystem-core

PY=".venv/bin/python"
if [ ! -x "$PY" ]; then
  PY="python3"
fi

echo "=== 1/2 Varredura e Integração Não Destrutiva OpenCode CLI ↔ Ecosystem Core ==="
"$PY" /mnt/c/Users/marce/opencode-ecosystem-core/scripts/audit_and_integrate_opencode_cli_wsl.py

echo ""
echo "=== 2/2 Bateria TDD Completa ==="
"$PY" -m pytest \
  tests/test_opencode_cli_integration.py \
  tests/test_model_cost_orchestration.py \
  tests/test_universal_gap_solver.py \
  tests/test_mcp_domain_router.py \
  tests/test_metabus_orchestration_fix.py \
  tests/test_r100_mcp_security.py \
  tests/test_sdd_tdd.py \
  -q
