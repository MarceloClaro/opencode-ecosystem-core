"""SPEC-935-R1257: política local explícita para a fronteira do túnel.

Somente o operador local pode publicar autorizações. Não há ferramenta MCP,
variável de bypass ou flag remota capaz de criar autoridade nesta política.
"""
from __future__ import annotations

from contextlib import contextmanager
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import time
from typing import Any
from urllib.parse import urlsplit
import uuid

MAX_FRAME_BYTES = 1024 * 1024
READ_TOOLS = frozenset({
    "ecosystem_integration_status", "ecosystem_artifact_handoff",
    "ecosystem_skill_plan", "ecosystem_claude_bughunter_plan",
    "ecosystem_library_search", "ecosystem_quantum_catalog",
    "ecosystem_knowledge_query", "ecosystem_status", "ecosystem_route",
    "ecosystem_workflow_status",
})
CORE_TOOL_NAMES = frozenset({
    "ecosystem_agent_profile", "ecosystem_local_ci", "ecosystem_knowledge_plan",
    "ecosystem_scientific_run", "ecosystem_scientific_verify",
    "ecosystem_integration_status", "ecosystem_rea", "ecosystem_rea_video",
    "ecosystem_production",
    "ecosystem_code_context", "ecosystem_browser", "ecosystem_scientific_runtime",
    "ecosystem_dataset_download", "ecosystem_dataset_custom",
    "ecosystem_scientific_plugins", "ecosystem_gemini_notebook",
    "ecosystem_artifact_handoff", "ecosystem_skill_plan",
    "ecosystem_claude_bughunter_plan", "ecosystem_library_search",
    "ecosystem_quantum_catalog", "ecosystem_knowledge_query",
    "ecosystem_text_spec", "ecosystem_status", "ecosystem_route", "ecosystem_run",
    "ecosystem_workflow", "ecosystem_workflow_status",
})
BLOCKED_TOOLS = frozenset({
    "ecosystem_scientific_plugins", "ecosystem_gemini_notebook",
})
DELEGATED_TOOLS = frozenset({"ecosystem_run", "ecosystem_workflow"})
DELEGATION_ECOSYSTEMS = frozenset({"claude", "codex", "antigravity"})
NETWORK_TOOLS = frozenset({
    "ecosystem_scientific_run", "ecosystem_scientific_runtime",
    "ecosystem_dataset_download", "ecosystem_browser",
})
EXECUTION_TOOLS = frozenset({
    "ecosystem_local_ci", "ecosystem_scientific_verify", "ecosystem_rea",
    "ecosystem_rea_video", "ecosystem_production", "ecosystem_code_context",
})
_OPERATIONS = {
    "ecosystem_agent_profile": {"inventory", "validate", "create", "register", "activate"},
    "ecosystem_local_ci": {"start", "status", "runs", "cancel"},
    "ecosystem_rea": {"status", "catalog", "layers"},
    "ecosystem_rea_video": {"status", "doctor", "summary", "decompose"},
    "ecosystem_production": {"status", "list", "plan"},
    "ecosystem_code_context": {"status", "query", "python_graph"},
    "ecosystem_browser": {"status", "run"},
    "ecosystem_quantum_catalog": {"status", "list", "search", "get", "history"},
    "ecosystem_knowledge_query": {"sources", "search"},
    "ecosystem_run": {"run"},
    "ecosystem_workflow": {"start", "resume"},
}
_EFFECT_FIELDS = {
    "ecosystem_knowledge_plan": {"problem", "target_state", "modules", "candidates", "dependencies", "max_candidates"},
    "ecosystem_scientific_run": {"question", "dataset_csv", "dataset_provenance", "method", "variables", "output_dir", "reference_sources"},
    "ecosystem_scientific_verify": {"package_dir", "timeout_seconds"},
    "ecosystem_dataset_download": {"provider", "dataset_id", "filenames", "output_dir", "revision", "max_bytes"},
    "ecosystem_dataset_custom": {"source_manifests", "output_dir", "name", "domain", "seed"},
    "ecosystem_scientific_runtime": {"runtime", "prompt", "model", "base_url", "output_dir", "runtime_dir", "timeout_seconds"},
}
_PATH_FIELDS = frozenset({
    "path", "output_dir", "dataset_csv", "package_dir", "runtime_dir",
    "source_manifests", "output_path", "input_path", "input_dir", "cache_root",
})
_URL_FIELDS = frozenset({"url", "base_url", "source_url", "allowed_origins", "endpoint", "model_endpoint"})
_GRANT_FIELDS = {
    "grant_id", "tool", "spec_id", "spec_sha256", "arguments_sha256",
    "scope", "expires_at", "used",
}
_HEX = re.compile(r"[0-9a-f]{64}")
_SPEC = re.compile(r"SPEC-935-R[1-9][0-9]*")
_SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,239}")


