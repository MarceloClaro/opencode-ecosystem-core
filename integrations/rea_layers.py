"""SPEC-935-R841/R842/R1426: registro coordenado das camadas de provedor do REA.

A prontidão é uma sonda local sobre variáveis de ambiente, configuração do
operador, diretórios e comandos declarados pelo próprio REA
(docs/architecture.mermaid, subgrafo "Provider Layers"). Ela **não** abre alvos,
**não** inicia o REA, **não** executa aplicações e **não** promove confiança.

A única execução é a admissão de versão dos motores cuja linha o REA audita
(Binwalk e Unblob, ``dist/contracts/firmware/firmwareToolRequirements.js``):
somente ``<motor> --version``, sem alvo, com stdin nulo, ambiente mínimo, prazo,
encerramento do grupo de processos e cache por impressão do arquivo — a mesma
regra que o REA aplica antes de usar o motor (SPEC-935-R1426).

Camadas "bundled" têm o motor embarcado no REA; camadas "engine" dependem de um
motor externo resolvido por variável de ambiente, cujo nome é documentado pelo
próprio REA (docs/*.md). ``provision`` separa o que o Core instala isoladamente
do que depende de licença/serviço comercial do operador.
"""

from __future__ import annotations

import contextlib
import errno
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


NATIVE_ROOT = Path.home() / ".local" / "share" / "opencode-core" / "native-rea"
PLAYWRIGHT_HOME = Path(os.environ.get("CORE_BROWSER_HOME")
                       or Path.home() / ".local" / "share" / "opencode-core" / "playwright-mcp")

# Caminhos padrão do launcher Hopper documentados pelo REA (docs/installation.md#hopper);
# substituível em teste para isolamento do host.
HOPPER_DEFAULT_LAUNCHERS: tuple[Path, ...] = (
    Path("/opt/hopper/bin/Hopper"),
    Path.home() / ".local" / "share" / "rea" / "hopper" / "bin" / "Hopper",
    Path("/Applications/Hopper Disassembler.app/Contents/MacOS/hopper"),
)

PROVISIONS = ("bundled", "free_isolated", "operator_commercial")


