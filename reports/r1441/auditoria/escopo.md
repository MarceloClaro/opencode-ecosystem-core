# Auditoria cruzada das cinco adoções do M1 e da ligação ao orquestrador (R1441)

Você é revisor **externo ao autor do código**. O trabalho é **achar defeitos**, não elogiar nem
resumir. Leia somente os arquivos listados abaixo, não navegue pelo histórico do git nem por outros
diretórios, e **não modifique nada**.

## O que existe e o que se afirma

Cinco práticas inspiradas no sistema M1 foram implementadas no Core (spec
`specs/SPEC-935-R1439-adocoes-m1.md`, registro `docs/ADOCOES_M1_R1439.md`, critérios R1439-1 a
R1439-5). Depois, três gates foram ligados à verificação do orquestrador
(`specs/SPEC-935-R1441-gates-no-orquestrador.md`).

| # | Frente | Código | Casos e testes |
|---|---|---|---|
| 1 | Guardião cego da referência | `scientific_lab/blind_guardian.py` | `tests/test_r1439_gate_rules.py` (casos `test_guardiao_*`), `tests/test_r1439_adocoes.py` |
| 2 | Números do README com fonte | `scripts/reconcile_operational_docs.py`, `docs/fatos.json`, marcadores `<!-- fato:... -->` em `README.md` | `tests/test_r1439_adocoes.py` |
| 3 | Uma mutação por regra dos portões | `scripts/gate_mutation.py` | `tests/test_r1439_gate_rules.py` |
| 4 | DOI preparado, não emitido | `CITATION.cff`, `.gitattributes` | `tests/test_r1439_adocoes.py` |
| 5 | Intervenções humanas por ciclo | `evolution/interventions.py` | `tests/test_r1439_adocoes.py` |
| 6 | Ligação ao orquestrador | `marceloclaro/adoption_gates.py`; em `marceloclaro/orchestrator.py` os métodos `report_completion` e `_verify_adoption_gates`; `scripts/gate_mutation_adocoes.py` | `tests/test_r1441_gates_no_orquestrador.py`, `tests/test_r1441_gate_rules.py`; medição em `reports/r1441/` |

Os documentos que afirmam coisas sobre elas: `docs/ADOCOES_M1_R1439.md`, `docs/comparacao-core-m1/main.tex`
e as duas specs.

## Limites já declarados (não os reporte como achado, a menos que a declaração seja falsa ou insuficiente)

- Guardião: a custódia é da mesma conta do repositório, então um processo com acesso a ela pode
  editar selo, veredito e recibo; não impede que um modelo conheça o valor pelo treinamento; senha
  fraca cai por tentativa e erro; a busca de referência visível ignora valores com menos de oito
  dígitos significativos e não é exaustiva.
- Fatos: só números marcados têm fonte; o restante do README é manual.
- Mutação: desliga condições da árvore sintática, não mede a semântica; só cobre as funções
  listadas; há 11 redundâncias declaradas com justificativa em `docs/ADOCOES_M1_R1439.md`.
- DOI: nada foi emitido; `export-ignore` só afeta `git archive`.
- Intervenções: cobre 184 de 1019 ciclos datados; não é taxa de sucesso.
- Ligação: só inspeciona o que a entrega **declara** (`artifacts`, `claims`); não descobre alteração
  não declarada; só alegações estruturadas; o gate de mutação roda código da raiz verificada em
  subprocesso (não é *sandbox*); o corpus de falhas foi criado por quem implementou os gates.
- A integração contínua do GitHub não executa (conta bloqueada por cobrança).
- Nada disto é validação externa, revisão por pares ou aceite editorial.

## Como procurar

1. **Contornos.** Como uma entrega, um agente ou um arquivo hostil faria o gate aprovar o que devia
   reprovar? Ou fazer o sistema gastar recursos, executar código inesperado ou vazar um segredo?
2. **Testes que não testam o que o nome diz**: casos tautológicos, asserções fracas, fixtures que
   escondem o defeito, regras "protegidas" por um caso que passaria de qualquer jeito.
3. **Alegações maiores que a evidência** em docs, specs, docstrings e mensagens de erro.
4. **Bugs de lógica e de borda**: arquivos ausentes, JSON malformado, unicode, caminhos, *symlinks*,
   condições de corrida, ordem de operações, tipos inesperados.
5. **O que o gate não cobre e o texto sugere cobrir.**

## Formato da resposta

Responda com **um único bloco JSON** e nada além dele:

```json
{
  "revisor": "<seu nome>",
  "escopo_lido": ["arquivo", "..."],
  "achados": [
    {
      "id": "A1",
      "frente": 1,
      "severidade": "alta | media | baixa",
      "arquivo": "caminho",
      "linhas": "NN-MM",
      "afirmacao": "o que está errado, em uma frase",
      "como_reproduzir": "passos ou código mínimo que demonstre",
      "correcao_sugerida": "...",
      "confianca": "alta | media | baixa"
    }
  ],
  "nada_encontrado_em": ["item verificado sem achado, com a razão"],
  "limites_da_revisao": ["o que você não conseguiu verificar"]
}
```

Não invente. Se não conseguir mostrar como reproduzir, declare confiança baixa. Se uma frente não foi
lida, diga em `limites_da_revisao`. Um relatório sem achados só vale se `nada_encontrado_em` disser o
que foi verificado e como.
