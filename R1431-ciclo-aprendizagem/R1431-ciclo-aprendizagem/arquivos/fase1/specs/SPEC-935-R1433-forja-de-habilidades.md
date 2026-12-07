---
spec_id: SPEC-935-R1433
title: Forja de habilidades — aprendizagem procedural com RED→GREEN e gate R1431
component: learning.skill_forge (proposto)
status: proposed
test_file: tests
depends_on:
  - SPEC-935-R1431
  - SPEC-935-R839
---

# SPEC-935-R1433 — Forja de habilidades (rascunho)

## Ideia

A lição R1431 é uma orientação em texto. A forja trata da aprendizagem
**procedural**: o executor propõe uma ferramenta ou skill (código Python puro,
sem rede) que resolve uma classe de falhas recorrentes.

## Ciclo proposto

1. Proposta = código, testes e manifesto (entradas, saídas, limites),
   gravados em área de quarentena fora de `skills/`.
2. Os testes precisam produzir **RED funcional** contra um stub vazio e
   **GREEN** contra a proposta, ambos registrados pelo `TDDHistory` (R839).
3. Análise estática obrigatória: sem `subprocess`, rede, `eval`/`exec` ou
   escrita fora de `tmp`; o `learning-auditor` revisa.
4. A habilidade entra no gate R1431 como uma lição do tipo `skill`, e a
   `adapter_factory` a disponibiliza ao executor. As regras de dano, de
   inconclusão e de aprovação humana são as mesmas.
5. Só depois da ativação humana a habilidade é copiada para `skills/` e
   registrada no `EvolutionRegistry`.

## Riscos

Código gerado é superfície de ataque. A quarentena, a análise estática e a
ativação humana são obrigatórias, e nenhuma habilidade roda fora de sandbox
antes da ativação.
