"""Exemplo: somar os hooks R1431 à política padrão do Core (R653).

Não altera hooks/policy.py. Use onde o Core monta os matchers do PreToolUse.
"""

from hooks.engine import run_hooks
from hooks.policy import default_matchers
from learning.hooks import matchers as learning_matchers

MATCHERS = default_matchers() + learning_matchers()

if __name__ == "__main__":
    print(run_hooks("PreToolUse", "Write", {"file_path": "benchmarks/autonomy_tasks.json"}, MATCHERS))
    print(run_hooks("PreToolUse", "Read", {"file_path": "benchmarks/autonomy_tasks.json"}, MATCHERS))
