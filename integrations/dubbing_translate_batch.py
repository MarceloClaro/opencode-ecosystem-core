"""R1045: tradução local em lote dos unidades preparadas.

Não sintetiza, não aprova tradução e não sobrescreve resultado existente.
Cache vinculado ao texto de origem; mudança de fonte bloqueia a retomada.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

from integrations import dubbing_batch, dubbing_review

VERSION = 'R1045-translate-1'


def _digest(value):
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True,
                         separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def _validate_batch(size):
    if type(size) is not int or isinstance(size, bool) or not 1 <= size <= 64:
        raise ValueError('batch_size must be integer in [1, 64]')


def translation_key(source_sha256, source_language, target_language,
                    target_locale, model):
    """Cache identity includes content, language pair, locale, model and code."""
    return _digest({'source_sha256': source_sha256,
                    'source_language': source_language,
                    'target_language': target_language,
                    'target_locale': target_locale,
                    'model': model, 'version': VERSION})


def _units(document):
    units = document.get('units')
    if not isinstance(units, list):
        raise ValueError('units list required')
    clean = []
    for unit in units:
        text = unit.get('source_text')
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f'{unit.get("id")}: empty source text')
        start, end = unit.get('start_part'), unit.get('end_part')
        if (isinstance(start, bool) or isinstance(end, bool)
                or not isinstance(start, (int, float)) or not isinstance(end, (int, float))
                or not math.isfinite(start) or not math.isfinite(end) or end <= start):
            raise ValueError(f'{unit.get("id")}: invalid timing')
        clean.append({'id': unit.get('id'), 'source_text': text.strip(),
                      'start_part': float(start), 'end_part': float(end),
                      'start_source': unit.get('start_source'),
                      'end_source': unit.get('end_source'),
                      'crosses_boundary': unit.get('crosses_boundary')})
    return clean


def translate_parts(parts_dir, translator, out_dir, *, batch_size=8,
                    src_lang='tr', tgt_lang='pt', target_locale='pt-BR',
                    review_root=None, limit=0):
    _validate_batch(batch_size)
    if type(limit) is not int or isinstance(limit, bool) or limit < 0:
        raise ValueError('limit must be a nonnegative integer')
    parts_dir = Path(parts_dir)
    out_dir = Path(out_dir)
    review_root = Path(review_root) if review_root is not None else parts_dir.parent
    if not isinstance(target_locale, str) or not target_locale.strip() or len(target_locale) > 40:
        raise ValueError('target_locale required (for example pt-BR)')
    target_locale = target_locale.strip()
    for label, value in (('src_lang', src_lang), ('tgt_lang', tgt_lang)):
        if not isinstance(value, str) or not value.strip() or len(value) > 32:
            raise ValueError(f'{label} required')
    files = sorted(parts_dir.glob('*.json'))
    files = files[:limit] if limit else files
    if not files:
        raise ValueError('no prepared parts')
    prepared = []
    for path in files:
        document = json.loads(path.read_text())
        pid = document.get('part_id') or path.stem
        units = _units(document)
        reviewed = dubbing_review.attach_source_reviews(review_root, pid, units)
        verdict = dubbing_batch.preflight('translate', {'units': reviewed})
        if verdict.get('allow') is not True:
            raise ValueError('hook blocked: ' + ','.join(verdict.get('blockers', [])))
        prepared.append((pid, units, reviewed))

    # A factory keeps model loading behind a successful preflight for every
    # prepared part. The command-line entrypoint passes a factory, not an
    # already-loaded translation model. A metadata provider allows a complete
    # verified cache hit to skip model construction entirely.
    factory = callable(translator) and not hasattr(translator, 'translate_batch')
    metadata_provider = getattr(translator, 'metadata', None)
    model_meta = metadata_provider() if callable(metadata_provider) else None
    if not factory and model_meta is None:
        model_meta = {}

    def plans_for(meta):
        plans = []
        for pid, units, reviewed in prepared:
            source_sha = _digest(units)
            key = translation_key(source_sha, src_lang, tgt_lang,
                                  target_locale, meta)
            target = out_dir / f'{pid}.json'
            cached_result = target.exists()
            if cached_result:
                old = json.loads(target.read_text())
                if old.get('translation_key') != key:
                    raise ValueError(
                        f'{pid}: translation configuration changed; refusing cached result')
            plans.append((pid, units, reviewed, source_sha, key, target, cached_result))
        return plans

    plans = plans_for(model_meta) if model_meta is not None else None
    needs_translation = plans is None or any(not row[-1] for row in plans)
    if factory and needs_translation:
        translator = translator()
        if not hasattr(translator, 'translate_batch'):
            raise ValueError('translator.translate_batch required')
        if model_meta is None:
            model_meta = translator.metadata() if hasattr(translator, 'metadata') else {}
            plans = plans_for(model_meta)
    elif factory and not needs_translation:
        # There are no model calls to make. Do not construct/load the model.
        pass
    elif not hasattr(translator, 'translate_batch'):
        raise ValueError('translator.translate_batch required')
    if plans is None:
        plans = plans_for(model_meta)
    if needs_translation:
        out_dir.mkdir(parents=True, exist_ok=True)
    parts = cached = units_count = 0
    for pid, units, reviewed, source_sha, key, target, cached_result in plans:
        if cached_result:
            cached += 1
            continue

        def execute_translation():
            translated = []
            for offset in range(0, len(units), batch_size):
                batch_rows = reviewed[offset:offset + batch_size]
                texts = [unit['source_text'] for unit in batch_rows]
                result = translator.translate_batch(texts, src_lang=src_lang,
                                                    tgt_lang=tgt_lang)
                if not isinstance(result, (list, tuple)) or len(result) != len(batch_rows):
                    raise ValueError(f'{pid}: translator count mismatch')
                for unit, text in zip(batch_rows, result):
                    if not isinstance(text, str) or not text.strip():
                        raise ValueError(f'{pid}: empty translation for {unit["id"]}')
                    translated.append({**unit, 'translated_text': text.strip()})
            payload = {'schema_version': 1, 'version': VERSION, 'part_id': pid,
                       'source_sha256': source_sha, 'translation_key': key,
                       'source_language': src_lang, 'target_language': tgt_lang,
                       'target_locale': target_locale.strip(), 'model': model_meta,
                       'status': 'machine_translation_pending_review',
                       'translation_verified': False, 'units': translated,
                       'limitations': [
                           'machine translation; names, idioms, gender and humor may be wrong',
                           'language code does not guarantee Brazilian Portuguese style',
                           'native-speaker review required before TTS']}
            with target.open('x', encoding='utf-8') as stream:
                stream.write(json.dumps(payload, ensure_ascii=False, indent=2,
                                        allow_nan=False) + '\n')
            return payload

        dubbing_batch.guarded('translate', {'units': reviewed}, execute_translation)
        parts += 1
        units_count += len(units)
        print(json.dumps({'part_id': pid, 'units': len(units)}), flush=True)
    return {'status': 'translated_pending_review', 'parts': parts,
            'cached': cached, 'units': units_count, 'out_dir': str(out_dir)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True)
    parser.add_argument('--model-dir', required=True)
    parser.add_argument('--out-dir', default='.dubbing-translation')
    parser.add_argument('--batch-size', type=int, default=8)
    parser.add_argument('--src-lang', default='tr')
    parser.add_argument('--tgt-lang', default='pt')
    parser.add_argument('--target-locale', default='pt-BR')
    parser.add_argument('--limit', type=int, default=0)
    args = parser.parse_args(argv)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from integrations import dubbing_batch
    from integrations.video_translation import M2M100Translator

    root = Path(args.root)
    status = dubbing_batch.status(root)
    parts_dir = dubbing_batch.confined_path(root, status['run_dir'] + '/parts')
    out = dubbing_batch.confined_path(root, args.out_dir)
    model_meta_cache = {}

    def translator_metadata():
        if 'metadata' not in model_meta_cache:
            model_meta_cache['metadata'] = M2M100Translator.metadata_for_path(
                args.model_dir, cpu_threads=4)
        return model_meta_cache['metadata']

    def translator_factory():
        metadata = translator_metadata()
        return M2M100Translator(
            args.model_dir, cpu_threads=4,
            expected_snapshot_sha256=metadata['snapshot_sha256'])

    translator_factory.metadata = translator_metadata
    result = translate_parts(parts_dir, translator_factory, out,
                             batch_size=args.batch_size, src_lang=args.src_lang,
                             tgt_lang=args.tgt_lang, target_locale=args.target_locale,
                             review_root=root, limit=args.limit)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
