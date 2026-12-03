"""R1326: fronteiras reais do Core, com CLI local hermético, não upstream."""
from __future__ import annotations

import asyncio
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import threading

import pytest

from integrations import rea_video_cli as adapter


FAKE = r'''#!/usr/bin/env python3
import json, os, subprocess, sys, time
from pathlib import Path
if '--help' in sys.argv:
    print('rea-video fake; secret=' + os.environ.get('SECRET', ''))
    raise SystemExit(0)
out = Path(sys.argv[sys.argv.index('-o') + 1])
out.mkdir(parents=True, exist_ok=True)
mode = Path(sys.argv[0]).name
(out / 'observed.json').write_text(json.dumps({'argv': sys.argv, 'env': dict(os.environ), 'cwd': os.getcwd()}))
if mode == 'slow':
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
    (out / 'child.pid').write_text(str(child.pid))
    time.sleep(60)
if mode != 'partial':
    (out / 'VIDEO.md').write_text('# Teste hermético\n')
    (out / 'breakdown.json').write_text(json.dumps({'shots': [{'base': {'label': 'live_action', 'confidence': 0.9}}]}))
if mode == 'malformed':
    (out / 'breakdown.json').write_text('not json')
print('executed hermetic fixture')
raise SystemExit(7 if mode == 'failed' else 0)
'''


@pytest.fixture
def local(tmp_path, monkeypatch):
    cli = tmp_path / 'rea-video'
    cli.write_text(FAKE)
    cli.chmod(0o755)
    video = tmp_path / 'clip with spaces.mp4'
    video.write_bytes(b'hermetic input; not a playable video')
    roots = [tmp_path / 'allowed']
    monkeypatch.setenv('REA_VIDEO_BIN', str(cli))
    return cli, video, roots, roots[0] / 'run with spaces'


def run(local, **options):
    cli, video, roots, out = local
    return adapter.decompose(video, out, cli=cli, allowed_output_roots=roots, **options)


def assert_error(expected, function, *args, match=None, **options):
    """Falha de contrato deve ser AssertionError também no recibo RED estrito."""
    error = None
    try:
        function(*args, **options)
    except Exception as exc:
        error = exc
    assert isinstance(error, expected), f'esperado {expected.__name__}; recebido {error!r}'
    if match is not None:
        assert match in str(error)


class TestReadOnly:
    def test_default_status_and_doctor_never_start_process(self, local, monkeypatch):
        def forbidden(*a, **kw):
            assert False, 'diagnóstico não pode iniciar processo'
        monkeypatch.setattr(adapter.subprocess, 'run', forbidden)
        monkeypatch.setattr(adapter.subprocess, 'Popen', forbidden)
        assert adapter.status()['available'] is True
        assert adapter.status()['executed'] is False
        assert adapter.status()['verification']['scope'] == 'installation_only'
        assert adapter.doctor(output_root=local[3])['executed'] is False
        assert not local[3].exists()

    def test_missing_cli_is_unavailable(self, monkeypatch):
        monkeypatch.delenv('REA_VIDEO_BIN', raising=False)
        monkeypatch.setattr(adapter.shutil, 'which', lambda _: None)
        result = adapter.status()
        assert result['available'] is False and result.get('executed') is False

    def test_explicit_help_probe_does_not_inherit_secret(self, local, monkeypatch):
        monkeypatch.setenv('SECRET', 'never-inherit')
        report = adapter.status(run_help=True)
        assert report['help_exit_code'] == 0
        assert report.get('executed') is True
        assert 'never-inherit' not in report['help_first_line']


