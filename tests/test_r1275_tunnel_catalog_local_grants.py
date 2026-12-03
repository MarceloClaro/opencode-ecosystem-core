"""R1275: catálogo integral e autorização local exata sem filho/rede reais."""
from __future__ import annotations

import asyncio
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import re
import time

import pytest


CORE_NAMES = {
    'ecosystem_agent_profile', 'ecosystem_local_ci', 'ecosystem_knowledge_plan',
    'ecosystem_scientific_run', 'ecosystem_scientific_verify',
    'ecosystem_integration_status', 'ecosystem_rea', 'ecosystem_rea_video',
    'ecosystem_production',
    'ecosystem_code_context', 'ecosystem_browser', 'ecosystem_scientific_runtime',
    'ecosystem_dataset_download', 'ecosystem_dataset_custom',
    'ecosystem_scientific_plugins', 'ecosystem_gemini_notebook',
    'ecosystem_artifact_handoff', 'ecosystem_skill_plan',
    'ecosystem_claude_bughunter_plan', 'ecosystem_library_search',
    'ecosystem_quantum_catalog', 'ecosystem_knowledge_query',
    'ecosystem_text_spec', 'ecosystem_status', 'ecosystem_route',
    'ecosystem_run', 'ecosystem_workflow', 'ecosystem_workflow_status',
}
BLOCKED = {'ecosystem_scientific_plugins', 'ecosystem_gemini_notebook'}


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False)


def request(name, args, rid=1, auth=None):
    params = {'name': name, 'arguments': args}
    if auth is not None:
        params['_meta'] = {'authorization': auth}
    return {'jsonrpc': '2.0', 'id': rid, 'method': 'tools/call', 'params': params}


@pytest.fixture
def bridge():
    return importlib.import_module('integrations.ecosystem_mcp_tunnel')


@pytest.fixture
def harness(bridge, tmp_path):
    root = tmp_path / 'core'
    specs = root / 'specs'
    specs.mkdir(parents=True)
    spec = specs / 'SPEC-935-R1275-test.md'
    spec.write_text('---\nspec_id: SPEC-935-R1275\n---\nContrato de teste local.\n')
    private = tmp_path / 'private'
    private.mkdir(mode=0o700)
    authfile = private / 'authorizations.json'
    policy = bridge.ToolPolicy(root=root, authorizations=authfile)
    session = bridge.TunnelBridge(policy)
    child, client = [], []

    async def send_child(line):
        child.append(json.loads(line))

    async def send_client(line):
        client.append(json.loads(line))

    def send(payload):
        wire = payload if isinstance(payload, str) else encode(payload)
        asyncio.run(session.process_line(wire, send_child, send_client))

    def reply(payload):
        asyncio.run(session.process_child_line(encode(payload), send_client))

    return session, root, spec, authfile, child, client, send, reply


def add_grant(h, name, args, operation, targets, effects=None, grant_id='local-approval-1'):
    _, root, spec, authfile, *_ = h
    record = {
        'grant_id': grant_id,
        'tool': name,
        'spec_id': 'SPEC-935-R1275',
        'spec_sha256': hashlib.sha256(spec.read_bytes()).hexdigest(),
        'arguments_sha256': hashlib.sha256(encode(args).encode()).hexdigest(),
        'scope': {
            'workspace': str(root),
            'operation': operation,
            'effects': effects or ['delegation', 'local_write', 'network'],
            'targets': sorted(set(targets)),
        },
        'expires_at': int(time.time()) + 900,
        'used': False,
    }
    authfile.write_text(encode({'version': 1, 'grants': [record]}))
    authfile.chmod(0o600)
    return record


def _actual_core_descriptors():
    """Lê o registro FastMCP, sem iniciar o servidor ou executar ferramentas."""
    from integrations.ecosystem_mcp import mcp

    registered = mcp._tool_manager.list_tools()
    return [
        {
            'name': tool.name,
            'description': tool.description or '',
            'inputSchema': tool.parameters,
        }
        for tool in registered
    ]


def _list_response(harness, descriptors, request_id=1):
    _, _, _, _, child, client, send, reply = harness
    send({'jsonrpc': '2.0', 'id': request_id, 'method': 'tools/list', 'params': {}})
    assert child and child[-1]['method'] == 'tools/list'
    reply({'jsonrpc': '2.0', 'id': child[-1]['id'], 'result': {'tools': descriptors}})
    return client[-1]


def test_runtime_catalog_exposes_all_27_and_marks_permanent_blocks(harness):
    response = _list_response(harness, _actual_core_descriptors() + [
        {'name': 'future_admin', 'inputSchema': {'type': 'object'}}
    ])
    tools = response['result']['tools']
    assert {item['name'] for item in tools} == CORE_NAMES
    by_name = {item['name']: item for item in tools}
    for name in BLOCKED:
        assert 'bloquead' in by_name[name]['description'].casefold()