class PolicyDenied(ValueError):
    """Recusa deliberada sem refletir argumentos ou dados privados."""


def _require(condition: bool) -> None:
    if not condition:
        raise PolicyDenied("Solicitação negada pela política explícita do túnel.")


def _json_value(value: Any, depth: int = 0) -> None:
    _require(depth <= 32)
    if type(value) is dict:
        for key, item in value.items():
            _require(type(key) is str)
            _json_value(key, depth + 1)
            _json_value(item, depth + 1)
    elif type(value) is list:
        for item in value:
            _json_value(item, depth + 1)
    elif type(value) is str:
        _require("\x00" not in value)
        value.encode("utf-8")
    elif type(value) is float:
        _require(math.isfinite(value))
    else:
        _require(value is None or type(value) in {bool, int})


def canonical(value: Any) -> str:
    try:
        _json_value(value)
        result = json.dumps(value, sort_keys=True, separators=(",", ":"),
                            ensure_ascii=False, allow_nan=False)
        _require(len(result.encode("utf-8")) <= MAX_FRAME_BYTES)
        return result
    except (ValueError, TypeError, UnicodeError, RecursionError) as exc:
        raise PolicyDenied("JSON inválido ou excessivo.") from exc


def strict_json(line: str | bytes) -> Any:
    def pairs(items):
        result = {}
        for key, value in items:
            _require(key not in result)
            result[key] = value
        return result

    def invalid_constant(_value):
        raise PolicyDenied("Constante JSON não permitida.")

    def finite_float(value):
        number = float(value)
        _require(math.isfinite(number))
        return number

    try:
        _require(isinstance(line, (str, bytes)))
        size = len(line.encode("utf-8")) if isinstance(line, str) else len(line)
        _require(size <= MAX_FRAME_BYTES)
        value = json.loads(line, object_pairs_hook=pairs,
                           parse_constant=invalid_constant, parse_float=finite_float)
        _json_value(value)
        return value
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError) as exc:
        raise PolicyDenied("JSON inválido ou excessivo.") from exc


def _text(value: Any, maximum: int = 2000) -> None:
    _require(type(value) is str and bool(value.strip()) and len(value) <= maximum
             and "\x00" not in value)


def _identifier(value: Any) -> None:
    _require(type(value) is str and _SLUG.fullmatch(value) is not None and ".." not in value)


def _keys(value: Any, allowed: set[str], required: set[str] | None = None) -> None:
    _require(type(value) is dict and set(value) <= allowed
             and (required or set()) <= set(value))


def _integer(value: Any, low: int, high: int) -> None:
    _require(type(value) is int and low <= value <= high)


def _burp(value: Any) -> bool:
    if isinstance(value, str):
        return "burp" in value.casefold()
    if isinstance(value, dict):
        return any(_burp(k) or _burp(v) for k, v in value.items())
    return isinstance(value, list) and any(_burp(item) for item in value)


def _effects(name: str) -> list[str]:
    if name in DELEGATED_TOOLS:
        return ["delegation", "local_write", "network"]
    if name in NETWORK_TOOLS:
        return ["local_write", "execution", "network"]
    if name in EXECUTION_TOOLS:
        return ["local_write", "execution"]
    return ["local_write"]


