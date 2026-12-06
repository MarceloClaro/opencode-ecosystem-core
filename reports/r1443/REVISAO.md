# R1443 — revisão cruzada interna e contraprovas

## Origem e escopo

- Spec de software: `specs/SPEC-935-R1443-verificacao-cega-papeis.md`.
- Contrato de revisão no gateway: `TSPEC-cfdd0e9b`.
- Primeira leitura: `task-2890aa3b`, agente coordenado `coder`, executor Codex CLI read-only,
  uma execução concluída (código 0). Leitura estática; o revisor não executou os testes.
- Rechecagem: `task-86677518`, perfil gerenciado **blind-review-ledger**, executor Codex CLI
  read-only, uma execução concluída (código 0). Separado da implementação do primário;
  **não é revisão externa** nem independência de conta/máquina/ecossistema.
- Houve tentativas bloqueadas antes da inferência por falta de agente interno elegível
  (`task-fcf01baf`, `task-5379b761`, `task-55f54a40`, `task-d2ddffac`). Não contam como revisões.
  A capacidade específica `blind_review_ledger` permitiu a rechecagem pelo perfil existente.

## Achados da primeira leitura e resposta executada pelo primário

| ID | Severidade do parecer | Falha | Correção e contraprova |
|---|---|---|---|
| R1443-01 | Alta | Papéis do veredito trocados ou retirados sem tocar no contrato/custódia | `_role_reasons` compara os papéis selados; ausência/nulidade deixa de cair no ramo legado quando o contrato declarou papéis. Testes adulteram apenas o veredito e preservam os bytes do contrato e do recibo. |
| R1443-02 | Alta | Recibo de quatro campos não vinculava juiz, marca, métricas ou observado | `_append_judgment` acrescenta `verdict_sha256` quando há papéis; `_custody_reasons` exige o hash completo. Recibo legado não satisfaz julgamento com papéis. Sem papéis, o formato antigo permanece igual. |
| R1443-03 | Média | `assign_roles` existia, mas o gate não o chamava | O gate resolve o trio na raiz conferida e reprova ausências/cards que declaram validação externa. Testes percorrem selo, julgamento e aceitação, não apenas o auxiliar isolado. |
| R1443-04 | Média | A última alegação sobrescrevia o resumo dos papéis | Precedência `nao_confere > ausente > declarada`, detalhes por contrato em ordem canônica e trio global apenas quando todos os trios válidos são iguais. Testes invertem as entradas. |

A primeira implementação havia removido a comparação contrato/veredito alegando que era redundante
com o hash. Isso estava **errado**: o hash cobre o contrato, não os campos copiados no veredito.
O parecer e as contraprovas levaram à reversão dessa simplificação. Mutação verde de condições não
detecta uma garantia semântica que não foi implementada nem testada.

## RED → GREEN observado

As 13 contraprovas foram executadas antes da correção: **13 falhas de asserção**, sem erro de coleta
ou importação. Depois da correção: suíte R1443 com **40 testes aprovados**. A reprodução arquivada
compara as duas versões usando o mesmo arquivo de teste e acrescenta três controles positivos:

```sh
.venv/bin/python reports/r1443/reproduzir.py /tmp/opencode/r1443/replay
```

Resultado observado: **13 RED, 3 controles, 16 GREEN**. O programa reconstrói a versão pré-correção
com o commit fixo `f9a310763c52a159d4f5e1ec140d5b734d998e6f` e `pre-auditoria.patch`; não modifica
o checkout. O recibo registra hashes do teste, patch e módulos, casos individuais e códigos de saída.
Isso é reprodução local da correção, **não** emissão retroativa do par formal de `TDDHistory`.

## Rechecagem do especialista

O agente `blind-review-ledger` registrou **“confirmado por leitura estática”** para as quatro
correções, com referências às funções e testes correspondentes. Não relatou novo achado no escopo.
Observou corretamente que `reasons` mantém a ordem de processamento; a independência de ordem
exigida e conferida é a do resumo e de `alegacoes`, não a da sequência de mensagens de diagnóstico.

Hashes informados pelo revisor da versão lida (conferir contra `manifest.json`):

| Arquivo | SHA-256 |
|---|---|
| `scientific_lab/blind_guardian.py` | `8425bee4695e614540a58886c18b9a0c6734e3735200dc0de8a6f54170b6ef20` |
| `scientific_lab/blind_protocol.py` | `ee5e888b9c90384780b5238d2bbb61a7f47dbf317c80e07725dbfbcae6c4957c` |
| `marceloclaro/adoption_gates.py` | `9867099bf0bdc5eda2bc8204da1f1d441cecf1714c4bbf2b88b6e4c5a6a9b248` |
| `tests/test_r1443_blind_protocol.py` | `50048fc0e1a9f4fa8c556e510aad16a2b673a24a0e10c3eedbb81494d55dd7e4` |

## Regressões e limitações

- Regras R1439/R1441: 359 testes aprovados; integração, auditoria R1441, R1443 e documento R1440:
  179 aprovados, uma meta-regra de mutação executada separadamente. Resultados de mutação finais
  observados: **guardião 42 condições, gate de adoções 102 condições, zero sem proteção** em ambos.
  O guardião inclui agora seus validadores de papéis e `_append_judgment`, antes fora da lista de
  funções examinadas. A mutação não substitui testes de invariantes.
- O teste histórico de contagem do relatório R1440 agora lê fontes do commit fixo anterior à R1443.
  Não se trocaram números históricos por contagens novas, nem se alterou o PDF/DOCX histórico.
- `protocolos/` está omitido por `skip-worktree`. As nove falhas de importação do lote amplo foram
  rechecadas com esses blobs em cópia temporária: **10 testes aprovados**, sem restaurar esses caminhos.
- Persistem duas falhas de consistência entre configuração e guias em `test_r1439_adocoes.py`,
  já observadas antes: o módulo de conciliação não foi alterado nesta rodada. Os arquivos de outra
  sessão permaneceram intactos; **não se declara a suíte global verde**.
- `doctor` com o `.venv`: zero falhas estruturais, avisos de runtimes opcionais. O Python global não
  tinha `whoosh`; resolver o symlink do Python do venv também perde a seleção do ambiente. Usar
  `.venv/bin/python`/`sys.executable`, sem `Path.resolve()` no executável.
- Ruff passa nos módulos, testes e reprodutor da rodada. O orquestrador tem **454 diagnósticos
  anteriores e 454 atuais**, com zero diagnósticos novos na comparação por código/mensagem/posição
  mapeada ao commit base. Não se aplicou uma reformatação ampla ao arquivo compartilhado.
- SpecVerifier: cinco critérios passam no escopo `criteria_only`; o recibo informa
  `red_history_valid: false`. O gate formal de entrega com histórico RED não foi certificado,
  contornado ou convertido em sucesso por esta evidência auxiliar.
- A5 continua: mesma conta pode alterar contrato, selo e custódia. Catálogo resolvido não prova
  identidade/execução do especialista nem desconhecimento prévio da referência. Sem custódia,
  `autenticidade` é `nao_verificada`; o juiz não é autenticado. Tudo permanece rigor **interno**,
  sem promoção de nível, alegação científica, aceite editorial ou validação externa.
- Nenhum push, instalação ou modificação de dados das crianças foi realizado. Os commits usam
  índice isolado e hooks desativados para impedir o post-commit que tenta publicar.
