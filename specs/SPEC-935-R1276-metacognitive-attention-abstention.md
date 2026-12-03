---
spec_id: SPEC-935-R1276
title: Auditoria contrafactual de atenção e supervisão para roteamento multiagente ambíguo
component: transformer.attention
version: 1.0.0
status: specified
owner: marceloclaro
origin: pedido do usuário para melhorar o OpenCode Ecosystem Core como orquestração multiagente coordenada por MarceloClaro, inspirada em Hugging Face Transformers e técnicas metacognitivas
test_file: tests/test_r1276_metacognitive_attention.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1276-AUDIT:
      - tests/test_r1276_metacognitive_attention.py::test_explain_reports_counterfactual_instability_without_claiming_calibration
      - tests/test_r1276_metacognitive_attention.py::test_single_candidate_is_not_held_for_routing_ambiguity
    R1276-SUPERVISION:
      - tests/test_r1276_metacognitive_attention.py::test_ambiguous_attention_route_abstains_before_volunteer_or_stake
    R1276-COMPATIBILITY:
      - tests/test_r1276_metacognitive_attention.py::test_single_candidate_passes_through_supervision_gate
      - tests/test_r1276_metacognitive_attention.py::test_legacy_router_without_audit_contract_keeps_existing_route
      - tests/test_r1276_metacognitive_attention.py::test_broken_audit_adapter_falls_back_to_legacy_route
      - tests/test_r1276_metacognitive_attention.py::test_inconsistent_audit_adapter_falls_back_to_legacy_route
---

# SPEC-935-R1276 — Atenção metacognitiva e abstenção em roteamento ambíguo

## Objetivo

Fortalecer o roteamento multiagente já existente com uma auditoria de decisão transparente: além das quatro cabeças heurísticas, medir a margem entre os dois melhores agentes e verificar se a escolha muda em contrafactuais que removem uma cabeça por vez. Quando a decisão por atenção for ambígua ou frágil, MarceloClaro deve abster-se de atribuição autônoma e pedir supervisão humana.

Transformers é referência arquitetural para abstrações e pipelines de modelos/tarefas, não uma dependência de inferência deste Core. A implementação deve ser original, local, determinística e compatível com a descrição vigente do roteamento como heurística multicritério — não como rede neural treinada.

## Escopo

- Acrescentar ao relatório de `AttentionRouter.explain` um diagnóstico metacognitivo calculado a partir dos mesmos scores já usados no ranking.
- Sinalizar revisão quando a margem de utilidade entre os dois primeiros candidatos for menor ou igual ao limiar heurístico documentado (0,025), ou quando a remoção de qualquer cabeça alterar o vencedor.
- Na rota de fallback por atenção de `MarceloClaroOrchestrator._on_cfp`, reter decisões sinalizadas em `awaiting_supervision`; publicar candidatos e razões no MetaBus e não emitir `task.volunteer` nem comprometer stake.
- Preservar o caminho já existente de roteamento por redução confiável e compatibilidade com adaptadores legados sem contrato de auditoria.

## Critérios de aceitação executáveis

- `R1276-AUDIT` — `AttentionRouter.explain` informa margem, vencedores leave-one-head-out, razões de revisão e estado de calibração sem alterar `heads`, `utility`, `weights` ou `ranking`; declara explicitamente `confidence_calibrated: false` e `confidence_promoted: false`.
- `R1276-SUPERVISION` — rota ambígua no caminho de atenção passa a `awaiting_supervision`, publica `task.supervision_required` com origem MarceloClaro e não publica voluntário nem compromete stake.
- `R1276-COMPATIBILITY` — candidato único, decisão estável e adaptadores legados ou inconsistentes permanecem roteáveis conforme o contrato anterior; relatórios inconsistentes não substituem a auditoria estruturada.

## Riscos e mitigação

- **Falso positivo no sinal de ambiguidade:** o limiar é heurístico, explícito e testado; manter o relatório auditável e limitar o bloqueio ao caminho de atenção, sem promovê-lo a confiança calibrada.
- **Roteador legado:** validar o formato do relatório antes de aplicar supervisão; se não houver o contrato estruturado, preservar a rota anterior.
- **Efeito colateral econômico:** pedir supervisão antes de publicar voluntário e antes de `economy.commit`; testar que ambas as ações não ocorrem.
- **Drift de API:** manter `route()` e as quatro cabeças existentes compatíveis; adicionar o diagnóstico apenas à explicação.

## Verificação

- RED: teste novo falha antes da implementação pela ausência da auditoria/abstenção.
- GREEN: testes focais passam e a regressão de atenção/Blackboard passa.
- Verificar com `git diff --check`, compilação/import focal e doctor do Core; registrar falhas ambientais preexistentes sem atribuí-las à mudança.

## Referência de inspiração

- Hugging Face, `transformers`: <https://github.com/huggingface/transformers> (README: framework de definições de modelos, interface unificada e pipelines; Apache-2.0 declarado pelo repositório). Consulta em 2026-11-21.
- O Core adapta somente a ideia geral de interface/pipeline modular. Não copia arquivos, implementação, API de inferência ou pesos do projeto upstream.
