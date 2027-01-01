# U1 — Desenho

Arquivos: `agentic_science_v2/agents.py` e `agentic_science_v2/deep_research.py`.

## `ReviewerAgent.review`

Retire o termo sorteado de cada fórmula e divida pela soma dos pesos restantes, para manter a escala
de 0 a 1. Com `c` = número de conceitos (mínimo 1), `h` = tamanho da hipótese e `s` = `strictness`:

```
novelty       = min(1, (0.3*(c/5)     + 0.4*(1 - 0.3*s))       / 0.7)
feasibility   = min(1, (0.5*(1-0.4*s) + 0.3*min(1, h/200))     / 0.8)
excitement    = min(1, (0.4*novelty   + 0.3*(c/4))             / 0.7)
effectiveness = min(1, (0.5*feasibility + 0.3*novelty)         / 0.8)
overall       = 0.3*novelty + 0.25*feasibility + 0.25*excitement + 0.2*effectiveness
```

Mantenha os arredondamentos atuais. Isso torna a nota repetível, não a torna válida: ela mede tamanho
de texto e número de conceitos. Por isso o aviso em `scores_meta` e em `rationale`.

Não coloque os metadados dentro de `idea.scores`: `EvolutionManagerAgent` calcula a média de
`scores.values()` e quebraria com texto.

## Sorteio de exploração

Use `self._rng = random.Random(seed)` na instância e troque `random.sample` por `self._rng.sample`.
Ordene os conceitos ao remover repetidos, porque a ordem de um `set` de textos muda entre execuções.
Com `seed=None`, o comportamento continua variado.

## Compatibilidade

- `ProblemCluster.score_basis` e `ResearchIdea.scores_meta` são campos novos com valor padrão, no fim
  das dataclasses.
- `tests/test_r101_agentic_science_v2.py` e `tests/test_r102_deep_research.py` continuam passando.
