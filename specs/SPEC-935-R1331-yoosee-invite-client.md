---
spec_id: SPEC-935-R1331
title: Cliente de convite com cofre local e endpoint configurável
component: integrations.yoosee_invite_client
status: green
test_file: tests/test_r1331_yoosee_invite_client.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1331-SECRET:
      - tests/test_r1331_yoosee_invite_client.py::test_invite_ref_reads_secret_and_redacts
    R1331-PARSE:
      - tests/test_r1331_yoosee_invite_client.py::test_parse_invite_exposes_only_non_sensitive_metadata
    R1331-REJECT:
      - tests/test_r1331_yoosee_invite_client.py::test_parse_invite_rejects_unsafe_or_incomplete_urls
    R1331-ACCEPT:
      - tests/test_r1331_yoosee_invite_client.py::test_accept_invite_uses_injected_opener_without_network
    R1331-GUARD:
      - tests/test_r1331_yoosee_invite_client.py::test_accept_invite_requires_https_endpoint_and_explicit_opener
---

# SPEC-935-R1331 — Cliente de convite com cofre local e endpoint configurável

## Objetivo e autorização

O operador decidiu em 27/11/2026 mudar o escopo da integração para
"integração automática ao link". Esta spec fornece, no Core, um mecanismo
**genérico** para ler uma URL de convite como segredo, validar sua forma e
expiração, e enviá-la a um endpoint explicitamente configurado por um `opener`
injetável. Ela **não** afirma que existe API pública documentada em
`share.yoosee.com`, não acessa esse domínio por padrão e não alega que um
convite do aplicativo Yoosee será aceito por essa rota.

O link e os valores (`InviteCode`, `DeviceID`, `Permission`, `SharerName`,
`ExpireTime`) colados pelo operador nesta conversa **não são entradas** desta
spec e não aparecem em arquivo, log, teste ou relatório. O convite exposto deve
ser considerado comprometido e revogado; qualquer uso posterior deve vir de
cofre controlado.

## Contrato

1. `InviteRef` usa `SecretRef` (SPEC-935-R1329) para obter a URL de uma variável
   de ambiente ou de um arquivo local com modo `0600`. `repr`/`str` nunca
   mostram a URL. Ausência ou permissão insegura falha fechado.
2. `parse_invite(url, now=..., allowed_hosts=...)` aceita somente HTTPS, exige
   `InviteCode`, `DeviceID`, `Permission` e `ExpireTime`, converte `Permission`
   e `ExpireTime` para inteiros e devolve apenas metadados não sensíveis:
   nomes dos campos presentes e booleano `expired`. Nenhum valor é devolvido,
   registrado ou incluído em mensagem de erro.
3. `accept_invite(url=..., endpoint=..., opener=..., timeout=..., allowed_hosts=...)`
   constrói uma requisição POST em memória com os parâmetros do convite e a
   envia exclusivamente pelo `opener` fornecido. Não há rede implícita: sem
   `opener` explícito a chamada falha.
4. O endpoint precisa ser HTTPS e o host da URL precisa constar em
   `allowed_hosts`. Allowlist vazia, endpoint HTTP ou host não autorizado são
   recusados antes de qualquer montagem de requisição.
5. `AcceptResult` contém somente `accepted` e `status`; `redacted()` devolve
   esses campos. Exceção do `opener` resulta em `accepted=False` sem mensagem
   com valores sensíveis. Status 2xx resulta em `accepted=True`.

## Critérios de aceitação executáveis

- `R1331-SECRET`: `InviteRef` lê ambiente e cofre `0600`, redige a URL e falha
  fechado quando o segredo não está disponível.
- `R1331-PARSE`: o parser expõe somente metadados não sensíveis e calcula
  expiração com relógio injetável.
- `R1331-REJECT`: URLs HTTP, incompletas, com inteiros inválidos ou com host
  fora da allowlist são recusadas sem ecoar valores.
- `R1331-ACCEPT`: a requisição usa `opener` falso, aplica timeout, não contacta
  rede e produz resultado redigido para 2xx, erro HTTP e exceção.
- `R1331-GUARD`: endpoint HTTP, `opener` ausente e allowlist vazia são
  recusados antes da requisição.

## Limites e não objetivos

- Não abrir `share.yoosee.com`, não usar o convite informado no chat, não
  registrar `InviteCode`, `DeviceID`, `Permission`, `SharerName` ou
  `ExpireTime`.
- Não prometer aceite do convite, compatibilidade com API Yoosee, obtenção de
  stream RTSP ou autorização de proprietário.
- Não implementar interface gráfica, Login de app, ONVIF, descoberta de
  dispositivo, persistência de estado nem renovação automática de convite.
- Testes são offline, com fixtures sintéticas e `opener` falso. Nenhum teste
  contacta rede.

## Verificação

Registrar RED antes da implementação e GREEN depois, executar
`tests/test_r1331_yoosee_invite_client.py`, `doctor` no `.venv` e
`git diff --check`. Registrar ciclo evolutivo e lição no MetaBus ao concluir,
separando evidência observada de integração real pendente.
