# U1 — Notas honestas em `agentic_science_v2`

## Problema 🟢

- `ReviewerAgent.review` soma `random.uniform(...)` às quatro notas de cada ideia. A mesma ideia,
  avaliada duas vezes, recebe notas diferentes, e o texto a chama de "alta", "viável" ou "empolgante".
- `MentorAgent.construct_problem_space` sorteia `feasibility`, `novelty_potential` e `embedding`.
  `select_cluster` escolhe a direção da pesquisa com base nesses números.
- `deep_research.py` devolve `value` e `simulation_score` sorteados em respostas simuladas.

## Requisitos

- **RF1** Avaliar a mesma ideia com o mesmo `strictness` dá sempre as mesmas notas.
- **RF2** Nenhuma nota, viabilidade, potencial ou embedding vem de gerador aleatório.
- **RF3** `idea.scores` continua só com números entre 0 e 1 e as chaves `novelty`, `feasibility`,
  `excitement`, `effectiveness` e `overall`.
- **RF4** `ResearchIdea` ganha `scores_meta`, também em `to_dict()`, com
  `score_kind: "heuristic_unvalidated"` e `evidence_eligible: False` após a avaliação.
- **RF5** `idea.rationale` avisa que a nota é "heurística não validada".
- **RF6** Sem informação para estimar, `feasibility` e `novelty_potential` valem 0.5 (neutro) e
  `embedding` fica vazio. `ProblemCluster.to_dict()` traz `score_basis: "sem_evidencia"`.
- **RF7** O sorteio de domínios e conceitos é exploração legítima e continua. `MentorAgent` e
  `PrimeResearcherAgent` aceitam `seed` opcional; a mesma semente repete a mesma escolha.
- **RF8** Em `deep_research.py`, `value` e `simulation_score` passam a `None`. Os rótulos de simulação
  já existentes não mudam.
- **RNF1** As assinaturas públicas atuais continuam válidas; parâmetros novos são opcionais.
