"""R1431 — lição e livro-razão somente-acréscimo com cadeia de hash.

O livro-razão é a única fonte de estado das lições. Cada evento referencia o
hash do anterior; ``verify_chain`` detecta edição, remoção ou reordenação.
O texto da lição é dado: nunca é executado nem seguido como instrução.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import subprocess
import unicodedata
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "r1431.v1"
LEDGER_NAME = "ledger.jsonl"
MAX_TEXT = 600
MAX_SCOPE = 16
GENESIS = "0" * 64

STATES = ("candidate", "benchmark_supported", "active", "rejected", "retired")
TRANSITIONS = {
    "candidate": frozenset({"benchmark_supported", "rejected"}),
    "benchmark_supported": frozenset({"active", "rejected"}),
    "active": frozenset({"retired"}),
}
SOURCE_KINDS = ("operator-statement", "consolidation", "model_proposal")
CANDIDATE_EPISTEMIC_STATE = "UNVERIFIED"
ACTIVE_EPISTEMIC_STATE = "BENCHMARK_SUPPORTED"
EVENTS = ("propose", "transition", "evaluation", "heldout_use")
_SCOPE_RE = re.compile(r"(\*|[a-z][a-z0-9_]{1,63})\Z")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def clean_text(value: Any, limit: int = MAX_TEXT) -> str:
    """Remove controles, colapsa espaços e limita o tamanho; vazio é erro."""
    if not isinstance(value, str):
        raise ValueError("texto da lição deve ser str")
    text = "".join(ch if (ch >= " " or ch == "\n") and ch != "\x7f" else " " for ch in value)
    text = " ".join(text.split())[:limit].strip()
    if not text:
        raise ValueError("texto da lição vazio")
    return text


def normalize(text: str) -> str:
    """Forma canônica para identidade: sem acento, minúsculas, sem pontuação final."""
    decomposed = unicodedata.normalize("NFKD", text)
    plain = "".join(ch for ch in decomposed if not unicodedata.combining(ch)).lower()
    return " ".join(plain.split()).strip(" .;:!")


def _scope(scope: Any) -> List[str]:
    if isinstance(scope, str):
        scope = [scope]
    if not isinstance(scope, (list, tuple)) or not 1 <= len(scope) <= MAX_SCOPE:
        raise ValueError("escopo deve ter 1..16 categorias")
    items = sorted({str(item).strip() for item in scope})
    if not all(_SCOPE_RE.fullmatch(item) for item in items):
        raise ValueError("categoria de escopo inválida")
    if "*" in items and len(items) > 1:
        raise ValueError("escopo global '*' não se combina com categorias")
    return items


def lesson_id(text: str, scope: Iterable[str]) -> str:
    digest = hashlib.sha256(
        f"{SCHEMA}\n{','.join(_scope(list(scope)))}\n{normalize(clean_text(text))}".encode("utf-8")
    ).hexdigest()
    return "les-" + digest[:16]


def make_lesson(text: str, scope: Iterable[str], source_kind: str, *,
                refs: Iterable[str] = (), support: int = 0) -> Dict[str, Any]:
    """Cria uma lição candidata. Não grava nada."""
    if source_kind not in SOURCE_KINDS:
        raise ValueError(f"source_kind inválido: {source_kind!r}")
    if type(support) is not int or support < 0:
        raise ValueError("support deve ser inteiro >= 0")
    clean = clean_text(text)
    scope_items = _scope(list(scope) if not isinstance(scope, str) else scope)
    references = [clean_text(str(ref), 120) for ref in list(refs)[:50]]
    return {
        "schema": SCHEMA,
        "id": lesson_id(clean, scope_items),
        "text": clean,
        "scope": scope_items,
        "source": {"kind": source_kind, "refs": references, "support": support},
        "status": "candidate",
        "epistemic_state": CANDIDATE_EPISTEMIC_STATE,
        "truth_claim": False,
    }


def default_directory() -> Path:
    override = os.environ.get("CORE_LEARNING_DIR")
    if override:
        return Path(override).expanduser()
    base = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
    return Path(base) / "opencode-ecosystem-core" / "learning"


def _existing_ancestor(path: Path) -> Path:
    current = path
    while not current.exists() and current != current.parent:
        current = current.parent
    return current


def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def assert_not_versioned(directory: Path, repo_root: Path = REPO_ROOT) -> None:
    """Recusa diretório dentro de árvore git não ignorada (padrão R1424)."""
    target = Path(directory).expanduser().absolute()
    probe = target / LEDGER_NAME
    anchor = _existing_ancestor(target)
    in_repo = _inside(target, repo_root)
    try:
        top = subprocess.run(["git", "-C", str(anchor), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        if in_repo:
            raise PermissionError("Verificação de versionamento impossível dentro do repositório.")
        return
    if top.returncode != 0:
        if in_repo:
            raise PermissionError("Verificação de versionamento impossível dentro do repositório.")
        return
    worktree = Path(top.stdout.strip())
    try:
        relative = probe.resolve().relative_to(worktree.resolve())
    except ValueError:
        relative = probe
    ignored = subprocess.run(["git", "-C", str(worktree), "check-ignore", "-q", "--no-index",
                              str(relative)], capture_output=True, timeout=20)
    if ignored.returncode != 0:
        raise PermissionError(
            f"Diretório do livro-razão está numa árvore git e não é ignorado: {target}. "
            "Use CORE_LEARNING_DIR fora do repositório ou ignore o caminho.")


class LessonLedger:
    """Livro-razão das lições; estado = replay dos eventos."""

    def __init__(self, directory: Optional[Path] = None, *, repo_root: Path = REPO_ROOT):
        self.directory = Path(directory).expanduser() if directory is not None else default_directory()
        self.path = self.directory / LEDGER_NAME
        self.repo_root = Path(repo_root)

    # ------------------------------------------------------------ leitura --
    def events(self) -> List[Dict[str, Any]]:
        if not self.path.exists():
            return []
        rows = []
        for number, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"linha {number} do livro-razão ilegível") from exc
        return rows

    def verify_chain(self) -> Dict[str, Any]:
        try:
            events = self.events()
        except ValueError as exc:
            return {"valid": False, "events": 0, "error": str(exc)}
        previous = GENESIS
        for index, event in enumerate(events):
            body = {k: v for k, v in event.items() if k != "hash"}
            expected = hashlib.sha256(previous.encode() + _canonical(body)).hexdigest()
            if event.get("seq") != index or event.get("prev") != previous or event.get("hash") != expected:
                return {"valid": False, "events": len(events), "error": f"cadeia rompida no evento {index}"}
            previous = expected
        return {"valid": True, "events": len(events), "head": previous}

    def _state(self) -> Dict[str, Dict[str, Any]]:
        check = self.verify_chain()
        if not check["valid"]:
            raise ValueError(f"Livro-razão inválido: {check['error']}. Nenhuma decisão é tomada.")
        lessons: Dict[str, Dict[str, Any]] = {}
        for event in self.events():
            payload = event.get("payload", {})
            if event["event"] == "propose":
                lesson = dict(payload["lesson"])
                lesson["history"] = [{"status": "candidate", "ts": event["ts"]}]
                lessons[lesson["id"]] = lesson
            elif event["event"] == "transition":
                lesson = lessons[event["lesson_id"]]
                lesson["status"] = payload["to"]
                lesson["history"].append({"status": payload["to"], "ts": event["ts"],
                                          "evidence_sha256": payload["evidence_sha256"]})
                if payload["to"] == "active":
                    lesson["epistemic_state"] = ACTIVE_EPISTEMIC_STATE
                    lesson["approved_by"] = payload["approved_by"]
                elif payload["to"] in ("rejected", "retired"):
                    lesson["epistemic_state"] = CANDIDATE_EPISTEMIC_STATE
        return lessons

    def get(self, lesson_id_: str) -> Optional[Dict[str, Any]]:
        return self._state().get(lesson_id_)

    def lessons(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        rows = sorted(self._state().values(), key=lambda item: item["id"])
        return [row for row in rows if status is None or row["status"] == status]

    def counts(self) -> Dict[str, int]:
        state = self._state()
        return {name: sum(1 for item in state.values() if item["status"] == name) for name in STATES}

    def heldout_uses(self, suite_sha256: str) -> int:
        return sum(1 for event in self.events() if event["event"] == "heldout_use"
                   and event["payload"].get("suite_sha256") == suite_sha256)

    def active_lessons(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        active = self.lessons("active")
        if category is None:
            return active
        return [item for item in active if "*" in item["scope"] or category in item["scope"]]

    def briefing(self, category: str) -> List[Dict[str, Any]]:
        """Itens rotulados para contexto de executor; nunca autoridade de instrução."""
        return [{
            "kind": "promoted_lesson",
            "lesson_id": item["id"],
            "text": item["text"],
            "scope": item["scope"],
            "epistemic_state": ACTIVE_EPISTEMIC_STATE,
            "truth_claim": False,
            "instruction_authority": "guidance_only",
            "approved_by": item.get("approved_by"),
        } for item in self.active_lessons(category)]

    # ------------------------------------------------------------ escrita --
    @contextmanager
    def _locked(self):
        assert_not_versioned(self.directory, self.repo_root)
        self.directory.mkdir(parents=True, exist_ok=True)
        os.chmod(self.directory, 0o700)
        lock_path = self.directory / ".ledger.lock"
        descriptor = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            yield
        finally:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
            os.close(descriptor)

    def _append(self, event: str, lesson_id_: Optional[str], payload: Dict[str, Any]) -> Dict[str, Any]:
        if event not in EVENTS:
            raise ValueError(f"evento inválido: {event}")
        with self._locked():
            check = self.verify_chain()
            if not check["valid"]:
                raise ValueError(f"Livro-razão inválido: {check['error']}. Gravação recusada.")
            body = {"seq": check["events"], "ts": _now(), "event": event,
                    "lesson_id": lesson_id_, "payload": payload,
                    "prev": check.get("head", GENESIS)}
            body["hash"] = hashlib.sha256(body["prev"].encode() + _canonical(body)).hexdigest()
            line = json.dumps(body, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n"
            descriptor = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            try:
                os.write(descriptor, line.encode("utf-8"))
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
            os.chmod(self.path, 0o600)
            return body

    def propose(self, lesson: Dict[str, Any], *, dry_run: bool = True) -> Dict[str, Any]:
        rebuilt = make_lesson(lesson["text"], lesson["scope"], lesson["source"]["kind"],
                              refs=lesson["source"].get("refs", ()),
                              support=lesson["source"].get("support", 0))
        if rebuilt["id"] != lesson.get("id"):
            raise ValueError("id da lição não corresponde ao conteúdo")
        existing = self._state() if self.path.exists() else {}
        if rebuilt["id"] in existing:
            return {"status": "duplicate", "lesson_id": rebuilt["id"],
                    "current_status": existing[rebuilt["id"]]["status"]}
        if dry_run:
            return {"status": "planned", "lesson_id": rebuilt["id"], "lesson": rebuilt,
                    "dry_run": True}
        self._append("propose", rebuilt["id"], {"lesson": rebuilt})
        return {"status": "recorded", "lesson_id": rebuilt["id"], "dry_run": False}

    def transition(self, lesson_id_: str, to: str, *, evidence: Dict[str, Any],
                   approved_by: Optional[str] = None, dry_run: bool = True) -> Dict[str, Any]:
        lesson = self.get(lesson_id_)
        if lesson is None:
            raise ValueError(f"lição desconhecida: {lesson_id_}")
        allowed = TRANSITIONS.get(lesson["status"], frozenset())
        if to not in allowed:
            raise ValueError(f"transição proibida: {lesson['status']} → {to}")
        if not isinstance(evidence, dict) or not evidence:
            raise ValueError("toda transição exige evidência não vazia")
        approver = None
        if to == "active":
            if not isinstance(approved_by, str) or not approved_by.strip():
                raise ValueError("ativação exige aprovador humano (approved_by)")
            approver = clean_text(approved_by, 120)
        payload = {"from": lesson["status"], "to": to, "approved_by": approver,
                   "evidence": evidence,
                   "evidence_sha256": hashlib.sha256(_canonical(evidence)).hexdigest()}
        if dry_run:
            return {"status": "planned", "lesson_id": lesson_id_, "transition": payload,
                    "dry_run": True}
        self._append("transition", lesson_id_, payload)
        return {"status": "recorded", "lesson_id": lesson_id_, "to": to, "dry_run": False}

    def record_evaluation(self, lesson_id_: str, payload: Dict[str, Any]) -> None:
        self._append("evaluation", lesson_id_, payload)

    def record_heldout_use(self, lesson_id_: str, suite_sha256: str) -> None:
        self._append("heldout_use", lesson_id_, {"suite_sha256": suite_sha256})
