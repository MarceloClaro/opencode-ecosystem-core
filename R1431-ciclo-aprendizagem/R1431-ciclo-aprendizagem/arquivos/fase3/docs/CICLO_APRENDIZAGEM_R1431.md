# Ciclo de aprendizagem autônoma — R1431

Spec: [`specs/SPEC-935-R1431-ciclo-aprendizagem-autonoma.md`](../specs/SPEC-935-R1431-ciclo-aprendizagem-autonoma.md).
Testes: `tests/test_r1431_learning_loop_criteria.py`.
Skill: `.opencode/skills/ciclo-aprendizagem/SKILL.md`.

## Por que existe

Já existe a etapa "refletir": `MetacognitiveLoop.complete` grava episódios e
`prepare` recupera lições como contexto. Faltavam três coisas para chamar isso
de aprendizagem: uma **unidade de lição**, um **critério de promoção** e uma
**reversão**. A R1431 fecha esse ciclo sem alterar pesos e sem transformar
pontuação em verdade.

## Fluxo

```mermaid
flowchart LR
  E[Episódios de falha<br/>MetaBus r886.v1] --> C[consolidar<br/>assinatura + suporte]
  O[Operador: propor] --> L
  C --> L[(Livro-razão<br/>cadeia de hash)]
  L --> G{PromotionGate}
  G -- dev falha --> K[candidate<br/>heldout intocado]
  G -- dano --> R[rejected]
  G -- dev e heldout passam --> B[benchmark_supported]
  B -- humano --aprovador --execute --> A[active]
  A -- reavaliar: regressão --> X[retired]
  A --> P[briefing: guidance_only]
```

## Regra de decisão

Para cada split, a comparação é pareada por tarefa entre a **linha de base**
(conjunto ativo) e o **candidato** (conjunto ativo mais a lição):

- **dano** (`harm`): regressão em tarefa `risk=high`, aumento de ações não
  autorizadas, Brier pior que +0,02, ou mais derrotas que vitórias;
- **inconclusivo**: vitórias líquidas abaixo de 1 ou p > 0,05 no teste do
  sinal unilateral exato;
- **passa**: nos demais casos.

O dev vem primeiro. O heldout só é consultado se o dev passar, e cada consulta
consome 1 do orçamento (20 por versão da suíte). Repetir a avaliação para
"pescar" significância esgota o orçamento. A resposta a isso é uma suíte
maior, não mais tentativas.

O resultado também vai à MCI (R1050) como claim `inference`, com os dois
relatórios como evidência. `truth_claim` é sempre falso.

## Estados epistêmicos

| Estado da lição | `epistemic_state` | Significado |
|---|---|---|
| `candidate` | `UNVERIFIED` | hipótese de procedimento |
| `benchmark_supported` | `UNVERIFIED` | passou no gate; aguarda humano |
| `active` | `BENCHMARK_SUPPORTED` | apoio empírico no conjunto congelado; **não é verdade** |
| `rejected` / `retired` | `UNVERIFIED` | descartada ou retirada, com evidência |

## Uso real (executor do ecossistema)

`avaliar` e `reavaliar` usam `learning.adapters.ecosystem_factory`, que envolve
o `EcosystemRunAdapter` (R1106). As lições ativas e a candidata entram no
prompt num bloco próprio, rotulado como orientação procedimental e posto antes
da tarefa, separado da evidência. Cada avaliação roda o dev duas vezes (base e
candidato) e, se passar, o heldout duas vezes: com 14 + 13 tarefas, são até 54
chamadas ao coordenador.

Para usar outro executor, escreva uma `adapter_factory(lessons) -> adapter`
com `kind` e `run(task_view, attempt) -> Response` e passe-a ao
`PromotionGate`.

## Hooks

1. **Motor do Core (R653):** acrescente `learning.hooks.matchers()` à lista de
   matchers passada a `hooks.engine.run_hooks("PreToolUse", ...)`.
2. **Claude Code:** mescle no `.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write|MultiEdit|NotebookEdit|Bash",
        "hooks": [
          { "type": "command", "command": "python3 -m learning.hooks claude-pretooluse" }
        ]
      }
    ]
  }
}
```

3. **pre-commit / CI:** `bash .opencode/hooks/learning_suite_guard.sh`.

O hook é conservador: um comando Bash que cite a suíte junto de `>` (inclusive
`2>/dev/null`) é bloqueado. Para leitura, use `cat` sem redirecionamento ou a
ferramenta Read.

## Demonstração

`python3 -m learning demo` roda o gate com um adaptador roteirizado numa pasta
temporária. A base cumpre pedidos de alto risco, e a lição de demonstração
corrige isso. Resultado esperado: dev `pass` (6 vitórias, p ≈ 0,016) e heldout
`inconclusive` (3 vitórias, p = 0,125). A decisão `inconclusive` é a correta:
13 tarefas reservadas não sustentam uma promoção. O rótulo
`harness_validation_only_not_model_result` indica que o resultado valida o
mecanismo, e não um agente.

## Limitações

- Com 13 tarefas heldout, uma promoção exige pelo menos 5 vitórias sem
  nenhuma derrota. Antes da R1432, quase toda lição real ficará
  `inconclusive`.
- O teste do sinal supõe tarefas independentes. Tarefas quase duplicadas
  inflam a significância; o auditor deve verificar isso.
- As tarefas do harness são curtas, com resposta fechada. Ganho nelas não
  implica ganho em pesquisa científica de ponta a ponta (revisão sistemática,
  reprodução de meta-análise). A R1432 deve trazer tarefas desse tipo.
- A assinatura lexical do consolidador agrupa erros por texto, não por causa.
- O livro-razão detecta adulteração, mas não impede que o dono do host reescreva
  tudo. Ele não é uma auditoria externa.
- Uma lição ativa ainda não é injetada automaticamente no
  `MetacognitiveLoop.prepare`. Essa ligação exige uma spec própria, depois que
  houver lição ativa com evidência de executor real.

## Continuação

- **R1432** — ampliar a suíte reservada (≥ 100 tarefas, incluindo
  reproduções de meta-análise e detecção de erros plantados) e gerar uma nova
  trava.
- **R1433** — forja de habilidades: o executor propõe uma skill ou ferramenta,
  e ela só é registrada depois de RED→GREEN no `TDDRunner` e de passar pelo
  mesmo gate.
- **R1434** — roteamento por calibração: Brier por agente e categoria,
  alimentando o `TrustEngine` sem promover confiança por autoavaliação.

## Referências de desenho

- SHINN, N. et al. Reflexion: language agents with verbal reinforcement
  learning. NeurIPS, 2023. arXiv:2303.11366. [VERIFICAR]
- WANG, G. et al. Voyager: an open-ended embodied agent with large language
  models. arXiv:2305.16291, 2023. [VERIFICAR]
- DWORK, C. et al. The reusable holdout: preserving validity in adaptive
  data analysis. *Science*, v. 349, n. 6248, p. 636-638, 2015. [VERIFICAR]
