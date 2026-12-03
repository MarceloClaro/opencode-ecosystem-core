---
spec_id: SPEC-935-R1378
title: Substituição local dos modelos OpenCode Go com falha regional
component: integrations.opencode_cli,cost_governance
status: implemented
test_file: tests/test_r1378_opencode_go_free_fallback.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1378-1:
      - "tests/test_r1378_opencode_go_free_fallback.py::test_active_agent_models_and_fallbacks_do_not_select_opencode_go"
      - "tests/test_r1378_opencode_go_free_fallback.py::test_primary_fallback_replaces_go_with_big_pickle"
    R1378-2:
      - "tests/test_r1378_opencode_go_free_fallback.py::test_big_pickle_is_registered_as_zero_cost_fallback"
    R1378-3:
      - "tests/test_r1378_opencode_go_free_fallback.py::test_console_route_uses_documented_inference_endpoint"
    R1378-4:
      - "tests/test_r1378_opencode_go_free_fallback.py::test_global_default_and_go_provider_configuration_are_preserved"
    R1378-5:
      - "tests/test_r1378_opencode_go_free_fallback.py::test_generated_config_matches_checked_in_config"
    R1378-6:
      - "tests/test_r1378_opencode_go_free_fallback.py::test_critical_chain_retains_a_non_free_fallback_after_big_pickle"
---

# SPEC-935-R1378 — substituição local dos modelos OpenCode Go com falha regional

**Estado:** implementada com testes locais; autenticação e inferência em runtime
permanecem não verificadas.

## Problema

O projeto gera seleções de `opencode-go/*` para o agente primário e para
agentes especialistas. O runtime reportou bloqueio regional para modelos Go
fora das regiões permitidas. O catálogo consultado pelo OpenCode lista
`opencode/big-pickle` como ativo e com custo publicado zero. A documentação do
Console informa que Big Pickle é gratuito por tempo limitado; durante esse
período, os prompts podem ser usados para melhorar o modelo.

## Objetivo

Substituir, somente na configuração gerada por este projeto, as seleções
automáticas de OpenCode Go por `opencode/big-pickle`, preservando os modelos
não Go já válidos quando não forem redundantes. Direcionar o provider
`opencode` ao endpoint OpenAI-compatible documentado para a inferência do
Console.

## Escopo

- `integrations/cost_governance.py`: cadeias automáticas sem referências
  `opencode-go/*`, com Big Pickle como alternativa gratuita declarada.
- `integrations/opencode_cli.py`: fallback do agente primário e endpoint do
  provider `opencode` conforme documentação atual do Console.
- `opencode.json`: regeneração determinística a partir do gerador.
- Testes R1019/R981 afetados e novo teste de regressão R1378.

## Fora de escopo e preservações

- Não alterar `/home/marceloclaro/.config/opencode/opencode.json`, a região
  **Global**, autenticação, credenciais ou variáveis de ambiente.
- Não remover o provider `opencode-go` nem seus modelos opcionais do catálogo;
  somente as seleções automáticas que causaram a falha deixam de apontar para
  ele.
- Não mudar o modelo global de projeto `ollama-local/llama3.2`, o modelo
  primário Ollama Cloud, nem o agente `romance-psicologico-molambudos`.
- Não alegar qualidade, entitlement, autenticação ou inferência funcional de
  Big Pickle com base apenas no catálogo ou na configuração.
- Não instalar dependências, atualizar o CLI ou migrar a configuração inteira
  entre versões V1/V2.

## Critérios de aceitação executáveis

- `R1378-1` As seleções automáticas de agentes e fallback do primário não usam
  `opencode-go/*`; Big Pickle substitui os modelos Go de fallback sem duplicar
  modelos na cadeia.
- `R1378-2` Big Pickle está no catálogo OpenCode com custo publicado de entrada
  e saída zero e é classificado como gratuito pela governança. A gratuidade é
  temporária, segundo a documentação consultada, e não implica cota, qualidade
  ou disponibilidade garantidas.
- `R1378-3` O provider `opencode` usa
  `https://opencode.ai/inference/openai/v1`, base URL que, com o sufixo
  OpenAI Chat Completions, corresponde ao endpoint documentado para Big
  Pickle.
- `R1378-4` O modelo global, a cabeça Ollama Cloud do primário e o provider Go
  permanecem inalterados; não há edição da configuração regional Global.
- `R1378-5` `opencode.json` é reproduzível por `build_config()`.
- `R1378-6` A cadeia crítica usa Big Pickle por decisão operacional, sem
  remover a alternativa não gratuita já declarada.

Testes novos devem demonstrar RED antes da implementação e GREEN depois; testes
focais, checks do gerador e regressões pertinentes devem passar.

## Evidência de disponibilidade e limites de validação

- Catálogo consultado: a integração de modelos retornou `opencode/big-pickle`,
  status `active`, custo publicado zero.
- Documentação oficial consultada em 2026-11-29:
  - <https://opencode.ai/docs/console/models/> — Big Pickle, período gratuito,
    uso de prompts para melhoria e endpoint de modelos OpenAI-compatible;
  - <https://opencode.ai/docs/console/harnesses/> — base URL do Console e
    restrição de que modelos free-tier só estão disponíveis a partir do
    OpenCode.
- O CLI local é OpenCode 1.19.5 e rejeita o `opencode.json` atual por
  incompatibilidade de configuração V1/V2; `opencode2` não foi localizado.
- `opencode auth list` retornou zero credenciais. O diagnóstico `doctor` não
  iniciou por ausência local de `whoosh`. Por isso esta spec não promete nem
  considera testada uma chamada real, autenticação ou funcionamento em uma
  sessão existente; estes dependem de credencial/entitlement e runtime
  compatível.

## Relação com decisões anteriores

Esta spec supersede somente a escolha de fallback OpenCode Go da R1019 e as
asserções R981 que exigiam que uma cadeia de alta complexidade começasse sem
modelo gratuito. O teste R981 de término da cadeia passou a verificar provider
declarado, não qualidade inferida. Não altera o modelo global, os demais limites
de custo nem os resultados históricos de benchmark. Big Pickle é adotado por
decisão operacional para contornar a falha regional, sem inferir equivalência
de capacidade com os modelos Go substituídos.

## Verificação local observada

- RED inicial: 4 falhas de asserção nos comportamentos a corrigir e 3 testes
  já verdes no novo arquivo de regressão.
- GREEN: 65 testes nas suítes R1378, R1019, R982 e R981; mais 67 regressões de
  OpenCode Console/Zen, reprodução de configuração e roteamento free.
- `integrations.opencode_cli --check`, `py_compile` dos módulos/testes tocados
  e `git diff --check` passaram.
- Nenhum teste realizou inferência. O teste de integração ao runtime ficou
  bloqueado por CLI local incompatível com a configuração V2 e ausência de
  credenciais.