def test_specifier_extracts_all_seven_executable_acceptance_criteria():
    from sdd.spec_engine import _parse_executable_acceptance_criteria

    spec_path = Path(__file__).resolve().parents[1] / 'specs/SPEC-935-R1275-tunnel-catalog-local-grants.md'
    criteria = _parse_executable_acceptance_criteria(spec_path.read_text(encoding='utf-8'))
    assert [criterion_id for criterion_id, _ in criteria] == [f'AC{i}' for i in range(1, 8)]


def test_missing_registered_name_fails_closed_instead_of_partial_catalog(harness):
    descriptors = [item for item in _actual_core_descriptors()
                   if item['name'] != 'ecosystem_run']
    response = _list_response(harness, descriptors)
    assert 'error' in response and 'result' not in response


def test_run_is_authorized_from_local_grant_without_client_meta(harness):
    _, root, _, authfile, child, client, send, reply = harness
    args = {
        'task': 'Analisar a correção local sem executar ferramentas.',
        'required_capabilities': ['code-review'],
        'max_steps': 2,
        'timeout': 40,
        'ecosystem': 'codex',
        'spec_id': 'SPEC-935-R1275',
    }
    add_grant(harness, 'ecosystem_run', args, 'run', ['executor:codex'])
    send(request('ecosystem_run', args))
    assert len(child) == 1
    assert child[0]['params'] == {'name': 'ecosystem_run', 'arguments': args}
    assert json.loads(authfile.read_text())['grants'][0]['used'] is True


def test_run_without_grant_or_with_changed_executor_is_denied(harness):
    _, _, _, authfile, child, client, send, _ = harness
    args = {
        'task': 'Revisão de texto, sem ferramentas.',
        'required_capabilities': [],
        'max_steps': 1,
        'timeout': 20,
        'ecosystem': 'codex',
        'spec_id': 'SPEC-935-R1275',
    }
    send(request('ecosystem_run', args))
    assert child == [] and 'error' in client[-1]
    add_grant(harness, 'ecosystem_run', args, 'run', ['executor:codex'])
    changed = {**args, 'ecosystem': 'antigravity'}
    send(request('ecosystem_run', changed, rid=2))
    assert child == [] and 'error' in client[-1]
    assert json.loads(authfile.read_text())['grants'][0]['used'] is False


def test_multiple_identical_grants_are_ambiguous_and_fail_closed(harness):
    _, _, _, authfile, child, client, send, _ = harness
    args = {
        'task': 'Revisão textual local.', 'required_capabilities': [],
        'max_steps': 1, 'timeout': 20, 'ecosystem': 'codex',
        'spec_id': 'SPEC-935-R1275',
    }
    record = add_grant(harness, 'ecosystem_run', args, 'run', ['executor:codex'])
    document = json.loads(authfile.read_text())
    second = {**record, 'grant_id': 'local-approval-2'}
    document['grants'].append(second)
    authfile.write_text(encode(document))
    authfile.chmod(0o600)
    send(request('ecosystem_run', args))
    assert child == [] and 'error' in client[-1]
    assert all(grant['used'] is False for grant in json.loads(authfile.read_text())['grants'])


def test_workflow_requires_explicit_executor_and_shared_spec_then_consumes_grant(harness):
    _, _, _, authfile, child, client, send, reply = harness
    args = {
        'nodes': [
            {'id': 'analyze', 'task': 'Análise somente textual.', 'dependencies': [],
             'required_capabilities': ['code-review'], 'ecosystem': 'claude',
             'per_node_max_steps': 1, 'spec_id': 'SPEC-935-R1275'},
            {'id': 'review', 'task': 'Revisão independente textual.',
             'dependencies': ['analyze'], 'required_capabilities': ['security-review'],
             'ecosystem': 'codex', 'per_node_max_steps': 1,
             'spec_id': 'SPEC-935-R1275'},
        ],
        'max_steps': 2,
        'timeout': 90,
        'workflow_id': None,
        'resume': False,
        'retry_failed': False,
    }
    add_grant(harness, 'ecosystem_workflow', args, 'start',
              ['executor:claude', 'executor:codex'])
    send(request('ecosystem_workflow', args))
    assert len(child) == 1
    assert child[0]['params'] == {'name': 'ecosystem_workflow', 'arguments': args}
    assert json.loads(authfile.read_text())['grants'][0]['used'] is True


