# Auditoria cruzada das cinco adoções do M1 e da ligação ao orquestrador (R1441)

Dossiê para revisão humana, produzido em 05/12/2026. **Não é validação externa, não emite o nível L4 e não
promove nenhum nível da escada L0–L5 do README.** O que ele entrega a uma pessoa ou a um terceiro é o que
conferir: achados, reproduções por execução, comandos e hashes.

## 1. Resumo

- **Quem revisou:** três execuções de IA, todas em leitura estática: duas do Codex (OpenAI) e uma do Claude
  (Anthropic), que é o mesmo fornecedor de quem escreveu o código. O Antigravity estava indisponível e não foi usado.
- **O que acharam:** 23 achados distintos (14 do Codex e 9 novos do revisor cruzado). Acrescento 2 que achei
  durante a correção (F1 e F2), sem revisor. Total: 25.
- **O que foi comprovado por execução:** todos os 23 achados dos revisores se reproduziram **no código antigo**
  (22 de 22 linhas de reprodução, em cópias temporárias). Um achado só vale depois disso.
- **Desfecho dos 25:** 18 corrigidos, 3 mitigados, 4 mantidos como limite declarado (seção 4).
- **Prova das correções:** os testes de regressão do lote 1 falham em 31 de 40 casos no código antigo e passam
  em todos no corrigido; a medição antes/depois com o **mesmo harness** (mesmo hash) manteve o aceite
  pré-registrado; a mutação do gate (85 regras) e a dos sete portões (226) não deixam regra sem caso.
- **O que isto não é:** o revisor cruzado confirmou só 11 dos 14 achados do Codex (a entrega do `codex_b`
  chegou truncada a partir do A3); nenhum revisor executou código; as reproduções e a classificação do que é
  "limite" são **minhas**, ou seja, do autor do código. Uma pessoa precisa refazê-las (seção 10).

## 2. O que esta auditoria é e o que não é

| Pergunta | Resposta |
|---|---|
| É revisão independente? | Não no sentido do Core. O `maturity.py`, em elaboração por outra sessão e ainda não commitado, lista `claude`, `codex` e `antigravity` entre os emissores **próprios** do ecossistema, e o spec do R1441 adota essa leitura. Serve para achar defeitos, não para atestar. |
| O revisor cruzado era independente do autor? | **Não quanto ao fornecedor.** O autor do código e das correções também é um Claude. O Codex é de outro fornecedor. |
| Vira `external-validation.json`? | Não, e não foi anexada. O gate do L4 (`scientific_lab/external_validation.py`, R1054) só confere o **hash de um manuscrito** e o campo `independent=true`; ele não verifica a independência. Anexar esta revisão seria afirmar o que não foi feito. |
| Promove algum nível? | Não. O README é explícito: "um nível não promove o outro". |
| Os revisores alteraram arquivos? | Não, pelo que se pode conferir. Na janela do workflow (18:22–18:29 UTC) só mudaram arquivos que eu mesmo gravei: as quatro saídas brutas e o recibo `reports/r1441/mutacao.json`, gerado por mim em paralelo. Conferido por `find -newermt` (sem `.git`, `.venv` e caches). |

## 3. Método e cadeia de custódia

| Etapa | O que foi feito | Onde está |
|---|---|---|
| Escopo | Briefing com os arquivos, os limites já declarados e o formato JSON da resposta. Pedia achar defeitos, não elogiar, e proibia modificar arquivos. | `escopo.md` |
| Revisão | Workflow `r1441-auditoria-cruzada-3`: `codex_a` (frentes 1, 2 e 6) e `codex_b` (frentes 3, 4 e 5) em sequência, depois `claude_cruzada` com os dois resultados como entrada. Concluiu em 377,6 s. As duas tentativas anteriores ficaram `blocked` sem executar nada (agentes internos sem capacidades compatíveis). | `workflow-status.json` |
| Saídas brutas | Resposta integral de cada etapa, antes de qualquer síntese minha. | `saida-codex_a.txt`, `saida-codex_b.txt`, `saida-claude_cruzada.txt` |
| Reprodução | Cada achado vira uma sonda executável, em cópias temporárias, que devolve `reproduzido` e a evidência. O mesmo roteiro roda antes e depois das correções. | `reproducoes.py` |
| Antes | 22 linhas, **22 reproduziram**. | `reproducoes-antes.json` |
| Depois | 24 linhas (o C6 foi dividido em dois e acrescentei o F2): as 19 esperadas como "corrigido" **não reproduzem mais**; as 5 esperadas como "limite" **continuam reproduzindo**, como previsto. | `reproducoes-depois.json` |
| RED/GREEN das correções | Árvore mínima com as versões do HEAD dos quatro módulos do R1439 corrigidos, onde os testes novos falham (RED), e a árvore de trabalho, onde passam (GREEN). | `red_green.py`, `red-green.json` |
| Gate anterior à auditoria | Versão que os revisores leram, reconstituída byte a byte (SHA-256 conferido contra o registrado antes das correções). | `versao-pre-auditoria/` |
| Zona sem prova de mutação | Contagem, por AST, das formas de decisão que o motor não instrumenta. | `formas_nao_mutadas.py`, `formas-nao-mutadas.json` |

