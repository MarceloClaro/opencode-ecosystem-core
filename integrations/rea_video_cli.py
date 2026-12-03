# -*- coding: utf-8 -*-
"""Adaptador de análise local para o `rea-video` (R1116/R1326).

O adaptador lê um vídeo local e escreve apenas em um diretório de saída
explicitamente autorizado. Ele **não** instala o rea-video, **não** baixa
modelos e **não** expõe comandos pagos (`remake-run`, `remake-plan`,
`capsule-draft`, `assemble`).

Uso:
    python3 -m integrations.rea_video_cli status
    python3 -m integrations.rea_video_cli doctor
    python3 -m integrations.rea_video_cli decompose clip.mp4 --out out/clip --dry-run
    python3 -m integrations.rea_video_cli decompose clip.mp4 --out out/clip --yes
    python3 -m integrations.rea_video_cli summary out/clip/breakdown.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Sequence

VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
DEFAULT_OUTPUT_ROOTS = (Path.cwd() / "out", Path("/tmp/opencode"))
SAFE_ENV_KEYS = (
    "PATH",
    "LANG",
    "LC_ALL",
    "LC_CTYPE",
    "PYTHONIOENCODING",
)
FORBIDDEN_COMMANDS = {
    "remake-run",
    "remake-plan",
    "capsule-draft",
    "assemble",
    "capsule",
    "remake",
}
FORBIDDEN_EXTRA_ARGS = {"--env-file"}
OFFLINE_FLAGS = (
    "--no-vlm", "--no-whole", "--no-stems", "--no-asr", "--no-ocr",
    "--no-speakers", "--no-survey", "--no-moments", "--no-packaging",
)
MAX_BREAKDOWN_BYTES = 16 * 1024 * 1024
MAX_LOG_BYTES = 4 * 1024 * 1024


class ReaVideoError(RuntimeError):
    """Falha controlada do adaptador."""

    def __init__(self, message: str, *, executed: bool = False):
        super().__init__(message)
        self.executed = executed


class ReaVideoUnavailable(ReaVideoError):
    """O binário rea-video não foi encontrado."""


class ReaVideoBlocked(ReaVideoError):
    """Operação bloqueada por política (pagamento, consentimento ou escopo)."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _verification(scope: str = "local_observation") -> dict[str, Any]:
    return {
        "scope": scope,
        "externally_validated": False,
        "confidence_promoted": False,
    }


def find_cli(explicit: str | Path | None = None) -> Path | None:
    """Localiza o binário: argumento > REA_VIDEO_BIN > PATH."""
    candidates: list[Path] = []
    if explicit is not None:
        candidates.append(Path(explicit).expanduser())
    env_value = os.environ.get("REA_VIDEO_BIN")
    if env_value:
        candidates.append(Path(env_value).expanduser())
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate.resolve()
        raise ReaVideoUnavailable(
            f"binário rea-video inválido ou não executável: {candidate}"
        )
    found = shutil.which("rea-video")
    return Path(found).resolve() if found else None