# Ferramentas de inspeção estática por caminho, com o campo de caminho exigido
# pelo schema real e valores fixos aceitos pela ferramenta.
LAYERS: tuple[dict[str, Any], ...] = (
    {
        "id": "javascript",
        "title": "JavaScript / Electron / sourcemaps",
        "kind": "bundled",
        "provision": "bundled",
        "engine": "Analisador JavaScript embarcado no REA",
        "env": (),
        "inspection": {"tool": "analyze_javascript_application", "path_field": "input_path",
                       "fixed": {"detail": "complete", "format": "auto", "integrity_policy": "fail"}},
        "tools": ("analyze_javascript_application", "recover_javascript_sources",
                  "compare_source_to_bundle", "trace_javascript_semantics", "export_web_scripts"),
        "reference": "docs/architecture.mermaid#inspector",
    },
    {
        "id": "native_ghidra",
        "title": "Binário nativo (Ghidra)",
        "kind": "engine",
        "provision": "free_isolated",
        "engine": "Ghidra 12.x + JDK 21",
        "env": (
            {"name": "GHIDRA_INSTALL_DIR", "kind": "dir", "default": NATIVE_ROOT / "ghidra_12.1.4_PUBLIC"},
            {"name": "JAVA_HOME", "kind": "dir", "default": NATIVE_ROOT / "jdk-21.0.12.1+1"},
        ),
        "inspection": None,
        "tools": ("open_binary", "analyze_function", "binary_session", "close_binary",
                  "batch_decompile", "list_procedures", "xrefs"),
        "reference": "docs/architecture.mermaid#ghidra-ida-hopper; SPEC-935-R823",
    },
    {
        "id": "native_ida",
        "title": "Binário nativo (IDA)",
        "kind": "engine",
        "provision": "operator_commercial",
        "engine": "IDA MCP registrado no REA",
        "env": ({"name": "REA_IDA_MCP_CONFIG", "kind": "path", "format": "ida_mcp_config"},),
        "inspection": None,
        "tools": ("open_binary", "analyze_function"),
        "reference": "docs/installation.md#ida",
    },
    {
        "id": "native_hopper",
        "title": "Binário nativo (Hopper)",
        "kind": "engine",
        "provision": "operator_commercial",
        "engine": "Hopper (launcher; demo/licença do operador)",
        "env": ({"name": "HOPPER_LAUNCHER_PATH", "kind": "command"},),
        "inspection": None,
        "tools": ("open_binary",),
        "reference": "docs/installation.md#hopper",
    },
    {
        "id": "apple",
        "title": "Apple (Mach-O / plist / Objective-C / Swift)",
        "kind": "bundled",
        "provision": "bundled",
        "engine": "Leitores Mach-O/plist embarcados no REA",
        "env": (),
        "inspection": {"tool": "inspect_plist", "path_field": "path", "fixed": {}},
        "tools": ("inspect_macho", "inspect_plist", "analyze_swift_types",
                  "get_objc_classes", "get_objc_protocols", "project_apple_application_graph"),
        "reference": "docs/architecture.mermaid#apple",
    },
    {
        "id": "android_jadx",
        "title": "Android (JADX headless)",
        "kind": "engine",
        "provision": "free_isolated",
        "engine": "jadx-headless-mcp 0.7.1",
        "env": ({"name": "REA_JADX_MCP_JAR", "kind": "path"},),
        "inspection": {"tool": "inspect_android_package", "path_field": "path", "fixed": {}},
        "tools": ("inspect_android_package", "inspect_android_class", "inspect_android_method",
                  "search_android_classes", "trace_android_references", "project_android_application_graph"),
        "reference": "docs/android-analysis.md",
    },
    {
        "id": "android_apktool",
        "title": "Android (recursos via apktool)",
        "kind": "engine",
        "provision": "free_isolated",
        "engine": "apktool",
        "env": ({"name": "REA_APKTOOL_COMMAND", "kind": "command"},),
        "inspection": {"tool": "decode_android_resources", "path_field": "path", "fixed": {}},
        "tools": ("decode_android_resources", "inspect_apktool_client"),
        "reference": "docs/apktool-resource-analysis.md",
    },
    {
        "id": "android_adb",
        "title": "Android (runtime em dispositivo via adb)",
        "kind": "engine",
        "provision": "free_isolated",
        "engine": "Android Platform Tools (adb)",
        "env": ({"name": "REA_ADB_PATH", "kind": "command"},),
        "inspection": None,
        "tools": ("inspect_adb_client", "inspect_adb_device", "list_adb_devices",
                  "capture_adb_screen", "collect_adb_bugreport", "read_adb_logcat"),
        "reference": "docs/android-analysis.md#adb",
    },
    {
        "id": "firmware",
        "title": "Firmware (binwalk + unblob)",
        "kind": "engine",
        "provision": "free_isolated",
        "engine": "Unblob 26.6.x e Binwalk 3.1.x",
        "env": (
            {"name": "REA_UNBLOB_COMMAND", "kind": "command"},
            {"name": "REA_BINWALK_COMMAND", "kind": "command"},
        ),
        "inspection": {"tool": "inspect_firmware_regions", "path_field": "path", "fixed": {}},
        "tools": ("inspect_firmware_regions", "extract_firmware"),
        "reference": "docs/firmware-analysis.md",
    },
    {
        "id": "native_offline_elf",
        "title": "ELF/core offline (pwntools)",
        "kind": "engine",
        "provision": "free_isolated",
        "engine": "pwntools 4.15.0 + pyelftools + Unicorn",
        "env": ({"name": "REA_PWNTOOLS_PYTHON", "kind": "command"},),
        "inspection": {"tool": "inspect_binary_layout", "path_field": "path", "fixed": {}},
        "tools": ("inspect_binary_layout",),
        "reference": "docs/binary-diagnostics.md",
    },
    {
        "id": "native_core_crash",
        "title": "Crash/core gravado (pwntools + pwndbg)",
        "kind": "engine",
        "provision": "free_isolated",
        "engine": "pwntools 4.15.0 + pwndbg + gdb",
        "env": (
            {"name": "REA_PWNTOOLS_PYTHON", "kind": "command"},
            {"name": "REA_PWNDBG_GDB", "kind": "command"},
            {"name": "REA_PWNDBG_GDBINIT", "kind": "path"},
            {"name": "REA_PWNDBG_VENV_PATH", "kind": "dir"},
        ),
        "inspection": {"tool": "inspect_recorded_crash", "path_field": "path", "fixed": {}},
        "tools": ("inspect_recorded_crash",),
        "reference": "docs/recorded-crashes.md",
    },
    {
        "id": "managed_dotnet",
        "title": "Gerenciado (.NET / PE managed)",
        "kind": "bundled",
        "provision": "bundled",
        "engine": "Leitor de metadados .NET embarcado no REA",
        "env": ({"name": "REA_ILSPY_CMD_PATH", "kind": "command", "optional": True},),
        "inspection": {"tool": "inspect_managed_artifact", "path_field": "path", "fixed": {}},
        "tools": ("inspect_managed_artifact", "inspect_managed_members",
                  "project_managed_application_graph"),
        "reference": "docs/architecture.mermaid#dotnet",
    },
    {
        "id": "pe_resources",
        "title": "Recursos PE",
        "kind": "bundled",
        "provision": "bundled",
        "engine": "Leitor PE embarcado no REA",
        "env": (),
        "inspection": {"tool": "inspect_pe_resources", "path_field": "path", "fixed": {}},
        "tools": ("inspect_pe_resources",),
        "reference": "docs/architecture.mermaid#pe",
    },
    {
        "id": "evm",
        "title": "EVM / bytecode (evmole)",
        "kind": "bundled",
        "provision": "bundled",
        "engine": "evmole embarcado no REA",
        "env": ({"name": "REA_EVM_PRLIMIT_COMMAND", "kind": "command", "optional": True},),
        "inspection": {"tool": "inspect_evm_interface", "path_field": "path", "fixed": {},
                       "encoding": True},
        "tools": ("inspect_evm_interface",),
        "reference": "docs/architecture.mermaid#evm",
    },
    {
        "id": "browser",
        "title": "Navegador / web runtime",
        "kind": "engine",
        "provision": "free_isolated",
        "engine": "Chromium coordenado (SPEC-935-R824)",
        "env": ({"name": "REA_BROWSER_EXECUTABLE", "kind": "path"},),
        "inspection": None,
        "tools": ("capture_browser_scenario", "capture_web_screenshot", "inspect_web_page",
                  "observe_web_session", "export_web_scripts"),
        "reference": "SPEC-935-R824",
    },
    {
        "id": "jeb",
        "title": "Android (JEB)",
        "kind": "engine",
        "provision": "operator_commercial",
        "engine": "JEB MCP",
        "env": ({"name": "REA_JEB_MCP_URL", "kind": "url", "format": "local_mcp_url",
                 "require_explicit": True},),
        "inspection": None,
        "tools": ("inspect_jeb_client", "list_jeb_units", "decompile_jeb_item"),
        "reference": "docs/architecture.mermaid#android",
    },
    {
        "id": "artifact",
        "title": "Artefatos e pacotes Evidence",
        "kind": "bundled",
        "provision": "bundled",
        "engine": "Leitor de artefatos embarcado no REA",
        "env": (),
        "inspection": {"tool": "inspect_keyed_archive", "path_field": "path", "fixed": {}},
        "tools": ("inspect_artifact", "inspect_keyed_archive", "extract_artifact",
                  "compare_artifacts", "export_evidence_bundle", "import_evidence_bundle"),
        "reference": "docs/architecture.mermaid#reference",
    },
    {
        "id": "reference",
        "title": "Referência e bundles de Evidence",
        "kind": "bundled",
        "provision": "bundled",
        "engine": "Leitor de referência embarcado no REA",
        "env": (),
        "inspection": None,
        "tools": ("get_evidence_bundle", "import_evidence_bundle", "export_evidence_bundle"),
        "reference": "docs/architecture.mermaid#reference",
    },
)

