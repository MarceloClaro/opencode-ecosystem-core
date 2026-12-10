---
spec_id: SPEC-935-R1447
title: Carga sob demanda de scikit-learn e SymPy no import do orquestrador
component: skills/tooling/rule_based_router.py; skills/tooling/local_classifier.py; reasoning/engines.py; marceloclaro/orchestrator.py
status: specified
test_file: tests/test_r1447_carga_sob_demanda.py
depends_on:
  - SPEC-935-R1446
  - SPEC-935-R818
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1447-1:
      - tests/test_r1447_carga_sob_demanda.py::test_importar_orquestrador_nao_carrega_sklearn_nem_sympy
      - tests/test_r1447_carga_sob_demanda.py::test_roteamento_por_regra_e_classificador_sem_treino_nao_carregam_sklearn
    R1447-2:
      - tests/test_r1447_carga_sob_demanda.py::test_roteador_devolve_os_mesmos_resultados_de_antes
      - tests/test_r1447_carga_sob_demanda.py::test_roteador_conta_os_mesmos_agentes_sem_treinar
      - tests/test_r1447_carga_sob_demanda.py::test_classificador_treinado_devolve_as_mesmas_previsoes_de_antes
    R1447-3:
      - tests/test_r1447_carga_sob_demanda.py::test_sympy_engine_informa_disponibilidade_sem_importar
      - tests/test_r1447_carga_sob_demanda.py::test_sympy_engine_indisponivel_quando_sympy_nao_existe
      - tests/test_r1447_carga_sob_demanda.py::test_sympy_engine_continua_resolvendo_equacoes
    R1447-4:
      - tests/test_r1447_carga_sob_demanda.py::test_lint_do_ci_passa_no_orquestrador
---

# SPEC-935-R1447 — Carga sob demanda de scikit-learn e SymPy no import do orquestrador

## Pedido e limites

Continuação do PR da R1446, pedida pelo usuário em 10/12/2026 com a orientação de seguir
SDD e TDD com rigor e evitar soluções engenhosas. A mudança deve ser a mais simples que
resolve o problema: mover importações para dentro das funções que as usam e adiar o
treino do roteador até a primeira consulta que precisa dele. Não há cache novo, thread,
proxy de módulo nem gancho de importação. Credenciais, provedor padrão, `opencode.json` e
a branch principal ficam intocados.

## Diagnóstico medido (branch da R1446, `a23d2e9`, Python 3.12, Linux)

`python -X importtime -c "import marceloclaro.orchestrator"`:

- `skills.tooling.rule_based_router` importa `sklearn.feature_extraction.text` e
  `sklearn.tree` no topo do módulo (cerca de 0,69 s, incluindo `scipy.stats`), e o
  roteador treina a árvore de decisão no construtor, que `LLMReductionLayer()` chama ao
  criar o orquestrador.
- `skills.tooling.local_classifier` importa `sklearn` no topo, mas só usa a biblioteca em
  `fit`.
- `reasoning.engines.SymPyEngine.__init__` executa `import sympy` só para saber se a
  biblioteca existe (cerca de 0,23 s), e o singleton `multi_reasoning` é criado no import
  do pacote `reasoning`.
- O job `lint` do CI falha também na `main` com 29 ocorrências de E402 em
  `marceloclaro/orchestrator.py`: as importações vêm depois de `sys.path.insert`, que é
  intencional para execução direta do arquivo.

## Critérios de aceitação executáveis

- `R1447-1` — Num processo novo, `import marceloclaro.orchestrator` não coloca `sklearn`
  nem `sympy` em `sys.modules`. Criar `RuleBasedRouter()`, rotear um texto que casa com
  uma regra textual e criar `LocalClassifier()` sem chamar `fit` também não carregam
  `sklearn`.
- `R1447-2` — O comportamento observável não muda. Para os textos de referência, o
  roteador devolve o mesmo agente, método e confiança que devolvia com treino no
  construtor (valores gravados a partir de `a23d2e9`); `get_stats()["agents"]` continua
  21 sem exigir treino; o classificador treinado devolve os mesmos rótulos e confianças.
  A árvore é treinada uma única vez, na primeira consulta sem regra; se o treino falhar,
  a consulta cai no agente `general`, como já acontecia com qualquer erro da árvore.
- `R1447-3` — `SymPyEngine().available` é `True` quando o SymPy está instalado e `False`
  quando não está, verificado por `importlib.util.find_spec` sem importar a biblioteca;
  o motor continua resolvendo equações e simplificando expressões como antes.
- `R1447-4` — O comando de lint do CI (`ruff check --select E4,E7,E9,F`) passa em
  `marceloclaro/orchestrator.py`. A ordem das importações é mantida e a exceção E402
  fica declarada no topo do arquivo, com a justificativa.

## Fora do escopo

`numpy`, `z3` (cerca de 13 ms) e o restante do grafo de importação ficam como estão.
Treinos concorrentes da árvore na primeira consulta são possíveis e inofensivos: o
treino é determinístico (`random_state=42`) e produz o mesmo modelo. A qualidade das
previsões da árvore (confiança de 0,17 em textos sem regra) não muda nesta rodada.
Tempos medidos são locais e não constituem benchmark externo.