def status(
    explicit: str | Path | None = None,
    *,
    run_help: bool = False,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """Presença sem executar. ``run_help=True`` é uma sonda opt-in legada."""
    base: dict[str, Any] = {
        "schema": "rea_video.status.v1",
        "available": False,
        "path": None,
        "help_exit_code": None,
        "help_first_line": None,
        "executed": False,
        "verification": _verification("installation_only"),
    }
    try:
        cli = find_cli(explicit)
    except ReaVideoUnavailable as error:
        base["error"] = str(error)
        return base
    if cli is None:
        base["error"] = "rea-video não encontrado no PATH nem em REA_VIDEO_BIN"
        return base

    base["available"] = True
    base["path"] = str(cli)
    if run_help:
        _validate_timeout(timeout)
        try:
            completed = subprocess.run(
                [str(cli), "--help"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=timeout,
                check=False,
                shell=False,
                cwd="/",
                env={key: os.environ[key] for key in SAFE_ENV_KEYS if key in os.environ},
            )
        except (OSError, subprocess.SubprocessError) as error:
            base["executed"] = isinstance(error, subprocess.TimeoutExpired)
            base["error"] = f"falha ao executar --help: {error}"
            return base
        output = (completed.stdout or completed.stderr or "").strip()
        base["executed"] = True
        base["verification"] = _verification()
        base["help_exit_code"] = completed.returncode
        base["help_first_line"] = output.splitlines()[0] if output else None
    return base


def doctor(
    explicit: str | Path | None = None, *, output_root: str | Path | None = None
) -> dict[str, Any]:
    """Confere binário, ffmpeg, ffprobe e escrita no diretório de saída."""
    checks: list[dict[str, Any]] = []
    try:
        cli = find_cli(explicit)
    except ReaVideoUnavailable as error:
        cli = None
        checks.append({"name": "cli", "ok": False, "detail": str(error)})
    else:
        checks.append(
            {
                "name": "cli",
                "ok": cli is not None,
                "detail": str(cli) if cli else "não encontrado",
            }
        )

    for tool in ("ffmpeg", "ffprobe"):
        path = shutil.which(tool)
        checks.append({"name": tool, "ok": path is not None, "detail": path or "não encontrado"})

    root = Path(output_root or Path.cwd() / "out").expanduser()
    if root.exists():
        writable = root.is_dir() and os.access(root, os.W_OK)
        detail = str(root)
    else:
        parent = root.parent
        writable = parent.exists() and os.access(parent, os.W_OK)
        detail = f"{root} (ausente; pai gravável: {parent})"
    checks.append({"name": "output_root", "ok": writable, "detail": detail})

    return {
        "schema": "rea_video.doctor.v1",
        "ok": all(check["ok"] for check in checks),
        "checks": checks,
        "executed": False,
        "verification": _verification("installation_only"),
    }


def _validate_video(path: str | Path) -> Path:
    candidate = Path(path).expanduser()
    if not candidate.is_file():
        raise ReaVideoError(f"vídeo não encontrado: {candidate}")
    if candidate.suffix.lower() not in VIDEO_SUFFIXES:
        raise ReaVideoError(
            f"extensão de vídeo não reconhecida: {candidate.suffix!r} "
            f"(aceitas: {', '.join(sorted(VIDEO_SUFFIXES))})"
        )
    return candidate.resolve()


def _validate_output(path: str | Path, roots: Sequence[str | Path]) -> Path:
    target = Path(path).expanduser().resolve()
    for root in roots:
        root_resolved = Path(root).expanduser().resolve()
        if target == root_resolved or root_resolved in target.parents:
            return target
    raise ReaVideoError(
        f"diretório de saída fora das raízes autorizadas: {target} "
        f"(autorizadas: {', '.join(str(root) for root in roots)})"
    )


def _prepare_output(path: Path, overwrite: bool) -> None:
    if path.exists():
        if not path.is_dir():
            raise ReaVideoError(f"saída existe e não é diretório: {path}")
        if any(path.iterdir()) and not overwrite:
            raise ReaVideoError(
                f"diretório de saída não vazio: {path}; use --overwrite para permitir"
            )
        if overwrite and any(entry.is_symlink() for entry in path.rglob("*")):
            raise ReaVideoError("symlink não permitido no diretório de saída existente")
        return
    path.mkdir(parents=True, exist_ok=True)


def _validate_timeout(timeout: float) -> None:
    try:
        valid = type(timeout) in (int, float) and math.isfinite(timeout) and 0 < timeout <= 1800
    except OverflowError:
        valid = False
    if not valid:
        raise ReaVideoError("timeout deve ser número finito positivo até 1800 segundos")


def _check_cancelled() -> None:
    from integrations.execution_control import ExecutionCancelled, is_cancelled
    if is_cancelled():
        raise ExecutionCancelled("Execução rea-video cancelada")


def _run_local(argv: list[str], runtime: Path, timeout: float) -> subprocess.CompletedProcess:
    """Grupo POSIX, logs limitados e cancelamento cooperativo; não é sandbox."""
    if os.name != "posix":
        raise ReaVideoBlocked("execução rea-video requer limpeza de grupo POSIX")
    _check_cancelled()
    env = {key: os.environ[key] for key in SAFE_ENV_KEYS if key in os.environ}
    for key, name in {
        "HOME": "home", "REA_VIDEO_HOME": "prefs", "XDG_CONFIG_HOME": "config",
        "XDG_CACHE_HOME": "cache", "XDG_DATA_HOME": "data", "TMPDIR": "tmp",
    }.items():
        directory = runtime / name
        directory.mkdir()
        env[key] = str(directory)
    env.update(TMP=env["TMPDIR"], TEMP=env["TMPDIR"], HF_HUB_OFFLINE="1",
               TRANSFORMERS_OFFLINE="1", PYTHONDONTWRITEBYTECODE="1")
    process = None
    with tempfile.TemporaryFile(dir=runtime) as stdout, tempfile.TemporaryFile(dir=runtime) as stderr:
        try:
            process = subprocess.Popen(
                argv, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                shell=False, env=env, cwd=runtime, start_new_session=True,
            )
            deadline = time.monotonic() + timeout
            while True:
                _check_cancelled()
                if any(os.fstat(stream.fileno()).st_size > MAX_LOG_BYTES for stream in (stdout, stderr)):
                    raise ReaVideoError("limite de logs excedido ao executar rea-video", executed=True)
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise ReaVideoError(f"timeout após {timeout}s ao executar rea-video", executed=True)
                try:
                    process.wait(timeout=min(0.05, remaining))
                    break
                except subprocess.TimeoutExpired:
                    continue
        finally:
            if process is not None:
                # Mesmo se o pai já encerrou, seus descendentes não ficam vivos.
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
        tails = []
        for stream in (stdout, stderr):
            size = os.fstat(stream.fileno()).st_size
            if size > MAX_LOG_BYTES:
                raise ReaVideoError("limite de logs excedido ao executar rea-video", executed=True)
            stream.seek(max(0, size - 4000))
            tails.append(stream.read().decode("utf-8", errors="replace"))
    return subprocess.CompletedProcess(argv, process.returncode, *tails)


def _build_argv(
    cli: Path,
    video: Path,
    out: Path,
    *,
    vlm: bool,
    lang: str | None,
    extra_args: Sequence[str] | None,
) -> list[str]:
    argv = [str(cli), "decompose", str(video), "-o", str(out)]
    if vlm:
        raise ReaVideoBlocked("VLM bloqueado: envio de mídia e provedores não estão autorizados")
    if lang is not None and lang not in ("en", "zh"):
        raise ReaVideoError("lang deve ser en ou zh")
    argv.extend(["--lang", lang or "en", *OFFLINE_FLAGS])
    for argument in extra_args or ():
        if argument not in OFFLINE_FLAGS:
            raise ReaVideoBlocked(
                f"argumento bloqueado em extra_args: {argument!r}; somente flags de desativação"
            )
    return argv


def _artifact_inventory(path: Path) -> dict[str, Any]:
    files: dict[str, Any] = {}
    for name in (
        "VIDEO.md",
        "breakdown.json",
        "report.html",
        "report.md",
        "storyboard.jpg",
        "audio.png",
        "capsule_analysis.json",
    ):
        candidate = path / name
        if candidate.is_symlink():
            raise ReaVideoError(f"symlink não permitido no inventário: {candidate}")
        if candidate.is_file():
            files[name] = {
                "bytes": candidate.stat().st_size,
                "sha256": _sha256(candidate),
            }
    counts = {}
    for name in ("shots", "stems"):
        directory = path / name
        if directory.is_symlink():
            raise ReaVideoError(f"symlink não permitido no inventário: {directory}")
        if directory.is_dir() and any(entry.is_symlink() for entry in directory.iterdir()):
            raise ReaVideoError(f"symlink não permitido no inventário: {directory}")
        counts[name] = (
            len([entry for entry in directory.iterdir() if entry.is_file()])
            if directory.is_dir()
            else 0
        )
    return {"files": files, "counts": counts}


def decompose(
    video: str | Path,
    out: str | Path,
    *,
    cli: str | Path | None = None,
    dry_run: bool = False,
    yes: bool = False,
    overwrite: bool = False,
    timeout: float = 1800.0,
    vlm: bool = False,
    lang: str | None = None,
    extra_args: Sequence[str] | None = None,
    allowed_output_roots: Sequence[str | Path] | None = None,
    env_passthrough: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Executa `rea-video decompose` com consentimento e saída autorizada.

    ``dry_run`` não cria diretório nem executa o binário. Sem ``yes``, a
    execução é bloqueada. O adaptador não escreve na entrada; alterações pelo
    executável externo são detectadas pelo hash, não impedidas por sandbox.
    """
    for name, value in (("yes", yes), ("dry_run", dry_run), ("overwrite", overwrite), ("vlm", vlm)):
        if type(value) is not bool:
            raise ReaVideoError(f"{name} deve ser booleano estrito")
    _validate_timeout(timeout)
    if env_passthrough:
        raise ReaVideoBlocked("env_passthrough bloqueado: credenciais e preferências não são herdadas")
    if not dry_run and not yes:
        raise ReaVideoBlocked(
            "decompose exige consentimento explícito (--yes); use --dry-run para revisar"
        )
    _check_cancelled()
    cli_path = find_cli(cli)
    if cli_path is None:
        raise ReaVideoUnavailable(
            "rea-video não encontrado; instale com o operador ou defina REA_VIDEO_BIN"
        )

    video_path = _validate_video(video)
    roots = (
        list(allowed_output_roots)
        if allowed_output_roots is not None
        else [Path.cwd() / "out", Path("/tmp/opencode")]
    )
    out_path = _validate_output(out, roots)
    if video_path.is_relative_to(out_path):
        raise ReaVideoError("vídeo de entrada não pode ficar dentro do diretório de saída")
    argv = _build_argv(
        cli_path, video_path, out_path, vlm=vlm, lang=lang, extra_args=extra_args
    )

    result: dict[str, Any] = {
        "schema": "rea_video.decompose.v1",
        "executed": False,
        "dry_run": dry_run,
        "ok": None,
        "command": argv,
        "out": str(out_path),
        "verification": _verification(),
    }
    if dry_run:
        return result

    _prepare_output(out_path, overwrite)
    result["input_sha256"] = _sha256(video_path)
    try:
        with tempfile.TemporaryDirectory(prefix=".core-rea-video-", dir=out_path) as runtime:
            completed = _run_local(argv, Path(runtime), timeout)
    except OSError as error:
        raise ReaVideoError(f"falha ao executar rea-video: {error}") from error

    try:
        artifacts = _artifact_inventory(out_path)
        input_unchanged = result["input_sha256"] == _sha256(video_path)
    except (ReaVideoError, OSError) as error:
        raise ReaVideoError(str(error), executed=True) from error
    result.update(
        {
            "executed": True,
            "ok": completed.returncode == 0,
            "exit_code": completed.returncode,
            "stdout_tail": (completed.stdout or "")[-4000:],
            "stderr_tail": (completed.stderr or "")[-4000:],
            "artifacts": artifacts,
        }
    )
    if completed.returncode != 0:
        result["error"] = f"rea-video retornou código {completed.returncode}"
    if not input_unchanged:
        result.update(ok=False, error="vídeo de entrada mudou durante a execução")
    if completed.returncode == 0:
        try:
            if "VIDEO.md" not in result["artifacts"]["files"]:
                raise ReaVideoError("pacote incompleto: VIDEO.md ausente")
            result["summary"] = summary(out_path / "breakdown.json")
        except ReaVideoError as error:
            result.update(ok=False, error=str(error))
    return result


def summary(breakdown: str | Path) -> dict[str, Any]:
    """Lê `breakdown.json` e resume shots, tipos e baixa confiança."""
    path = Path(breakdown).expanduser()
    if not path.is_file():
        raise ReaVideoError(f"breakdown não encontrado: {path}")
    if path.is_symlink():
        raise ReaVideoError("symlink não permitido para breakdown")
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_BREAKDOWN_BYTES + 1)
        if len(raw) > MAX_BREAKDOWN_BYTES:
            raise ReaVideoError("breakdown excede limite de tamanho")
        def reject_nonfinite(value: str) -> None:
            raise ValueError(f"constante JSON não finita: {value}")
        data = json.loads(raw.decode("utf-8"), parse_constant=reject_nonfinite)
    except (OSError, ValueError) as error:
        raise ReaVideoError(f"breakdown inválido: {error}") from error

    shots = data.get("shots") if isinstance(data, dict) else None
    if not isinstance(shots, list) or any(not isinstance(shot, dict) for shot in shots):
        raise ReaVideoError("breakdown deve conter shots como lista de objetos")

    types: Counter[str] = Counter()
    low_confidence = 0
    unknown_confidence = 0
    uncertain = 0
    disputed = 0
    for shot in shots:
        base = shot.get("base", {})
        if not isinstance(base, dict):
            raise ReaVideoError("shot.base deve ser objeto")
        shot_type = (
            base.get("label")
            or shot.get("type")
            or shot.get("shot_type")
            or shot.get("visual_type")
            or "unknown"
        )
        types[str(shot_type)] += 1
        confidence = base.get("confidence", shot.get("confidence"))
        numeric = type(confidence) in (int, float) and 0 <= confidence <= 1
        if not numeric:
            unknown_confidence += 1
        if shot.get("low_confidence") is True or (
            numeric and confidence < 0.5
        ):
            low_confidence += 1
        uncertain += bool(base.get("uncertain"))
        disputed += bool(base.get("disputed"))

    return {
        "schema": "rea_video.summary.v1",
        "source": str(path),
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "top_level_keys": sorted(data.keys()) if isinstance(data, dict) else [],
        "shot_count": len(shots),
        "low_confidence_count": low_confidence,
        "unknown_confidence_count": unknown_confidence,
        "uncertain_count": uncertain,
        "disputed_count": disputed,
        "types": dict(sorted(types.items())),
        "verification": _verification(),
    }


def remake_run(*_args: Any, **_kwargs: Any) -> None:
    """Comando pago: bloqueado por política."""
    raise ReaVideoBlocked(
        "remake-run bloqueado: a operação chama provedores pagos e não é exposta "
        "pelo Core. Execute manualmente com autorização e orçamento explícitos."
    )


def _print(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Adaptador somente leitura do rea-video"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    status_parser = sub.add_parser("status", help="estado do binário")
    status_parser.add_argument("--cli")

    doctor_parser = sub.add_parser("doctor", help="checagens de ambiente")
    doctor_parser.add_argument("--cli")
    doctor_parser.add_argument("--output-root")

    decompose_parser = sub.add_parser("decompose", help="analisa um vídeo")
    decompose_parser.add_argument("video")
    decompose_parser.add_argument("--out", required=True)
    decompose_parser.add_argument("--cli")
    decompose_parser.add_argument("--dry-run", action="store_true")
    decompose_parser.add_argument("--yes", action="store_true")
    decompose_parser.add_argument("--overwrite", action="store_true")
    decompose_parser.add_argument("--timeout", type=float, default=1800.0)
    decompose_parser.add_argument("--vlm", action="store_true")
    decompose_parser.add_argument("--lang", choices=("zh", "en"))
    decompose_parser.add_argument("--extra", action="append", default=[])

    summary_parser = sub.add_parser("summary", help="resume breakdown.json")
    summary_parser.add_argument("breakdown")

    remake_parser = sub.add_parser("remake-run", help="bloqueado por política")
    remake_parser.add_argument("args", nargs="*")

    args = parser.parse_args(argv)

    try:
        if args.command == "status":
            result = status(args.cli)
            _print(result)
            return 0 if result["available"] else 1

        if args.command == "doctor":
            result = doctor(args.cli, output_root=args.output_root)
            _print(result)
            return 0 if result["ok"] else 1

        if args.command == "decompose":
            result = decompose(
                    args.video,
                    args.out,
                    cli=args.cli,
                    dry_run=args.dry_run,
                    yes=args.yes,
                    overwrite=args.overwrite,
                    timeout=args.timeout,
                    vlm=args.vlm,
                    lang=args.lang,
                    extra_args=args.extra,
                )
            _print(result)
            return 0 if result["dry_run"] or result["ok"] else 1

        if args.command == "summary":
            _print(summary(args.breakdown))
            return 0

        if args.command == "remake-run":
            remake_run()
            return 0
    except ReaVideoBlocked as error:
        _print({"ok": False, "blocked": True, "error": str(error), "executed": error.executed,
                "verification": _verification()})
        return 2
    except ReaVideoError as error:
        _print({"ok": False, "error": str(error), "executed": error.executed,
                "verification": _verification()})
        return 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
