"""Fachada fechada R1326, compartilhada pelo primário, CLI e MCP.

Nenhuma operação instala upstream. Apenas decompose autorizado inicia processo.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from integrations import rea_video_cli as adapter


FIELDS = {
    "status": {"operation"},
    "doctor": {"operation"},
    "summary": {"operation", "breakdown"},
    "decompose": {"operation", "video", "out", "yes", "dry_run", "overwrite", "lang", "timeout_seconds"},
}


def validate_config(config: Any) -> dict[str, Any]:
    if not isinstance(config, dict):
        raise ValueError("config deve ser objeto")
    operation = config.get("operation")
    if not isinstance(operation, str) or operation not in FIELDS:
        raise ValueError("operation deve ser status, doctor, summary ou decompose")
    if set(config) - FIELDS[operation]:
        raise ValueError("campos desconhecidos ou não permitidos nesta operação")
    for key in ({"summary": ("breakdown",), "decompose": ("video", "out")}.get(operation, ())):
        value = config.get(key)
        if (not isinstance(value, str) or not value.strip() or len(value) > 4096
                or any(ord(c) < 32 for c in value) or "://" in value):
            raise ValueError(f"{key} deve ser caminho local não vazio")
    if operation == "decompose":
        for key in ("yes", "dry_run", "overwrite"):
            if key in config and type(config[key]) is not bool:
                raise ValueError(f"{key} deve ser booleano estrito")
        if "lang" in config and config["lang"] not in ("en", "zh"):
            raise ValueError("lang deve ser en ou zh")
        try:
            adapter._validate_timeout(config.get("timeout_seconds", 1800))
        except adapter.ReaVideoError as exc:
            raise ValueError(str(exc)) from exc
    return dict(config)


class ReaVideoService:
    """Não aceita argv livre, executável, raízes ou ambiente vindos do MCP."""

    def action(self, config: Any) -> dict[str, Any]:
        report: dict[str, Any] = {
            "schema": "core.rea_video.v1", "success": False, "executed": False,
            "status": "invalid_request", "response": None,
            "verification": adapter._verification(),
        }
        try:
            request = validate_config(config)
        except ValueError as exc:
            return {**report, "error": str(exc)}
        operation = request["operation"]
        report["operation"] = operation
        manifest = json.loads(Path(__file__).with_name("rea_video_source.json").read_text(encoding="utf-8"))
        report["provenance"] = {
            "repository": manifest["repository"], "inspected_commit": manifest["commit"],
            "license": manifest["license"], "runtime_commit": None,
            "limitation": "Commit da inspeção documental; não identifica o executável instalado.",
        }
        try:
            if operation == "status":
                response = adapter.status(run_help=False)
                status = "completed" if response["available"] else "unavailable"
            elif operation == "doctor":
                response = adapter.doctor()
                status = "completed" if response["ok"] else "unavailable"
            elif operation == "summary":
                response = adapter.summary(request["breakdown"])
                status = "completed"
            else:
                response = adapter.decompose(
                    request["video"], request["out"], yes=request.get("yes", False),
                    dry_run=request.get("dry_run", False), overwrite=request.get("overwrite", False),
                    timeout=request.get("timeout_seconds", 1800), lang=request.get("lang", "en"),
                )
                status = "planned" if response["dry_run"] else ("completed" if response["ok"] else "failed")
            report.update(status=status, success=status in {"completed", "planned"},
                          executed=response.get("executed", False), response=response,
                          verification=response["verification"])
            if not report["success"]:
                report["error"] = response.get("error", "Ambiente indisponível ou execução incompleta")
        except adapter.ReaVideoBlocked as exc:
            report.update(status="blocked", error=str(exc), executed=getattr(exc, "executed", False))
        except adapter.ReaVideoUnavailable as exc:
            report.update(status="unavailable", error=str(exc))
        except (adapter.ReaVideoError, OSError) as exc:
            report.update(status="failed", error=str(exc), executed=getattr(exc, "executed", False))
        return report