_BY_ID = {layer["id"]: layer for layer in LAYERS}
LAYER_IDS = frozenset(_BY_ID)

# Superfícies que o próprio REA declara no catálogo MCP (campo `surface`). Servem
# apenas de âncora de auditoria: toda ferramenta listada em uma camada deve
# pertencer a uma destas superfícies, e o schema ainda é conferido no handshake.
SURFACES: dict[str, tuple[str, ...]] = {
    "javascript": ("electron-provider", "application"),
    "native_ghidra": ("official-proxy", "enhanced", "session"),
    "native_ida": ("session", "enhanced", "official-proxy"),
    "native_hopper": ("session",),
    "apple": ("native-provider", "enhanced", "application"),
    "android_jadx": ("android-provider", "application"),
    "android_apktool": ("apktool-provider",),
    "android_adb": ("adb-provider",),
    "firmware": ("firmware-provider",),
    "native_offline_elf": ("native-provider",),
    "native_core_crash": ("native-provider",),
    "managed_dotnet": ("managed-provider", "application"),
    "pe_resources": ("native-provider",),
    "evm": ("artifact-provider",),
    "browser": ("browser-provider", "application"),
    "jeb": ("jeb-provider",),
    "artifact": ("artifact-provider", "session"),
    "reference": ("session", "artifact-provider"),
}


def layer_surfaces(layer_id: str) -> tuple[str, ...]:
    return SURFACES.get(layer_id, ())


ENCODINGS = frozenset({"raw", "hex"})

# Requisitos de versão declarados pelo REA (docs/*.md); informativos, não provados aqui.
REQUIREMENTS = {
    "native_ghidra": "Ghidra 12.x e JDK 21 (caminhos absolutos completos)",
    "native_ida": "IDA MCP registrado em REA_IDA_MCP_CONFIG (licença comercial do operador)",
    "native_hopper": "Hopper launcher (HOPPER_LAUNCHER_PATH ou instalação padrão; demo/licença comercial do operador)",
    "android_jadx": "jadx-headless-mcp 0.7.1 (fat jar)",
    "android_apktool": "apktool 2.7.0 ou mais recente + runtime Java",
    "android_adb": "Android Platform Tools (adb) em PATH ou REA_ADB_PATH",
    "firmware": "Unblob 26.6.x e Binwalk 3.1.x + prlimit",
    "native_offline_elf": "Python 3.12 com pwntools, pyelftools 0.33 e Unicorn 2.1.2",
    "native_core_crash": "pwntools + pwndbg (gdbinit.py) e gdb",
    "browser": "Chromium Playwright (R824) via REA_BROWSER_EXECUTABLE",
    "jeb": "JEB MCP em URL local explícita (REA_JEB_MCP_URL; serviço comercial do operador)",
}