class ToolPolicy:
    def __init__(self, root: Path | str | None = None,
                 authorizations: Path | str | None = None):
        self.root = Path(root or Path(__file__).resolve().parents[1]).resolve()
        self.authorizations = Path(authorizations or
            Path.home() / ".config/opencode-core/tunnel-authorizations.json")

    def _name(self, name: Any) -> None:
        _require(type(name) is str and name in CORE_TOOL_NAMES)

    @staticmethod
    def _spec_identifier(value: Any) -> None:
        _require(type(value) is str and _SPEC.fullmatch(value) is not None)

    def operation(self, name: str, args: dict[str, Any]) -> str:
        self._name(name)
        _require(name not in BLOCKED_TOOLS)
        _require(type(args) is dict)
        canonical(args)
        if name == "ecosystem_run":
            return "run"
        if name == "ecosystem_workflow":
            _keys(args, {"nodes", "max_steps", "timeout", "workflow_id", "resume", "retry_failed"},
                  {"nodes", "max_steps", "timeout", "workflow_id", "resume", "retry_failed"})
            _require(type(args["resume"]) is bool)
            _require(type(args["retry_failed"]) is bool)
            _require(not args["retry_failed"] or args["resume"] is True)
            _require((args["workflow_id"] is not None) == args["resume"])
            if args["workflow_id"] is not None:
                _identifier(args["workflow_id"])
            return "resume" if args["resume"] else "start"
        if name in _OPERATIONS:
            _keys(args, {"config"}, {"config"})
            config = args["config"]
            _require(type(config) is dict)
            operation = config.get("operation")
            _require(type(operation) is str and operation in _OPERATIONS[name])
            return operation
        return "call"

    def _read_arguments(self, name: str, args: dict[str, Any], operation: str) -> None:
        if name in {"ecosystem_integration_status", "ecosystem_status", "ecosystem_claude_bughunter_plan"}:
            _keys(args, set())
        elif name in {"ecosystem_artifact_handoff", "ecosystem_skill_plan", "ecosystem_workflow_status"}:
            field = {"ecosystem_artifact_handoff": "artifact_id",
                     "ecosystem_skill_plan": "skill_name",
                     "ecosystem_workflow_status": "workflow_id"}[name]
            _keys(args, {field}, {field})
            _identifier(args[field])
        elif name == "ecosystem_library_search":
            _keys(args, {"query", "top_k"}, {"query"})
            _text(args["query"])
            if "top_k" in args:
                _integer(args["top_k"], 1, 10)
        elif name == "ecosystem_route":
            _keys(args, {"task", "required_capabilities", "ecosystem"}, {"task"})
            _text(args["task"])
            capabilities = args.get("required_capabilities")
            if capabilities is not None:
                _require(type(capabilities) is list and len(capabilities) <= 64)
                for item in capabilities:
                    _text(item, 240)
            if args.get("ecosystem") is not None:
                _require(args["ecosystem"] in {"claude", "codex", "antigravity", "chatgpt", "opencode"})
        elif name == "ecosystem_quantum_catalog":
            config = args["config"]
            fields = {
                "status": set(), "history": {"limit", "offset"},
                "list": {"limit", "offset", "kind", "include_historical"},
                "search": {"query", "limit", "offset", "kind", "stack", "category", "include_historical"},
                "get": {"identifier"},
            }
            required = {"operation"} | ({"query"} if operation == "search" else
                                        {"identifier"} if operation == "get" else set())
            _keys(config, fields[operation] | {"operation"}, required)
            if "limit" in config:
                _integer(config["limit"], 1, 100)
            if "offset" in config:
                _integer(config["offset"], 0, 10**7)
            if "include_historical" in config:
                _require(type(config["include_historical"]) is bool)
            if "kind" in config:
                _require(config["kind"] in {"repository", "organization"})
            for key in ("query", "identifier", "stack", "category"):
                if key in config:
                    _text(config[key])
        elif name == "ecosystem_knowledge_query":
            config = args["config"]
            if operation == "sources":
                _keys(config, {"operation"})
            else:
                _keys(config, {"operation", "source_id", "query", "limit"},
                      {"operation", "source_id", "query", "limit"})
                _require(config["source_id"] in {"books", "quantum_catalog"})
                _text(config["query"])
                _integer(config["limit"], 1, 10)

    def _effect_arguments(self, name: str, args: dict[str, Any], operation: str) -> None:
        _require(not _burp(args))
        if name == "ecosystem_run":
            _keys(args, {"task", "required_capabilities", "max_steps", "timeout", "ecosystem", "spec_id"},
                  {"task", "ecosystem", "spec_id"})
            _text(args["task"])
            _require(args["ecosystem"] in DELEGATION_ECOSYSTEMS)
            self._spec_identifier(args["spec_id"])
            if "required_capabilities" in args and args["required_capabilities"] is not None:
                _require(type(args["required_capabilities"]) is list
                         and len(args["required_capabilities"]) <= 64)
                for item in args["required_capabilities"]:
                    _text(item, 240)
            if "max_steps" in args:
                _integer(args["max_steps"], 1, 3)
            if "timeout" in args:
                _require(type(args["timeout"]) in {int, float}
                         and math.isfinite(args["timeout"])
                         and 1 <= args["timeout"] <= 120)
            return
        if name == "ecosystem_workflow":
            _require(type(args["nodes"]) is list and 1 <= len(args["nodes"]) <= 8)
            _integer(args["max_steps"], 1, 8)
            _require(type(args["timeout"]) in {int, float}
                     and math.isfinite(args["timeout"]) and 1 <= args["timeout"] <= 180)
            identifiers = set()
            dependencies = {}
            for node in args["nodes"]:
                _keys(node, {"id", "task", "dependencies", "required_capabilities",
                             "ecosystem", "per_node_max_steps", "spec_id"},
                      {"id", "task", "ecosystem", "spec_id"})
                _identifier(node["id"])
                _require(len(node["id"]) <= 64)
                _text(node["task"])
                _require(node["ecosystem"] in DELEGATION_ECOSYSTEMS)
                self._spec_identifier(node["spec_id"])
                _require(node["id"] not in identifiers)
                identifiers.add(node["id"])
                node_deps = node.get("dependencies", [])
                _require(type(node_deps) is list and len(node_deps) <= 8
                         and all(type(dep) is str and len(dep) <= 64
                                 and _SLUG.fullmatch(dep) is not None for dep in node_deps)
                         and len(node_deps) == len(set(node_deps))
                         and node["id"] not in node_deps)
                dependencies[node["id"]] = node_deps
                capabilities = node.get("required_capabilities", [])
                _require(type(capabilities) is list and len(capabilities) <= 64)
                for item in capabilities:
                    _text(item, 240)
                if "per_node_max_steps" in node:
                    _integer(node["per_node_max_steps"], 1, 3)
            _require(all(set(deps) <= identifiers for deps in dependencies.values()))
            visiting, visited = set(), set()

            def visit(node_id):
                if node_id in visiting:
                    raise PolicyDenied("Ciclo de dependências no workflow.")
                if node_id in visited:
                    return
                visiting.add(node_id)
                for dependency in dependencies[node_id]:
                    visit(dependency)
                visiting.remove(node_id)
                visited.add(node_id)

            for node_id in identifiers:
                visit(node_id)
            return
        if name == "ecosystem_text_spec":
            _keys(args, {"task", "criteria"}, {"task", "criteria"})
            _text(args["task"])
            _require(type(args["criteria"]) is list and 1 <= len(args["criteria"]) <= 10)
            for item in args["criteria"]:
                _text(item, 1000)
            return
        _keys(args, {"config"}, {"config"})
        config = args["config"]
        _require(type(config) is dict)
        if name in _EFFECT_FIELDS:
            _keys(config, _EFFECT_FIELDS[name])
            if name == "ecosystem_scientific_runtime":
                # Core otherwise supplies endpoint/runtime outside the declared scope.
                _require({"base_url", "runtime_dir", "output_dir"} <= config.keys())
            elif name == "ecosystem_dataset_download":
                _require({"provider", "dataset_id", "filenames", "output_dir"} <= config.keys())
                _require(config["provider"] in {"huggingface", "kaggle"})
                _require(type(config["dataset_id"]) is str and re.fullmatch(
                    r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}/[A-Za-z0-9][A-Za-z0-9_.-]{0,95}",
                    config["dataset_id"]) is not None)
            return
        fields = {
            "ecosystem_agent_profile": {
                "inventory": set(), "validate": {"agent_id"}, "register": {"agent_id"},
                "create": {"profile"}, "activate": {"agent_id", "task"},
            },
            "ecosystem_local_ci": {
                "start": {"profile"}, "status": {"run_id"}, "runs": {"limit"}, "cancel": {"run_id"},
            },
            "ecosystem_rea": {op: set() for op in ("status", "catalog", "layers")},
            "ecosystem_rea_video": {
                "status": set(), "doctor": set(), "summary": {"breakdown"},
                "decompose": {"video", "out", "yes", "dry_run", "overwrite",
                              "lang", "timeout_seconds"},
            },
            "ecosystem_production": {
                "status": set(), "list": set(),
                "plan": {"goal", "risk_level", "budget", "consent", "max_steps", "persist", "safe_checks"},
            },
            "ecosystem_code_context": {
                "status": {"timeout_seconds"}, "query": {"tool", "arguments", "timeout_seconds"},
                "python_graph": {"tool", "arguments", "timeout_seconds"},
            },
            "ecosystem_browser": {
                "status": set(), "run": {"url", "steps", "allowed_origins", "timeout_seconds", "screenshot"},
            },
        }
        _keys(config, {"operation"} | fields[name][operation], {"operation"})
        if name == "ecosystem_browser" and operation == "run":
            _require("url" in config)

    def _path(self, value: Any) -> str:
        _text(value, 4096)
        _require(not any(character in value for character in "*?[]"))
        path = Path(value)
        _require(path.is_absolute() and str(path) == value)
        _require(path.resolve() == path and path.is_relative_to(self.root))
        return str(path)

    @staticmethod
    def _url(value: str) -> str:
        _text(value, 4096)
        _require(not any(character in value for character in "*[]\\"))
        parsed = urlsplit(value)
        _require(parsed.scheme in {"http", "https"} and bool(parsed.hostname)
                 and parsed.username is None and parsed.password is None
                 and not any(character.isspace() for character in value)
                 and parsed.geturl() == value)
        # Accessing port also validates its syntax and range.
        parsed.port
        return value

    def scope(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        operation = self.operation(name, args)
        if name in READ_TOOLS:
            self._read_arguments(name, args, operation)
        else:
            self._effect_arguments(name, args, operation)
        network = name in NETWORK_TOOLS
        targets: set[str] = set()

        if name == "ecosystem_run":
            targets.add(f"executor:{args['ecosystem']}")
        elif name == "ecosystem_workflow":
            targets.update(f"executor:{node['ecosystem']}" for node in args["nodes"])

        def visit(value, field=""):
            if isinstance(value, dict):
                for key, item in value.items():
                    visit(item, key)
            elif isinstance(value, list):
                for item in value:
                    visit(item, field)
            elif isinstance(value, str):
                if field in _PATH_FIELDS or field.endswith(("_path", "_dir")):
                    targets.add(self._path(value))
                elif field in _URL_FIELDS or value.lstrip().lower().startswith(("http://", "https://")):
                    _require(network)
                    targets.add(self._url(value))
        if name not in READ_TOOLS and name not in DELEGATED_TOOLS:
            visit(args)
        if name == "ecosystem_dataset_download":
            config = args["config"]
            base = "https://huggingface.co/datasets/" if config["provider"] == "huggingface" else "https://www.kaggle.com/datasets/"
            targets.add(base + config["dataset_id"])
        elif name == "ecosystem_scientific_run" and "reference_sources" not in args["config"]:
            targets.update({"https://api.crossref.org/works", "https://api.openalex.org/works"})
        return {
            "workspace": str(self.root), "operation": operation,
            "effects": _effects(name),
            "targets": sorted(targets) if targets else [str(self.root)],
        }

    @contextmanager
    def _source(self):
        descriptor = None
        parent_descriptor = None
        try:
            path = self.authorizations
            _require(path.is_absolute() and str(path) == str(path.resolve())
                     and not path.is_relative_to(self.root))
            parent_descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            parent = os.fstat(parent_descriptor)
            _require(parent.st_uid == os.getuid() and stat.S_IMODE(parent.st_mode) == 0o700)
            descriptor = os.open(path.name, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK,
                                 dir_fd=parent_descriptor)
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            info = os.fstat(descriptor)
            _require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
                     and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) == 0o600
                     and 0 < info.st_size <= MAX_FRAME_BYTES)
            observed = os.stat(path.name, dir_fd=parent_descriptor, follow_symlinks=False)
            _require((observed.st_dev, observed.st_ino) == (info.st_dev, info.st_ino))
            raw = os.read(descriptor, MAX_FRAME_BYTES + 1)
            document = strict_json(raw)
            self._validate_document(document)
            yield descriptor, document
        except (OSError, ValueError, TypeError, KeyError, UnicodeError, RuntimeError) as exc:
            raise PolicyDenied("Autorização local indisponível ou inválida.") from exc
        finally:
            if descriptor is not None:
                os.close(descriptor)
            if parent_descriptor is not None:
                os.close(parent_descriptor)

    @staticmethod
    def _validate_document(document: Any) -> None:
        _keys(document, {"version", "grants"}, {"version", "grants"})
        _require(type(document["version"]) is int and document["version"] == 1
                 and type(document["grants"]) is list and len(document["grants"]) <= 256)
        identifiers = set()
        for record in document["grants"]:
            _keys(record, _GRANT_FIELDS, _GRANT_FIELDS)
            _identifier(record["grant_id"])
            _require(record["grant_id"] not in identifiers)
            identifiers.add(record["grant_id"])

    def _spec_hash(self, spec_id: Any) -> str:
        self._spec_identifier(spec_id)
        directory = self.root / "specs"
        _require(directory.resolve() == directory)
        matches = list(directory.glob(spec_id + "-*.md"))
        _require(len(matches) == 1)
        path = matches[0]
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            info = os.fstat(descriptor)
            _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                     and 0 < info.st_size <= MAX_FRAME_BYTES)
            raw = os.read(descriptor, MAX_FRAME_BYTES + 1)
            _require(len(raw) <= MAX_FRAME_BYTES)
            text = raw.decode("utf-8")
            _require(text.startswith("---\n"))
            end = text.find("\n---\n", 4)
            _require(end >= 0)
            entries = re.findall(r"(?m)^spec_id:[ \t]*(.*?)[ \t]*$", text[4:end])
            _require(entries == [spec_id])
            return hashlib.sha256(raw).hexdigest()
        finally:
            os.close(descriptor)

    def create_grant_record(self, name: str, args: dict[str, Any], spec_id: str,
                            ttl_seconds: int = 900, grant_id: str | None = None) -> dict[str, Any]:
        """Monta grant exato; não o persiste nem concede autorização por si só."""
        scope = self.scope(name, args)
        self._spec_identifier(spec_id)
        if name == "ecosystem_run":
            _require(args.get("spec_id") == spec_id)
        elif name == "ecosystem_workflow":
            _require(all(node.get("spec_id") == spec_id for node in args["nodes"]))
        _integer(ttl_seconds, 1, 3600)
        identifier = uuid.uuid4().hex if grant_id is None else grant_id
        _identifier(identifier)
        return {
            "grant_id": identifier,
            "tool": name,
            "spec_id": spec_id,
            "spec_sha256": self._spec_hash(spec_id),
            "arguments_sha256": hashlib.sha256(canonical(args).encode("utf-8")).hexdigest(),
            "scope": scope,
            "expires_at": int(time.time()) + ttl_seconds,
            "used": False,
        }

    def publish_grant(self, record: dict[str, Any]) -> None:
        """Persiste grant sob lock, após a confirmação humana feita pela CLI."""
        descriptor = parent_descriptor = None
        created = False
        try:
            name = record.get("tool") if type(record) is dict else None
            self._valid_record(record, name)
            path = self.authorizations
            _require(path.is_absolute() and str(path) == str(path.resolve())
                     and not path.is_relative_to(self.root))
            path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
            _require(path.parent.resolve() == path.parent)
            parent_descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            parent = os.fstat(parent_descriptor)
            _require(parent.st_uid == os.getuid() and stat.S_IMODE(parent.st_mode) == 0o700)
            flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
            try:
                descriptor = os.open(path.name, flags | os.O_CREAT | os.O_EXCL,
                                     0o600, dir_fd=parent_descriptor)
                created = True
            except FileExistsError:
                descriptor = os.open(path.name, flags, dir_fd=parent_descriptor)
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            info = os.fstat(descriptor)
            _require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
                     and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) == 0o600
                     and info.st_size <= MAX_FRAME_BYTES)
            observed = os.stat(path.name, dir_fd=parent_descriptor, follow_symlinks=False)
            _require((observed.st_dev, observed.st_ino) == (info.st_dev, info.st_ino))
            if created:
                document = {"version": 1, "grants": []}
            else:
                _require(info.st_size > 0)
                os.lseek(descriptor, 0, os.SEEK_SET)
                document = strict_json(os.read(descriptor, MAX_FRAME_BYTES + 1))
                self._validate_document(document)
            _require(all(item["grant_id"] != record["grant_id"] for item in document["grants"]))
            _require(len(document["grants"]) < 256)
            document["grants"].append(record)
            payload = canonical(document).encode("utf-8")
            os.lseek(descriptor, 0, os.SEEK_SET)
            offset = 0
            while offset < len(payload):
                written = os.write(descriptor, payload[offset:])
                _require(written > 0)
                offset += written
            os.ftruncate(descriptor, len(payload))
            os.fsync(descriptor)
            if created:
                os.fsync(parent_descriptor)
        except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            raise PolicyDenied("Grant local não foi persistido.") from exc
        finally:
            if descriptor is not None:
                os.close(descriptor)
            if parent_descriptor is not None:
                os.close(parent_descriptor)

    def _valid_record(self, record: dict[str, Any], name: str) -> bool:
        self._name(name)
        _require(name not in READ_TOOLS and name not in BLOCKED_TOOLS
                 and record["tool"] == name and record["used"] is False)
        expiry = record["expires_at"]
        _require(type(expiry) in {int, float} and math.isfinite(expiry)
                 and time.time() < expiry <= time.time() + 3600)
        for field in ("spec_sha256", "arguments_sha256"):
            _require(type(record[field]) is str and _HEX.fullmatch(record[field]) is not None)
        _require(record["spec_sha256"] == self._spec_hash(record["spec_id"]))
        scope = record["scope"]
        _keys(scope, {"workspace", "operation", "effects", "targets"},
              {"workspace", "operation", "effects", "targets"})
        _require(scope["workspace"] == str(self.root))
        operation = scope["operation"]
        _require(type(operation) is str and operation in _OPERATIONS.get(name, {"call"}))
        expected_effects = _effects(name)
        _require(scope["effects"] == expected_effects and type(scope["effects"]) is list)
        targets = scope["targets"]
        _require(type(targets) is list and bool(targets) and len(targets) <= 128)
        checked = []
        for target in targets:
            _text(target, 4096)
            if target.startswith("executor:"):
                _require(name in DELEGATED_TOOLS
                         and target.removeprefix("executor:") in DELEGATION_ECOSYSTEMS)
                checked.append(target)
            elif target.startswith(("http://", "https://")):
                _require(name in NETWORK_TOOLS)
                checked.append(self._url(target))
            else:
                checked.append(self._path(target))
        _require(checked == sorted(set(checked)))
        return True

    def visible(self, name: str) -> bool:
        try:
            self._name(name)
            return True
        except (PolicyDenied, OSError, ValueError, TypeError, KeyError):
            return False

    def authorize(self, name: str, args: dict[str, Any],
                  selection: dict[str, Any] | None = None) -> None:
        operation = self.operation(name, args)
        if name in READ_TOOLS:
            _require(selection is None)
            self._read_arguments(name, args, operation)
            return
        scope = self.scope(name, args)
        if selection is not None:
            _keys(selection, {"grant_id", "spec_id", "scope"},
                  {"grant_id", "spec_id", "scope"})
            _identifier(selection["grant_id"])
        argument_hash = hashlib.sha256(canonical(args).encode("utf-8")).hexdigest()
        try:
            with self._source() as (descriptor, document):
                matches = []
                for candidate in document["grants"]:
                    try:
                        self._valid_record(candidate, name)
                        _require(candidate["arguments_sha256"] == argument_hash
                                 and canonical(candidate["scope"]) == canonical(scope))
                        if name == "ecosystem_run":
                            _require(args["spec_id"] == candidate["spec_id"])
                        elif name == "ecosystem_workflow":
                            _require(all(node["spec_id"] == candidate["spec_id"]
                                         for node in args["nodes"]))
                        if selection is not None:
                            _require(candidate["grant_id"] == selection["grant_id"]
                                     and canonical(selection) == canonical({
                                         "grant_id": candidate["grant_id"],
                                         "spec_id": candidate["spec_id"],
                                         "scope": candidate["scope"]}))
                        matches.append(candidate)
                    except (PolicyDenied, OSError, ValueError, TypeError, KeyError):
                        continue
                _require(len(matches) == 1)
                record = matches[0]
                record["used"] = True
                payload = canonical(document).encode("utf-8")
                os.lseek(descriptor, 0, os.SEEK_SET)
                offset = 0
                while offset < len(payload):
                    written = os.write(descriptor, payload[offset:])
                    _require(written > 0)
                    offset += written
                os.ftruncate(descriptor, len(payload))
                os.fsync(descriptor)
        except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            raise PolicyDenied("Operação sem autorização específica válida.") from exc
