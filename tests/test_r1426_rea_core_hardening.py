"""SPEC-935-R1426: endurecimento do subsistema REA do Core.

Herméticos (C1–C9) e aceite de host (C4, C10, C11). As APIs novas são
acessadas de forma defensiva para que, antes da implementação, toda falha seja
uma AssertionError (exigência do gate RED do Core), nunca erro de coleta.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import stat
import sys
import time

import pytest

from integrations import rea_layers
from integrations.rea_bridge import ReaBridge

NATIVE = Path.home() / ".local/share/opencode-core/native-rea"
RECEIPT = NATIVE / "install-receipt-r1426.json"
BINWALK_CONDA_SHA256 = "1920763bab7aa6c8544f897c0a9f38e928913b5cbafbf5d84ddb8b46378f29e1"
COMMERCIAL = {"native_ida", "native_hopper", "jeb"}


def _attr(obj, name):
    value = getattr(obj, name, None)
    assert value is not None, f"{getattr(obj, '__name__', obj)}.{name} ausente (SPEC-935-R1426)"
    return value


def _script(path: Path, body: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\n" + body + "\n")
    path.chmod(0o755)
    return path


def _versions(row) -> dict:
    return {item.get("name"): item for item in (row.get("versions") or []) if isinstance(item, dict)}


@pytest.fixture
def isolated(monkeypatch, tmp_path):
    """Raiz nativa vazia, PATH vazio, sem overrides e sem cache de versão."""
    root = tmp_path / "native"
    root.mkdir()
    monkeypatch.setattr(rea_layers, "NATIVE_ROOT", root)
    monkeypatch.setattr(rea_layers, "PLAYWRIGHT_HOME", tmp_path / "playwright")
    monkeypatch.setattr(rea_layers, "HOPPER_DEFAULT_LAUNCHERS", ())
    monkeypatch.setenv("PATH", "")
    for name in list(os.environ):
        if name.startswith("REA_") or name in {"HOPPER_LAUNCHER_PATH", "CORE_BROWSER_HOME"}:
            monkeypatch.delenv(name, raising=False)
    if isinstance(getattr(rea_layers, "_VERSION_CACHE", None), dict):
        monkeypatch.setattr(rea_layers, "_VERSION_CACHE", {})
    return root


# --- C1: CLI intercalada ------------------------------------------------------

def test_c1_cli_accepts_options_before_path(tmp_path):
    from marceloclaro.rea_cli import run_rea_cli
    calls = []

    class Primary:
        def __init__(self, **kwargs):
            pass

        def rea_action(self, config):
            calls.append(config)
            return {"status": "completed", "success": True}

    target = tmp_path / "x.hex"
    target.write_text("0x00")
    assert run_rea_cli(["layer", "--layer", "evm", "--encoding", "hex", str(target)], Primary) == 0
    assert run_rea_cli(["analyze_binary", "--procedure", "entry", "--timeout", "30", str(target)], Primary) == 0
    assert calls[0] == {"operation": "layer", "timeout_seconds": 60.0, "path": str(target),
                        "layer": "evm", "encoding": "hex"}
    assert calls[1] == {"operation": "analyze_binary", "timeout_seconds": 30.0, "path": str(target),
                        "procedure": "entry"}
    # As validações existentes permanecem: status não aceita caminho.
    assert run_rea_cli(["status", str(target)], Primary) == 2


# --- C2: Evidence nativa completa ----------------------------------------------

SERVER_V68 = r'''
import json,os,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent.parent
(root/'pid').write_text(str(os.getpid()))
mode=(root/'mode').read_text()
analysis={'procedure':{'type':'string'}} if mode=='legacy-schema' else {'procedure':{'type':'string'},'detail':{'type':'string','enum':['complete','summary']}}
tools=[{'name':n,'inputSchema':{'type':'object','properties':p}} for n,p in (
 ('open_binary',{'path':{},'provider_id':{}}),('analyze_function',analysis),
 ('binary_session',{}),('close_binary',{}))]
target=None;closed=False
for line in sys.stdin:
 m=json.loads(line)
 with (root/'requests.jsonl').open('a') as f:f.write(json.dumps(m)+'\n')
 if 'id' not in m:continue
 method=m.get('method')
 if method=='initialize':r={'protocolVersion':m['params']['protocolVersion'],'capabilities':{'tools':{}},'serverInfo':{'name':'rea-hermetic','version':'6.8.0'}}
 elif method=='tools/list':r={'tools':tools}
 elif method=='tools/call':
  n=m['params']['name'];a=m['params'].get('arguments',{})
  if n=='open_binary':
   closed=False;target=Path(a['path']);v={'result':{'open':True,'path':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}}
  elif n=='analyze_function':
   subject={'local_path':str(target),'digest':{'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}}
   complete={'evidence_id':'ev_'+'c'*64,'operation':'analyze_function','provider':{'id':'ghidra','name':'Ghidra','version':'12.1.4'},'subject':subject,'normalized_result':{'procedure':{'name':a['procedure']}},'limitations':['Hermetic artificial fixture'],'confidence':'observed','authority':'shipped-artifact'}
   view={'evidence_id':'ev_'+'d'*64,'operation':'inspect_analysis_view','provider':{'id':'rea-analysis-view','name':'REA analysis view projection','version':'1'},'subject':subject,'parameters':{'parent_evidence_id':complete['evidence_id'],'view':{'kind':'summary'}},'normalized_result':{'kind':'summary','parent_operation':'analyze_function'},'limitations':['Hermetic summary view']}
   wants=mode=='legacy-schema' or (a.get('detail')=='complete' and mode!='ignore-detail')
   v=complete if wants else view
  elif n=='binary_session':v={'result':{'open':False}} if closed else {'result':{'open':True,'path':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'analysis_provider_binding':{'provider':{'id':'ghidra','name':'Ghidra','version':'12.1.4'}}}}
  elif n=='close_binary':
   closed=True;v={'result':{'open':False}}
  else:v={'error':{'code':'FORBIDDEN'}}
  r={'content':[{'type':'text','text':json.dumps(v)}],'structuredContent':v,'isError':False}
 else:r={}
 print(json.dumps({'jsonrpc':'2.0','id':m['id'],'result':r}),flush=True)
'''


@pytest.fixture
def native68(tmp_path, monkeypatch):
    runtime = tmp_path / "runtime"
    (runtime / "scripts").mkdir(parents=True)
    (runtime / "dist").mkdir()
    (runtime / "node_modules").mkdir()
    (runtime / "scripts/rea.mjs").write_text(SERVER_V68)
    (runtime / "dist/main.js").write_text("// fixture")
    (runtime / "package.json").write_text(json.dumps({"name": "rea-agents", "version": "6.8.0"}))
    (runtime / "mode").write_text("success")
    ghidra = tmp_path / "ghidra"
    (ghidra / "support").mkdir(parents=True)
    (ghidra / "support/analyzeHeadless").write_text("#!/bin/sh\nexit 1\n")
    (ghidra / "support/analyzeHeadless").chmod(0o700)
    java = tmp_path / "jdk"
    (java / "bin").mkdir(parents=True)
    for name in ("java", "javac"):
        (java / "bin" / name).symlink_to(sys.executable)
    monkeypatch.setenv("REA_SOURCE_DIR", str(runtime))
    monkeypatch.setenv("REA_NODE_BIN", sys.executable)
    monkeypatch.setenv("GHIDRA_INSTALL_DIR", str(ghidra))
    monkeypatch.setenv("JAVA_HOME", str(java))
    target = tmp_path / "known binary"
    target.write_bytes(b"\x7fELF" + b"inert-fixture")
    target.chmod(0o600)
    return runtime, target


def _analysis_arguments(runtime):
    rows = [json.loads(line) for line in (runtime / "requests.jsonl").read_text().splitlines()]
    return [row["params"].get("arguments") for row in rows
            if row.get("method") == "tools/call" and row["params"]["name"] == "analyze_function"]


def _analyze(tmp_path, target):
    return ReaBridge(tmp_path).action({"operation": "analyze_binary", "path": str(target),
                                       "procedure": "fixture_add", "timeout_seconds": 10})


def test_c2_requests_complete_native_evidence_when_schema_offers(native68, tmp_path):
    runtime, target = native68
    result = _analyze(tmp_path, target)
    assert _analysis_arguments(runtime) == [{"procedure": "fixture_add", "detail": "complete"}]
    assert result["success"] is True, result.get("error")
    assert result.get("analysis_detail") == "complete"
    assert result["cleanup"]["closed"] is True


def test_c2_summary_view_is_still_rejected(native68, tmp_path):
    runtime, target = native68
    (runtime / "mode").write_text("ignore-detail")
    result = _analyze(tmp_path, target)
    assert result["success"] is False
    assert "Ghidra" in (result.get("error") or "")


def test_c2_legacy_schema_keeps_procedure_only(native68, tmp_path):
    runtime, target = native68
    (runtime / "mode").write_text("legacy-schema")
    result = _analyze(tmp_path, target)
    assert _analysis_arguments(runtime) == [{"procedure": "fixture_add"}]
    assert result["success"] is True, result.get("error")


# --- C3: admissão de versão espelhando o REA ------------------------------------

@pytest.mark.parametrize("name,banner,status,observed", [
    ("REA_BINWALK_COMMAND", "binwalk 3.1.0", "verified", "3.1.0"),
    ("REA_BINWALK_COMMAND", "binwalk 3.1.2", "compatible", "3.1.2"),
    ("REA_BINWALK_COMMAND", "binwalk 3.1.0-rc1", "compatible", "3.1.0-rc1"),
    ("REA_BINWALK_COMMAND", "binwalk 2.3.3", "unsupported", "2.3.3"),
    ("REA_BINWALK_COMMAND", "Binwalk v2.3.3", "unresolved", None),
    ("REA_BINWALK_COMMAND", "", "unresolved", None),
    ("REA_UNBLOB_COMMAND", "26.6.4", "verified", "26.6.4"),
    ("REA_UNBLOB_COMMAND", "26.6.9", "compatible", "26.6.9"),
    ("REA_UNBLOB_COMMAND", "25.1.0", "unsupported", "25.1.0"),
    ("REA_UNBLOB_COMMAND", "unblob 26.6.4", "unresolved", None),
])
def test_c3_admission_mirrors_rea(name, banner, status, observed):
    admit = _attr(rea_layers, "admit_version")
    verdict = admit(name, banner)
    assert verdict["status"] == status
    assert verdict.get("observed") == observed


def test_c3_mirror_matches_installed_rea_contract():
    audited = _attr(rea_layers, "AUDITED_VERSIONS")
    source = Path(os.environ.get("REA_SOURCE_DIR") or Path.home() / ".local/share/opencode-core/rea-6.8.0")
    contract = source / "dist/contracts/firmware/firmwareToolRequirements.js"
    assert contract.is_file(), "contrato de firmware do REA instalado ausente"
    text = contract.read_text()
    for name, engine in (("REA_BINWALK_COMMAND", "binwalk"), ("REA_UNBLOB_COMMAND", "unblob")):
        block = text.split(f"{engine}: defineToolRequirement(", 1)[1].split("})", 1)[0]
        declared = re.search(r"version:\s*\[(\d+),\s*(\d+),\s*(\d+)\]", block)
        assert declared is not None
        assert tuple(audited[name]["version"]) == tuple(int(part) for part in declared.groups())
        assert f'commandEnvironment: "{name}"' in block


def _firmware(root, binwalk_banner, binwalk_exit=0, unblob_banner="26.6.4"):
    _script(root / "bin" / "binwalk",
            f'[ "$1" = "--version" ] && {{ echo "{binwalk_banner}"; exit {binwalk_exit}; }}\nexit 0')
    _script(root / "bin" / "unblob", f'[ "$1" = "--version" ] && {{ echo "{unblob_banner}"; exit 0; }}\nexit 0')


def test_c3_firmware_rejects_unsupported_binwalk(isolated):
    _firmware(isolated, "binwalk 2.3.3")
    row = rea_layers.probe_layer("firmware")
    assert row["ready"] is False
    assert "3.1" in row["reason"]
    versions = _versions(row)
    assert versions.get("REA_BINWALK_COMMAND", {}).get("status") == "unsupported"
    assert versions.get("REA_UNBLOB_COMMAND", {}).get("status") == "verified"


def test_c3_firmware_ready_with_audited_versions(isolated):
    _firmware(isolated, "binwalk 3.1.0")
    row = rea_layers.probe_layer("firmware")
    assert row["ready"] is True
    assert {item.get("status") for item in _versions(row).values()} == {"verified"}


def test_c3_nonzero_exit_and_oversized_banner_are_unresolved(isolated):
    _firmware(isolated, "binwalk 3.1.0", binwalk_exit=2)
    row = rea_layers.probe_layer("firmware")
    assert row["ready"] is False
    assert _versions(row).get("REA_BINWALK_COMMAND", {}).get("status") == "unresolved"
    _firmware(isolated, "binwalk 3.1.0" + " " * 2000 + "x")
    row = rea_layers.probe_layer("firmware")
    assert row["ready"] is False
    assert _versions(row).get("REA_BINWALK_COMMAND", {}).get("status") == "unresolved"


def test_c3_version_probe_has_deadline(isolated, monkeypatch):
    monkeypatch.setattr(rea_layers, "VERSION_PROBE_TIMEOUT", 0.5, raising=False)
    _script(isolated / "bin" / "binwalk", "exec /bin/sleep 30")
    _script(isolated / "bin" / "unblob", "echo 26.6.4")
    started = time.monotonic()
    row = rea_layers.probe_layer("firmware")
    assert time.monotonic() - started < 10
    assert row["ready"] is False
    assert _versions(row).get("REA_BINWALK_COMMAND", {}).get("status") == "unresolved"


def test_c3_version_cache_reexecutes_only_when_engine_changes(isolated, tmp_path):
    counter = tmp_path / "count"
    _script(isolated / "bin" / "binwalk", f'echo x >> "{counter}"\necho "binwalk 3.1.0"')
    _script(isolated / "bin" / "unblob", "echo 26.6.4")
    rea_layers.probe_layer("firmware")
    rea_layers.probe_layer("firmware")
    assert counter.is_file() and len(counter.read_text().splitlines()) == 1
    # Conteúdo de tamanho diferente invalida a impressão do arquivo.
    _script(isolated / "bin" / "binwalk", f'# revisado\necho y >> "{counter}"\necho "binwalk 3.1.1"')
    row = rea_layers.probe_layer("firmware")
    assert len(counter.read_text().splitlines()) == 2
    assert _versions(row).get("REA_BINWALK_COMMAND", {}).get("status") == "compatible"


# --- C4/C5/C6: descoberta isolada, caminho de invocação e revisão numérica -----

def test_c4_isolated_adb_and_gdb_win_over_path(isolated, tmp_path, monkeypatch):
    adb = _script(isolated / "android" / "platform-tools" / "adb", "exit 0")
    gdb = _script(isolated / "bin" / "gdb", "exit 0")
    system = tmp_path / "system-bin"
    _script(system / "adb", "exit 0")
    _script(system / "gdb", "exit 0")
    monkeypatch.setenv("PATH", str(system))
    environment = rea_layers.engine_environment()
    assert environment.get("REA_ADB_PATH") == str(adb)
    assert environment.get("REA_PWNDBG_GDB") == str(gdb)
    assert rea_layers._env_state({"name": "REA_ADB_PATH", "kind": "command"})["source"] == "isolated_engine"


def test_c4_path_fallback_is_labelled_system_path(isolated, tmp_path, monkeypatch):
    system = tmp_path / "system-bin"
    _script(system / "adb", "exit 0")
    monkeypatch.setenv("PATH", str(system))
    state = rea_layers._env_state({"name": "REA_ADB_PATH", "kind": "command"})
    assert state["ok"] is True and state["source"] == "system_path"


def test_c5_command_keeps_invocation_path(isolated, tmp_path, monkeypatch):
    venv = tmp_path / "venv" / "bin"
    venv.mkdir(parents=True)
    link = venv / "python"
    link.symlink_to(sys.executable)
    monkeypatch.setenv("REA_PWNTOOLS_PYTHON", str(link))
    state = rea_layers._env_state({"name": "REA_PWNTOOLS_PYTHON", "kind": "command"})
    assert state["ok"] is True
    assert state["resolved"] == str(link)
    assert state.get("target") == os.path.realpath(sys.executable)


def test_c6_highest_numeric_chromium_revision(isolated, tmp_path):
    home = tmp_path / "playwright" / "browsers"
    _script(home / "chromium-1247" / "chrome-linux64" / "chrome", "exit 0")
    newest = _script(home / "chromium-1252" / "chrome-linux64" / "chrome", "exit 0")
    assert rea_layers.engine_environment().get("REA_BROWSER_EXECUTABLE") == str(newest)


# --- C7: configuração do operador ------------------------------------------------

def _config(root, env, mode=0o600, schema=1):
    path = root / "operator-layers.json"
    path.write_text(json.dumps({"schema": schema, "env": env}))
    path.chmod(mode)
    return path


def test_c7_operator_config_supplies_commercial_inputs_without_restart(isolated, tmp_path):
    hopper = _script(tmp_path / "vendor" / "Hopper", "exit 0")
    _config(isolated, {"HOPPER_LAUNCHER_PATH": str(hopper), "REA_JEB_MCP_URL": "http://127.0.0.1:9000"})
    row = rea_layers.probe_layer("native_hopper")
    assert row["ready"] is True and row["env"][0]["source"] == "operator_config"
    jeb = rea_layers.probe_layer("jeb")
    assert jeb["ready"] is True and jeb["env"][0]["source"] == "operator_config"
    environment = rea_layers.engine_environment()
    assert environment.get("HOPPER_LAUNCHER_PATH") == str(hopper)
    assert environment.get("REA_JEB_MCP_URL") == "http://127.0.0.1:9000"
    assert ReaBridge._child_environment().get("HOPPER_LAUNCHER_PATH") == str(hopper)


def test_c7_process_environment_wins_over_operator_config(isolated, tmp_path, monkeypatch):
    first = _script(tmp_path / "a" / "Hopper", "exit 0")
    second = _script(tmp_path / "b" / "Hopper", "exit 0")
    _config(isolated, {"HOPPER_LAUNCHER_PATH": str(first)})
    monkeypatch.setenv("HOPPER_LAUNCHER_PATH", str(second))
    state = rea_layers._env_state({"name": "HOPPER_LAUNCHER_PATH", "kind": "command"})
    assert state["source"] == "environment" and state["resolved"] == str(second)
    assert "HOPPER_LAUNCHER_PATH" not in rea_layers.engine_environment()


@pytest.mark.parametrize("mutation", ["world_writable", "symlink", "bad_schema", "bad_json"])
def test_c7_insecure_or_malformed_file_is_rejected_whole(isolated, tmp_path, mutation):
    hopper = _script(tmp_path / "vendor" / "Hopper", "exit 0")
    path = _config(isolated, {"HOPPER_LAUNCHER_PATH": str(hopper)})
    if mutation == "world_writable":
        path.chmod(0o666)
    elif mutation == "symlink":
        real = tmp_path / "elsewhere.json"
        path.rename(real)
        path.symlink_to(real)
    elif mutation == "bad_schema":
        _config(isolated, {"HOPPER_LAUNCHER_PATH": str(hopper)}, schema=2)
    else:
        path.write_text("{")
    assert rea_layers.probe_layer("native_hopper")["ready"] is False
    report = rea_layers.layers_status().get("operator_config") or {}
    assert report.get("status") == "rejected"
    assert "HOPPER_LAUNCHER_PATH" not in rea_layers.engine_environment()


def test_c7_undeclared_and_relative_values_never_exported(isolated, tmp_path):
    hopper = _script(tmp_path / "vendor" / "Hopper", "exit 0")
    _config(isolated, {"LD_PRELOAD": "/tmp/evil.so", "REA_APKTOOL_COMMAND": "relative/apktool",
                       "HOPPER_LAUNCHER_PATH": str(hopper)})
    environment = rea_layers.engine_environment()
    assert "LD_PRELOAD" not in environment and "REA_APKTOOL_COMMAND" not in environment
    assert environment.get("HOPPER_LAUNCHER_PATH") == str(hopper)
    report = rea_layers.layers_status().get("operator_config") or {}
    assert report.get("status") == "loaded"
    assert set(report.get("rejected") or {}) == {"LD_PRELOAD", "REA_APKTOOL_COMMAND"}


def test_c7_invalid_operator_value_reported_but_not_exported(isolated, tmp_path):
    _config(isolated, {"HOPPER_LAUNCHER_PATH": str(tmp_path / "absent" / "Hopper"),
                       "REA_JEB_MCP_URL": "http://example.com:9000"})
    hopper = rea_layers.probe_layer("native_hopper")
    assert hopper["ready"] is False and hopper["env"][0]["source"] == "operator_config"
    jeb = rea_layers.probe_layer("jeb")
    assert jeb["ready"] is False and jeb["env"][0]["source"] == "operator_config"
    environment = rea_layers.engine_environment()
    assert "HOPPER_LAUNCHER_PATH" not in environment and "REA_JEB_MCP_URL" not in environment


def test_c7_configure_writes_atomically_with_private_mode(isolated, tmp_path):
    configure = _attr(rea_layers, "configure_operator_layers")
    hopper = _script(tmp_path / "vendor" / "Hopper", "exit 0")
    report = configure(set_values={"HOPPER_LAUNCHER_PATH": str(hopper)}, unset=[])
    path = isolated / "operator-layers.json"
    assert report["success"] is True and path.is_file()
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert json.loads(path.read_text()) == {"schema": 1, "env": {"HOPPER_LAUNCHER_PATH": str(hopper)}}
    assert rea_layers.probe_layer("native_hopper")["ready"] is True
    configure(set_values={}, unset=["HOPPER_LAUNCHER_PATH"])
    assert json.loads(path.read_text())["env"] == {}
    assert rea_layers.probe_layer("native_hopper")["ready"] is False


@pytest.mark.parametrize("values", [
    {"LD_PRELOAD": "/x"},
    {"HOPPER_LAUNCHER_PATH": "relative/Hopper"},
    {"HOPPER_LAUNCHER_PATH": "/absent/Hopper"},
    {"REA_JEB_MCP_URL": "http://10.0.0.1:1"},
])
def test_c7_configure_refuses_invalid_values_without_writing(isolated, values):
    configure = _attr(rea_layers, "configure_operator_layers")
    with pytest.raises(ValueError):
        configure(set_values=values, unset=[])
    assert not (isolated / "operator-layers.json").exists()


def test_c7_cli_configure_reaches_primary_and_mcp_cannot(tmp_path):
    from marceloclaro.orchestrator import MarceloClaroOrchestrator
    from marceloclaro.rea_cli import run_rea_cli
    calls = []

    class Primary:
        def __init__(self, **kwargs):
            pass

        def rea_configure_action(self, config):
            calls.append(config)
            return {"status": "completed", "success": True}

    argv = ["configure", "--set", "HOPPER_LAUNCHER_PATH=/opt/hopper/bin/Hopper", "--unset", "REA_JEB_MCP_URL"]
    assert run_rea_cli(argv, Primary) == 0
    assert calls == [{"operation": "configure", "set": {"HOPPER_LAUNCHER_PATH": "/opt/hopper/bin/Hopper"},
                      "unset": ["REA_JEB_MCP_URL"]}]
    assert run_rea_cli(["configure", "--set", "SEM_IGUAL"], Primary) == 2
    assert run_rea_cli(["configure"], Primary) == 2
    assert run_rea_cli(["layers", "--set", "A=B"], Primary) == 2
    assert callable(getattr(MarceloClaroOrchestrator, "rea_configure_action", None))
    with pytest.raises(ValueError):
        ReaBridge(tmp_path)._validate({"operation": "configure"})


# --- C8: classificação das pendências --------------------------------------------

def test_c8_provision_classification_and_summary(isolated):
    status = rea_layers.layers_status()
    provisions = {row["id"]: row.get("provision") for row in status["layers"]}
    assert {key for key, value in provisions.items() if value == "operator_commercial"} == COMMERCIAL
    assert {key for key, value in provisions.items() if value == "bundled"} == {
        row["id"] for row in status["layers"] if row["kind"] == "bundled"}
    assert set(provisions.values()) == {"bundled", "free_isolated", "operator_commercial"}
    by_provision = status["summary"].get("pending_by_provision") or {}
    assert sum(by_provision.values()) == status["summary"]["pending"]
    assert by_provision.get("operator_commercial") == 3


def test_c8_compact_report_carries_provision_versions_and_operator_state(isolated, tmp_path):
    from marceloclaro.rea_reports import compact_rea_report
    _firmware(isolated, "binwalk 2.3.3")
    compact = compact_rea_report(ReaBridge(tmp_path).action({"operation": "layers"}), tmp_path)
    rows = {row["id"]: row for row in compact["layers"]}
    assert rows["firmware"].get("provision") == "free_isolated"
    assert {item.get("status") for item in rows["firmware"].get("versions") or []} == {"unsupported", "verified"}
    assert (compact.get("operator_config") or {}).get("status") == "absent"
    assert len(json.dumps(compact)) < 12_000


# --- C9: recibos versionados sob sparse checkout -----------------------------------

def test_c9_versioned_receipts_readable_under_sparse_checkout(request):
    try:
        versioned_text = request.getfixturevalue("versioned_text")
    except pytest.FixtureLookupError:
        versioned_text = None
    assert versioned_text is not None, "fixture versioned_text ausente em tests/conftest.py"
    data = json.loads(versioned_text("outputs/core-r843/config-gates.json"))
    assert data["flags"] == {"externally_validated": False, "confidence_promoted": False}
    with pytest.raises(AssertionError):
        versioned_text("outputs/core-r843/nao-existe.json")


# --- Aceite de host (C4, C10, C11) ---------------------------------------------------

def test_host_c4_no_path_symlinks_and_isolated_sources():
    for name in ("adb", "gdb"):
        link = Path.home() / ".local/bin" / name
        assert not (link.is_symlink() and os.path.realpath(link).startswith(str(NATIVE))), \
            f"symlink de contorno da R1328 remanescente: {link}"
    for layer_id, name in (("android_adb", "REA_ADB_PATH"), ("native_core_crash", "REA_PWNDBG_GDB")):
        states = {state["name"]: state for state in rea_layers.probe_layer(layer_id)["env"]}
        assert states[name]["source"] == "isolated_engine"
        assert str(states[name]["resolved"]).startswith(str(NATIVE))


def test_host_c10_binwalk_line_admitted_by_rea():
    row = rea_layers.probe_layer("firmware")
    versions = _versions(row)
    assert versions.get("REA_BINWALK_COMMAND", {}).get("status") == "verified"
    assert versions.get("REA_BINWALK_COMMAND", {}).get("observed") == "3.1.0"
    assert versions.get("REA_UNBLOB_COMMAND", {}).get("status") == "verified"
    assert row["ready"] is True
    assert not (NATIVE / "venv-binwalk").exists(), "fallback binwalk 2.x (pip) remanescente"
    assert not (NATIVE / "binwalk" / "usr").exists(), "fallback binwalk 2.3.3 (Ubuntu) remanescente"


def test_host_c10_c11_receipt_binds_artifact_and_live_evidence():
    assert RECEIPT.is_file(), "recibo install-receipt-r1426.json ausente"
    data = json.loads(RECEIPT.read_text())
    assert data.get("spec_id") == "SPEC-935-R1426"
    artifact = (data.get("artifacts") or {}).get("binwalk_conda") or {}
    assert artifact.get("sha256") == BINWALK_CONDA_SHA256
    assert str(artifact.get("url", "")).startswith("https://conda.anaconda.org/conda-forge/")
    assert data.get("flags") == {"externally_validated": False, "confidence_promoted": False}
    live = data.get("live_evidence") or {}
    assert {"native_offline_elf", "evm", "firmware", "analyze_binary_ghidra"} <= set(live)
    for name, item in live.items():
        assert item.get("success") is True, name
        assert item.get("evidence_id"), name
        assert len(item.get("response_sha256") or "") == 64, name
        assert item.get("target_executed") is False, name
    assert live["analyze_binary_ghidra"].get("provider") == "ghidra"
    assert live["analyze_binary_ghidra"].get("analysis_detail") == "complete"
