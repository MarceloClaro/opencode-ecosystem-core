---
spec_id: SPEC-935-R1386
title: Restauração isolada do runtime Playwright MCP
status: implemented
version: 1.0
component: integrations/browser_bridge
round_id: R1386
test_file: tests/test_r1386_browser_runtime_recovery.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1386-STATUS:
      - tests/test_r1386_browser_runtime_recovery.py::test_status_fails_closed_when_action_dependency_is_missing
    R1386-ISOLATION:
      - tests/test_r1386_browser_runtime_recovery.py::test_status_checks_isolated_paths_without_launching
    R1386-PACKAGE:
      - tests/test_r1386_browser_runtime_recovery.py::test_installed_runtime_matches_pinned_package_when_provisioned
---

# SPEC-935-R1386 — restauração isolada do runtime Playwright MCP

## Problema

O BrowserBridge exige `@playwright/mcp@0.0.83` no runtime local isolado, mas o
diretório `~/.local/share/opencode-core/playwright-mcp/node_modules` está
ausente. Node v24.22.3 e Chromium 1252 já existem. A ferramenta `websearch`
também retornou HTTP 402/429; esta especificação não presume que a restauração
do browser corrija a disponibilidade do provedor externo de busca.

## Escopo e limites

- Restaurar o pacote oficial Microsoft `@playwright/mcp@0.0.83` somente sob
  `~/.local/share/opencode-core/playwright-mcp/`, mantendo Chromium e Node
  existentes.
- Fixar a dependência no `package.json`/`package-lock.json` local do runtime e
  conferir o SRI publicado pelo registry antes da instalação. Instalação sem
  scripts de pacote.
- Não alterar `opencode.json`, configuração global, região/modelo Global,
  configurações de proxy do sistema, nem instalar dependências no Python global.
- Verificar status e uma navegação somente leitura a uma página pública com
  origem explicitamente permitida. O status deve detectar também os módulos
  Python usados no caminho de execução (`mcp`, `anyio` e `sniffio`). Não clicar,
  preencher formulários ou autenticar.
- Tratar o erro 402/429 do serviço de `websearch` como indisponibilidade externa;
  mitigação é usar o browser restaurado e/ou `fetch` direto para fontes públicas,
  sem alegar que a API de busca foi reparada.

## Critérios de aceitação

1. **AC1 / RED:** o teste focal falha antes da restauração porque o runtime
   reporta o pacote/launcher ausente.
2. **AC2:** o runtime contém `@playwright/mcp` exatamente na versão 0.0.83 e o
   SHA-512 do tarball corresponde ao `dist.integrity` publicado pelo npm.
3. **AC3:** `BrowserBridge.status()` informa `completed`/`available` apenas
   quando os módulos `mcp`, `anyio` e `sniffio` necessários à execução estão
   presentes; identifica launcher isolado, Node e Chromium existentes e mantém
   `browser_executed=false` (status não inicia browser). A falta de qualquer
   módulo de execução deve resultar em `unavailable` com causa legível.
4. **AC4:** uma execução read-only pelo browser chega à origem autorizada,
   retorna título/conteúdo e confirma o fechamento da sessão; evidência local
   fica identificada por SHA-256.
5. **AC5:** não há alterações na configuração OpenCode global e não se modifica
   nem se remove Chromium/Node previamente existentes.
6. **AC6:** HTTP 402/429 de `websearch` é relatado como falha do serviço de busca;
   a disponibilidade alternativa do browser/fetch é verificada separadamente.

## Plano TDD e verificação

- Executar primeiro o teste focal contra o runtime atual (RED).
- Restaurar o pacote em diretório isolado usando metadados SRI do registry e
  `--ignore-scripts`; não executar scripts de terceiros.
- Reexecutar o teste focal (GREEN), consultar `ecosystem_browser` em `status` e
  então fazer um único `run` de leitura em página pública previamente escolhida.
- Registrar hashes, URLs, versões, saídas, limitações e reflexão no Evolution
  Registry/MetaBus. Não considerar status de instalação como prova de navegação.

## Critérios de aceitação executáveis

- `R1386-STATUS` — status recusa execução se qualquer dependência Python direta
  (`mcp`, `anyio`, `sniffio`) estiver ausente e indica a causa.
- `R1386-ISOLATION` — status identifica apenas caminhos do runtime informado e
  não inicia nem altera o Chromium durante a verificação de instalação.
- `R1386-PACKAGE` — instalação provisionada aponta a versão 0.0.83, SRI exato
  do registry e pins Python correspondentes; em CI limpo este teste pode ser
  ignorado se o runtime host-local não estiver provisionado.

## Achado durante a verificação

