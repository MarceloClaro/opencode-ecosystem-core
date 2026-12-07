#!/usr/bin/env bash
# Exemplo de .git/hooks/pre-commit: bloqueia commit que altere a suíte congelada.
set -e
ROOT="$(git rev-parse --show-toplevel)"
bash "$ROOT/.opencode/hooks/learning_suite_guard.sh" "$ROOT"
