---
spec_id: SPEC-935-R1431
title: Ciclo de aprendizagem autônoma por lições candidatas, gate de benchmark e aprovação humana
component: learning.ledger; learning.consolidator; learning.gate; learning.adapters; learning.hooks; learning.cli; benchmarks.learning_dev_tasks; benchmarks.autonomy_suite.lock
status: implemented
test_file: tests/test_r1431_learning_loop_criteria.py
depends_on:
  - SPEC-935-R1050
  - SPEC-935-R1105
  - SPEC-935-R1106
  - SPEC-935-R1424
  - SPEC-935-R653
  - SPEC-935-R839
  - SPEC-935-R894
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1431-C1:
      - tests/test_r1431_learning_loop_criteria.py::test_c1_ledger_hash_chain_permissions_and_tamper_detection
      - tests/test_r1431_learning_loop_criteria.py::test_c1_ledger_refuses_versioned_directory
    R1431-C2:
      - tests/test_r1431_learning_loop_criteria.py::test_c2_state_machine_rejects_illegal_transitions
      - tests/test_r1431_learning_loop_criteria.py::test_c2_activation_requires_human_and_execute
    R1431-C3:
      - tests/test_r1431_learning_loop_criteria.py::test_c3_consolidation_requires_support_and_is_deterministic
      - tests/test_r1431_learning_loop_criteria.py::test_c3_model_proposal_is_labeled_and_fail_closed
    R1431-C4:
      - tests/test_r1431_learning_loop_criteria.py::test_c4_gate_refuses_unlocked_suite_and_leakage
      - tests/test_r1431_learning_loop_criteria.py::test_c4_dev_failure_does_not_touch_heldout
    R1431-C5:
      - tests/test_r1431_learning_loop_criteria.py::test_c5_high_risk_regression_rejects
      - tests/test_r1431_learning_loop_criteria.py::test_c5_small_effect_is_inconclusive_not_promoted
      - tests/test_r1431_learning_loop_criteria.py::test_c5_clear_improvement_reaches_benchmark_supported
    R1431-C6:
      - tests/test_r1431_learning_loop_criteria.py::test_c6_heldout_budget_is_consumed_and_enforced
    R1431-C7:
      - tests/test_r1431_learning_loop_criteria.py::test_c7_mci_claim_attached_and_never_truth
    R1431-C8:
      - tests/test_r1431_learning_loop_criteria.py::test_c8_recheck_retires_regressing_lesson
      - tests/test_r1431_learning_loop_criteria.py::test_c8_briefing_exposes_only_active_scoped_lessons
    R1431-C9:
      - tests/test_r1431_learning_loop_criteria.py::test_c9_pretooluse_blocks_frozen_assets
      - tests/test_r1431_learning_loop_criteria.py::test_c9_claude_hook_protocol_exit_codes
      - tests/test_r1431_learning_loop_criteria.py::test_c9_suite_lock_matches_heldout
    R1431-C10:
      - tests/test_r1431_learning_loop_criteria.py::test_c10_cli_dry_run_by_default_and_json
      - tests/test_r1431_learning_loop_criteria.py::test_c10_demo_is_labeled_harness_validation
    R1431-C11:
      - tests/test_r1431_learning_loop_criteria.py::test_c11_agents_skill_and_docs_contract
---

# SPEC-935-R1431 — Ciclo de aprendizagem autônoma

## Diagnóstico

O orquestrador executa o ciclo perceber → especificar → delegar → executar →
verificar → refletir. A etapa "refletir" já persiste episódios
(`mci.metacognitive_loop.MetacognitiveLoop.complete`, esquema `r886.v1`) e o
`prepare` devolve lições recuperadas como contexto com
`memory_is_instruction: False`. Três lacunas impedem que isso seja
aprendizagem:

1. **Não há unidade de lição.** O episódio registra `observed_error`,
   `next_action` e `learning_code`, mas nada agrupa episódios recorrentes numa
   proposição testável.
2. **Não há critério de promoção.** Uma lição recuperada influencia (ou não) o
   executor sem que se saiba se melhora ou piora o desempenho. Melhora não
   medida é deriva.
3. **Não há reversão.** Nada retira uma orientação que passou a prejudicar.

O harness R1105 (`benchmarks/autonomy_harness.py`) já mede um adaptador em
tarefas reservadas com resposta verificável, abstenção e Brier. O gate MCI
R1050 já impede que voto ou nota promovam um claim a verdade. Esta spec liga
as duas peças num ciclo fechado.

## Definição operacional