class TestPolicy:
    @pytest.mark.parametrize('extra', [
        ['--env-file=x'], ['--env-file', 'x'], ['--out=/tmp/escape'],
        ['-o', '/tmp/escape'], ['--out', '/tmp/escape'], ['--o=/tmp/escape'],
        ['--vlm'], ['--plugin=x'], ['remake-run'], ['--'], ['https://example.org/a'],
        ['--workers', '1000'], ['--no-vlm=true'], ['--lang', 'xx'],
    ])
    def test_unsafe_extra_arguments_rejected_before_side_effects(self, local, extra):
        assert_error(adapter.ReaVideoBlocked, run, local, yes=True, extra_args=extra)
        assert not local[3].exists()

    @pytest.mark.parametrize('options', [
        {'vlm': True}, {'env_passthrough': ['OPENAI_API_KEY']},
        {'yes': 'true'}, {'dry_run': 'false'}, {'overwrite': 1},
        {'lang': 'pt'}, {'timeout': 0}, {'timeout': -1}, {'timeout': True},
        {'timeout': float('inf')}, {'timeout': float('nan')}, {'timeout': 1801},
        {'timeout': 10**1000},
    ])
    def test_invalid_typed_options_rejected(self, local, options):
        assert_error(adapter.ReaVideoError, run, local, **options)
        assert not local[3].exists()

    def test_consent_is_required(self, local):
        assert_error(adapter.ReaVideoBlocked, run, local)
        assert not local[3].exists()


class TestExecution:
    def test_dry_run_is_pure_and_always_disables_optional_models(self, local):
        result = run(local, dry_run=True)
        assert result['executed'] is False
        assert not local[3].exists()
        assert {'--no-vlm', '--no-stems', '--no-asr', '--no-ocr', '--no-speakers',
                '--no-survey', '--no-moments', '--no-packaging'} <= set(result['command'])

    def test_execution_has_isolated_preferences_and_hashes(self, local, monkeypatch):
        for key in ['SECRET', 'OPENAI_API_KEY', 'GEMINI_API_KEY', 'PYTHONPATH', 'REA_VIDEO_HOME']:
            monkeypatch.setenv(key, 'never-inherit')
        before = local[1].read_bytes()
        result = run(local, yes=True, lang='en')
        assert result['executed'] is True and result['ok'] is True
        observed = json.loads((local[3] / 'observed.json').read_text())
        env = observed['env']
        assert all(env.get(k) != 'never-inherit' for k in ['SECRET', 'OPENAI_API_KEY', 'GEMINI_API_KEY', 'PYTHONPATH', 'REA_VIDEO_HOME'])
        assert Path(env['HOME']).is_relative_to(local[3])
        assert Path(env['REA_VIDEO_HOME']).is_relative_to(local[3])
        assert Path(observed['cwd']).is_relative_to(local[3])
        assert not Path(observed['cwd']).exists(), 'runtime temporário deve ser limpo'
        assert local[1].read_bytes() == before
        assert result['input_sha256'] == hashlib.sha256(before).hexdigest()
        assert result['artifacts']['files']['VIDEO.md']['sha256'] == hashlib.sha256((local[3] / 'VIDEO.md').read_bytes()).hexdigest()
        assert result['verification']['externally_validated'] is False

    def test_nonzero_exit_never_claims_success(self, local):
        cli = local[0].with_name('failed')
        cli.write_text(FAKE); cli.chmod(0o755)
        result = run((cli, *local[1:]), yes=True)
        assert result['exit_code'] == 7 and result['ok'] is False

    @pytest.mark.skipif(os.name != 'posix', reason='grupo POSIX')
    def test_timeout_cleans_descendants(self, local):
        cli = local[0].with_name('slow')
        cli.write_text(FAKE); cli.chmod(0o755)
        assert_error(adapter.ReaVideoError, run, (cli, *local[1:]), yes=True, timeout=0.6, match='timeout')
        pid = int((local[3] / 'child.pid').read_text())
        state = Path(f'/proc/{pid}/stat')
        try:
            assert not state.exists() or state.read_text().split()[2] == 'Z'
        finally:
            # A fixture também limpa o descendente quando o baseline RED falha.
            try:
                os.kill(pid, 9)
            except ProcessLookupError:
                pass

    def test_pre_cancelled_request_does_not_execute(self, local):
        from integrations.execution_control import cancellation_scope, ExecutionCancelled
        event = threading.Event(); event.set()
        with cancellation_scope(event):
            assert_error(ExecutionCancelled, run, local, yes=True)
        assert not local[3].exists()