## 4. Achados e desfecho

Severidade e confiança são as que cada revisor atribuiu; não as recalibrei. **Corrigido** = a sonda deixou de
reproduzir. **Mitigado** = o defeito continua na configuração padrão, mas agora há chave ou registro que o torna
visível ou evitável. **Limite** = continua, está declarado e não foi tratado como resolvido.

| # | Origem | Sev. | O que era | Antes → depois | Desfecho |
|---|---|---|---|---|---|
| 1 | codex_a/A1 | alta | Dois julgamentos concorrentes do mesmo contrato gravavam vereditos e recibos conflitantes | 2 recibos conflitantes → 6 tentativas sem conflito | **Corrigido**: o selo é reivindicado por renomeação atômica antes de qualquer gravação |
| 2 | codex_a/A2 | baixa | O registro mandava usar `--revelar` depois do julgamento, o que o código recusa | reproduz → não | **Corrigido** (texto) |
| 3 | codex_a/A3 | média | Marcador de fato partido em linhas era ignorado e deixava passar número errado | passou com 584 (fonte: 576) → recusado | **Corrigido** |
| 4 | codex_a/A4 | média | Fonte fora da raiz e valor que não é número eram aceitos | leu fora da raiz → recusado | **Corrigido** |
| 5 | codex_a/A5 | alta | O gate de cegamento aceita contrato e veredito escritos à mão, sem a custódia do guardião | forja passa → forja passa **sem** custódia, reprova **com** ela | **Mitigado**: a conferência existe, mas é opcional (seção 5) |
| 6 | codex_a/A6 | média | A contagem de checks vem do próprio README, então uma contagem errada e coerente passa | passa → passa | **Limite** |
| 7 | codex_a/A7 | média | Motor ausente com o arquivo de casos declarado deixava de acionar o gate em vez de reprovar | `None` → reprova (`mutacao_indisponivel`) | **Corrigido** |
| 8 | codex_a/A8 | média | Relatório do motor com zero regras avaliadas era aceito como aprovação | passa → inconclusivo | **Corrigido** |
| 9 | codex_b/A1 | média | O motor aprovava um portão que não gerava nenhuma mutação | código 0 → recusa (`funções ausentes`, `nenhuma regra`) | **Corrigido** |
| 10 | codex_b/A2 | média | Predicados devolvidos e `all`/`any` ficam fora da mutação, contra o que o texto dizia | reproduz → reproduz | **Limite** (texto corrigido e zona medida, seção 7) |
| 11 | codex_b/A3 | média | O registro afirmava, sem ressalva, que a pasta de dados não entra no pacote do Zenodo, enquanto o próprio `.gitattributes` admite que ferramentas podem ignorar a regra | afirmação sem ressalva → "não foi verificado" (o `git archive` local é testado; o pacote do Zenodo, não) | **Corrigido** (texto e teste) |
| 12 | codex_b/A4 | baixa | O teste do ORCID aceitava qualquer valor verdadeiro e lista de autores vazia | expressão fraca → formato e dígito verificador | **Corrigido** |
| 13 | codex_b/A5 | média | O identificador do ciclo só era delimitado à direita: `XR1` contava como `R1` | atribuía → não atribui | **Corrigido** (critério `r1441-v2`) |
| 14 | codex_b/A6 | média | A pergunta ao usuário contava pelo horário da mensagem, não pelo da resposta: uma resposta dada depois do ciclo entrava na conta dele | contagem 2 → 1 no caso de borda | **Corrigido** (critério `r1441-v2`) |
| 15 | claude/C1 | alta | O gate não cobre o próprio gate nem a sua infraestrutura | tocar o gate passava sem verificação → reprova sem revisão humana | **Corrigido** (política de infraestrutura) |
| 16 | claude/C2 | alta | O motor e a tabela de redundâncias saem da própria árvore verificada: a entrega altera a régua e passa | motor adulterado absorvia o sobrevivente → reprova | **Corrigido**, com limite: a revisão é declaração do operador (seção 5) |
| 17 | claude/C3 | alta | Um caso sentinela que lê `builtins.MUTANT` mata todos os mutantes e o gate aprova | aprova → recusado pelo motor | **Corrigido** |
| 18 | claude/C4 | média | `opencode.json` não aciona o gate de fatos; fonte não normalizada; um fato malformado apaga as fontes dos outros | `None` → aciona | **Corrigido** |
| 19 | claude/C5 | média | Sem orçamento total: declarar o arquivo de casos dispara 7 subprocessos de até 600 s | só prazo por portão → orçamento total de 900 s | **Mitigado**: continua síncrono e sem cache |
| 20 | claude/C6 | média (conf. média) | Artefato declarado fora da raiz era descartado em silêncio | veredito inexistente → veredito registra `fora_da_raiz` | **Mitigado**: continua **sem verificação** |
| 21 | claude/C7 | baixa | O recibo da alegação é opcional e só é recusado com o valor literal `reference_visible` | passa → passa | **Limite** |
| 22 | claude/C8 | média | O docstring dizia que toda condição decisiva tem caso, o que a mutação não prova | texto afirmava demais → texto restrito às formas instrumentadas | **Limite** (texto corrigido e zona medida) |
| 23 | claude/C9 | baixa | O registro falava em "sal" revelado; o que se imprime é o *nonce* | reproduz → não | **Corrigido** (texto) |
| 24 | autor/F1 | — | O estilo de formatação vinha do marcador do README e uma largura de 400 milhões estourava a memória | estouro → recusado | **Corrigido** (lista fechada de estilos) |
| 25 | autor/F2 | — | Um padrão de 7 caracteres no catálogo de fatos trava a conferência dentro do processo do orquestrador | 8 s sem terminar → o gate responde em 3,1 s | **Corrigido** (subprocesso com prazo e limite de memória) |

