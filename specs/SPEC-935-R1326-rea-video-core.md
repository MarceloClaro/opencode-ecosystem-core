---
spec_id: SPEC-935-R1326
title: Integração governada do rea-video ao primário do Core
component: integrations.rea_video_service
status: specified
version: 1.0.0
test_file: tests/test_r1326_rea_video_core.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1326-READ:
      - tests/test_r1326_rea_video_core.py::TestReadOnly
    R1326-POLICY:
      - tests/test_r1326_rea_video_core.py::TestPolicy
    R1326-EXECUTION:
      - tests/test_r1326_rea_video_core.py::TestExecution
    R1326-SUMMARY:
      - tests/test_r1326_rea_video_core.py::TestSummary
    R1326-ARTIFACTS:
      - tests/test_r1326_rea_video_core.py::TestArtifacts
    R1326-ROUTES:
      - tests/test_r1326_rea_video_core.py::TestRoutes
    R1326-DOCS:
      - tests/test_r1326_rea_video_core.py::TestDocumentation
---

# SPEC-935-R1326 — rea-video sob MarceloClaro

## Objetivo

Completar o adaptador R1116 existente, sem duplicá-lo: expor status, doctor,
summary e decompose pela CLI principal, pelo orquestrador e pelo gateway MCP.
O pedido autoriza alterações no Core, não instalação de dependências externas,
download de modelos, envio de mídia, inferência paga ou geração de vídeo.

## Fonte observada

- Repositório: https://github.com/JuneYaooo/rea-video
- Commit inspecionado: `c7162340f94b0b6fc61d0bfeb3c6f0fbe8a4f166`.
- Licença do código: Apache-2.0. Pesos e mídia têm termos próprios.
- A leitura de `cli.py` constatou VLM por preferências e downloads opcionais por
  stems/OCR/ASR/speakers. A classificação atual usa `shots[].base.label` e
  `shots[].base.confidence`; o R1116 só lia campos planos.
- Fontes serão descritas por URLs fixadas e hashes em manifesto, sem incorporar
  ou executar código upstream. Inspeção não prova precisão de classificações.

## Contrato

1. `status` e `doctor` normais não executam o CLI externo; diagnóstico de presença
   não significa runtime testado. A sonda legada `status(run_help=True)` continua
   explícita e não é exposta pela nova fachada. `summary` só lê um JSON local.
2. `decompose` real exige `yes is True`; dry-run não cria saída nem executa.
   O perfil suportado desativa explicitamente VLM, OCR, ASR, stems, speakers,
   survey, moments e packaging. `vlm=True` e passthrough de ambiente são bloqueados.
3. Opções livres são substituídas por allowlist de flags que apenas desativam
   recursos; não aceitar `--out`, `-o`, `--env-file=...`, abreviações, URLs,
   posições extras ou opções desconhecidas. `lang` só aceita en/zh; timeout é
   número finito positivo até 1800 s; booleanos são estritos.
4. O processo recebe ambiente mínimo, HOME/cache/prefs/TMP e cwd temporários
   dentro da saída autorizada, sem herdar credenciais, PYTHONPATH ou preferências.
   Executar sem shell e sem stdin. Cancelamento/timeout limpam o grupo POSIX;
   logs têm limite. Isto não é sandbox de filesystem/rede: um executável
   adulterado ou o `.env` da instalação continuam fora da garantia do adaptador.
5. Saídas ficam em `out/` do cwd ou `/tmp/opencode`, salvo raízes explícitas apenas
   na API Python de baixo nível. O vídeo não pode estar dentro da saída.
   Inventário não segue symlinks. SHA-256 é calculado em streaming. Exit code
   zero sem VIDEO.md e breakdown.json válido não é sucesso completo.
6. `summary` suporta campos atuais e legados, rejeita estrutura/UTF-8/JSON
   inválidos e tamanho excessivo, não trata bool/NaN como confiança numérica.
   Incerteza e disputa são contadas separadamente; o resumo não valida rótulos.
7. A fachada aceita apenas campos tipados por operação; erros viram respostas
   controladas sem sucesso fictício. CLI retorna 0 para sucesso/plano, 1 para
   falha/ausência e 2 para pedido inválido/bloqueado. MCP usa o mesmo primário.
8. Observações no MetaBus contêm operação, status e hashes, não o texto dos
   relatórios. Todos os resultados distinguem observação local, execução e
   ausência de validação externa; não há promoção de confiança.

## Critérios de aceitação executáveis

- `R1326-READ` — status/doctor não iniciam subprocesso; ausência é explícita e
  sonda opt-in não herda segredo do ambiente.
- `R1326-POLICY` — consentimento, tipagem, limites e allowlist fechada impedem
  escapes antes de criar saída ou iniciar processo.
- `R1326-EXECUTION` — CLI hermético comprova flags, ambiente/cwd, dry-run,
  artefatos, exit codes e limpeza do grupo em timeout/cancelamento.
- `R1326-SUMMARY` — estruturas atual/legada, contagens e casos inválidos cobertos.
- `R1326-ARTIFACTS` — symlinks não são inventariados; entrada não pode ser saída;
  resultado parcial não é sucesso; hashes correspondem aos bytes observados.
- `R1326-ROUTES` — orquestrador, CLI principal e MCP usam a mesma fachada, com
  auditoria delimitada e sem aceitação de configurações desconhecidas.
- `R1326-DOCS` — manual, skill e manifesto fixado descrevem uso, termos, limites
  e instalação externa pendente, sem alegar que o runtime foi executado.

## Plano SDD/TDD

Registrar RED com a suíte nova antes de implementar; não alterar o contrato
para mascarar falhas. GREEN com a mesma suíte; executar a regressão R1116 e as
rotas MCP/CLI relevantes. Aplicar SpecVerifier com histórico RED/GREEN pareado,
conferir diff e doctor. Se a árvore mudar concorrentemente, congelar fontes e
registrar novo par sem alegar cronologia anterior. Preservar alterações alheias.

## Não objetivos

Não instalar upstream ou pesos; não chamar provedores; não executar vídeo real,
render, remake-run/remake-plan/capsule; não alterar permissões globais/MCPs de
terceiros, criar agentes ou publicar no GitHub. A revisão delegada foi bloqueada
antes de inferência (workflow `rea-video-r1326-design`); não alegar revisão externa.
