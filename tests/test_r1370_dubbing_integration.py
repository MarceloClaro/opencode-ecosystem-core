"""Contratos R1370: recibos humanos, gates reales y superfícies Core."""
import asyncio
import hashlib
import importlib
import json
from pathlib import Path
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def review_api():
    return importlib.import_module('integrations.dubbing_review')


def make_unit():
    return {
        'id': 'U00001', 'source_text': 'Merhaba.',
        'start_source': 0.0, 'end_source': 1.0,
        'start_part': 0.0, 'end_part': 1.0,
        'crosses_boundary': False,
    }


def test_review_receipts_require_confirmation_are_add_only_and_hash_bound(tmp_path):
    api = review_api()
    unit = make_unit()
    subject = api.subject_for(unit, 'source')
    with pytest.raises(ValueError, match='confirmation'):
        api.record_review(tmp_path, 'P0001', unit['id'], 'source', subject,
                          reviewer='operador', evidence='escuta 1', confirmed=False)

    first = api.record_review(tmp_path, 'P0001', unit['id'], 'source', subject,
                              reviewer='operador', evidence='escuta 1', confirmed=True)
    assert first['status'] == 'reviewed'
    assert api.load_review(tmp_path, 'P0001', unit['id'], 'source', subject) == first
    assert api.load_review(tmp_path, 'P0001', unit['id'], 'source',
                           {**subject, 'source_text': 'alterado'}) is None
    with pytest.raises(ValueError, match='already exists'):
        api.record_review(tmp_path, 'P0001', unit['id'], 'source', subject,
                          reviewer='operador', evidence='nota diferente', confirmed=True)
    assert len(list((tmp_path / '.dubbing-reviews' / 'P0001').glob('*.json'))) == 1


def test_review_cli_rejects_non_tty_before_loading_project_subject(monkeypatch):
    api = review_api()
    monkeypatch.setattr(api.sys, 'stdin', type('NoTTY', (), {'isatty': lambda self: False})())
    with pytest.raises(SystemExit):
        api.main(['--root', '/nonexistent', '--part', 'P0001', '--unit', 'U00001',
                  '--stage', 'source'])


class FakeTranslator:
    def __init__(self, model='fixture-A'):
        self.model = model
        self.calls = []

    def metadata(self):
        return {'name': self.model}

    def translate_batch(self, texts, src_lang='tr', tgt_lang='pt'):
        self.calls.append((list(texts), src_lang, tgt_lang))
        return [f'PT-BR:{text}' for text in texts]


def make_parts(tmp_path, *, reviewed=False):
    parts = tmp_path / 'parts'
    parts.mkdir()
    unit = make_unit()
    (parts / 'P0001.json').write_text(json.dumps({
        'part_id': 'P0001', 'units': [unit],
    }))
    if reviewed:
        api = review_api()
        api.record_review(tmp_path, 'P0001', unit['id'], 'source',
                          api.subject_for(unit, 'source'), reviewer='operador',
                          evidence='revisão de origem', confirmed=True)
    return parts


def test_translate_gate_blocks_before_model_call_or_output(tmp_path):
    from integrations import dubbing_translate_batch as translation

    parts = make_parts(tmp_path)
    model = FakeTranslator()
    factory_calls = []
    out = tmp_path / 'translated'
    with pytest.raises(ValueError, match='source_review_pending'):
        translation.translate_parts(parts, lambda: (factory_calls.append(True) or model),
                                    out, review_root=tmp_path)
    assert model.calls == []
    assert factory_calls == []
    assert not out.exists()


def test_translation_cache_binds_model_language_and_ptbr_locale(tmp_path):
    from integrations import dubbing_translate_batch as translation

    parts = make_parts(tmp_path, reviewed=True)
    out = tmp_path / 'translated'
    first = FakeTranslator('fixture-A')
    result = translation.translate_parts(parts, first, out, review_root=tmp_path,
                                         src_lang='tr', tgt_lang='pt',
                                         target_locale='pt-BR')
    row = json.loads((out / 'P0001.json').read_text())
    assert row['target_locale'] == 'pt-BR'
    assert row['translation_key']
    assert result['status'] == 'translated_pending_review'

    factory_calls = []
    def cached_factory():
        factory_calls.append(True)
        return FakeTranslator('fixture-A')
    cached_factory.metadata = lambda: {'name': 'fixture-A'}
    same = translation.translate_parts(parts, cached_factory, out,
                                       review_root=tmp_path, src_lang='tr',
                                       tgt_lang='pt', target_locale='pt-BR')
    assert same['cached'] == 1
    assert factory_calls == []
    changed = FakeTranslator('fixture-B')
    with pytest.raises(ValueError, match='configuration changed'):
        translation.translate_parts(parts, changed, out, review_root=tmp_path,
                                    src_lang='tr', tgt_lang='pt',
                                    target_locale='pt-BR')
    assert changed.calls == []