Contagem: 18 corrigidos (1–4, 7–9, 11–18, 23–25), 3 mitigados (5, 19, 20), 4 limites (6, 10, 21, 22).

**Veredito cruzado.** O Claude confirmou 11 achados do Codex (codex_a/A1–A8 e codex_b/A1–A3). Os três restantes
(codex_b/A4, A5 e A6) **não receberam veredito cruzado**, porque a entrega do `codex_b` chegou truncada ao
revisor a partir do A3. Eles estão apoiados no Codex e nas minhas reproduções por execução, todas positivas.

## 5. O que ficou como limite ou mitigado, em detalhe

- **A5, veredito sem custódia.** A pasta de custódia é escolhida por quem sela (`--custodia`), fora do
  repositório. O gate não tem como descobri-la sozinho, então a conferência é opcional
  (`adoption_gates_custody`) e o veredito diz `autenticidade: nao_verificada` quando ela falta. Com a pasta
  informada, o recibo do julgamento tem de existir lá e ser igual ao veredito (id, data, resultado e hash do
  contrato). Mesmo assim a custódia é da mesma conta do repositório: quem escreve nela forja o recibo.
- **A6, contagem de checks.** A contagem vem do README, não do diagnóstico estrutural. README e blocos
  concordam entre si e podem estar errados juntos. Obter a contagem do diagnóstico exigiria rodar o diagnóstico
  estrutural dentro da verificação de cada entrega; não medi esse custo nem tentei.
- **C1/C2, revisão do instrumento.** Tocar o gate, o motor, os casos do gate, a conciliação dos fatos,
  `tests/conftest.py` ou `pytest.ini` reprova a entrega, e a mutação **não é executada** sobre uma árvore cuja
  régua foi alterada. O operador libera com `adoption_gates_infra_review = True`. Isso é uma **declaração, não
  uma prova**: quem tem acesso ao processo também pode ligá-la, ou desligar os gates. Alterar o próprio
  orquestrador não é gatilho (um arquivo grande, tocado por muito trabalho legítimo); o gate não se protege disso.
