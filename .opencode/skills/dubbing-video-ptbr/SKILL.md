---
name: dubbing-video-ptbr
description: Orquestre tradução e dublagem local de vídeo para PT-BR com agentes de diálogo, continuidade vocal, lote e QA; exige revisão humana vinculada por hash, consentimento de voz e aprovação audiovisual. Não instala modelos/MCPs nem publica.
---

# Tradução e dublagem de vídeo para PT-BR — SPEC-935-R1370

## Propósito e limites

Use o pipeline local já existente do Core. O código de idioma do tradutor pode
ser `pt`; isso **não garante português brasileiro**. `target_locale=pt-BR` é
metadado de localização e exige edição/revisão de falante nativo. O cache é
reutilizado somente quando fonte, par de idiomas, locale, fingerprint do
snapshot local do modelo e versão coincidem. Cache válido pode evitar carregar
o modelo de novo.

No harness, use `integrations.dubbing_translate_batch`; as APIs/CLI de baixo
nível R1038 não são uma rota governada por esta skill e não devem ser usadas
para processamento de produção sem revisão separada.

Não instale nem ative repositórios externos, não baixe pesos, não envie mídia a
serviços, não clone vozes e não re-renderize o piloto R1367. A curadoria GitHub
está em `docs/dubbing-ptbr-github-candidates.md`; todas as opções externas
continuam `not adopted`. Não alegue aceleração antes de benchmark na máquina e
pipeline reais.

Os recibos locais de revisão são add-only pelo fluxo suportado, vinculados a
hashes e criados por CLI com TTY e confirmação interativa. O dono do filesystem
pode alterá-los; eles registram uma declaração do operador, sem assinatura.
Não provam identidade criptográfica nem que a pessoa realmente escutou o
conteúdo.
Agentes e MCP não registram nem aprovam revisões.

## Harness — sequência e transferências

Execute sequencialmente. Cada etapa produz um artefato/recibo identificado por
parte e hash; pendências bloqueiam somente o efeito subsequente. Não declare
etapa concluída por perfil registrado, prompt preparado ou arquivo existente.

1. **Escopo e entrada — `dubbing-batch-engineer`**: confirmar raiz que o
   operador escolheu em `DUBBING_PROJECT_ROOT`, inventariar mídia/modelos,
   licenças e autorizações; registrar hashes, versões e limites. Não acessar
   diretórios fora da raiz.
2. **Preparação — MCP `dubbing-local`**: consultar `dubbing_status`, executar
   `dubbing_prepare` somente após autorização para gravar snapshot e inspecionar
   `dubbing_part`. Preparado significa rascunho, não transcrição aprovada.
3. **Revisão da fonte — `dubbing-audio-qa` + operador**: conferir transcrição,
   intervalos, falas sobrepostas e segmentação. Fronteira cruzada, áudio
   inaudível ou ASR vazio requer reconciliação; não preencher por inferência.
   Para cada unidade aprovada, o operador executa a CLI interativa:

   ```bash
   .venv/bin/python -m integrations.dubbing_review \
     --root "$DUBBING_PROJECT_ROOT" --part P0001 --unit U00001 --stage source
   ```

4. **Tradução em lote — `dubbing-batch-engineer`**: após todos os itens da
   parte passarem pelo preflight, executar o adaptador local com snapshot já
   fornecido e autorizado. Exemplo para fonte turca:

   ```bash
   .venv/bin/python -m integrations.dubbing_translate_batch \
     --root "$DUBBING_PROJECT_ROOT" --model-dir /caminho/local/modelo \
     --src-lang tr --tgt-lang pt --target-locale pt-BR --batch-size 8
   ```

   O adaptador não baixa modelo; se a revisão de fonte estiver pendente em
   qualquer parte selecionada, o hook nega antes de carregar o tradutor ou chamar
   inferência. Use `--limit 1` para processar somente a primeira parte. A alteração do
   modelo/idiomas/locale não reaproveita silenciosamente cache incompatível.
