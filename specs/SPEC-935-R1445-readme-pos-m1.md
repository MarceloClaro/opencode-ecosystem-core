---
spec_id: SPEC-935-R1445
title: README com avaliação pós-M1 e commit/pull não destrutivos
component: README.md; operacao-git
status: specified
test_file: tests/test_r1445_readme_pos_m1.py
depends_on:
  - SPEC-935-R1441
  - SPEC-935-R1443
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1445-1:
      - tests/test_r1445_readme_pos_m1.py::test_readme_explica_as_implementacoes_pos_m1
    R1445-2:
      - tests/test_r1445_readme_pos_m1.py::test_medicao_pareada_confere_com_o_recibo_r1441
      - tests/test_r1445_readme_pos_m1.py::test_resultados_r1443_conferem_com_manifesto_e_recibos
    R1445-3:
      - tests/test_r1445_readme_pos_m1.py::test_avaliacao_distingue_rigor_interno_de_validacao_externa
      - tests/test_r1445_readme_pos_m1.py::test_links_locais_da_atualizacao_apontam_para_artefatos
      - tests/test_r1445_readme_pos_m1.py::test_spec_tem_tres_criterios_executaveis
---

# SPEC-935-R1445 — README pós-M1 e integração Git preservando trabalho

## Pedido e limites

Em 06/12/2026 o usuário pediu commit e pull, atualizando o README com implementações,
avaliação da evolução e mudanças posteriores à comparação com o M1. Não há pedido de push,
rebase, descarte, inclusão irrestrita de arquivos pendentes ou alteração de dados das crianças.

O checkpoint R1443 já está no commit `bf82937f`. `README.md` tem mudanças anteriores de outra
sessão e existe uma spec R1444 de sincronização independente. Esta rodada não altera essa spec,
não se apropria de sua autorização e só inclui no commit o próprio trecho documental, testes,
spec e registro R1445. O trabalho de outras sessões e o índice previamente preparado são preservados.

## Critérios de aceitação executáveis

- `R1445-1` — acrescentar bloco delimitado por `pos-m1-r1445:start/end`, com implementações
  R1439/R1440/R1441/R1443: guardião, fontes dos números, mutação, ligação ao orquestrador,
  separação de papéis, resolução de especialistas e vínculo de custódia. Não alegar que ID
  resolvido comprova execução do agente nem que todo contrato legado passa a exigir papéis.
- `R1445-2` — os números vêm dos recibos existentes, sem inventar uma medição nova: detecção
  R1441 0/11 → 11/11, falsos positivos 0/8 e controle 2/2; R1443 com 40 testes focais, regressão
  de 538 testes, mutação com 42 condições do guardião e 102 das adoções, zero sobreviventes.
  Contagens são snapshots de escopos distintos, não soma de testes independentes nem suíte global.
- `R1445-3` — avaliação qualitativa ancorada em evolução de engenharia/controle da entrega,
  não superioridade ao M1 ou qualidade científica. Declarar revisão interna, A5/mesma conta,
  histórico TDD formal pendente no R1443 e duas falhas preexistentes naquele checkpoint;
  não promover L4, validação externa, nota, aceite ou equivalência científica. Links locais existem.

## Operação Git e aceitação observável

1. Consultar memória, executar doctor e registrar HEAD, upstream, índice, estado esparso e
   caminhos pendentes. Hooks desativados por invocação, porque post-commit tenta push.
2. Executar RED antes de atualizar o bloco e GREEN depois; obter revisão interna separada.
3. Construir o README do commit a partir do HEAD mais o bloco próprio; não incluir as alterações
   anteriores de outra sessão. Índice temporário, inspeção do diff e verificação de concorrência
   em HEAD antes do commit. Não usar `git add .`, `git reset --hard`, `git clean` ou stash global.
4. Fazer pull com merge (`--no-rebase --no-edit --no-autostash`) em worktree temporário, sem
   checkout dos dados de crianças. Não executar hooks recebidos do remoto. Em conflito, parar.
5. Promover o resultado para `main` apenas por fast-forward, com o HEAD esperado e sem caminhos
   de integração que colidam com alterações pendentes. Se houver colisão, não aplicar à árvore
   compartilhada; conservar o resultado isolado e informar o impedimento.
6. Verificar ancestrais dos commits local/remoto, teste documental pós-integração, preservação do
   índice/conteúdo alheio e registrar os hashes. Nenhum push nem alegação de sincronização remota
   de saída: pull só traz e integra o remoto.

Os testes documentais não fingem um teste RED de Git. A operação Git é validada pelos comandos
reais, conflitos, ancestrais e hashes, não por simuladores tratados como execução concluída.
Se outra sessão mover HEAD ou editar um caminho em curso, reexaminar antes de gravar; não
sobrescrever seu trabalho. Todo resultado distingue commit, pull isolado, promoção e bloqueios.