- **C5, orçamento.** O orçamento (900 s no total, 600 s por portão) limita o pior caso, que antes era de cerca de
  70 minutos de bloqueio por entrega. Continua síncrono e sem cache por hash. Esgotar o orçamento reprova a
  entrega por inconclusão, não por culpa dela.
- **C6, fora da raiz.** Reprovar toda entrega com um caminho fora da raiz geraria falsos positivos em massa (por
  exemplo, relatórios em `/tmp`). Em vez disso o veredito passa a existir e lista os caminhos em `fora_da_raiz`
  (até 20, 200 caracteres cada). Quem lê o evento vê que não foi verificado; o gate não verifica a outra árvore.
- **C7, recibo opcional.** Não exigi o recibo na alegação, nem o vinculei ao contrato. A alegação sem recibo
  continua passando se o veredito conferir.
- **A2/C8, formas sem mutação.** Medidas na seção 7. O texto que prometia mais foi corrigido.
- **Divergência preexistente (observada em 05/12/2026, não é achado dos revisores).** O gate compara o estado
  da árvore, não a mudança da entrega. Às 23:14 UTC outra sessão acrescentou o MCP `gemini-mcp` ao
  `opencode.json` antes de atualizar os guias, e a conferência real do repositório passou a apontar os sete
  guias. Nesse estado, **toda** entrega que toca um guia ou uma fonte é reprovada, mesmo sem ter causado a
  divergência. Isso exigiu tornar herméticos os meus testes, que copiavam os guias vivos; o repositório não foi tocado.

## 6. Achados do autor

F1 e F2 vieram de ler o meu próprio código com a pergunta "o que acontece se este dado for hostil". Não tiveram
revisor, então valem menos como evidência independente. F1 (estilo de formatação vindo do README) foi
reproduzido antes da correção. **F2 não teve reprodução "antes" sobre o gate antigo**: a sonda mostra que a
conferência em processo (`synchronize`, o que o gate antigo chamava) não termina em 8 s com um padrão de 7
caracteres e uma fonte de 41 bytes, e que o gate corrigido responde em 3,1 s.

## 7. Zona sem prova de mutação (medida)

O revisor cruzado declarou não ter medido o alcance das formas que o motor não instrumenta nos sete portões.
A contagem por AST (`formas-nao-mutadas.json`) dá, para as funções dos sete portões do R1439 (226 regras
instrumentadas):

| Forma | Contagem |
|---|---|
| Expressões booleanas de topo fora de teste e fora de `and` (limite **superior**) | 10 |
| Predicado atribuído diretamente (limite **inferior** das formas diretas) | 1 |
| `or` fora de teste (valor padrão) | 5 |
| `try/except` que muda o resultado | 7 |
| `while`, `assert`, `match` | 0 |

Para o gate das adoções: 85 regras instrumentadas, 7 expressões booleanas fora de teste (superior), 1 atribuição
direta, 5 `or` fora de teste e 12 `except`. Isso mede o tamanho da zona sem prova de mutação; **não** diz se cada
forma é decisiva nem se algum caso a exercita.

## 8. O que os revisores disseram não ter verificado

| Frente | codex_a | codex_b | claude (cruzado) |
|---|---|---|---|
| 1 Guardião | leu | não leu | leu |
| 2 Fatos | leu | não leu | leu |
| 3 Mutação | só a interação com a frente 6 | leu | leu o motor, não os casos por inteiro |
| 4 DOI | não leu | leu | não leu `CITATION.cff` |
| 5 Intervenções | não leu | leu | não leu `evolution/interventions.py` |
| 6 Ligação ao orquestrador | leu | não leu | leu |

Declarações dos próprios revisores: nenhum executou testes, hooks, scripts ou subprocessos; as reproduções
deles foram deduzidas do código. Ninguém viu o banco real de sessões do OpenCode, o esquema oficial do
`CITATION.cff` nem o pacote efetivamente depositado no Zenodo. Ninguém recalculou os números M1–M5 da medição.
O revisor cruzado não leu o `main.tex` do relatório R1440. **Portanto as frentes 4 e 5 foram lidas por um único
revisor (`codex_b`), e dois dos três achados dele nelas (A4 e A5) ficaram sem veredito cruzado.**