class TestSummary:
    def test_current_schema_and_legacy_are_counted_separately(self, tmp_path):
        p = tmp_path / 'breakdown.json'
        p.write_text(json.dumps({'shots': [
            {'type': 'wrong', 'base': {'label': 'live_action', 'confidence': 0.9}},
            {'base': {'label': 'ai_video', 'confidence': 0.3, 'uncertain': 'check'}},
            {'type': 'code', 'confidence': 0.8},
            {'base': {'label': 'ai_video', 'confidence': True, 'disputed': 'check'}},
        ]}))
        result = adapter.summary(p)
        assert result['shot_count'] == 4
        assert result['types'] == {'ai_video': 2, 'code': 1, 'live_action': 1}
        assert result['low_confidence_count'] == 1
        assert result.get('unknown_confidence_count') == 1
        assert result.get('uncertain_count') == 1 and result.get('disputed_count') == 1
        assert result['source_sha256'] == hashlib.sha256(p.read_bytes()).hexdigest()
        assert result['verification']['confidence_promoted'] is False

    @pytest.mark.parametrize('content', [b'[]', b'{}', b'{"shots":{}}',
        b'{"shots":[1]}', b'bad', b'\xff', b'{"shots":[{"base":false}]}',
        b'{"shots":[{"confidence":NaN}]}'])
    def test_malformed_json_is_not_empty_success(self, tmp_path, content):
        p = tmp_path / 'bad.json'; p.write_bytes(content)
        assert_error(adapter.ReaVideoError, adapter.summary, p)

    def test_oversized_json_rejected(self, tmp_path, monkeypatch):
        monkeypatch.setattr(adapter, 'MAX_BREAKDOWN_BYTES', 64, raising=False)
        p = tmp_path / 'big.json'; p.write_text(json.dumps({'shots': [], 'padding': 'x' * 65}))
        assert_error(adapter.ReaVideoError, adapter.summary, p)


class TestArtifacts:
    def test_symlink_artifact_is_not_read_or_hashed(self, tmp_path):
        out = tmp_path / 'out'; out.mkdir()
        private = tmp_path / 'private'; private.write_text('secret')
        (out / 'VIDEO.md').symlink_to(private)
        assert_error(adapter.ReaVideoError, adapter._artifact_inventory, out, match='symlink')

    def test_symlink_directory_is_not_counted(self, tmp_path):
        out = tmp_path / 'out'; out.mkdir()
        private = tmp_path / 'private'; private.mkdir()
        (private / 'x').write_text('secret')
        (out / 'shots').symlink_to(private, target_is_directory=True)
        assert_error(adapter.ReaVideoError, adapter._artifact_inventory, out, match='symlink')

    def test_output_cannot_contain_input_even_with_overwrite(self, local):
        cli, video, roots, out = local
        out.mkdir(parents=True)
        video_inside = out / 'clip.mp4'; video_inside.write_bytes(b'input')
        assert_error(adapter.ReaVideoError, adapter.decompose, video_inside, out, cli=cli, yes=True, overwrite=True, allowed_output_roots=roots)
        assert video_inside.read_bytes() == b'input'
        assert not (out / 'observed.json').exists()

    @pytest.mark.parametrize('mode', ['partial', 'malformed'])
    def test_exit_zero_without_valid_package_is_not_success(self, local, mode):
        cli = local[0].with_name(mode); cli.write_text(FAKE); cli.chmod(0o755)
        result = run((cli, *local[1:]), yes=True)
        assert result['executed'] is True and result['exit_code'] == 0
        assert result['ok'] is False and result['error']


