from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from PIL import Image

from integrations.core_intro_gif_r1470 import (
    GIF_HEIGHT,
    GIF_WIDTH,
    HEIGHT,
    TOTAL_FRAMES,
    WIDTH,
    render_frame,
)

ROOT = Path(__file__).resolve().parent.parent
GIF = ROOT / "docs/core-intro.gif"
MP4 = ROOT / "docs/core-intro.mp4"
README = ROOT / "README.md"

OPENCODE_JSON_SHA = "1c055dea8d2c1906799775145c04a142f8763acb1362822075ed142cb5d583d8"
ACTIVATED_JSON_SHA = "f88eff64f56910b35ec0bf461b6c846d1bb3062cc60dd14fda42dcf820a6cbd4"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_gif_animado_valido() -> None:
    assert GIF.is_file()
    assert GIF.stat().st_size <= 8_000_000
    with Image.open(GIF) as image:
        assert image.format == "GIF"
        assert image.size == (GIF_WIDTH, GIF_HEIGHT) == (800, 450)
        assert image.n_frames == 368
        assert image.info.get("loop") == 0


@pytest.mark.skipif(shutil.which("ffprobe") is None, reason="ffprobe indisponível")
def test_mp4_video_valido() -> None:
    assert MP4.is_file()
    output = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=codec_name,width,height,nb_frames,r_frame_rate",
         "-of", "json", str(MP4)],
        capture_output=True, text=True, check=True,
    ).stdout
    stream = json.loads(output)["streams"][0]
    assert stream["codec_name"] == "h264"
    assert (stream["width"], stream["height"]) == (WIDTH, HEIGHT)
    assert stream["nb_frames"] == "552"
    assert stream["r_frame_rate"] == "12/1"


def test_readme_referencia_gif_e_novos_pacotes() -> None:
    text = README.read_text(encoding="utf-8")
    match = re.search(r'<img src="docs/core-intro\.gif"[^>]*>', text)
    assert match, "README sem o GIF do Core"
    assert "alt=" in match.group(0)
    assert "youtube-agent-skill" in text
    assert "drama-skills" in text


def test_render_frame_deterministico() -> None:
    first = render_frame(40)
    second = render_frame(40)
    assert first.size == (WIDTH, HEIGHT)
    assert first.mode == "RGB"
    assert first.tobytes() == second.tobytes()


def test_configuracao_inalterada() -> None:
    assert sha256(ROOT / "opencode.json") == OPENCODE_JSON_SHA
    assert sha256(ROOT / "federation/activated.json") == ACTIVATED_JSON_SHA