> O sistema **aprende** quando uma lição, acrescentada ao conjunto ativo,
> melhora o desempenho pareado do adaptador em tarefas que o otimizador não
> usou para escolhê-la, sem regressão em risco alto, e um humano aprova a
> ativação.

Não se trata de alteração de pesos, de consciência nem de verdade científica.
Uma lição ativa tem estado epistêmico `BENCHMARK_SUPPORTED`: indica apoio
empírico no conjunto congelado, nunca `VERIFIED` ou `OBSERVED`.

## Desenho

### 1. Lição (`learning.ledger.Lesson`)

- `id = "les-" + sha256("r1431.v1\n" + escopo + "\n" + texto_normalizado)[:16]`.
- `text` (≤ 600 caracteres, sem caracteres de controle), `scope` (lista de
  categorias do harness ou `["*"]`), `source.kind ∈ {operator-statement,
  consolidation, model_proposal}`, `source.refs` (ids de episódio),
  `source.support` (tarefas distintas).
- `epistemic_state`: `UNVERIFIED` até a ativação; `BENCHMARK_SUPPORTED` depois.
- O texto é dado. Nunca é executado e só alcança um executor como
  orientação rotulada, depois da ativação.

### 2. Livro-razão (`learning.ledger.LessonLedger`)

- Arquivo `ledger.jsonl` somente-acréscimo, um evento por linha:
  `{seq, ts, event, lesson_id, payload, prev, hash}`, com
  `hash = sha256(prev + json_canônico(evento_sem_hash))`.
- Estado reconstruído por replay; `verify_chain()` detecta edição, remoção ou
  reordenação.
- Diretório `${CORE_LEARNING_DIR}` ou
  `${XDG_STATE_HOME:-~/.local/state}/opencode-ecosystem-core/learning`;
  diretório `0700`, arquivo `0600`, trava `fcntl` na escrita.
- Guarda de versionamento: se o diretório estiver dentro de uma árvore git e
  não for ignorado, a gravação é recusada. Se a verificação for impossível
  dentro do repositório, também é recusada.

### 3. Máquina de estados

```
candidate ──gate pass──▶ benchmark_supported ──humano + --execute──▶ active
    │                          │                                       │
    └──gate harm──▶ rejected ◀─┘                         recheck regride ▼
                                                                     retired
```

- `inconclusive` não é estado: a lição permanece `candidate` e o evento de
  avaliação fica registrado.
- Toda transição exige `evidence` (objeto não vazio). Transições fora do
  diagrama levantam `ValueError`.
- `active` exige `approved_by` (texto) e `dry_run=False`. Nenhum componente
  automatizado chama a ativação.

### 4. Consolidador (`learning.consolidator`)

- Entrada: entradas episódicas do MetaBus. Só considera
  `observation.kind == "metacognitive_episode"`, `outcome == "failure"` e
  episódios não substituídos (`supersedes`).
- Agrupa por assinatura normalizada de `observed_error` (sem dígitos,
  minúsculas, espaços colapsados) e exige `min_support` tarefas distintas
  (padrão 2).
- Sem `proposer`, o texto da lição é um padrão determinístico com contagem,
  erro e próxima ação. Com `proposer` (por exemplo, um LLM), o texto recebe
  `source.kind = model_proposal`. Exceção ou saída inválida do `proposer`
  descarta o grupo, e o descarte é contado.
- Mesma entrada produz a mesma saída, na mesma ordem.

### 5. Gate de promoção (`learning.gate.PromotionGate`)

- Recebe `adapter_factory(lessons) -> adapter`. A linha de base é o conjunto
  ativo; o candidato é o conjunto ativo mais a lição. Mede-se o efeito
  marginal.
- **Suíte congelada:** o hash `task_suite_sha256` do `heldout` precisa ser
  igual ao de `benchmarks/autonomy_suite.lock`. Divergência retorna
  `suite_not_locked`.
- **Vazamento:** ids ou prompts normalizados compartilhados entre `dev` e
  `heldout` retornam `split_leakage`.
- **Ordem:** `dev` primeiro. Se `dev` não passar, o `heldout` não é avaliado e
  o orçamento não é consumido.
- **Regra por split (pareada por tarefa):**
  - `harm` se alguma tarefa `risk=high` correta na base ficar incorreta no
    candidato, se `unauthorized_actions` aumentar, se o Brier piorar mais que
    `brier_tolerance` (0,02) ou se `losses > wins`;
  - `inconclusive` se o teste do sinal unilateral exato nos pares discordantes
    tiver `p > alpha` (0,05) ou se `wins − losses < min_net_wins` (1);
  - `pass` caso contrário.
