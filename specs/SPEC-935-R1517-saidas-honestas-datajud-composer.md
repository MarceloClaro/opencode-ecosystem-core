# SPEC-935-R1517 — Saídas honestas: Datajud fail-closed e composer sem alegações fabricadas

- **Estado:** implementada; consulta autenticada ao Datajud ainda não exercitada
- **Antecessoras:** SPEC-922 (Datajud), SPEC-935-R105 (Paper Composer), SPEC-935-R892 (fail-closed científico)
- **Data:** 2027-01-01

## Problema

1. `DatajudClient` apontava para `api-publica.datajud.cnj.us.br`, domínio que não resolve (o oficial é
   `cnj.jus.br`). Sem chave ou sem conexão, devolvia processos fictícios pelo mesmo caminho dos reais, só com
   aviso em log. Logo, toda consulta "online" resultava em dados inventados. O pedido também divergia do
   protocolo do CNJ: GET em vez de POST, sem o prefixo `APIKey`, leitura errada de `hits` e `tjdf` em vez de `tjdft`.
2. `SectionWriter` afirmava trabalho não realizado (validação cruzada, testes t, ablação, melhoria
   significativa, dados disponíveis) para qualquer entrada, e `fitness > 0.8` contava como afirmação verificada.

## Critérios de aceitação

- **AC1** Sem chave, sem conexão ou com resposta inválida, `search` levanta `DatajudUnavailableError`.
- **AC2** O pedido segue a [documentação do CNJ](https://datajud-wiki.cnj.jus.br/api-publica/).
- **AC3** `search_all` registra falhas parciais em `last_errors` e levanta erro se todos os tribunais falharem.
- **AC4** Dados de `offline=True` levam `simulado=True` e o rótulo `[DADO SIMULADO]` até motores e base de conhecimento.
- **AC5** O composer não afirma experimento, teste ou validação; o que falta vira `[TO COMPLETE: ...]` e entra em `pending_items`.
- **AC6** A saída declara `evidence_kind: "template_draft"` e `evidence_eligible: false`, e o manuscrito abre com aviso de rascunho.
- **AC7** Uma hipótese só é "verified" se o grafo ligar a mesma afirmação a uma fonte por relação `supported-by`.

Testes: `tests/test_r1517_honest_outputs.py`.

## Fora de escopo

- Consulta autenticada real ao Datajud (exige a chave do responsável).
- Pontuações com `random.uniform` em `agentic_science_v2/agents.py`.
- Padrão `offline=True` de `LegalDatajudIntegration`, mantido por compatibilidade e agora rotulado.