class TestRoutes:
    def test_service_rejects_unknown_operations_and_keys(self):
        assert importlib.util.find_spec('integrations.rea_video_service') is not None
        from integrations.rea_video_service import ReaVideoService
        for config in [None, {}, {'operation': 'remake-run'}, {'operation': 'status', 'yes': True},
                       {'operation': 'decompose', 'video': 'x.mp4', 'out': 'x', 'extra_args': ['--vlm']},
                       {'operation': 'decompose', 'video': 'x.mp4', 'out': 'x', 'yes': 'true'}]:
            result = ReaVideoService().action(config)
            assert result['success'] is False and result['status'] == 'invalid_request'

    def test_primary_records_only_bounded_observation(self, local):
        from marceloclaro.orchestrator import MarceloClaroOrchestrator
        primary = object.__new__(MarceloClaroOrchestrator)
        assert callable(getattr(primary, 'rea_video_action', None))
        calls = []
        primary._record_knowledge_outcome = lambda *args: calls.append(args) or {'persisted': True}
        report = primary.rea_video_action({'operation': 'status'})
        assert report['success'] is True
        assert calls[0][0] == 'ecosystem.rea-video'
        assert calls[0][2]['executed'] is False
        assert len(calls[0][2]['report_sha256']) == 64
        assert 'response' not in calls[0][2] and 'stdout_tail' not in calls[0][2]
        assert report['metacognition']['confidence_promoted'] is False

    def test_cli_dispatches_to_primary(self, monkeypatch, capsys):
        from marceloclaro import cli
        calls = []
        class Primary:
            def __init__(self, **kw):
                assert kw['auto_load_agents'] is False
            def rea_video_action(self, config):
                calls.append(config)
                return {'success': True, 'status': 'planned'}
        monkeypatch.setattr(cli, 'MarceloClaroOrchestrator', Primary)
        monkeypatch.setattr(sys, 'argv', ['core', 'rea-video', 'decompose', 'x.mp4', '--out', 'out/x', '--dry-run'])
        assert cli.main() == 0
        assert calls[0]['operation'] == 'decompose' and calls[0]['dry_run'] is True
        assert json.loads(capsys.readouterr().out)['status'] == 'planned'

    @pytest.mark.parametrize('status,code', [('blocked', 2), ('invalid_request', 2), ('failed', 1), ('unavailable', 1)])
    def test_cli_failure_codes(self, status, code, capsys):
        assert importlib.util.find_spec('marceloclaro.rea_video_cli') is not None
        from marceloclaro.rea_video_cli import run_rea_video_cli
        class Primary:
            def __init__(self, **kw): pass
            def rea_video_action(self, config): return {'success': False, 'status': status}
        assert run_rea_video_cli(['status'], Primary) == code
        capsys.readouterr()

    def test_mcp_delegates_to_same_primary(self, monkeypatch):
        from integrations import ecosystem_mcp as gateway
        assert callable(getattr(gateway, 'ecosystem_rea_video', None))
        calls = []
        monkeypatch.setattr(gateway, '_knowledge_operation', lambda *a: calls.append(a) or {'success': True})
        config = {'operation': 'status'}
        result = asyncio.run(gateway.ecosystem_rea_video(config))
        assert result['success'] is True
        assert calls == [('rea_video_action', {'config': config})]


class TestDocumentation:
    def test_source_manifest_and_instructions_are_explicit(self):
        root = Path(__file__).resolve().parents[1]
        assert (root / 'integrations/rea_video_source.json').is_file()
        manifest = json.loads((root / 'integrations/rea_video_source.json').read_text())
        assert manifest['repository'] == 'https://github.com/JuneYaooo/rea-video'
        assert manifest['commit'] == 'c7162340f94b0b6fc61d0bfeb3c6f0fbe8a4f166'
        assert manifest['license'] == 'Apache-2.0'
        assert manifest['upstream_executed'] is False
        assert all(len(f['sha256']) == 64 and manifest['commit'] in f['url'] for f in manifest['files'])
        docs = (root / 'docs/REA_VIDEO.md').read_text()
        assert 'marceloclaro.cli rea-video status' in docs
        assert 'ecosystem_rea_video' in docs
        assert 'não é sandbox' in docs
        skill = (root / '.opencode/skills/rea-video-cli/SKILL.md').read_text()
        assert 'R1326' in skill and '--no-vlm' in skill
