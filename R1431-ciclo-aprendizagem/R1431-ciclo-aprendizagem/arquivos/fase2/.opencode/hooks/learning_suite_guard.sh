#!/usr/bin/env bash
# ============================================================================
# learning_suite_guard.sh — trava da suíte heldout (SPEC-935-R1431)
# ----------------------------------------------------------------------------
# Recalcula task_suite_sha256 do split heldout de benchmarks/autonomy_tasks.json
# e compara com benchmarks/autonomy_suite.lock. Use em pre-commit ou CI.
# Exit 0 = suíte congelada intacta; 1 = divergência ou leitura impossível.
# Mudar a suíte exige nova spec (R1432) e nova trava gerada por decisão humana.
#
# Uso: learning_suite_guard.sh [RAIZ_DO_REPO]
# ============================================================================
set -u
ROOT="${1:-$(cd "$(dirname "$0")/../.." && pwd)}"
cd "${ROOT}" || { echo "learning_suite_guard: DENIED (raiz inexistente: ${ROOT})" >&2; exit 1; }
OUT="$(PYTHONPATH="${ROOT}${PYTHONPATH:+:${PYTHONPATH}}" python3 -c '
import json, sys
from learning.gate import check_lock
r = check_lock()
print(json.dumps(r, ensure_ascii=False))
sys.exit(0 if r["ok"] else 1)
' 2>&1)"
RC=$?
if [ "${RC}" -ne 0 ]; then
  echo "learning_suite_guard: DENIED — suíte heldout diverge da trava R1431" >&2
  echo "${OUT}" >&2
  exit 1
fi
echo "learning_suite_guard: OK ${OUT}"
exit 0
