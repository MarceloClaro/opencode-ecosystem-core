---
spec_id: SPEC-935-R1275
title: Catálogo integral e grants locais exatos no túnel MCP
component: integrations.ecosystem_mcp_tunnel
status: proposed
test_file: tests/test_r1275_tunnel_catalog_local_grants.py
supersedes: SPEC-935-R1257
---

# SPEC-935-R1275 — Catálogo integral e grants locais

## Objetivo e autorização

Corrigir a divergência entre a escolha do operador (catálogo total e grants
locais exatos para `ecosystem_run`/`ecosystem_workflow`) e R1257, sem ampliar
permissões por prefixo, descoberta ou seleção remota. Este ciclo cobre somente
código, testes e documentação locais. Não inicia/reinicia o túnel, não abre
rede, não chama ferramentas MCP reais, não cria grants reais e não executa
commit/push. O timer de checkpoint automático deve permanecer desabilitado.

`integrations/chatgpt_status_mcp.py` deve permanecer byte a byte idêntico ao
baseline `9251190e8f9bfb98ff96e6099e60a695285df84a`.

## Critérios de aceitação executáveis

- `AC1` — Inventário visível: `tools/list` expõe todos os 27 nomes explicitamente
  registrados no contrato Core quando o filho fornece os 27 descritores. Filtra
  nomes desconhecidos. Se faltar um nome conhecido, falha com erro genérico em
  vez de devolver catálogo parcial. O resultado é testado contra o registro
  FastMCP efetivamente construído em runtime, sem iniciar servidor ou chamar
  ferramenta.
- `AC2` — Bloqueio visível: `ecosystem_scientific_plugins` e
  `ecosystem_gemini_notebook` permanecem visíveis para inventário, com descrição
  de bloqueio permanente, mas `tools/call` sempre os nega, mesmo com grant.
- `AC3` — Chamadas locais: ferramentas de leitura mantêm argumentos estritos.
  Outras ferramentas conhecidas exigem grant local exato de uso único. O grant
  casa ferramenta, operação, hash canônico dos argumentos completos, workspace,
  efeitos, alvos e hash da SPEC; seleção opcional de ID pelo cliente nunca cria
  autoridade. Sem seleção do cliente, só é aceito um único grant compatível;
  ambiguidades, replay, grants expirados ou arquivo inválido são negados.
- `AC4` — Delegação grantável: `ecosystem_run` e `ecosystem_workflow` não são
  proxies genéricos de MCP; podem ser autorizados por grant local exato. Run
  exige executor explícito entre `claude`, `codex` e `antigravity`, `task` e
  `spec_id` igual à SPEC do grant. Workflow exige 1–8 nós, executor explícito
  por nó, `spec_id` igual à SPEC do grant em todos os nós, IDs únicos e
  dependências válidas. Operação start/resume, orçamento, timeout, flags,
  executor(es) e todos os argumentos integram o hash integral. O escopo usa
  efeitos `delegation`, `local_write` e `network`, e alvos `executor:<id>`.
  Isso registra o destino declarado; não é sandbox nem intercepta efeitos
  transitivos internos do executor.
- `AC5` — Emissão local: CLI offline lê argumentos JSON de arquivo regular local,
  mostra argumentos canônicos, SPEC/hash, efeitos, alvos, prazo e ID, e só grava
  grant após confirmação interativa exata. Arquivo/diretório de autorizações
  permanecem privados, same-UID, sem symlink/hardlink e com modos 0600/0700;
  gravação é bloqueada, validada e sincronizada antes de retornar. Nenhum grant
  real é emitido neste ciclo. A seleção de `params._meta` é opcional e não é
  requisito para clientes MCP que não permitem metadados arbitrários.
- `AC6` — Protocolo: requests inválidos não são encaminhados; respostas do filho
  são correlacionadas por ID interno. IDs de cliente duplicados pendentes não
  recebem resposta ambígua reutilizando o ID; notificações, órfãos, batch e
  paginação inesperada não abrem caminho alternativo. Initialize anuncia só
  tools. O estado MCP de status permanece inalterado.
- `AC7` — Evidência: RED reproduz divergências de catálogo, grant de run/workflow,
  emissão sem confirmação e resposta duplicada; GREEN e regressões focais
  passam com filho simulado e sem chamadas reais. Doctor, `git diff --check`,
  hash do status e estado do timer são registrados. 33×28 permanece bloqueado
  sem caminho e lista redigida do `.mcp.json` privado; nenhuma validação remota é
  alegada.

## Limites

`ecosystem_scientific_plugins` e `ecosystem_gemini_notebook` permanecem negadas.
Nenhum grant permite tool names fora da allowlist. Grants consentem com os
argumentos e executor(es) declarados, não confinam comportamento interno,
redirects ou efeitos transitivos. Ativação do túnel e validação no ChatGPT
exigem autorização posterior separada.

Uso operacional futuro da CLI (não executado neste ciclo):

```text
python -m integrations.tunnel_authorization_cli issue \
  --tool ecosystem_run --spec-id SPEC-935-R1275 \
  --arguments-file /caminho/privado/arguments.json --ttl-seconds 600
```

O operador revisa a exibição integral e digita o desafio de uso único; cancelar
ou usar entrada não interativa não persiste grant.