## 9. Custos medidos

- **Fatos:** a conferência passou de cerca de 25–36 ms (em processo) para cerca de 88–100 ms (subprocesso
  com prazo), medido pelo mesmo harness, nos casos que declaram guias.
- **Entregas sem declaração relevante:** 0,013 ms de mediana, contra 0,003 ms sem a ligação (aceite: até +5 ms).
- **Mutação do gate das adoções:** 230,6 s para 85 regras, mais 0,5 s do controle de vacuidade (85 regras, todas
  sobrevivem: a prova não é vazia). Os sete portões do R1439 levaram 219,3 s no total (o do guardião, 166,4 s, é a
  maior parte).
- **Medição antes/depois**, mesmo critério e mesmo hash do harness (`643e169a8c70…`), 21 casos: detecção 0/11 → 11/11,
  falsos positivos 0/8 → 0/8, controle SDD 2/2 → 2/2, eventos neutros idênticos (também idênticos aos da versão
  medida antes da auditoria). Recibos: `../antes.json`, `../depois.json` (versão anterior à auditoria),
  `../depois-pos-auditoria.json` e `../comparacao-pos-auditoria.json`. Limites do próprio corpus: falhas injetadas por
  quem implementou os gates, corpus pequeno, uma máquina.

## 10. Por que isto não é L4 e o que uma pessoa precisa fazer

**O que o L4 exige.** O README define L4 como "artefato independente verificado", via o gate do R1054, e diz que
**não foi emitido**. O gate recebe um JSON com `independent: true`, um `verifier` e o SHA-256 de um **manuscrito**
da pasta de saída; confere o hash, não a independência.

**O que falta, em ordem de importância:**

1. **Alguém que não seja o autor nem um emissor do ecossistema.** Hoje os três revisores são IA do próprio
   Core; o autor das correções é um deles.
2. **Um artefato ao qual o gate possa se ligar.** O gate confere um manuscrito. A auditoria é de código e de
   texto; seria preciso decidir qual manuscrito (por exemplo, o relatório do R1440) o revisor humano assina, e
   que o hash dele fique registrado.
3. **Um humano que refaça as reproduções.** Eu escrevi as sondas e decidi o que é "limite". Uma pessoa deve
   rodar `reproducoes.py` e `red_green.py`, ler as saídas brutas e contestar a minha classificação.

**Roteiro para o auditor:**

1. Ler `escopo.md` e as três `saida-*.txt` e conferir se a tabela da seção 4 omitiu ou reduziu algum achado.
2. Rodar `.venv/bin/python reports/r1441/auditoria/reproducoes.py /tmp/depois.json` e comparar com
   `reproducoes-depois.json` (esperado: 19 "não reproduz" e 5 "reproduz"). Para o "antes" da frente 6, usar o
   gate guardado em `versao-pre-auditoria/`.
3. Rodar `.venv/bin/python reports/r1441/auditoria/red_green.py /tmp/rg.json` (esperado: 31 falham no antigo,
   9 controles, 0 falham no corrigido).
4. Contestar as decisões que tomei: custódia opcional (A5), revisão do instrumento como declaração do operador
   (C1/C2), registrar em vez de reprovar o que está fora da raiz (C6), orçamento de 900 s (C5), critério `r1441-v2`
   das intervenções, e **não** tratar o orquestrador como instrumento (C1).
5. Verificar o que ninguém verificou: o pacote que o Zenodo recebe, o esquema do `CITATION.cff`, o banco real de
   sessões, e a referência real de um contrato cego, que **nunca foi selado** (depende de uma pessoa guardiã).

## 11. Limites desta rodada

Revisão estática por IA; reproduções e classificação feitas pelo autor, que tem interesse no resultado; corpus
de medição criado por quem implementou os gates; uma única máquina; a CI do GitHub não executou (conta bloqueada
por cobrança); o ledger TDD formal segue quebrado por defeito anterior, então o par RED/GREEN é evidência simples
em arquivos, não o ledger. Nada foi publicado, enviado ao GitHub ou submetido a periódico.