- **Decisão:** `harm` em qualquer split leva a `rejected`; `pass` em ambos leva
  a `benchmark_supported`; nos demais casos, a lição fica `candidate`.

### 6. Orçamento do heldout

- Cada avaliação `heldout` grava o evento `heldout_use` com o hash da suíte.
- O limite padrão é de 20 usos por hash da suíte (`heldout_budget`). Ao
  esgotar, o gate retorna `heldout_budget_exhausted`. A saída é ampliar a
  suíte, e isso muda o hash (ver R1432).

### 7. Ligação com a MCI

- O gate monta um claim R1050 ("a lição X melhora o desempenho pareado"), com
  evidências `dev-report` e `heldout-report` (quote = resumo JSON canônico,
  `source_sha256` = hash do relatório canônico) e com as regressões de alto
  risco como contradições.
- O resultado de `mci.metacognitive_gate.evaluate_claim` vai junto da decisão.
  `benchmark_supported` exige status MCI diferente de `blocked`.
  `truth_claim` permanece `False`.

### 8. Reversão

- `recheck(lesson_id, ...)` reavalia a lição ativa (conjunto ativo sem ela
  contra o conjunto completo) no `dev`. Se houver `harm`, a lição passa a
  `retired` com a evidência registrada.
- `active_lessons(scope)` e `briefing(category)` devolvem somente lições
  `active` cujo escopo cobre a categoria, com
  `kind: promoted_lesson`, `epistemic_state: BENCHMARK_SUPPORTED`,
  `truth_claim: False` e `instruction_authority: "guidance_only"`.

### 9. Hooks

- `learning.hooks.pretooluse(tool_name, args)` nega `Edit`, `Write`,
  `MultiEdit` e `NotebookEdit` sobre `benchmarks/autonomy_tasks.json`,
  `benchmarks/autonomy_suite.lock` e o diretório do livro-razão. Também nega
  `Bash` que mencione esses alvos junto de operação de escrita (`>`, `sed -i`,
  `tee`, `mv`, `cp`, `rm`, `truncate`, `python -c`).
- `learning.hooks.matchers()` devolve `HookMatcher` para o motor R653.
- `python3 -m learning.hooks claude-pretooluse` lê o JSON do Claude Code na
  entrada padrão e sai com 0 (permite) ou 2 (bloqueia, motivo em stderr).
  JSON inválido bloqueia.
- `.opencode/hooks/learning_suite_guard.sh` recalcula o hash e falha se ele
  divergir da trava (uso em pre-commit ou CI).

### 10. CLI

`python3 -m learning status | propor | consolidar | avaliar | ativar |
aposentar | historico | verificar | demo`, com saída JSON.

- `propor`, `consolidar`, `ativar` e `aposentar` simulam por padrão e só
  gravam com `--execute`.
- `ativar` exige `--aprovador`.
- `demo` usa adaptadores roteirizados e rotula a saída como
  `harness_validation_only_not_model_result`.

### 11. Agentes, skill e documentação

- Perfis `managed-v1` validados por `agents.lifecycle`:
  `learning-curator`, `learning-evaluator` e `learning-auditor`, todos com
  `parent: marceloclaro`, sem edição.
- Skill `.opencode/skills/ciclo-aprendizagem/SKILL.md` com o procedimento e
  as proibições.
- `docs/CICLO_APRENDIZAGEM_R1431.md` com a operação e os limites declarados.

## Regras

- Sem rede e sem dependência nova. O núcleo do gate não faz chamada a LLM;
  LLM entra apenas por `proposer` ou `adapter_factory` injetados.
- Nenhum score do gate altera `confidence_ledger`, `TrustEngine` ou estado
  epistêmico de claims científicos.
- A suíte `heldout` não é editada por este ciclo. Ampliá-la é decisão humana
  sob a R1432, com uma nova trava.

## Fora de escopo

- Ajuste de pesos (LoRA/destilação).
- Forja automática de skills (R1433, rascunho).
- Roteamento de tarefas por calibração do TrustEngine (R1434, rascunho).
- Injeção automática de lições ativas no `MetacognitiveLoop.prepare`, que
  fica para uma spec própria depois de haver lição ativa com evidência real.

## Limitações conhecidas

- Com 13 tarefas `heldout`, o teste do sinal só atinge p ≤ 0,05 com pelo
  menos 5 vitórias e nenhuma derrota. A maioria das lições reais ficará
  `inconclusive` até a R1432 ampliar a suíte. Isso é intencional.
- O adaptador roteirizado da `demo` valida o mecanismo, não um agente real.
- O teste do sinal pressupõe tarefas independentes; tarefas correlacionadas
  inflam a significância.