# Mantido por compatibilidade com testes legados que o substituem; a descoberta
# é sempre recalculada porque instalação/configuração podem mudar no processo.
_DISCOVERED: dict[str, str] | None = None

# --- admissão de versão (espelho de dist/firmware/FirmwareVersion.js) ----------

# Espelho de dist/contracts/firmware/firmwareToolRequirements.js (REA 6.8.0);
# tests/test_r1426_rea_core_hardening.py confere contra o REA instalado.
AUDITED_VERSIONS: dict[str, dict[str, Any]] = {
    "REA_BINWALK_COMMAND": {"engine": "binwalk", "name": "Binwalk", "version": (3, 1, 0),
                            "banner_prefix": "binwalk "},
    "REA_UNBLOB_COMMAND": {"engine": "unblob", "name": "Unblob", "version": (26, 6, 4),
                           "banner_prefix": ""},
}
VERSION_PROBE_TIMEOUT = 15.0
VERSION_CACHE_TTL = 300.0
VERSION_BANNER_MAX_BYTES = 1024
_VERSION_CACHE_LIMIT = 64
_VERSION_CACHE: dict[tuple[Any, ...], tuple[float, dict[str, Any]]] = {}
# O REA usa /u: \d casa somente dígitos ASCII; o espelho é explícito.
_VERSION_TOKEN = re.compile(r"([0-9]+)\.([0-9]+)\.([0-9]+)([-+][0-9A-Za-z.-]+)?")
_SAFE_INTEGER = 2 ** 53 - 1

# --- configuração do operador ---------------------------------------------------

OPERATOR_CONFIG_NAME = "operator-layers.json"
OPERATOR_CONFIG_SCHEMA = 1
OPERATOR_CONFIG_MAX_BYTES = 64 * 1024
OPERATOR_VALUE_MAX_CHARS = 4096


def _declared_entries() -> dict[str, dict[str, Any]]:
    entries: dict[str, dict[str, Any]] = {}
    for item in LAYERS:
        for entry in item["env"]:
            entries.setdefault(entry["name"], entry)
    return entries


_ENTRIES = _declared_entries()
DECLARED_ENV = frozenset(_ENTRIES)


def layer(layer_id: str) -> dict[str, Any] | None:
    return _BY_ID.get(layer_id)


def layer_inspection(layer_id: str) -> dict[str, Any] | None:
    entry = _BY_ID.get(layer_id)
    return dict(entry["inspection"]) if entry and entry.get("inspection") else None


