#!/usr/bin/env bash
# ============================================================================
# aplicar.sh — aplica o pacote SPEC-935-R1431 em fases SDD/TDD
# ----------------------------------------------------------------------------
# Uso:  bash aplicar.sh /caminho/opencode-ecosystem-core <fase> [--execute]
#
#   checar   pré-condições (raiz, git, arquivos já existentes)
#   fase1    spec, testes, suíte dev, trava, agentes + opencode.json → RED
#   fase2    implementação learning/ + guarda + script de ciclo → C1–C10 verdes
#   fase3    skill e documentação → GREEN (recibo pareado)
#   ciclo    registra o ciclo evolutivo (simula; grava só com --execute)
#   tudo     checar + fase1 + fase2 + fase3
#
# Nunca sobrescreve arquivo diferente: para e mostra o conflito.
# Não faz commit nem push. O commit escopado é seu (ver LEIA-ME).
# ============================================================================
set -u
PKG="$(cd "$(dirname "$0")" && pwd)"
REPO="${1:-}"
FASE="${2:-}"
EXTRA="${3:-}"
SPEC="SPEC-935-R1431"
TEST="tests/test_r1431_learning_loop_criteria.py"

die(){ echo "✗ $*" >&2; exit 1; }
ok(){ echo "✓ $*"; }
titulo(){ echo; echo "══ $* ══"; }

[ -n "${REPO}" ] && [ -n "${FASE}" ] || die "uso: bash aplicar.sh /caminho/do/repo checar|fase1|fase2|fase3|ciclo|tudo [--execute]"
REPO="$(cd "${REPO}" 2>/dev/null && pwd)" || die "repositório inexistente"
cd "${REPO}" || die "não foi possível entrar em ${REPO}"
if [ -x "${REPO}/.venv/bin/python" ]; then PY="${REPO}/.venv/bin/python"; else PY="${PYTHON:-python3}"; fi
export PYTHONPATH="${REPO}${PYTHONPATH:+:${PYTHONPATH}}"

copiar(){  # copia uma fase, recusando sobrescrever conteúdo diferente
  local fase="$1" src rel dst conflitos=0
  while IFS= read -r -d '' src; do
    rel="${src#${PKG}/arquivos/${fase}/}"
    dst="${REPO}/${rel}"
    if [ -e "${dst}" ] && ! cmp -s "${src}" "${dst}"; then
      echo "  conflito: ${rel} já existe com conteúdo diferente"; conflitos=$((conflitos+1))
    fi
  done < <(find "${PKG}/arquivos/${fase}" -type f -print0)
  [ "${conflitos}" -eq 0 ] || die "${conflitos} conflito(s) em ${fase}; nada foi copiado"
  while IFS= read -r -d '' src; do
    rel="${src#${PKG}/arquivos/${fase}/}"
    mkdir -p "$(dirname "${REPO}/${rel}")"
    cp -p "${src}" "${REPO}/${rel}"
    echo "  + ${rel}"
  done < <(find "${PKG}/arquivos/${fase}" -type f -print0)
  chmod +x "${REPO}/.opencode/hooks/learning_suite_guard.sh" 2>/dev/null || true
}

tdd(){  # recibo RED/GREEN autenticado (R839); falha aqui não aborta
  echo "  → ${PY} -m marceloclaro.cli tdd-history $1 ${SPEC}"
  "${PY}" -m marceloclaro.cli tdd-history "$1" "${SPEC}" 2>/dev/null | tail -12 \
    || echo "  (tdd-history indisponível; registre manualmente depois)"
}

checar(){
  titulo "checar"
  [ -f opencode.json ] && [ -d marceloclaro ] && [ -d mci ] && [ -f benchmarks/autonomy_harness.py ] \
    || die "isto não parece o opencode-ecosystem-core (faltam opencode.json/marceloclaro/mci/harness)"
  ok "raiz do Core: ${REPO}"
  "${PY}" -c "import yaml, pytest" 2>/dev/null || die "instale pytest e pyyaml no ambiente (${PY})"
  ok "python: $(${PY} --version 2>&1)"
  [ -d learning ] && [ ! -f learning/gate.py ] && die "já existe learning/ diferente deste pacote"
  if git rev-parse --git-dir >/dev/null 2>&1; then
    echo "  branch atual: $(git branch --show-current)"
    [ -n "$(git status --porcelain -- benchmarks/autonomy_tasks.json)" ] \
      && die "benchmarks/autonomy_tasks.json tem alteração local: a trava não confere"
  fi
  local esperado atual
  esperado="$(sed -n 's/.*"tasks_sha256": "\([0-9a-f]*\)".*/\1/p' "${PKG}/arquivos/fase1/benchmarks/autonomy_suite.lock")"
  atual="$("${PY}" -c 'from benchmarks.autonomy_harness import load_tasks, task_suite_sha256; print(task_suite_sha256(load_tasks(split="heldout")))')"
  [ "${esperado}" = "${atual}" ] || die "suíte heldout difere da trava do pacote (${atual} ≠ ${esperado}); não aplique sem revisar"
  ok "suíte heldout confere com a trava (${atual:0:12}…)"
}

regenerar(){  # opencode.json entra no manifesto do recibo RED: regenere ANTES do RED
  echo "  → regenerando opencode.json a partir do catálogo (agentes novos)"
  "${PY}" -m integrations.opencode_cli 2>&1 | tail -1
  echo "  → reconciliando contagens nos documentos"
  "${PY}" scripts/reconcile_operational_docs.py 2>&1 | tail -1
}

fase1(){
  titulo "fase 1 — spec, testes, suíte dev, trava e agentes (RED)"
  copiar fase1
  regenerar
  echo "  → pytest ${TEST} (espera-se FALHA por asserção)"
  "${PY}" -m pytest "${TEST}" -q -p no:cacheprovider 2>&1 | tail -3
  tdd red
}

fase2(){
  titulo "fase 2 — implementação learning/ (C1–C10)"
  [ -f "${TEST}" ] || die "rode a fase1 antes"
  copiar fase2
  "${PY}" -m pytest "${TEST}" -q -p no:cacheprovider -k "not c11" 2>&1 | tail -3
  "${PY}" -m learning demo | "${PY}" -c 'import json,sys; d=json.load(sys.stdin); print("  demo:", d["decision"], "| dev", d["dev"]["verdict"], "| heldout", d["heldout"]["verdict"])'
}

fase3(){
  titulo "fase 3 — skill e documentação (GREEN)"
  [ -f learning/gate.py ] || die "rode a fase2 antes"
  copiar fase3
  "${PY}" -m pytest "${TEST}" -q -p no:cacheprovider 2>&1 | tail -3
  tdd green
  bash .opencode/hooks/learning_suite_guard.sh "${REPO}" | tail -1
  "${PY}" -m learning verificar >/dev/null && ok "livro-razão e trava válidos"
  echo "  próximos passos manuais: LEIA-ME §5 (hooks) e §6 (commit escopado)."
}

ciclo(){
  titulo "registro do ciclo evolutivo"
  if [ "${EXTRA}" = "--execute" ]; then "${PY}" scripts/r1431_registrar_ciclo.py --execute
  else "${PY}" scripts/r1431_registrar_ciclo.py; echo "  (simulação; repita com --execute para gravar)"; fi
}

case "${FASE}" in
  checar) checar ;;
  fase1) checar && fase1 ;;
  fase2) fase2 ;;
  fase3) fase3 ;;
  ciclo) ciclo ;;
  tudo) checar && fase1 && fase2 && fase3 ;;
  *) die "fase desconhecida: ${FASE}" ;;
esac
