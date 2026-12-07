---
spec_id: SPEC-935-R1444
title: Commit das alterações autorizadas e integração não destrutiva de origin/main
component: operacao-git
status: ready_for_commit
test_file: tests/test_r1444_git_docs.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1444-D1:
      - tests/test_r1444_git_docs.py::test_todos_os_guias_estao_sincronizados
    R1444-D2:
      - tests/test_r1444_git_docs.py::test_correcao_de_fonte_e_isolada_e_idempotente
    R1444-D3:
      - tests/test_r1444_git_docs.py::test_sincronizacao_preserva_conteudo_editorial
---

# SPEC-935-R1444 — Commit e pull com preservação de trabalho

## Objetivo e autorização

Em 06/12/2026 o operador escolheu explicitamente **Todas as alterações** para
revisão, commit e pull. A autorização não inclui push, rebase, descarte de
arquivos, alteração de credenciais nem correções funcionais alheias à operação.

## Estado inicial observado

- Branch `main`, upstream `origin/main`, HEAD `f9a31076`.
- Após fetch: cinco commits exclusivamente locais e quatro exclusivamente remotos.
- Há alterações rastreadas, um arquivo previamente preparado no índice e arquivos
  novos, incluindo dados científicos e uma skill de terceiro com licença MIT.
- As alterações anteriores em `~/.config/opencode`, `~/.bashrc` e `~/.profile`
  estão fora deste repositório e não serão incluídas.
- Doctor com o Python de `.venv`: 17 verificações estruturais passando, cinco
  avisos de infraestrutura opcional e nenhuma verificação falhando.
- Durante a revisão outra sessão criou o checkpoint `bf82937f` (R1443).
  Ele deve ser preservado; o número de commits exclusivamente locais passou a seis.
- O checkout é esparso. Não restaurar nem incluir como exclusões os milhares de
  caminhos `skip-worktree` que estão ausentes por escolha anterior do operador.
- O hook local `post-commit` tenta push automático. Para respeitar o escopo sem
  push, desabilitar hooks somente nas invocações desta operação usando
  `git -c core.hooksPath=/dev/null`; não alterar a configuração persistente.

## Critérios de aceitação

1. Inventariar todos os caminhos pendentes e preservar as alterações existentes.
   Examinar segredos sem imprimir valores, licenças, sintaxe e integridade.
2. Executar as suítes locais pertinentes às mudanças R1430/R1436–R1443; registrar
   comandos, resultados, skips e limitações. Não confundir teste omitido com aprovado.
3. Nenhum commit se houver segredo, regressão não resolvida ou arquivo não revisado.
   Não corrigir código de outros trabalhos silenciosamente para obter testes verdes.
4. Revisar o índice completo e produzir commit somente com o conteúdo autorizado.
   A cópia de código de terceiro não autoriza executar seus scripts ou hooks.
   Preparar apenas os caminhos inventariados, não caminhos omitidos pelo checkout
   esparso. Se HEAD ou conteúdo mudarem por concorrência, reexaminar antes de gravar.
5. Integrar o remoto com `git pull --no-rebase --no-edit origin main`, preservando
   os commits dos dois lados. Parar e informar se surgirem conflitos; não escolher
   automaticamente uma versão nem executar reset, clean ou force.
6. Conferir novamente a suíte relevante, a ancestralidade de `origin/main`, o
   estado final do Git e o hash do commit. Não afirmar sincronização com push.

## Verificação e limites

Esta é uma operação de versionamento, não a implementação de uma funcionalidade.
Não se inventará um histórico RED→GREEN para código já existente. A validação
consiste em executar os testes dos trabalhos recebidos, controles de segurança e
checagens Git antes e depois da integração. Revisão automatizada é interna, não
validação externa. O registro de resultado deve distinguir commit concluído,
pull concluído, conflitos, avisos de ambiente e eventual impedimento.

As dependências científicas existentes podem ser fornecidas pelo ambiente
`/tmp/opencode/domain-runtimes/science-unified/.venv`, sem instalação nova.
Logs operacionais ficam em `/tmp/opencode/r1444-git-sync/`, fora do commit.

## Resultado do preflight — bloqueado antes do commit

- Varredura heurística: 189 arquivos examinados, 87 Python e 29 JSON analisados
  estaticamente; nenhum padrão de segredo ou erro de sintaxe encontrado.
- Workflow de revisão `workflow-9ba2d1123a404eab85b251ac457fb339`: bloqueado,
  nenhum agente interno elegível atribuído, nenhuma inferência executada.
  A revisão delegada não é apresentada como concluída.
- Suíte pré-commit interrompida após 357,80 segundos porque já apresentava falhas:
  41 testes passaram, dois falharam, 19 avisos; restante não concluído.
- Os dois bloqueadores foram reexecutados isoladamente e falharam novamente:
  `test_numeros_do_readme_conferem_com_as_fontes` e
  `test_mudar_a_fonte_reprova_o_texto_e_a_sincronizacao_o_corrige`, em
  `tests/test_r1439_adocoes.py`. A documentação está divergente das fontes e
  a expectativa do segundo teste não contempla os demais guias a sincronizar.