def _validate_ida_mcp_config(candidate: Path) -> tuple[bool, str]:
    """Fail-closed: aceita somente os formatos documentados de REA_IDA_MCP_CONFIG
    (docs/ida-provider.md do REA 6.4.0): registro stdio com command+args,
    supervisor headless com mode/url, ou objeto mcpServers com entrada ida-pro-mcp."""
    try:
        payload = json.loads(candidate.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return False, f"JSON inválido: {exc.__class__.__name__}"
    if not isinstance(payload, dict):
        return False, "registro deve ser um objeto JSON"

    def _registration_ok(reg: object) -> bool:
        if not isinstance(reg, dict):
            return False
        has_stdio = isinstance(reg.get("command"), str) and reg.get("command") and \
            isinstance(reg.get("args"), list) and all(isinstance(a, str) for a in reg["args"])
        has_url = isinstance(reg.get("url"), str) and _validate_local_mcp_url(reg["url"])[0]
        if "url" in reg and not has_url:
            return False
        if not (has_stdio or has_url):
            return False
        mode = reg.get("mode")
        if mode is not None and mode != "headless":
            return False
        for key, expected in (("env", dict), ("timeoutMs", int), ("workspaceRoot", str)):
            if key in reg and not isinstance(reg[key], expected):
                return False
        return True

    if _registration_ok(payload):
        return True, "registro stdio/headless válido"
    servers = payload.get("mcpServers")
    if isinstance(servers, dict) and isinstance(servers.get("ida-pro-mcp"), dict) \
            and _registration_ok(servers["ida-pro-mcp"]):
        return True, "mcpServers com entrada ida-pro-mcp válida"
    return False, "registro não corresponde a command+args, url/mode ou mcpServers:ida-pro-mcp"


def _validate_local_mcp_url(value: str) -> tuple[bool, str]:
    """Fail-closed, espelha o REA (docs/jeb-analysis.md): http/https absoluto,
    host literal 127.0.0.1 ou [::1]; rejeita credenciais, query e fragmento."""
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as exc:
        return False, f"URL inválida: {exc.__class__.__name__}"
    if parsed.scheme not in ("http", "https"):
        return False, "esquema deve ser http ou https"
    if parsed.hostname not in ("127.0.0.1", "::1"):
        return False, "host deve ser literal 127.0.0.1 ou [::1]"
    if port == 0 or parsed.netloc.endswith(":"):
        return False, "porta deve estar entre 1 e 65535"
    if parsed.username is not None or parsed.password is not None:
        return False, "URL não pode conter credenciais"
    if parsed.query or parsed.fragment:
        return False, "URL não pode conter query ou fragmento"
    return True, "URL MCP local válida"


def _executable(path: Path) -> bool:
    return path.is_file() and os.access(path, os.X_OK)


def _assess(entry: dict[str, Any], value: str) -> dict[str, Any]:
    """Valida um valor já escolhido conforme o tipo declarado; nunca inventa caminho.

    Para comandos, ``resolved`` é o caminho absoluto efetivamente invocado (sem
    seguir symlinks: um interpretador de venv deixa de ser venv quando resolvido);
    ``target`` registra o realpath quando ele difere, para auditoria.
    """
    name = entry["name"]
    kind = entry.get("kind", "path")
    fmt = entry.get("format")
    if kind == "url":
        if fmt == "local_mcp_url":
            ok, reason = _validate_local_mcp_url(value)
            return {"resolved": value, "ok": ok, "reason": None if ok else reason}
        return {"resolved": value, "ok": True, "reason": None}
    candidate = Path(value).expanduser()
    if fmt == "ida_mcp_config":
        resolved = str(candidate.resolve())
        if not candidate.is_file():
            return {"resolved": resolved, "ok": False, "reason": f"{name} não é arquivo"}
        ok, reason = _validate_ida_mcp_config(candidate)
        return {"resolved": resolved, "ok": ok, "reason": None if ok else reason}
    if kind == "command":
        if _executable(candidate):
            found: str | None = os.path.abspath(candidate)
        else:
            located = shutil.which(value)
            found = os.path.abspath(located) if located else None
        state: dict[str, Any] = {"resolved": found, "ok": bool(found),
                                 "reason": None if found else f"{name}: executável não encontrado"}
        if found and os.path.realpath(found) != found:
            state["target"] = os.path.realpath(found)
        return state
    resolved = str(candidate.resolve())
    ok = candidate.is_dir() if kind == "dir" else candidate.is_file()
    return {"resolved": resolved, "ok": ok, "reason": None if ok else f"{name}: caminho ausente"}


# --- configuração do operador ----------------------------------------------------

def operator_config_path() -> Path:
    return NATIVE_ROOT / OPERATOR_CONFIG_NAME


def _value_problem(entry: dict[str, Any] | None, value: Any) -> str | None:
    if entry is None:
        return "variável não declarada por nenhuma camada REA"
    if not isinstance(value, str) or not value or len(value) > OPERATOR_VALUE_MAX_CHARS:
        return f"valor deve ser texto com 1 a {OPERATOR_VALUE_MAX_CHARS} caracteres"
    if any(ord(character) < 32 or ord(character) == 127 for character in value):
        return "valor contém caracteres de controle"
    if entry.get("kind") != "url" and not os.path.isabs(value):
        return "caminho deve ser absoluto"
    return None


def _read_operator_config() -> tuple[dict[str, str], dict[str, Any]]:
    """Lê a configuração do operador fail-closed; arquivo inseguro é recusado por inteiro."""
    path = operator_config_path()
    report: dict[str, Any] = {"path": str(path), "status": "absent", "accepted": [], "rejected": {}}
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        descriptor = os.open(path, flags)
    except FileNotFoundError:
        return {}, report
    except OSError as exc:
        reason = ("deve ser arquivo regular (link simbólico recusado)" if exc.errno == errno.ELOOP
                  else f"arquivo ilegível: {exc.__class__.__name__}")
        report.update(status="rejected", reason=reason)
        return {}, report
    problem = None
    payload: Any = None
    with os.fdopen(descriptor, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            problem = "deve ser arquivo regular (link simbólico recusado)"
        elif info.st_uid != os.getuid():
            problem = "dono diferente do operador do processo"
        elif info.st_mode & 0o022:
            problem = "gravável por grupo ou outros; use modo 0600"
        elif info.st_size > OPERATOR_CONFIG_MAX_BYTES:
            problem = "arquivo excede 64 KiB"
        else:
            try:
                payload = json.loads(stream.read(OPERATOR_CONFIG_MAX_BYTES + 1).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                problem = f"JSON inválido: {exc.__class__.__name__}"
    if problem is None and (not isinstance(payload, dict)
                            or payload.get("schema") != OPERATOR_CONFIG_SCHEMA
                            or not isinstance(payload.get("env"), dict)
                            or set(payload) - {"schema", "env"}):
        problem = 'esquema deve ser {"schema": 1, "env": {...}}'
    if problem is not None:
        report.update(status="rejected", reason=problem)
        return {}, report
    values: dict[str, str] = {}
    for name, value in payload["env"].items():
        issue = _value_problem(_ENTRIES.get(name), value)
        if issue:
            report["rejected"][str(name)[:80]] = issue
        else:
            values[name] = value
    report.update(status="loaded", accepted=sorted(values))
    return values, report


# --- descoberta ------------------------------------------------------------------

def _chromium_revision(path: Path) -> int:
    match = re.search(r"chromium-([0-9]+)", str(path))
    return int(match.group(1)) if match else -1


def _discover() -> dict[str, tuple[str, str]]:
    """Motores presentes: raiz isolada primeiro; PATH só como recurso rotulado."""
    root = NATIVE_ROOT
    found: dict[str, tuple[str, str]] = {}
    for name, path in (("REA_UNBLOB_COMMAND", root / "bin" / "unblob"),
                       ("REA_APKTOOL_COMMAND", root / "bin" / "apktool"),
                       ("REA_BINWALK_COMMAND", root / "bin" / "binwalk")):
        if _executable(path):
            found[name] = (str(path), "isolated_engine")
    jar = root / "jadx-headless-mcp-0.7.1-all.jar"
    if jar.is_file():
        found["REA_JADX_MCP_JAR"] = (str(jar), "isolated_engine")
    for name, isolated, command in (("REA_ADB_PATH", root / "android" / "platform-tools" / "adb", "adb"),
                                    ("REA_PWNDBG_GDB", root / "bin" / "gdb", "gdb")):
        if _executable(isolated):
            found[name] = (str(isolated), "isolated_engine")
        else:
            system = shutil.which(command)
            if system:
                found[name] = (os.path.abspath(system), "system_path")
    pwntools_python = root / "py-pwntools" / "bin" / "python"
    if os.access(pwntools_python, os.X_OK):
        found["REA_PWNTOOLS_PYTHON"] = (str(pwntools_python), "isolated_engine")
    pwndbg_init = root / "pwndbg" / "gdbinit.py"
    if pwndbg_init.is_file():
        found["REA_PWNDBG_GDBINIT"] = (str(pwndbg_init), "isolated_engine")
    pwndbg_venv = root / "pwndbg" / ".venv"
    if pwndbg_venv.is_dir():
        found["REA_PWNDBG_VENV_PATH"] = (str(pwndbg_venv), "isolated_engine")
    browsers = sorted(PLAYWRIGHT_HOME.glob("browsers/chromium-*/chrome-linux*/chrome"),
                      key=lambda path: (_chromium_revision(path), str(path)), reverse=True)
    browser = next((path for path in browsers if _executable(path)), None)
    if browser is not None:
        found["REA_BROWSER_EXECUTABLE"] = (str(browser), "isolated_engine")
    hopper = next((path for path in HOPPER_DEFAULT_LAUNCHERS if _executable(path)), None)
    if hopper is not None:
        found["HOPPER_LAUNCHER_PATH"] = (str(hopper), "vendor_default")
    return found


def _candidates(operator_values: dict[str, str] | None = None) -> dict[str, tuple[str, str]]:
    """Valor e origem das variáveis ausentes do ambiente do processo.

    Precedência: ambiente do processo (fora daqui) > configuração do operador >
    raiz isolada > PATH. Uma variável presente no ambiente, mesmo vazia, nunca é
    substituída: override explícito inválido não cai em fallback.
    """
    if operator_values is None:
        operator_values, _ = _read_operator_config()
    found: dict[str, tuple[str, str]] = {}
    for name, value in operator_values.items():
        if name not in os.environ:
            found[name] = (value, "operator_config")
    for name, pair in _discover().items():
        if name not in os.environ and name not in found:
            found[name] = pair
    return found


def _discovered() -> dict[str, str]:
    # A instalação/configuração pode mudar após o setup no mesmo processo.
    return engine_environment()


def engine_environment() -> dict[str, str]:
    """Exporta comandos de motores já presentes e valores válidos do operador; nunca inventa caminhos."""
    exported: dict[str, str] = {}
    for name, (value, source) in _candidates().items():
        if source == "operator_config":
            entry = _ENTRIES.get(name)
            if entry is None or not _assess(entry, value)["ok"]:
                continue
        exported[name] = value
    return exported


def _env_state(entry: dict[str, Any],
               candidates: dict[str, tuple[str, str]] | None = None) -> dict[str, Any]:
    name = entry["name"]
    kind = entry.get("kind", "path")
    optional = bool(entry.get("optional"))
    require_explicit = bool(entry.get("require_explicit"))
    value = os.environ.get(name, "")
    source = "environment"
    if not value:
        pair = (candidates if candidates is not None else _candidates()).get(name)
        if pair is not None:
            value, source = pair
    state: dict[str, Any] = {"name": name, "kind": kind, "optional": optional, "set": bool(value),
                             "value": value or None, "resolved": None, "ok": False,
                             "source": source if value else None, "reason": None}
    if not value:
        default = entry.get("default")
        if default is not None and Path(default).exists() and not require_explicit:
            state.update(resolved=str(default), ok=True, source="default")
        elif optional:
            state["source"] = "optional_absent"
        else:
            state["reason"] = f"{name} não configurado"
        return state
    state.update(_assess(entry, value))
    return state


# --- admissão de versão ----------------------------------------------------------

def admit_version(name: str, banner: str) -> dict[str, Any]:
    """Classifica o banner de ``--version`` como o REA (FirmwareVersion.js).

    ``verified``: idêntico à versão auditada; ``compatible``: mesma linha
    major.minor; ``unsupported``: outra linha; ``unresolved``: banner ilegível.
    """
    spec = AUDITED_VERSIONS[name]
    major, minor, patch = spec["version"]
    verified = f"{major}.{minor}.{patch}"
    verdict: dict[str, Any] = {"engine": spec["engine"],
                               "requirement": f"{spec['name']} {major}.{minor}.x (verified with {verified})",
                               "banner": banner[:200], "observed": None}
    prefix = spec["banner_prefix"]
    token = banner if not prefix else (banner[len(prefix):] if banner.startswith(prefix) else None)
    match = _VERSION_TOKEN.fullmatch(token) if token is not None else None
    if match is None or any(int(part) > _SAFE_INTEGER for part in match.groups()[:3]):
        return {**verdict, "status": "unresolved"}
    if (int(match.group(1)), int(match.group(2))) != (major, minor):
        return {**verdict, "status": "unsupported", "observed": token}
    return {**verdict, "status": "verified" if token == verified else "compatible", "observed": token}


def _version_banner(command: str) -> tuple[str | None, str | None]:
    """Executa somente ``<motor> --version``: sem alvo, stdin nulo, ambiente mínimo e prazo."""
    environment = {"PATH": os.environ.get("PATH") or os.defpath, "HOME": str(Path.home()),
                   "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"}
    with tempfile.TemporaryDirectory(prefix="rea-version-") as workdir:
        try:
            process = subprocess.Popen([command, "--version"], stdin=subprocess.DEVNULL,
                                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                       env=environment, cwd=workdir, start_new_session=True)
        except OSError as exc:
            return None, f"--version não pôde ser executado ({exc.__class__.__name__})"
        try:
            output, _ = process.communicate(timeout=VERSION_PROBE_TIMEOUT)
        except subprocess.TimeoutExpired:
            # O grupo pertence somente a esta sonda; descendentes também são encerrados.
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(process.pid, signal.SIGKILL)
            try:
                process.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
            return None, f"--version excedeu o prazo de {VERSION_PROBE_TIMEOUT:g} s"
    if process.returncode != 0:
        return None, f"--version terminou com código {process.returncode}"
    if len(output) > VERSION_BANNER_MAX_BYTES:
        return None, (f"banner de versão com {len(output)} bytes; "
                      f"o REA aceita até {VERSION_BANNER_MAX_BYTES}")
    return output.decode("utf-8", errors="replace").strip(), None


def _fingerprint(command: str) -> tuple[Any, ...] | None:
    try:
        link = os.lstat(command)
        info = os.stat(command)
    except OSError:
        return None
    return (command, os.path.realpath(command), info.st_dev, info.st_ino, info.st_size,
            info.st_mtime_ns, link.st_ino, link.st_mtime_ns)


def _admit_command(name: str, command: str) -> dict[str, Any]:
    fingerprint = _fingerprint(command)
    key = (name, fingerprint)
    now = time.monotonic()
    cached = _VERSION_CACHE.get(key) if fingerprint is not None else None
    if cached is not None and now - cached[0] < VERSION_CACHE_TTL:
        return dict(cached[1])
    banner, error = _version_banner(command)
    if error is not None:
        verdict = {**admit_version(name, ""), "error": error}
    else:
        verdict = admit_version(name, banner or "")
    verdict["method"] = "engine_version_banner"
    if fingerprint is not None:
        if len(_VERSION_CACHE) >= _VERSION_CACHE_LIMIT:
            _VERSION_CACHE.clear()
        _VERSION_CACHE[key] = (now, dict(verdict))
    return verdict


def _admissions(env: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{"name": state["name"], **_admit_command(state["name"], state["resolved"])}
            for state in env
            if state["name"] in AUDITED_VERSIONS and state["ok"] and state["resolved"]]


# --- sonda -----------------------------------------------------------------------

def probe_layer(layer_id: str, *, candidates: dict[str, tuple[str, str]] | None = None) -> dict[str, Any]:
    entry = _BY_ID[layer_id]
    if candidates is None:
        candidates = _candidates()
    env = [_env_state(item, candidates) for item in entry["env"]]
    required = [state for state in env if not state["optional"]]
    versions = _admissions(env)
    if entry["kind"] == "bundled":
        ready = True
        reason = "Motor embarcado no REA; sem dependência externa obrigatória."
    else:
        missing = [state["name"] for state in required if not state["ok"]]
        refused = [row for row in versions if row["status"] in ("unsupported", "unresolved")]
        ready = bool(required) and not missing and not refused
        parts = []
        if missing:
            parts.append("Motores externos pendentes: " + ", ".join(missing) + ".")
        if refused:
            parts.append("Versão não admitida pelo REA: " + "; ".join(
                f"{row['name']} ({row['status']}; exige {row['requirement']}; "
                f"observado {row.get('observed') or row.get('error') or 'banner ilegível'})"
                for row in refused) + ".")
        if not parts:
            compatible = [row for row in versions if row["status"] == "compatible"]
            parts.append("Motores externos resolvidos." + (
                " Versão compatível, não idêntica à auditada: " + "; ".join(
                    f"{row['name']} {row['observed']} ({row['requirement']})" for row in compatible) + "."
                if compatible else ""))
        reason = " ".join(parts)
    inspection = entry.get("inspection")
    return {
        "id": entry["id"], "title": entry["title"], "kind": entry["kind"],
        "provision": entry["provision"], "engine": entry["engine"], "ready": ready, "env": env,
        "versions": versions,
        "requirement": REQUIREMENTS.get(entry["id"]),
        "inspection_tool": (inspection or {}).get("tool"),
        "surfaces": list(SURFACES.get(entry["id"], ())),
        "tools": list(entry["tools"]), "reference": entry["reference"], "reason": reason,
    }


def layers_status() -> dict[str, Any]:
    """Mapa de prontidão das camadas; nunca abre alvo nem inicia o REA."""
    operator_values, operator_report = _read_operator_config()
    candidates = _candidates(operator_values)
    rows = [probe_layer(layer_id, candidates=candidates) for layer_id in _BY_ID]
    ready = [row for row in rows if row["ready"]]
    pending = [row for row in rows if not row["ready"]]
    return {
        "operation": "layers", "status": "completed", "success": True,
        "verification": "local_readiness_probe",
        "layers": rows,
        "summary": {
            "total": len(rows), "ready": len(ready), "pending": len(pending),
            "inspectable": sum(1 for row in rows if row["inspection_tool"]),
            "pending_by_provision": {provision: sum(1 for row in pending if row["provision"] == provision)
                                     for provision in PROVISIONS},
        },
        "operator_config": operator_report,
        "limitations": [
            "A prontidão é sonda de configuração local; não prova execução da camada.",
            "Camadas empacotadas ainda dependem do runtime REA (operation=status/session).",
            "Nenhum alvo é aberto nem executado por esta operação.",
            "Motores com versão auditada pelo REA (Binwalk/Unblob) executam somente --version, "
            "sem alvo, com prazo e cache; a admissão espelha FirmwareVersion.js.",
            "operator_commercial depende de licença/serviço do operador; nenhuma dessas camadas "
            "fica pronta sem motor real.",
        ],
    }


def configure_operator_layers(set_values: dict[str, str] | None = None,
                              unset: list[str] | None = None) -> dict[str, Any]:
    """Grava a configuração do operador (atômica, modo 0600); recusa valor não validado.

    Fail-closed: variável não declarada, caminho relativo, valor que não passa a
    validação da própria camada ou arquivo existente inseguro impedem a gravação.
    """
    set_values = dict(set_values or {})
    unset = list(unset or [])
    if not set_values and not unset:
        raise ValueError("configure exige ao menos um --set NOME=VALOR ou --unset NOME.")
    if set(set_values) & set(unset):
        raise ValueError("A mesma variável não pode ser definida e removida na mesma operação.")
    for name in [*set_values, *unset]:
        if name not in _ENTRIES:
            raise ValueError(f"{name}: variável não declarada por nenhuma camada REA.")
    for name, value in set_values.items():
        issue = _value_problem(_ENTRIES[name], value)
        if issue:
            raise ValueError(f"{name}: {issue}; nada foi gravado.")
        assessed = _assess(_ENTRIES[name], value)
        if not assessed["ok"]:
            raise ValueError(f"{name}: {assessed['reason'] or 'valor não validado'}; nada foi gravado.")
    path = operator_config_path()
    current, report = _read_operator_config()
    if report["status"] == "rejected":
        raise ValueError(f"Configuração existente recusada ({report.get('reason')}); "
                         f"corrija ou remova {path} antes de gravar.")
    updated = {name: value for name, value in current.items() if name not in unset}
    updated.update(set_values)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps({"schema": OPERATOR_CONFIG_SCHEMA, "env": dict(sorted(updated.items()))},
                         ensure_ascii=False, indent=2) + "\n"
    descriptor, temporary = tempfile.mkstemp(prefix=".operator-layers.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(temporary)
        raise
    status = layers_status()
    return {
        "operation": "configure", "status": "completed", "success": True,
        "verification": "local_readiness_probe", "path": str(path),
        "set": sorted(set_values), "unset": sorted(unset),
        "dropped": sorted(report.get("rejected") or {}),
        "summary": status["summary"], "operator_config": status["operator_config"],
        "limitations": ["Configuração local do operador; não prova licença, execução da camada "
                        "nem validação externa."],
    }
