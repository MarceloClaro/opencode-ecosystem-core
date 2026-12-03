"""Entrada rea-video do primário (R1326), sem atalhos para argv upstream."""
from __future__ import annotations

import argparse
import json
from typing import Any, Callable


def run_rea_video_cli(argv: list[str], orchestrator_factory: Callable[..., Any]) -> int:
    parser = argparse.ArgumentParser(prog="marceloclaro rea-video", allow_abbrev=False)
    sub = parser.add_subparsers(dest="operation", required=True)
    sub.add_parser("status", help="presença do CLI, sem executar")
    sub.add_parser("doctor", help="presença de CLI/ffmpeg/ffprobe, sem executar")
    summary = sub.add_parser("summary", help="ler breakdown.json local", allow_abbrev=False)
    summary.add_argument("breakdown")
    decompose = sub.add_parser("decompose", help="análise local com recursos opcionais desativados", allow_abbrev=False)
    decompose.add_argument("video")
    decompose.add_argument("--out", required=True)
    decompose.add_argument("--yes", action="store_true")
    decompose.add_argument("--dry-run", action="store_true")
    decompose.add_argument("--overwrite", action="store_true")
    decompose.add_argument("--lang", choices=("en", "zh"), default="en")
    decompose.add_argument("--timeout", type=float, default=1800, dest="timeout_seconds")
    try:
        request = vars(parser.parse_args(argv))
    except SystemExit as exc:
        return int(exc.code)
    primary = orchestrator_factory(auto_load_agents=False)
    report = primary.rea_video_action(request)
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    if report.get("success") is True:
        return 0
    return 2 if report.get("status") in {"invalid_request", "blocked"} else 1