- Recibos: `precommit.log`, `precommit.xml`, `documentation-blockers.log` e
  `documentation-blockers.xml`, no diretório operacional acima.
- Nenhum commit, pull, push, descarte ou alteração funcional foi executado por
  esta tarefa. A correção da documentação/testes depende de autorização adicional.

## Emenda autorizada — correção documental

Depois do bloqueio, o operador escolheu **Corrigir e continuar**. Fica autorizada
a atualização dos blocos gerados e de `docs/fatos.json` com o sincronizador
existente. Não alterar fontes de evidência, números históricos nem parâmetros
científicos. A expectativa do teste R1439 deve partir de uma cópia sincronizada,
isolando a mudança de fonte que pretende testar. A conferência do repositório
deve abranger todos os guias, em vez de aceitar divergências fora do README.

## Critérios de aceitação executáveis

- `R1444-D1` — nenhum dos guias ou fatos gerados diverge de suas fontes.
- `R1444-D2` — após preparar uma cópia sincronizada, mudar a fonte de WER deve
  alterar exatamente fatos e README, restaurar o texto correto e ser idempotente.
- `R1444-D3` — a sincronização de inventário preserva conteúdo editorial de todos
  os guias, incluindo blocos acrescentados por outras sessões.

O RED deve ser observado antes da correção dos documentos. A regressão do ajuste
documental não exige repetir as campanhas caras de mutação integral dos sete
gates; a exclusão desses sete casos deve ser explícita no recibo, sem remover
testes nem alegar execução da suíte global. Os testes unitários dos motores e
dos gates continuam no escopo da regressão.

## Integração concorrente e ambiente

Outra sessão concluiu R1445 e integrou o remoto, chegando ao HEAD `25ccea7a`.
Esses commits não são atribuídos à execução R1444. A suíte nova R1431 foi trazida,
mas o pacote `learning/` permaneceu ausente por não fazer parte dos cones locais.
Se `learning/` estiver inteiramente ausente e versionado no HEAD, é permitido
materializar **somente esse pacote novo** via Git, sem restaurar os demais caminhos
esparsos, mudar fontes ou descartar arquivos. Isso permite testar o código já
integrado; não é uma nova implementação nem mudança das escolhas esparsas anteriores.

O RED documental foi observado (`docs-red.xml`: uma falha por divergência e dois
testes aprovados) e o GREEN focal passou (`docs-green.xml`: cinco testes).
O SpecVerifier aprovou os três critérios documentais em `criteria_only`, com
evidência runtime válida. O histórico TDD formal do repositório não foi atestado:
a tentativa de captura integral excedeu 120 segundos; não confundir esses dois gates.

Durante a operação surgiram novos arquivos de outro trabalho em
`reports/artigo_mineral_v4_20261207/`. Eles não pertencem ao inventário autorizado
inicial e serão preservados fora do commit. O conjunto é delimitado por
`inventory-precommit.json`, acrescentando apenas `tests/test_r1444_git_docs.py`
e `installer/windows/README.md` da correção autorizada. Preparar o candidato a
partir do HEAD com índice temporário e `git add --sparse` **somente para essa
lista explícita**; isso inclui os pilotos/bundle já inventariados fora dos cones,
sem inserir outros arquivos omitidos ou recém-criados por sessões paralelas.

## Evidência de prontidão do conjunto revisado

- `docs-red.xml`: uma falha funcional observada antes da correção; dois testes
  já passando. `docs-green.xml`: os três critérios e os dois bloqueadores R1439
  passaram depois da correção, sem remover verificações.
- `learning-green.xml`: 21 testes passaram depois de materializar `learning/`
  diretamente do HEAD, sem alterar seu conteúdo versionado.
- `regression-ready.xml`: **610 testes passaram**, sete campanhas integrais de
  mutação R1439 foram explicitamente desmarcadas, 19 avisos de normalização FITS;
  359,46 segundos. A regressão inclui a campanha do gate de adoções R1441.
  Isso não é a suíte global do repositório.
- SpecVerifier documental: três critérios aprovados em `criteria_only`,
  `runtime_evidence_valid=true`, `red_history_valid=false`; não é atestado do
  histórico TDD integral nem entrega de software certificada.
- Revisão interna pelo primário: `task-06e08b13`, agente `test-engineer`, executor
  Codex. Leitura estática concluiu que o ajuste não enfraquece o gate. Apontou
  que os testes documentais ainda leem a contagem de checks do README; a contagem
  de 22 checks foi conferida separadamente no doctor real desta operação.
- `git diff --check` tem 131 avisos em 12 fontes byte a byte: dois documentos
  upstream da skill e dez respostas textuais Horizons. Seus hashes são cobertos
  pelos testes de integridade. Não normalizar essas fontes para ocultar avisos.
  A checagem delimitada ao conteúdo first-party passou, sem mudar `.gitattributes`
  para desligar regras ou suprimir erros do código.

O commit e o pull só serão considerados concluídos quando houver comandos Git
efetivamente bem-sucedidos e hashes registrados; esta seção registra a prontidão
anterior à operação, não antecipa seu resultado.