def test_workflow_rejects_implicit_executor_and_dependency_cycle(harness):
    _, _, _, _, child, client, send, _ = harness
    args = {
        'nodes': [
            {'id': 'a', 'task': 'A', 'dependencies': ['b'], 'ecosystem': 'codex',
             'spec_id': 'SPEC-935-R1275'},
            {'id': 'b', 'task': 'B', 'dependencies': ['a'], 'ecosystem': 'claude',
             'spec_id': 'SPEC-935-R1275'},
        ],
        'max_steps': 2, 'timeout': 30, 'workflow_id': None,
        'resume': False, 'retry_failed': False,
    }
    send(request('ecosystem_workflow', args))
    assert child == [] and 'error' in client[-1]
    invalid_executor = {**args, 'nodes': [
        {**args['nodes'][0], 'dependencies': [], 'ecosystem': None},
        {**args['nodes'][1], 'dependencies': ['a']},
    ]}
    send(request('ecosystem_workflow', invalid_executor, rid=2))
    assert child == [] and 'error' in client[-1]


@pytest.mark.parametrize('name,args', [
    ('ecosystem_scientific_plugins', {'config': {'operation': 'request'}}),
    ('ecosystem_gemini_notebook', {'config': {'operation': 'mcp'}}),
])
def test_permanently_blocked_tools_remain_visible_but_calls_are_denied(harness, name, args):
    descriptors = _actual_core_descriptors()
    response = _list_response(harness, descriptors)
    assert name in {item['name'] for item in response['result']['tools']}
    *_, child, client, send, reply = harness
    forwarded_before = len(child)
    send(request(name, args))
    assert len(child) == forwarded_before and 'error' in client[-1]


def test_duplicate_pending_client_id_is_dropped_without_ambiguous_response(harness):
    _, _, _, _, child, client, send, reply = harness
    send({'jsonrpc': '2.0', 'id': 'same', 'method': 'tools/list', 'params': {}})
    send({'jsonrpc': '2.0', 'id': 'same', 'method': 'ping', 'params': {}})
    assert len(child) == 1
    assert client == []
    reply({'jsonrpc': '2.0', 'id': child[0]['id'], 'result': {'tools': _actual_core_descriptors()}})
    assert len(client) == 1 and client[0]['id'] == 'same'


def test_offline_grant_cli_requires_exact_interactive_confirmation(harness, tmp_path):
    session, root, spec, authfile, *_ = harness
    module_spec = importlib.util.find_spec('integrations.tunnel_authorization_cli')
    assert module_spec is not None, 'falta CLI local de emissão interativa de grants'
    from integrations.tunnel_authorization_cli import main

    args = {
        'task': 'Revisar somente a especificação.',
        'required_capabilities': [],
        'max_steps': 1,
        'timeout': 20,
        'ecosystem': 'codex',
        'spec_id': 'SPEC-935-R1275',
    }
    args_file = tmp_path / 'arguments.json'
    args_file.write_text(encode(args))
    args_file.chmod(0o600)
    argv = ['issue', '--tool', 'ecosystem_run', '--spec-id', 'SPEC-935-R1275',
            '--arguments-file', str(args_file), '--ttl-seconds', '300']

    prompts = []
    def confirm(prompt):
        prompts.append(prompt)
        match = re.search(r'AUTORIZAR [0-9a-f]{32}', prompt)
        assert match is not None
        return match.group(0)

    assert main(argv, policy=session.policy, input_fn=confirm) == 0
    assert prompts and authfile.exists()
    document = json.loads(authfile.read_text())
    assert len(document['grants']) == 1
    assert document['grants'][0]['used'] is False
    assert stat_mode(authfile) == 0o600


def test_offline_grant_cli_cancel_does_not_persist(harness, tmp_path):
    session, _, _, authfile, *_ = harness
    module_spec = importlib.util.find_spec('integrations.tunnel_authorization_cli')
    assert module_spec is not None
    from integrations.tunnel_authorization_cli import main

    args = {
        'task': 'Revisar somente a especificação.',
        'required_capabilities': [], 'max_steps': 1, 'timeout': 20,
        'ecosystem': 'codex', 'spec_id': 'SPEC-935-R1275',
    }
    args_file = tmp_path / 'arguments.json'
    args_file.write_text(encode(args))
    args_file.chmod(0o600)
    argv = ['issue', '--tool', 'ecosystem_run', '--spec-id', 'SPEC-935-R1275',
            '--arguments-file', str(args_file), '--ttl-seconds', '300']
    assert main(argv, policy=session.policy, input_fn=lambda _prompt: 'CANCELAR') == 2
    assert not authfile.exists()


def stat_mode(path):
    return os.stat(path, follow_symlinks=False).st_mode & 0o777
