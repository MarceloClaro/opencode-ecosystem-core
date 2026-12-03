"""Núcleo científico opcional do Core.

A versão 0.1.0 oferece validação de engenharia local. Não é uma afirmação de
maturidade científica, validação observacional ou prontidão para produção.
"""

from types import MappingProxyType

FRAMEWORK_VERSION = "0.1.0"
MATURITY = MappingProxyType({
    "level": "engineering_alpha",
    "production_ready": False,
    "scientific_validation": False,
    "external_validation": False,
    "scope": "local_engineering_validation",
})

__all__ = ["FRAMEWORK_VERSION", "MATURITY"]
