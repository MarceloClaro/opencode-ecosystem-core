"""CLI local do pacote científico; nenhum subcomando abre rede."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from . import FRAMEWORK_VERSION, MATURITY
from .datasets import DATA_ROOT
from .provenance import load_json_artifact, sha256_file


def _print(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))


def _status() -> dict[str, Any]:
    return {
        "framework_version": FRAMEWORK_VERSION,
        "maturity": dict(MATURITY),
        "domains": ["geospatial", "astronomy", "planetary"],
        "data_root": str(DATA_ROOT),
        "external_validation": False,
        "scientific_validation": False,
        "network_access": "not_used",
        "assessment_hint": "Use 'assess' para recomputar a validação e obter o nível sustentado pela evidência; 'status' é apenas o piso estático.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m marceloclaro.science.cli",
        description="Validação local do framework científico, sem rede.",
    )
    sub = parser.add_subparsers(dest="operation", required=True)
    sub.add_parser("status")
    verify = sub.add_parser("verify")
    verify.add_argument("--output")
    verify.add_argument("--root", help="Raiz alternativa do manifesto e dos dados locais")
    validate = sub.add_parser("validate", help="Validação offline contra referências independentes")
    validate.add_argument("--root", help="Raiz de protocolo, manifesto e referências de validação")
    validate.add_argument("--output")
    assess_parser = sub.add_parser("assess", help="Recomputa evidência e avalia a escada de maturidade")
    assess_parser.add_argument("--root")
    assess_parser.add_argument("--output")
    acquire = sub.add_parser("acquire", help="Aquisição pública explícita; nunca usada pelos testes")
    acquire.add_argument("--root")
    acquire.add_argument("--execute", action="store_true", help="Consentimento obrigatório para abrir rede")
    geotiff = sub.add_parser("geotiff")
    geotiff.add_argument("path")
    fits = sub.add_parser("fits")
    fits.add_argument("path")
    sbdb = sub.add_parser("sbdb")
    sbdb.add_argument("path")
    try:
        args = parser.parse_args(argv)
        if args.operation == "status":
            _print(_status())
            return 0
        if args.operation == "verify":
            from .datasets import validate_reference_datasets
            result = validate_reference_datasets(root=args.root or DATA_ROOT)
            if args.output:
                output = Path(args.output)
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_text(
                    json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8",
                )
            _print(result)
            return 0 if result["status"] == "local_engineering_validated" else 1
        if args.operation in {"validate", "assess"}:
            from .validation import VALIDATION_ROOT
            root = args.root or VALIDATION_ROOT
            if args.operation == "validate":
                from .validation import run_validation
                result = run_validation(root=root)
                success = result["all_gates_passed"] is True and result["protocol_registered"] is True
            else:
                from .maturity import assess
                result = assess(root=root)
                success = result["level"] != "engineering_alpha"
            if args.output:
                output = Path(args.output)
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_text(
                    json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8",
                )
            _print(result)
            return 0 if success else 1
        if args.operation == "acquire":
            from .acquire import run_acquisition
            from .validation import VALIDATION_ROOT, load_protocol, protocol_sha256
            if not args.execute:
                raise PermissionError("Rede recusada: use --execute para autorizar a aquisição pública")
            # O protocolo é sempre o pré-registrado; --root é o destino dos dados.
            protocol = load_protocol(VALIDATION_ROOT)
            result = run_acquisition(
                root=args.root or VALIDATION_ROOT,
                protocol=protocol,
                execute=True,
                protocol_sha256_value=protocol_sha256(VALIDATION_ROOT),
                protocol_source=VALIDATION_ROOT / "protocol.json",
            )
            _print(result)
            return 0
        if args.operation == "geotiff":
            from .geospatial import inspect_geotiff
            result = inspect_geotiff(args.path)
        elif args.operation == "fits":
            from .astronomy import inspect_fits
            result = inspect_fits(args.path)
        elif args.operation == "sbdb":
            from .planetary import validate_sbdb_consistency
            digest = sha256_file(args.path)
            record = load_json_artifact(args.path, digest)
            result = validate_sbdb_consistency(record)
            result["computed_sha256"] = digest
            result["provenance_verified"] = False
        else:
            raise ValueError("Operação desconhecida")
        result["external_validation"] = False
        result["scientific_validation"] = False
        _print(result)
        if args.operation == "sbdb":
            return 0 if result.get("within_tolerance") is True else 1
        return 0
    except (ValueError, OSError, ImportError, RuntimeError, TypeError, KeyError, ArithmeticError) as exc:
        payload = {
            "status": "error",
            "error": str(exc),
            "external_validation": False,
            "scientific_validation": False,
        }
        if getattr(args, "operation", None) == "verify" and getattr(args, "output", None):
            output = Path(args.output)
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                encoding="utf-8",
            )
        _print(payload)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
