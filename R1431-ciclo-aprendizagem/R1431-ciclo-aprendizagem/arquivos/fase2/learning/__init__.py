"""SPEC-935-R1431 — ciclo de aprendizagem autônoma.

Fluxo: episódio (MCI) → lição candidata (``UNVERIFIED``) → gate pareado em
``dev`` e ``heldout`` congelado → ``benchmark_supported`` → aprovação humana →
``active`` → reavaliação → ``retired`` se houver regressão.

Nada aqui altera pesos, ``confidence_ledger`` ou o estado epistêmico de claims
científicos. ``BENCHMARK_SUPPORTED`` significa apoio empírico no conjunto
congelado, e não verdade.
"""

from learning.ledger import (  # noqa: F401
    ACTIVE_EPISTEMIC_STATE,
    STATES,
    TRANSITIONS,
    LessonLedger,
    default_directory,
    lesson_id,
    make_lesson,
)

__all__ = [
    "ACTIVE_EPISTEMIC_STATE",
    "STATES",
    "TRANSITIONS",
    "LessonLedger",
    "default_directory",
    "lesson_id",
    "make_lesson",
]