5. **Adaptação brasileira — `dubbing-dialogue-director` + operador**: revisar
   cada `translated_text` para sentido, registro, naturalidade, nomes, gênero,
   ironia, intenção, duração e vocabulário brasileiro. Editar o rascunho de
   tradução local antes de registrar a revisão. Depois, criar recibos `translation`
   e `intent` por unidade via CLI interativa; intenção requer personagem
   resolvido. Uma edição posterior invalida o hash do recibo.
6. **Voz e consentimento — `dubbing-voice-continuity` + operador**: conferir
   mapeamento global, origem/uso permitido da referência e hash do arquivo. Não
   inferir identidade, idade, gênero ou consentimento por embeddings. O caminho
   da referência deve estar dentro da raiz do projeto; hash divergente, symlink
   ou autorização ausente bloqueia TTS.
7. **Síntese — `dubbing-batch-engineer`**: somente executar XTTS para partes
   aprovadas. O hook `dubbing_batch.guarded('tts', ...)` valida fonte,
   fronteira, tradução, intenção e integridade vocal antes de carregar XTTS.
   O motor é carregado uma vez após a primeira parte autorizada e reutilizado no
   lote; isso é uma decisão de implementação, não uma medição de speedup.
8. **QA de áudio — `dubbing-audio-qa` + escuta humana**: conferir hash do WAV,
   palavras excedentes/omitidas, inteligibilidade, clipping, duração real,
   ruído, continuidade e naturalidade. ASR/medidas são triagem técnica, não
   aprovação perceptual.
9. **Montagem e entrega — operador + QA audiovisual**: o gate `assemble/render`
   continua fechado até recibos audiovisuais vinculados serem implementados e
   aprovados. Este harness não autoriza mux final, alteração do R1367, upload
   ou publicação.

## Perfis e responsabilidade

- `dubbing-batch-engineer`: execução local, cache, recibos, confinamento e
  bloqueios; não aprova texto, voz ou áudio.
- `dubbing-dialogue-director`: pragmática e adaptação PT-BR; não aprova por
  fluência nem altera sentido para enganar ASR.
- `dubbing-voice-continuity`: mapeamento e proveniência de voz; não concede
  consentimento.
- `dubbing-audio-qa`: triagem e QA técnico; não substitui escuta humana.

Perfis são recursos configurados. O uso de um perfil não prova execução,
aprovação ou qualidade.

## MCP e hooks

O MCP `dubbing-local` lê `DUBBING_PROJECT_ROOT` herdada do ambiente do
operador. Sem raiz válida retorna `unconfigured`. Ferramentas disponíveis:
`dubbing_status`, `dubbing_prepare`, `dubbing_part`, `dubbing_review_status` e
`dubbing_audit_pilot`. Somente `dubbing_prepare` grava snapshot; nenhuma
ferramenta executa shell, TTS, revisão humana, upload ou publicação.

Hooks de execução `guarded('translate', ...)` e `guarded('tts', ...)` negam por
padrão em erro, falta de revisão, alteração de hash, fronteira pendente ou voz
não íntegra. Não contornar os hooks nem escrever aprovação no MCP. O status de
revisão é somente leitura.

## Retomada e eficiência mensurável

- Use IDs de parte/unidade e cache; não reexecute partes com recibos verificados
  sem necessidade. Cache de tradução é ligado ao fingerprint do modelo; cache
  de parte TTS é ligado ao conteúdo, recibos, voz, parâmetros e versão, e não
  pode pular um gate após edição.
- Manter o mesmo tradutor carregado e usar lotes evita construção repetida no
  fluxo normal. Registrar `cache_hit`, modelo, parâmetros, idioma e duração real.
- Para alegar melhoria, comparar baseline e nova execução no mesmo hardware,
  modelo, mídia, qualidade e seed; registrar tempo total, RTF, memória, falhas e
  revisão perceptual. Sem essa comparação, registrar `speedup=not_measured`.
- Não usar R1367 como benchmark novo nem sobrepor seus artefatos já concluídos.

## Parada obrigatória

Pare e peça intervenção do operador diante de raiz ausente, falta de autorização
de voz, transcrição/revisão incompleta, código/modelo/licença desconhecidos,
hash divergente, sobreposição não resolvida, hook negado ou QA audiovisual
pendente. Nunca transformar um bloqueio em aprovação automática.