def test_translation_model_snapshot_fingerprint_changes_with_weights(tmp_path):
    from integrations.video_translation import M2M100Translator

    snapshot = tmp_path / 'model'
    snapshot.mkdir()
    for name, content in {
        'config.json': '{}', 'tokenizer_config.json': '{}',
        'pytorch_model.bin': 'weights-A', 'vocab.json': '{}',
    }.items():
        (snapshot / name).write_text(content)
    first = M2M100Translator.metadata_for_path(snapshot)
    (snapshot / 'pytorch_model.bin').write_text('weights-B')
    second = M2M100Translator.metadata_for_path(snapshot)
    assert first['snapshot_sha256'] != second['snapshot_sha256']


def make_xtts_project(tmp_path):
    root = tmp_path
    run_dir = '.dubbing-batch/test-run'
    batch_dir = root / run_dir
    (batch_dir / 'parts').mkdir(parents=True)
    unit = make_unit()
    (batch_dir / 'parts' / 'P0001.json').write_text(json.dumps({
        'part_id': 'P0001', 'units': [unit],
    }))
    (batch_dir / 'manifest.json').write_text(json.dumps({'part_ids': ['P0001']}))
    (root / '.dubbing-speakers').mkdir()
    (root / '.dubbing-speakers' / 'P0001.json').write_text(json.dumps({
        'units': [{'id': unit['id'], 'cluster': 0, 'blocked': False}],
    }))
    (root / '.dubbing-translation').mkdir()
    (root / '.dubbing-translation' / 'P0001.json').write_text(json.dumps({
        'target_locale': 'pt-BR',
        'units': [{'id': unit['id'], 'translated_text': 'Bom dia.'}],
    }))
    voice_path = root / 'voices' / 'reference.wav'
    voice_path.parent.mkdir()
    voice_path.write_bytes(b'voice-fixture')
    voice_hash = hashlib.sha256(voice_path.read_bytes()).hexdigest()
    (voice_path.parent / 'auto-speakers.json').write_text(json.dumps({
        'characters': {'char_01': {
            'cluster': 0, 'reference': 'voices/reference.wav', 'sha256': voice_hash,
        }},
    }))
    return root, run_dir, unit, voice_hash


def test_xtts_gate_blocks_before_engine_load_or_take_directory(tmp_path, monkeypatch):
    from integrations import dubbing_batch, dubbing_xtts

    root, run_dir, _unit, _voice_hash = make_xtts_project(tmp_path)
    monkeypatch.setattr(dubbing_batch, 'status', lambda _root: {'run_dir': run_dir})

    def forbidden_engine(*_args, **_kwargs):
        raise AssertionError('XTTS model must not be loaded before approval')

    monkeypatch.setattr(dubbing_xtts, 'XttsEngine', forbidden_engine)
    with pytest.raises(ValueError, match='source_review_pending'):
        dubbing_xtts.run_parts(root, snapshot=root / 'model-snapshot')
    assert not (root / '.dubbing-takes').exists()