Após a instalação do launcher, o status passou a `completed`, mas o primeiro
`run` falhou antes de abrir o browser: o ambiente `.venv` do Core não contém
`sniffio`, importado diretamente por `BrowserBridge.action()`. Portanto, o
status inicial verificava o SDK MCP, mas não todos os módulos Python do caminho
de execução. A correção deve tornar essa verificação fail-closed e declarar a
dependência direta para a reinstalação do ambiente. AnyIO também é uma
dependência importada diretamente pelo BrowserBridge; ambas foram adicionadas
ao manifesto mínimo como pins explícitos.

## Resultado observado — 2026-11-30

- RED inicial de setup: o primeiro runner de teste não tinha `anyio`; a suíte
  foi movida para um venv de teste dedicado e isolado. No venv corrigido, o teste
  focal falhou pelo motivo esperado: pacote/launcher MCP ausentes.
- RED adicional reproduzido: após a restauração do pacote, um teste demonstrou
  que `status()` dizia `completed` mesmo com `sniffio` ausente. O status foi
  atualizado para exigir `mcp`, `anyio` e `sniffio`.
- Registry npm consultado: `@playwright/mcp@0.0.83`, Apache-2.0, origem
  `microsoft/playwright-mcp`; `dist.integrity` publicado:
  `sha512-oNcl+Ae2/IAjhfPeP46BfIkSakfmprY+aOtkv5MjrQ4lPav4/yNtPhL0iq8SlIM90oApWgBDUxaNKvktazUKOg==`.
  `npm pack` local produziu tarball de 24.095 bytes e o SHA-512 calculado
  coincidiu com esse SRI. A instalação foi feita no runtime isolado com
  `--ignore-scripts`; `package-lock.json` conserva o mesmo SRI e a versão exata.
- Runtime: Node v24.22.3; `@playwright/mcp` 0.0.83; Chromium existente foi
  preservado (SHA-256
  `e44893f0eb826ba2e9c0e44e182f910e8d8473ce00b9eb7ae7a652512f02cd78`).
  Foram adicionados `anyio==4.16.0` e `sniffio==1.3.1` a `requirements.txt`; o
  venv local do Core contém `mcp==1.28.1`, `anyio==4.16.0` e `sniffio==1.3.1`.
- GREEN: teste focal R1386 passou 5/5; regressão R824 passou 31/31. O doctor
  executado pelo venv do projeto ficou `degraded` (17 pass, 5 warn, 0 fail,
  principalmente provedores/CLIs opcionais ausentes) e reportou o browser como
  pass. Não se confundiu esse inventário com execução.
- Status MCP observado: `available=true`, versão 0.0.83,
  `browser_executed=false`, `verification=installation_only`.
- Smoke test real somente leitura em `https://example.com/`: status completed,
  `browser_executed=true`, ações `navigate` e `read`, título “Example Domain”,
  fechamento confirmado. Evidência integral:
  `.opencode/browser/evidence/c49afde9ae264e89e19bb206ddcda5b6f9656c16a4c7c7cffc137cd7913e2401.json`,
  SHA-256 `c49afde9ae264e89e19bb206ddcda5b6f9656c16a4c7c7cffc137cd7913e2401`.
  O receipt mantém `externally_validated=false`.
- Mitigação de busca testada: Google e DuckDuckGo exibiram desafios anti-bot; não
  foram resolvidos. A navegação para Bing trouxe apenas a estrutura da página e
  o fetch HTTP foi recusado por `robots.txt` em `/search`; nenhum contorno foi
  tentado. A API externa `websearch` continua sujeita aos erros HTTP 402/429 já
  observados. Logo, o browser foi restaurado para navegação/leitura direta, mas
  a busca geral não foi reparada; usar URLs oficiais conhecidas e fontes/API
  permitidas via fetch, ou um provedor de busca autorizado e disponível.
- Risco residual: a dependência Playwright instalada espera Chromium revision
  1247, enquanto o runtime preservado contém Chromium 1252 (Google Chrome for
  Testing 157.0.8103.15; Playwright metadata esperava 155.0.8059.12). O smoke
  básico completou, mas não é validação abrangente de compatibilidade; a revisão
  1247 não foi baixada nem o Chromium existente foi substituído.
- Execução de integração adicional: busca browser por raw GitHub excedeu 90 s;
  isso não invalida o smoke público concluído. O conteúdo raw conhecido pode
  continuar sendo consultado por fetch direto quando a origem responder.
- A2A: CFP postado, mas o Blackboard registrou tarefa `blocked` sem voluntário
  elegível. Uma revisão somente leitura por `code-reviewer` identificou, entre
  outros pontos, a dependência ausente de `sniffio`, a necessidade de pin para
  `anyio`, o risco da revisão Chromium e cobertura de integridade; os itens
  corrigíveis foram endereçados ou registrados acima.
- Nenhuma alteração foi feita em `opencode.json` ou em configuração global;
  instalação ficou em `~/.local/share/opencode-core/playwright-mcp`, as
  dependências Python no venv local, e a evidência da navegação no workspace.
