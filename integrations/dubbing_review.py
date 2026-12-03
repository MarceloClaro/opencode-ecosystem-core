"""R1370: recibos locais add-only pelo fluxo e vinculados a revisões humanas.

Os recibos são declarações locais, não identidade criptográfica nem prova de
escuta. A gravação por CLI exige TTY e confirmação; nenhum agente/MCP escreve
aprovações. Revisões ficam fora do snapshot hash-sealed de preparação.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

from integrations import dubbing_batch as batch

VERSION = 'R1370-review-1'
STAGES = {'source', 'translation', 'intent'}
HEX = re.compile(r'[0-9a-f]{64}')


def subject_for(unit, stage, *, translated_text=None, character_id=None,
                target_locale=None):
    if not isinstance(unit, dict):
        raise ValueError('unit object required')
    if stage not in STAGES:
        raise ValueError('unsupported review stage')
    source = {key: unit.get(key) for key in
              ('source_text', 'start_source', 'end_source')}
    if not isinstance(source['source_text'], str) or not source['source_text'].strip():
        raise ValueError('source text required for review subject')
    if source['start_source'] is None or source['end_source'] is None:
        raise ValueError('source timing required for review subject')
    if stage == 'source':
        return source
    text = translated_text if translated_text is not None else unit.get('translated_text')
    if not isinstance(text, str) or not text.strip():
        raise ValueError('translated text required for review subject')
    if (not isinstance(target_locale, str) or not target_locale.strip()
            or len(target_locale) > 40):
        raise ValueError('target locale required for translation review')
    target = {**source, 'translated_text': text.strip(),
              'target_locale': target_locale.strip()}
    if stage == 'translation':
        return target
    if not isinstance(character_id, str) or not batch.ID.fullmatch(character_id):
        raise ValueError('resolved character required for intent review')
    return {**target, 'character_id': character_id}


def _review_path(root, part_id, unit_id, stage, subject_sha256):
    if not isinstance(part_id, str) or not batch.ID.fullmatch(part_id):
        raise ValueError('invalid part ID')
    if not isinstance(unit_id, str) or not batch.ID.fullmatch(unit_id):
        raise ValueError('invalid unit ID')
    if stage not in STAGES or not isinstance(subject_sha256, str) or not HEX.fullmatch(subject_sha256):
        raise ValueError('invalid review stage or subject digest')
    return batch.confined_path(
        root, f'.dubbing-reviews/{part_id}/{unit_id}.{stage}.{subject_sha256}.json')


def load_review(root, part_id, unit_id, stage, subject):
    subject_sha256 = batch.digest(subject)
    path = _review_path(root, part_id, unit_id, stage, subject_sha256)
    if not path.exists():
        return None
    record = batch.read_json(path)
    if (record.get('version') != VERSION or record.get('part_id') != part_id
            or record.get('unit_id') != unit_id or record.get('stage') != stage
            or record.get('status') != 'reviewed'
            or not isinstance(record.get('reviewer'), str)
            or not isinstance(record.get('evidence'), str)
            or not batch.review_bound(record, subject)):
        raise ValueError('review receipt integrity mismatch')
    return record


def record_review(root, part_id, unit_id, stage, subject, *, reviewer, evidence,
                  confirmed=False):
    if confirmed is not True:
        raise ValueError('explicit human confirmation is required')
    if not isinstance(reviewer, str) or not reviewer.strip() or len(reviewer) > 160:
        raise ValueError('reviewer label required (max 160 characters)')
    if not isinstance(evidence, str) or not evidence.strip() or len(evidence) > 1000:
        raise ValueError('concise evidence note required (max 1000 characters)')
    subject_sha256 = batch.digest(subject)
    path = _review_path(root, part_id, unit_id, stage, subject_sha256)
    record = {
        'version': VERSION, 'part_id': part_id, 'unit_id': unit_id,
        'stage': stage, 'status': 'reviewed',
        'reviewer': reviewer.strip(), 'evidence': evidence.strip(),
        'subject_sha256': subject_sha256,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        old = batch.read_json(path)
        if old == record:
            return old
        raise ValueError('review already exists for this exact subject')
    batch.write_new(path, record)
    return record


def _project_subject(root, part_id, unit_id, stage):
    status = batch.status(root)
    part_path = batch.confined_path(root, f'{status["run_dir"]}/parts/{part_id}.json')
    part = batch.read_json(part_path)
    source_unit = next((u for u in part.get('units', []) if u.get('id') == unit_id), None)
    if source_unit is None:
        raise ValueError('unit is not present in the verified source snapshot')
    if stage == 'source':
        return subject_for(source_unit, 'source')

    translated_path = batch.confined_path(root, f'.dubbing-translation/{part_id}.json')
    translated_doc = batch.read_json(translated_path)
    translated = next((u for u in translated_doc.get('units', [])
                       if u.get('id') == unit_id), None)
    if translated is None:
        raise ValueError('translation unit not found')
    if stage == 'translation':
        return subject_for(source_unit, stage,
                           translated_text=translated.get('translated_text'),
                           target_locale=translated_doc.get('target_locale'))

    assignment_path = batch.confined_path(root, f'.dubbing-speakers/{part_id}.json')
    assignment_doc = batch.read_json(assignment_path)
    assigned = next((u for u in assignment_doc.get('units', [])
                     if u.get('id') == unit_id), None)
    if not isinstance(assigned, dict) or assigned.get('blocked'):
        raise ValueError('unblocked speaker assignment required for intent review')
    registry = batch.read_json(batch.confined_path(root, 'voices/auto-speakers.json'))
    character_id = next((cid for cid, record in registry.get('characters', {}).items()
                         if record.get('cluster') == assigned.get('cluster')), None)
    return subject_for(source_unit, stage,
                       translated_text=translated.get('translated_text'),
                       character_id=character_id,
                       target_locale=translated_doc.get('target_locale'))


def attach_source_reviews(root, part_id, units):
    result = []
    for unit in units:
        row = dict(unit)
        row['source_review'] = load_review(
            root, part_id, row.get('id'), 'source', subject_for(row, 'source'))
        result.append(row)
    return result


def attach_tts_reviews(root, part_id, source_units, translation_units, assignment,
                       registry, *, target_locale):
    assigned = {row.get('id'): row for row in assignment.get('units', [])}
    cluster_to_character = {
        rec.get('cluster'): cid for cid, rec in registry.get('characters', {}).items()
        if type(rec.get('cluster')) is int
    }
    source_by_id = {row.get('id'): row for row in source_units}
    translated = []
    for translation in translation_units:
        uid = translation.get('id')
        source = source_by_id.get(uid)
        if source is None:
            raise ValueError(f'{uid}: source unit missing for review binding')
        row = {**translation}
        row['target_locale'] = target_locale
        source_subject = subject_for(source, 'source')
        row['source_review'] = load_review(root, part_id, uid, 'source', source_subject)
        translation_subject = subject_for(
            source, 'translation', translated_text=row.get('translated_text'),
            target_locale=target_locale)
        row['translation_review'] = load_review(
            root, part_id, uid, 'translation', translation_subject)
        assignment_row = assigned.get(uid)
        character_id = None
        if isinstance(assignment_row, dict) and not assignment_row.get('blocked'):
            character_id = cluster_to_character.get(assignment_row.get('cluster'))
        if character_id is not None:
            intent_subject = subject_for(
                source, 'intent', translated_text=row.get('translated_text'),
                character_id=character_id, target_locale=target_locale)
            row['intent_review'] = load_review(
                root, part_id, uid, 'intent', intent_subject)
        else:
            row['intent_review'] = None
        translated.append(row)
    return translated


def _character_ids(assignment, registry):
    assigned = {row.get('id'): row for row in assignment.get('units', [])}
    cluster_to_character = {
        rec.get('cluster'): cid for cid, rec in registry.get('characters', {}).items()
        if type(rec.get('cluster')) is int
    }
    result = {}
    for uid, row in assigned.items():
        if isinstance(row, dict) and not row.get('blocked'):
            result[uid] = cluster_to_character.get(row.get('cluster'))
    return result


def review_status(root, part_id):
    if not isinstance(part_id, str) or not batch.ID.fullmatch(part_id):
        raise ValueError('invalid part ID')
    status = batch.status(root)
    part = batch.read_json(batch.confined_path(
        root, f'{status["run_dir"]}/parts/{part_id}.json'))
    source_units = part.get('units', [])
    result = {'part_id': part_id, 'total_units': len(source_units),
              'source_reviewed': 0, 'translation_reviewed': 0,
              'intent_reviewed': 0, 'translation_available': False,
              'status': 'review_pending'}
    for unit in source_units:
        subject = subject_for(unit, 'source')
        if load_review(root, part_id, unit.get('id'), 'source', subject):
            result['source_reviewed'] += 1
    translation_path = batch.confined_path(root, f'.dubbing-translation/{part_id}.json')
    if translation_path.is_file():
        result['translation_available'] = True
        translation_doc = batch.read_json(translation_path)
        assignment_path = batch.confined_path(root, f'.dubbing-speakers/{part_id}.json')
        registry_path = batch.confined_path(root, 'voices/auto-speakers.json')
        assignment = batch.read_json(assignment_path) if assignment_path.is_file() else {'units': []}
        registry = batch.read_json(registry_path) if registry_path.is_file() else {'characters': {}}
        characters = _character_ids(assignment, registry)
        source_by_id = {u.get('id'): u for u in source_units}
        for row in translation_doc.get('units', []):
            source = source_by_id.get(row.get('id'))
            if source is None:
                continue
            target = subject_for(source, 'translation',
                                 translated_text=row.get('translated_text'),
                                 target_locale=translation_doc.get('target_locale'))
            if load_review(root, part_id, row.get('id'), 'translation', target):
                result['translation_reviewed'] += 1
            character = characters.get(row.get('id'))
            if character is not None:
                intent = subject_for(source, 'intent',
                                     translated_text=row.get('translated_text'),
                                     character_id=character,
                                     target_locale=translation_doc.get('target_locale'))
                if load_review(root, part_id, row.get('id'), 'intent', intent):
                    result['intent_reviewed'] += 1
    if result['total_units'] and result['source_reviewed'] == result['total_units']:
        result['status'] = 'source_reviewed'
    if (result['total_units'] and result['source_reviewed'] == result['total_units']
            and result['translation_available']
            and result['translation_reviewed'] == result['total_units']
            and result['intent_reviewed'] == result['total_units']):
        result['status'] = 'text_and_intent_reviewed'
    result['declaration_limit'] = 'local reviewer label/evidence; identity and listening not cryptographically verified'
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True)
    parser.add_argument('--part', required=True)
    parser.add_argument('--unit', required=True)
    parser.add_argument('--stage', choices=sorted(STAGES), required=True)
    parser.add_argument('--reviewer')
    parser.add_argument('--evidence')
    args = parser.parse_args(argv)
    if not sys.stdin.isatty():
        parser.error('interactive TTY required; agents/MCP cannot record approvals')
    subject = _project_subject(args.root, args.part, args.unit, args.stage)
    print('Objeto sujeito à revisão:')
    print(json.dumps(subject, ensure_ascii=False, indent=2))
    answer = input('Você revisou pessoalmente este item? [s/N] ').strip().casefold()
    if answer not in {'s', 'sim', 'y', 'yes'}:
        print('Revisão não registrada.', file=sys.stderr)
        return 2
    reviewer = args.reviewer or input('Identificação declarada do revisor: ').strip()
    evidence = args.evidence or input('Nota/evidência da revisão: ').strip()
    record = record_review(args.root, args.part, args.unit, args.stage, subject,
                           reviewer=reviewer, evidence=evidence, confirmed=True)
    print(json.dumps({'status': 'reviewed', 'subject_sha256': record['subject_sha256'],
                      'part_id': args.part, 'unit_id': args.unit,
                      'stage': args.stage}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