def test_xtts_gate_allows_only_hash_bound_reviews_and_reuses_one_engine(tmp_path, monkeypatch):
    from integrations import dubbing_batch, dubbing_review, dubbing_xtts, dubbing_synth

    root, run_dir, unit, voice_hash = make_xtts_project(tmp_path)
    monkeypatch.setattr(dubbing_batch, 'status', lambda _root: {'run_dir': run_dir})
    source = dubbing_review.subject_for(unit, 'source')
    translated = dubbing_review.subject_for(
        unit, 'translation', translated_text='Bom dia.', target_locale='pt-BR')
    intent = dubbing_review.subject_for(
        unit, 'intent', translated_text='Bom dia.', character_id='char_01',
        target_locale='pt-BR')
    for stage, subject in [('source', source), ('translation', translated),
                           ('intent', intent)]:
        dubbing_review.record_review(
            root, 'P0001', unit['id'], stage, subject, reviewer='fixture',
            evidence='approved test fixture', confirmed=True)

    constructed = []
    class FakeEngine:
        name = 'test-xtts'
        def __init__(self, _snapshot):
            constructed.append(True)

    synthesized = []
    def fake_synthesize(root_arg, part, voices, engine, params, version):
        synthesized.append((part, voices, engine, params, version))
        return {'part_status': 'tts_batch_pending_review', 'takes': [], 'failures': []}

    monkeypatch.setattr(dubbing_xtts, 'XttsEngine', FakeEngine)
    monkeypatch.setattr(dubbing_synth, 'synthesize_part', fake_synthesize)
    result = dubbing_xtts.run_parts(root, snapshot=root / 'snapshot')
    assert result['parts'] == 1
    assert constructed == [True]
    assert len(synthesized) == 1
    assert synthesized[0][1]['char_01']['integrity_checked'] is True
    assert synthesized[0][1]['char_01']['reference_sha256'] == voice_hash
    cached = dubbing_xtts.run_parts(root, snapshot=root / 'snapshot')
    assert cached['cached'] == 1
    assert len(synthesized) == 1

    translation_path = root / '.dubbing-translation' / 'P0001.json'
    changed_translation = json.loads(translation_path.read_text())
    changed_translation['units'][0]['translated_text'] = 'Oi.'
    translation_path.write_text(json.dumps(changed_translation))
    with pytest.raises(ValueError, match='translation_review_pending'):
        dubbing_xtts.run_parts(root, snapshot=root / 'snapshot')
    assert len(synthesized) == 1


def test_translation_locale_is_in_review_subject_and_tts_gate(tmp_path, monkeypatch):
    from integrations import dubbing_batch, dubbing_review, dubbing_xtts

    root, run_dir, unit, _voice_hash = make_xtts_project(tmp_path)
    monkeypatch.setattr(dubbing_batch, 'status', lambda _root: {'run_dir': run_dir})
    source = dubbing_review.subject_for(unit, 'source')
    translated = dubbing_review.subject_for(
        unit, 'translation', translated_text='Bom dia.', target_locale='pt-BR')
    intent = dubbing_review.subject_for(
        unit, 'intent', translated_text='Bom dia.', character_id='char_01',
        target_locale='pt-BR')
    for stage, subject in [('source', source), ('translation', translated),
                           ('intent', intent)]:
        dubbing_review.record_review(
            root, 'P0001', unit['id'], stage, subject, reviewer='fixture',
            evidence='approved test fixture', confirmed=True)
    translation_path = root / '.dubbing-translation' / 'P0001.json'
    payload = json.loads(translation_path.read_text())
    payload['target_locale'] = 'pt-PT'
    translation_path.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match='target_locale must be pt-BR'):
        dubbing_xtts.run_parts(root, snapshot=root / 'snapshot')


def test_build_config_wires_local_mcp_and_ptbr_harness_command():
    from integrations.opencode_cli import build_config

    config = build_config()
    mcp = config['mcp']['dubbing-local']
    assert mcp['type'] == 'local'
    assert mcp['command'] == ['.venv/bin/python', '-m', 'integrations.dubbing_mcp']
    assert mcp['cwd'] == str(ROOT)
    assert mcp['enabled'] is True
    command = config['command']['dubbing-ptbr']['template']
    for name in ('dubbing-dialogue-director', 'dubbing-voice-continuity',
                 'dubbing-audio-qa', 'dubbing-batch-engineer'):
        assert name in command


def test_mcp_review_status_is_read_only_and_unconfigured_safe():
    from integrations import dubbing_mcp

    server = dubbing_mcp.create_server(allow_unconfigured=True)
    tools = asyncio.run(server.list_tools())
    tool = next(t for t in tools if t.name == 'dubbing_review_status')
    assert tool.annotations.readOnlyHint is True
    assert tool.annotations.destructiveHint is False
    assert 'root' not in tool.inputSchema.get('properties', {})
    answer = asyncio.run(server.call_tool('dubbing_review_status', {'part_id': 'P0001'}))
    assert 'unconfigured' in str(answer)


def test_skill_documents_existing_agents_and_no_unapproved_render():
    skill = (ROOT / '.opencode/skills/dubbing-video-ptbr/SKILL.md').read_text()
    for name in ('dubbing-dialogue-director', 'dubbing-voice-continuity',
                 'dubbing-audio-qa', 'dubbing-batch-engineer'):
        assert name in skill
    assert 'R1367' in skill and 'não' in skill.casefold()
    assert 'SPEC-935-R1370' in skill
