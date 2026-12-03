"""R1327: gate técnico e editorial do Reels sobre qubits, sem rede."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path('/tmp/opencode/qubit-reels-r1327')
ASSETS = ROOT / 'assets'
MP4 = ROOT / 'entrega' / 'qubit_reels_1080x1920.mp4'
SRT = ROOT / 'qubit_reels_ptbr.srt'
QA = ROOT / 'qa.json'


def _text(path: Path) -> str:
    try:
        return path.read_text(encoding='utf-8')
    except (OSError, UnicodeError):
        return ''


def _json(path: Path) -> dict:
    text = _text(path)
    try:
        value = json.loads(text) if text else {}
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def _probe() -> dict:
    exe = shutil.which('ffprobe')
    if not exe or not MP4.is_file():
        return {}
    try:
        done = subprocess.run(
            [exe, '-v', 'error', '-print_format', 'json',
             '-show_format', '-show_streams', str(MP4)],
            capture_output=True, text=True, timeout=60, check=False,
        )
        return json.loads(done.stdout) if done.returncode == 0 and done.stdout else {}
    except (OSError, ValueError, subprocess.SubprocessError):
        return {}


class TestBrief:
    def test_direction_and_scene_map_are_explicit(self):
        brief = _text(ROOT / 'brief.md')
        scenes = _text(ROOT / 'scene_map.md')
        for term in ('Público', 'Mensagem', '9:16', 'PT-BR', 'sem voz'):
            assert term.lower() in brief.lower(), f'ficha incompleta: {term}'
        for term in ('superposição', 'medição', 'emaranhamento', '0 e 1'):
            assert term.lower() in scenes.lower(), f'mapa incompleto: {term}'


class TestAssets:
    def test_six_hashes_assets_exist_and_are_intact(self):
        manifest = _json(ASSETS / 'manifest.json')
        items = manifest.get('images', [])
        assert len(items) == 6, 'esperadas seis imagens de cena'
        for item in items:
            path = ASSETS / item['file']
            assert path.is_file(), f'imagem ausente: {item["file"]}'
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            assert digest == item['sha256'], f'hash divergente: {item["file"]}'
            assert item['width'] == 1080 and item['height'] == 1920


class TestMp4:
    def test_vertical_h264_aac_within_duration(self):
        data = _probe()
        streams = data.get('streams', [])
        video = [s for s in streams if s.get('codec_type') == 'video']
        audio = [s for s in streams if s.get('codec_type') == 'audio']
        assert video, 'sem trilha de vídeo'
        assert audio, 'sem trilha de áudio'
        assert video[0].get('width') == 1080, f'largura={video[0].get("width")}'
        assert video[0].get('height') == 1920, f'altura={video[0].get("height")}'
        assert video[0].get('codec_name') == 'h264', video[0].get('codec_name')
        assert audio[0].get('codec_name') == 'aac', audio[0].get('codec_name')
        duration = float(data.get('format', {}).get('duration') or 0)
        assert 45 <= duration <= 60, f'duração={duration}'


class TestCaptions:
    def test_portuguese_captions_are_accurate_and_complete(self):
        srt = _text(SRT)
        assert srt.strip(), 'legenda ausente'
        for term in ('qubit', 'superposição', 'medi', 'emaranhado', 'computador quântico'):
            assert term.lower() in srt.lower(), f'conceito ausente: {term}'
        for forbidden in ('0 e 1 ao mesmo tempo', 'mais rápido que a luz para enviar',
                          'energia livre', 'curar'):
            assert forbidden.lower() not in srt.lower(), f'afirmação proibida: {forbidden}'


class TestQa:
    def test_technical_qa_report_is_within_limits(self):
        report = _json(QA)
        assert report, 'relatório de QA ausente'
        assert report.get('black_max_seconds', 99) <= 2.0
        assert report.get('silence_max_seconds', 99) <= 3.0
        lufs = float(report.get('integrated_lufs', -99))
        assert -18.0 <= lufs <= -10.0, f'LUFS={lufs}'
        assert float(report.get('true_peak_dbfs', 99)) <= -1.0
        assert int(report.get('frames_sampled', 0)) >= 5
        assert report.get('visually_reviewed_by_human') is False
