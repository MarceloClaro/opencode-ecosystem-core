"""Núcleo científico opcional do Core.

A versão 0.2.0 adiciona validação offline contra referências independentes.
O piso estático continua engineering_alpha; `assess` recomputa a evidência e
pode atingir engineering_beta. Nenhum nível declara certificação emitida pelo
Core, validação científica externa ou prontidão para produção.
"""

from types import MappingProxyType

FRAMEWORK_VERSION = "0.2.0"
MATURITY = MappingProxyType({
    "level": "engineering_alpha",
    "production_ready": False,
    "scientific_validation": False,
    "external_validation": False,
    "scope": "local_engineering_validation",
})

__all__ = ["FRAMEWORK_VERSION", "MATURITY"]
