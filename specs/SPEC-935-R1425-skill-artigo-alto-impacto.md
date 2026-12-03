---
spec_id: SPEC-935-R1425
title: Skill de redação de artigo científico de alto impacto com prompt-mestre do operador
component: .opencode/skills/artigo-cientifico-alto-impacto
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R469
  - SPEC-935-R470
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1425-C1:
      - tests/test_r1425_skill_artigo_alto_impacto_criteria.py::test_c1_skill_structure_and_routable_ptbr_description
    R1425-C2:
      - tests/test_r1425_skill_artigo_alto_impacto_criteria.py::test_c2_original_prompt_preserved_and_hashed
    R1425-C3:
      - tests/test_r1425_skill_artigo_alto_impacto_criteria.py::test_c3_header_states_auditable_rules_in_ptbr
    R1425-C4:
      - tests/test_r1425_skill_artigo_alto_impacto_criteria.py::test_c4_output_language_gate
    R1425-C5:
      - tests/test_r1425_skill_artigo_alto_impacto_criteria.py::test_c5_acquisition_policy_stated_without_new_authorization
---

# SPEC-935-R1425 — Skill de redação de artigo de alto impacto

## Diagnóstico

O operador forneceu um prompt-mestre de redação de artigo científico (papel,
fluxo de pesquisa em nove fases, disciplina de evidências, formato de entrega
e regras por seção, do título aos agradecimentos) e pediu que fosse
incorporado ao Core. O prompt está escrito em chinês e obriga saída em
português do Brasil. O operador perguntou se escrever prompts, hooks e
skills em chinês reduz o gasto de tokens.

Medição feita nesta rodada, sobre um trecho contíguo do próprio prompt
(1.508 caracteres em chinês) e sua tradução fiel (4.640 caracteres):

| Tokenizador | Chinês | PT-BR | Economia do chinês |
|---|---|---|---|
| DeepSeek-V3 | 873 | 1.343 | 35,0% |
| GLM-4 | 887 | 1.346 | 34,1% |
| Qwen3 | 939 | 1.395 | 32,7% |
| Llama-3.2 | 1.120 | 1.404 | 20,2% |
| OpenAI o200k_base | 1.061 | 1.172 | 9,5% |
| OpenAI cl100k_base | 1.457 | 1.407 | -3,6% |

Limites da medição: uma amostra, um tradutor, tokenizador do Claude não
medido. A economia atinge apenas tokens de entrada; a saída em PT-BR não
muda. O método e a amostra estão em `reports/r1425/`.

Dois fatos do Core restringem onde o chinês pode ser usado:

1. O roteador por atenção tokeniza com `[a-zA-Zà-úÀ-Ú0-9]+`
   (`transformer/embedder.py`). Texto em chinês não gera token: descrição,
   nome e capacidades em chinês ficam invisíveis ao roteamento.
2. A governança do Core depende de revisão humana. Regra que o operador
   precisa auditar deve existir em português.

## Desenho

1. A skill fica em `.opencode/skills/artigo-cientifico-alto-impacto/`.
2. **Forma híbrida**: frontmatter e cabeçalho de regras em PT-BR; corpo com
   o prompt-mestre original, sem alteração, entre os marcadores
   `<!-- PROMPT-ORIGINAL:INICIO -->` e `<!-- PROMPT-ORIGINAL:FIM -->`.
3. **Proveniência**: `references/PROVENIENCIA.json` registra SHA-256, número
   de caracteres e de bytes do corpo. O corpo foi copiado do histórico local
   de prompts, não redigitado. O teste confere corpo e manifesto.
4. **Regras do Core no cabeçalho**, em PT-BR: saída em português do Brasil;
   proibição de inventar referência, autor, ano, página, DOI ou dado;
   marcação `[VERIFICAR]`; ausência de promessa de Qualis, nota ou aceite;
   precedência dos gates do Core sobre o corpo; divisão de trabalho com as
   skills `pesquisa-artigo-qualis-a1` e `artigo-academico-abnt`.
5. **Gate de idioma da saída**: `scripts/verificar_saida_ptbr.py` reprova
   texto com caracteres chineses, japoneses, coreanos ou pontuação de largura
   total, e avisa sobre os usos de português europeu que o próprio prompt
   proíbe. O gate detecta violação; não garante que o texto esteja em PT-BR.
6. **Aquisição de texto integral**: a skill não cria autorização nova. O
   cabeçalho remete às políticas vigentes (`open_science_only`, R469, e
   resolvedor restrito opcional com base legal declarada, R470).

## Regras

- O corpo não é editado sem recalcular a proveniência.
- A frase do corpo segundo a qual a regra de idioma não pode ser sobreposta
  vale dentro da skill; não se sobrepõe aos gates do Core.
- A skill não busca, não baixa e não cita por conta própria: descreve como
  o agente que a carrega deve trabalhar com as ferramentas do Core.

## Fora de escopo

- Tradução do corpo para português.
- Conversão de outras skills, hooks ou prompts para chinês.
- Qualquer mudança em `research/downloader.py`, na auditoria de acesso
  aberto ou nas specs R468, R469 e R470.

## Critérios de aceitação executáveis

- `R1425-C1`: a skill existe; `name` é igual ao diretório; a descrição tem
  entre 80 e 1024 caracteres, não contém caracteres chineses e gera ao menos
  doze tokens no tokenizador do roteador do Core.
- `R1425-C2`: o texto entre os marcadores confere em SHA-256, caracteres e
  bytes com `references/PROVENIENCIA.json`, é majoritariamente chinês e
  contém as duas declarações de saída obrigatória em PT-BR do original.
- `R1425-C3`: o cabeçalho, em PT-BR e sem caracteres chineses, declara
  saída em português do Brasil, proibição de invenção, `[VERIFICAR]`,
  ausência de promessa de Qualis ou aceite, precedência dos gates do Core e
  o comando do gate de idioma.
- `R1425-C4`: o gate aprova texto em PT-BR com Abstract em inglês, reprova
  linhas com caracteres chineses ou pontuação de largura total indicando a
  linha, avisa sobre `ficheiro` e `equipa`, declara seu limite e devolve
  códigos de saída 0, 1 e 2.
- `R1425-C5`: o cabeçalho declara a política de aquisição vigente
  (`open_science_only`, sem contorno de paywall) e não contém autorização
  nova relativa a Sci-Hub.

## Evidência

O corpo desta spec não é editado depois da fase RED. A evidência fica nos
recibos do histórico TDD local, em `reports/r1425/README.md` (medição de
tokens, método, amostra e limites) e no ciclo do registro de evolução.
