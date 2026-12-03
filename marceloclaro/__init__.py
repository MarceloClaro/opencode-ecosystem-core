# -*- coding: utf-8 -*-
"""
Pacote marceloclaro — Orquestrador central do OpenCode Ecosystem Core.

O orquestrador é carregado somente quando solicitado. Isso permite que
subpacotes científicos opcionais sejam usados sem importar toda a cadeia de
dependências do orquestrador.
"""

__version__ = "1.0.0"
__all__ = ["MarceloClaroOrchestrator"]


def __getattr__(name: str):
    if name == "MarceloClaroOrchestrator":
        from .orchestrator import MarceloClaroOrchestrator
        return MarceloClaroOrchestrator
    raise AttributeError(name)
