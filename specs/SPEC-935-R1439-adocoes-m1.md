---
spec_id: SPEC-935-R1439
title: Adoções da comparação com o M1 — guardião cego, números com fonte, mutação por regra, DOI e intervenções humanas
component: scientific_lab.blind_guardian; scripts.reconcile_operational_docs; scripts.gate_mutation; evolution.interventions; docs/fatos.json; CITATION.cff
status: specified
test_file: tests
depends_on:
  - SPEC-1054
  - SPEC-935-R448
  - SPEC-935-R462
  - SPEC-935-R822
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1439-1:
      - tests/test_r1439_gate_rules.py::test_guardiao_julga_uma_vez_sem_mostrar_a_referencia
      - tests/test_r1439_gate_rules.py::test_guardiao_reprova_e_so_revela_se_a_pessoa_pedir
      - tests/test_r1439_gate_rules.py::test_guardiao_recusa_referencia_que_ja_esta_no_repositorio
      - tests/test_r1439_gate_rules.py::test_guardiao_detecta_tolerancia_afrouxada_depois
      - tests/test_r1439_adocoes.py::test_terminal_do_guardiao_esconde_o_que_a_pessoa_digita
      - tests/test_r1439_adocoes.py::test_benchmark_bcg_declara_que_nao_e_cego
    R1439-2:
      - tests/test_r1439_adocoes.py::test_numeros_do_readme_conferem_com_as_fontes
      - tests/test_r1439_adocoes.py::test_mudar_a_fonte_reprova_o_texto_e_a_sincronizacao_o_corrige
      - tests/test_r1439_adocoes.py::test_numero_marcado_sem_fonte_e_recusado
    R1439-3:
      - tests/test_r1439_adocoes.py::test_toda_regra_do_portao_tem_um_caso_que_a_protege
    R1439-4:
      - tests/test_r1439_adocoes.py::test_release_traz_orcid_valido_e_marca_o_que_nao_pode_entrar_no_pacote
      - tests/test_r1439_adocoes.py::test_export_ignore_tira_o_caminho_do_pacote_do_git_archive
    R1439-5:
      - tests/test_r1439_adocoes.py::test_intervencoes_contam_so_a_pessoa_e_so_a_sessao_de_origem
---

# SPEC-935-R1439 — Adoções da comparação com o M1

**Pedido (04/12/2026):** implementar as cinco adoções recomendadas pela comparação entre o Core
e o M1, de Jorge Yuri dos Santos Correa (estudo de caso, doi:10.5281/zenodo.23891979; auditoria,
doi:10.5281/zenodo.24785071). Nenhum código do M1 foi copiado nem executado. O repositório do M1 é
público (código da primeira versão sob Apache-2.0); o da arquitetura reduzida é privado. Correção de
05/12/2026: a redação anterior dizia que o código "não é público".

## Problema

O Core verifica que a ferramenta calcula certo, mas com a resposta à vista. Também tem números
no README que ninguém confere, regras de portão que nenhum teste protege e nenhuma medida do
trabalho humano por ciclo.

## Critérios de aceitação executáveis

- `R1439-1` — **Guardião cego.** A referência de uma replicação L3 fica cifrada, fora do
  repositório, com senha que só a pessoa guardiã conhece. O contrato (métricas e tolerâncias) é
  fixado antes. O programa compara uma única vez, sem devolver a referência nem a diferença no
  veredito gravado; recusa referência que já esteja no repositório, contrato alterado depois de
  selado, tolerância negativa e rejulgamento com selo restaurado. A pessoa pode imprimir a
  referência no terminal, para conferência por terceiros, sem gravá-la no repositório. O benchmark
  BCG passa a declarar `reference_visible`.
- `R1439-2` — **Números com fonte.** Cada número marcado no README sai de `docs/fatos.json`, que
  guarda valor, fonte e método. `scripts/reconcile_operational_docs.py` recalcula a partir da
  fonte, falha com `--check` se algo divergir e recusa número marcado sem fonte.
- `R1439-3` — **Uma mutação por regra.** Para cada condição dos portões de publicação, submissão,
  alegações, auditoria, registro de ciclos, guardião e entrega SDD/TDD, há um caso de teste que
  falha quando só aquela condição é desligada, inclusive se o caso passar a ser pulado. Regras
  redundantes são declaradas com o motivo; a mutação mede condições da AST, não a semântica.
- `R1439-4` — **Preparo do DOI.** `CITATION.cff` traz ORCID válido (formato e dígito verificador)
  de toda a autoria, e o `.gitattributes` marca com `export-ignore` o que não pode entrar no pacote
  gerado por `git archive`. Que o pacote efetivamente depositado no Zenodo honre a marca **não foi
  verificado**: conferir a lista de arquivos dele é do autor, antes de depositar.
- `R1439-5` — **Intervenções humanas.** O programa conta mensagens e respostas da pessoa por
  ciclo evolutivo, sem ler o texto das conversas, separa os ciclos sem uma única sessão de origem
  em vez de estimá-los e declara quantos ciclos ficaram fora da janela do banco.

## Fora de escopo

- Publicar no Zenodo, criar release ou alterar o GitHub: são atos do autor.
- Julgar um primeiro contrato cego: exige uma referência escolhida e guardada por uma pessoa.
- Marcar os números do README que não têm fonte legível por máquina no clone.
