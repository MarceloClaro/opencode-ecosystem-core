import { spawn } from "node:child_process"
import { mkdirSync, rmSync } from "node:fs"
import { tmpdir } from "node:os"
import { dirname, join } from "node:path"
import { fileURLToPath } from "node:url"

import {
  createCoreProgressWatcher,
  defaultCoreProgressPath,
  defaultVoiceActiveSessionPath,
  didacticClosing,
  writeActiveSession,
} from "./core-progress.js"

export const GREETING = "Olá, professor Marcelo Claro!"

// Textos canônicos do estilo "discreta" (R1377/R1379). Permanecerão exatamente
// assim nesse estilo; o JARVIS usa os pools abaixo.
export const START_STATUS = "Estou trabalhando na sua solicitação."
export const FAILURE_STATUS = "O OpenCode encontrou um erro; confira os detalhes no terminal."
export const INTERRUPTED_STATUS = "A execução foi interrompida."
export const RETRY_STATUS = "A solicitação será tentada novamente."
export const EMPTY_STATUS = "A execução terminou sem uma resposta final para vocalizar."

// Aviso visível fixo (SPEC-935-R1402, M6): nunca contém payload nem detalhe
// dinâmico; é disparado uma única vez por falha real de síntese.
export const VOICE_FAILURE_TOAST = "A voz local não está disponível; confira o diagnóstico no terminal."

// Fraseado JARVIS (SPEC-935-R1397): pools fechados com rotação determinística
// por contador interno; nenhuma frase é gerada em tempo de execução.
export const JARVIS_CUE_POOLS = {
  start: [
    "Às ordens. Iniciando o trabalho na sua solicitação.",
    "Sistema ativo. Processando o pedido agora.",
    "Entendido. Iniciando o processamento agora.",
  ],
  failure: [
    "Detectei um erro na execução; confira o terminal.",
    "Encontrei uma falha no processo; detalhes no terminal.",
    "A execução encontrou um problema; consulte o terminal.",
  ],
  interrupted: [
    "Execução interrompida, como solicitado.",
    "Pausa confirmada; operação cancelada.",
    "Interrompi a execução neste ponto.",
  ],
  retry: [
    "Vou tentar a solicitação novamente.",
    "Repetindo a solicitação para concluir.",
    "Nova tentativa em andamento.",
  ],
  empty: [
    "Sem resposta final para vocalizar nesta execução.",
    "Nada para vocalizar ao final desta execução.",
    "Execução concluída sem texto final disponível.",
  ],
}

// Saudação temporal do JARVIS: 5h–11h59 "Bom dia", 12h–17h59 "Boa tarde",
// caso contrário "Boa noite", sempre no horário local.
export function timeAwareGreeting(now = new Date()) {
  const date = now instanceof Date ? now : new Date(now)
  const hour = Number.isFinite(date.getHours()) ? date.getHours() : 12
  let period = "Boa noite"
  if (hour >= 5 && hour < 12) period = "Bom dia"
  else if (hour >= 12 && hour < 18) period = "Boa tarde"
  return `${period}, professor Marcelo Claro!`
}

// Briefing de fim de turno (SPEC-935-R1399): pontos de atenção por rotação
// determinística. Cada pista recebe apenas o total validado de atenções.
export const JARVIS_ATTENTION_CUES = [
  (count) => (count === 1 ? "Um ponto exige a sua atenção." : `${count} pontos exigem a sua atenção.`),
  (count) => (count === 1 ? "Há um item aguardando a sua decisão." : `Há ${count} itens aguardando a sua decisão.`),
  (count) => (count === 1 ? "Uma situação precisa de você." : `${count} situações precisam de você.`),
]

// Balanço do turno: 1 linha com segmentos pluralizados apenas para contagens
// positivas; sem atividade, não há linha.
export function briefingBalanceText({ tasks = 0, done = 0, specs = 0, failed = 0 } = {}) {
  const segments = []
  if (tasks > 0) {
    segments.push(`${tasks} ${tasks === 1 ? "tarefa movimentada" : "tarefas movimentadas"}`)
  }
  if (done > 0) {
    segments.push(`${done} ${done === 1 ? "concluída" : "concluídas"}`)
  }
  if (specs > 0) {
    segments.push(`${specs} ${specs === 1 ? "especificação verificada" : "especificações verificadas"}`)
  }
  if (failed > 0) {
    segments.push(`${failed} ${failed === 1 ? "reprovação de especificação" : "reprovações de especificação"}`)
  }
  if (!segments.length) return undefined
  return `Resumo da rodada: ${segments.join(", ")}.`
}

const TASK_TOPICS = new Set([
  "task.post",
  "task.cfp",
  "task.volunteer",
  "task.assigned",
  "task.complete",
])

// R1407 (M12): o teto de anúncios por turno agora é configurável via
// options.toolAnnouncementsPerTurn; o padrão 2 preserva R1377/R1379.
const MAX_TOOL_ANNOUNCEMENTS_PER_TURN = 2
const DEFAULT_MAX_CHARS = 5000
const SPEECH_TIMEOUT_MS = 180_000
const SPEECH_SEGMENTER = typeof Intl.Segmenter === "function"
  ? new Intl.Segmenter("pt-BR", { granularity: "grapheme" })
  : undefined
const PLUGIN_DIRECTORY = dirname(fileURLToPath(import.meta.url))
const DEFAULT_PROJECT_ROOT = join(PLUGIN_DIRECTORY, "..", "..")
const DEFAULT_BRIDGE = join(DEFAULT_PROJECT_ROOT, "integrations", "opencode_voice_bridge.py")
const DEFAULT_PYTHON = join(DEFAULT_PROJECT_ROOT, ".venv", "bin", "python")

function boundedPositiveInt(value, fallback, minimum) {
  const number = Number(value)
  return Number.isSafeInteger(number) && number >= minimum ? number : fallback
}

function configFrom(options = {}) {
  const hasConfiguredMaximum = options.maxChars !== undefined
  const configuredMaximum = Number(options.maxChars)
  const maxCharsValid = !hasConfiguredMaximum || (
    Number.isSafeInteger(configuredMaximum) && configuredMaximum >= 8
  )
  const hasConfiguredCoreProgress = options.coreProgress !== undefined
  const configuredCoreProgress = options.coreProgress || {}
  return {
    python: String(options.python || process.env.OPENCODE_VOICE_PYTHON || DEFAULT_PYTHON),
    bridge: String(options.bridge || process.env.OPENCODE_VOICE_BRIDGE || DEFAULT_BRIDGE),
    projectRoot: String(options.projectRoot || DEFAULT_PROJECT_ROOT),
    voice: String(options.voice || "faber-medium"),
    // Keep the bridge usable for short fixed status messages, but do not
    // replace an invalid user cap with 5000 for the final response.
    maxChars: maxCharsValid && hasConfiguredMaximum ? configuredMaximum : DEFAULT_MAX_CHARS,
    maxCharsValid,
    engine: "piper",
    // Mitigações de robustez (SPEC-935-R1401): opt-in, default off para
    // preservar os argumentos fixos do caminho padrão (R1379-C6).
    streamAudio: Boolean(options.streamAudio),
    fallbackEngine: Boolean(options.fallbackEngine),
    // R1407: vocalização de ferramenta/terminal — opt-in. O teto padrão (2)
    // preserva o contrato de R1377/R1379; valores inválidos caem no padrão;
    // o máximo é 6 anúncios por turno.
    toolAnnouncementsPerTurn: Math.min(
      boundedPositiveInt(options.toolAnnouncementsPerTurn, 2, 1),
      6,
    ),
    toolNames: Boolean(options.toolNames),
    // R1422: modo aula opt-in — justificativa didática por categoria e
    // encadeamento do turno; padrão preserva os textos atuais.
    lesson: Boolean(options.lesson),
    // R1423: explicação produzida por LLM local, opt-in; fallback ao template.
    lessonLlm: Boolean(options.lessonLlm),
    // Modelo local para a explicação (ex.: "Big PickleDefault / OpenCode").
    lessonModel: options.lessonModel ? String(options.lessonModel) : undefined,
    // R1428: conteúdo da saída no escopo do explicador, opt-in; o trecho é
    // limitado e o payload completo nunca é vocalizado.
    lessonContent: Boolean(options.lessonContent),
    // R1429: fontes elegíveis (tool_success, shell, tool_failed); default todas.
    lessonContentSources: Array.isArray(options.lessonContentSources)
      && options.lessonContentSources.length
      ? options.lessonContentSources.filter((source) => LESSON_CONTENT_SOURCES.has(source))
      : [...LESSON_CONTENT_SOURCES],
    // R1424: endpoint ligado junto com o OpenCode; autoinício opcional do
    // comando do operador (argv, sem shell).
    lessonLlmCommand: Array.isArray(options.lessonLlmCommand)
      ? options.lessonLlmCommand.map(String)
      : undefined,
    lessonLlmAutoStart: options.lessonLlmAutoStart !== false,
    lessonLlmStartTimeoutMs: boundedPositiveInt(options.lessonLlmStartTimeoutMs, 8000, 500),
    normalize: {
      enabled: Boolean(options.normalize?.enabled),
      endpoint: String(options.normalize?.endpoint || "http://127.0.0.1:9379/v1"),
      model: options.normalize?.model ? String(options.normalize.model) : undefined,
      timeoutMs: boundedPositiveInt(options.normalize?.timeoutMs, 5000, 100),
      maxChars: boundedPositiveInt(options.normalize?.maxChars, 500, 64),
    },
    // Estilo de voz (SPEC-935-R1397): JARVIS é o padrão; "discreta" mantém os
    // textos canônicos. Qualquer outro valor cai no padrão sem erro.
    voiceStyle: options.voiceStyle === "discreta" ? "discreta" : "jarvis",
    // Discreet Core narration (SPEC-935-R1395): enabled by default, opt-out
    // via options.coreProgress.enabled=false. Invalid numbers fall back to
    // safe defaults. Missing file is normal silence, never an error.
    coreProgress: {
      enabled: hasConfiguredCoreProgress
        ? Boolean(configuredCoreProgress.enabled || (
          configuredCoreProgress.enabled !== false && configuredCoreProgress.didactic?.enabled === true
        ))
        : true,
      path: String(
        configuredCoreProgress.path
        || process.env.OPENCODE_VOICE_CORE_PROGRESS
        || defaultCoreProgressPath(),
      ),
      minIntervalMs: boundedPositiveInt(configuredCoreProgress.minIntervalMs, 8000, 1000),
      maxPerTurn: boundedPositiveInt(configuredCoreProgress.maxPerTurn, 5, 1),
      maxChars: boundedPositiveInt(configuredCoreProgress.maxChars, 200, 8),
      pollIntervalMs: boundedPositiveInt(configuredCoreProgress.pollIntervalMs, 2000, 500),
      // R1410/R1414: duas pontas explicitamente ativadas; taskId declarado
      // ou auto=true com a sessão visível (heartbeat). Sem vínculo, o leitor
      // didático não consome eventos globais.
      didactic: {
        enabled: configuredCoreProgress.didactic?.enabled === true,
        taskId: configuredCoreProgress.didactic?.taskId,
        auto: configuredCoreProgress.didactic?.auto === true,
        dossier: configuredCoreProgress.didactic?.dossier === true,
        activeSessionPath: configuredCoreProgress.didactic?.activeSessionPath
          ? String(configuredCoreProgress.didactic.activeSessionPath)
          : undefined,
      },
    },
  }
}

function toolCategory(toolName) {
  const name = String(toolName || "")
    .replace(/([a-z0-9])([A-Z])/g, "$1_$2")
    .toLowerCase()
  const tokens = new Set(name.split(/[^a-z0-9]+/).filter(Boolean))
  if (
    ["read", "grep", "glob", "list", "file", "filesystem"].some((token) => tokens.has(token)) ||
    (tokens.has("code") && tokens.has("context"))
  ) {
    return { key: "files", text: "Estou consultando arquivos locais." }
  }
  if (["edit", "write", "patch", "replace", "delete"].some((token) => tokens.has(token))) {
    return { key: "edit", text: "Estou atualizando arquivos do projeto." }
  }
  if (["bash", "shell", "terminal", "command", "execute"].some((token) => tokens.has(token))) {
    return { key: "terminal", text: "Vou executar um comando no terminal." }
  }
  if (["websearch", "browser", "fetch", "search"].some((token) => tokens.has(token))) {
    return { key: "web", text: "Estou pesquisando informações externas." }
  }
  return { key: "other", text: "Estou usando uma ferramenta para avançar." }
}

// R1407 (M11): conclusões e falhas são canônicas nos dois estilos de voz —
// frases fixas, sem payload, por categoria de ferramenta.
const TOOL_DONE_TEXT = {
  files: "Concluí a consulta dos arquivos.",
  edit: "Concluí a atualização dos arquivos.",
  terminal: "Concluí o comando no terminal.",
  web: "Concluí a pesquisa externa.",
  other: "Concluí a ferramenta.",
}
const TOOL_FAILURE_TEXT = {
  files: "A consulta dos arquivos falhou; confira o terminal.",
  edit: "A atualização dos arquivos falhou; confira o terminal.",
  terminal: "O comando no terminal falhou; confira o terminal.",
  web: "A pesquisa externa falhou; confira o terminal.",
  other: "A ferramenta falhou; confira o terminal.",
}

// R1422: justificativa didática por categoria (modo aula opt-in). Nunca
// contém conteúdo da saída; explica o papel da etapa no processo.
const LESSON_START_TEXT = {
  files: "Vou consultar arquivos para entender o que já existe antes de alterar qualquer coisa.",
  edit: "Vou atualizar os arquivos para aplicar a alteração planejada.",
  terminal: "Vou executar um comando no terminal para verificar o comportamento do sistema.",
  web: "Vou pesquisar informações externas para embasar a decisão.",
  other: "Vou usar uma ferramenta auxiliar para avançar na tarefa.",
}
const LESSON_DONE_TEXT = {
  files: "A consulta terminou; agora posso avaliar o conteúdo encontrado e decidir a próxima etapa.",
  edit: "A atualização foi concluída; o próximo passo é verificar se a mudança atende ao pedido.",
  terminal: "O comando terminou; o resultado do processo está na saída do terminal, que não leio em voz alta por segurança.",
  web: "A pesquisa terminou; os dados encontrados serão usados para justificar a próxima decisão.",
  other: "A ferramenta terminou; sigo com a etapa seguinte.",
}
const LESSON_FAILURE_TEXT = {
  files: "A etapa falhou; vou ajustar a abordagem e conferir a causa no terminal.",
  edit: "A etapa falhou; vou ajustar a abordagem e conferir a causa no terminal.",
  terminal: "A etapa falhou; vou ajustar a abordagem e conferir a causa no terminal.",
  web: "A etapa falhou; vou ajustar a abordagem e conferir a causa no terminal.",
  other: "A etapa falhou; vou ajustar a abordagem e conferir a causa no terminal.",
}
const LESSON_TRACE_LABELS = {
  files: "consultei arquivos",
  edit: "atualizei os arquivos",
  terminal: "executei um comando no terminal",
  web: "pesquisei informações externas",
  other: "usei uma ferramenta auxiliar",
}

function lessonTraceText(trace) {
  if (!Array.isArray(trace) || trace.length === 0) return undefined
  const steps = trace.slice(0, 4).map((entry) => LESSON_TRACE_LABELS[entry.key] || entry.key)
  if (!steps.length) return undefined
  const parts = [`Como processamos: primeiro ${steps[0]}`]
  for (let index = 1; index < steps.length; index += 1) {
    parts.push(index === steps.length - 1 && steps.length > 1
      ? `por fim ${steps[index]}`
      : `depois ${steps[index]}`)
  }
  return `${parts.join("; ")}. As saídas detalhadas ficam no terminal; falo o papel de cada etapa, não o conteúdo.`
}
// R1407 (M13): nomes de ferramenta só entram em frase fixa se casarem com a
// whitelist estrita; qualquer outra string cai na frase canônica da categoria.
const SAFE_TOOL_NAME_PATTERN = /^[a-z0-9][a-z0-9._-]{0,31}$/i
const TOOL_NAME_TEXTS = {
  files: (name) => `Estou consultando arquivos com a ferramenta ${name}.`,
  edit: (name) => `Estou atualizando arquivos com a ferramenta ${name}.`,
  terminal: (name) => `Vou executar a ferramenta ${name} no terminal.`,
  web: (name) => `Estou pesquisando com a ferramenta ${name}.`,
  other: (name) => `Estou usando a ferramenta ${name}.`,
}

function safeToolNameText(toolName, key) {
  const name = String(toolName || "")
  if (!SAFE_TOOL_NAME_PATTERN.test(name)) return undefined
  const builder = TOOL_NAME_TEXTS[key]
  return builder ? builder(name) : undefined
}

function isAbortError(error) {
  if (!error || typeof error !== "object") return false
  return [error.name, error.type, error._tag, error.code]
    .some((value) => typeof value === "string" && /(abort|interrupt|cancel)/i.test(value))
}

function lastTurnText(turn) {
  const messageIDs = [...turn.messageParts.keys()]
  const latestMessageID = messageIDs.at(-1)
  if (!latestMessageID) return undefined
  const parts = turn.messageParts.get(latestMessageID)
  const entries = [...parts.entries()]
  const ordinalParts = entries.length > 0 && entries.every(([key]) => typeof key === "number")
  if (ordinalParts) entries.sort(([left], [right]) => left - right)
  const text = ordinalParts
    ? entries.map(([, value]) => value).join("").trim()
    : entries.map(([, value]) => value.trim()).filter(Boolean).join("\n").trim()
  return text || undefined
}

function speechUnits(text) {
  if (SPEECH_SEGMENTER) {
    return [...SPEECH_SEGMENTER.segment(text)].map(({ segment }) => segment)
  }
  return Array.from(text)
}

function speechUnitsLength(units) {
  return units.reduce((total, unit) => total + Array.from(unit).length, 0)
}

function speechUnitsWithin(units, maxChars) {
  const kept = []
  let count = 0
  for (const unit of units) {
    const length = Array.from(unit).length
    if (count + length > maxChars) break
    kept.push(unit)
    count += length
  }
  return kept
}

function boundedSpeechText(
  text,
  maxChars,
  completePrefix = "",
  partialPrefix = completePrefix,
) {
  if (typeof text !== "string" || !Number.isSafeInteger(maxChars) || maxChars < 8) return undefined
  const content = text.trim()
  if (!content) return undefined
  const contentUnits = speechUnits(content)
  let contentLength = speechUnitsLength(contentUnits)
  const completeUnits = speechUnits(completePrefix)
  const completeLength = speechUnitsLength(completeUnits)

  if (completeLength + contentLength <= maxChars) {
    return [...completeUnits, ...contentUnits].join("")
  }

  // If the complete content fits but the full accessibility label does not,
  // retain all of it under a short final-answer cue rather than falsely
  // describing the content as partial.
  const shortCompleteUnits = speechUnits("Final: ")
  const shortCompleteLength = speechUnitsLength(shortCompleteUnits)
  if (shortCompleteLength + contentLength <= maxChars) {
    return [...shortCompleteUnits, ...contentUnits].join("")
  }

  let partialUnits = speechUnits(partialPrefix)
  let partialLength = speechUnitsLength(partialUnits)
  // Prefer the full partial label whenever it and an ellipsis fit exactly.
  // For tiny caps, “Parcial…” is the shortest clear partiality cue.
  if (partialLength + 1 > maxChars) {
    partialUnits = speechUnits(maxChars > 8 ? "Parcial " : "Parcial")
    partialLength = speechUnitsLength(partialUnits)
  }

  const contentBudget = Math.max(0, maxChars - partialLength - 1)
  const kept = speechUnitsWithin(contentUnits, contentBudget)
  return `${partialUnits.join("")}${kept.join("")}…`
}

// Normalização local da fala (SPEC-935-R1401, M4): prompt de três modos
// adaptado de padrões MIT externos; apenas a resposta final é normalizada,
// nunca o payload cru de logs ou eventos.
export const NORMALIZE_SYSTEM_PROMPT = `Você converte respostas de um assistente de terminal em texto falado natural em português do Brasil.
Três modos, conforme a complexidade:
1. NARRAR: respostas curtas — normalize código para fala (camelCase vira palavras separadas; caminhos viram "arquivo ponto extensão").
2. RESUMIR: respostas longas — condense em no máximo 3 frases essenciais.
3. NOTIFICAR: mensagens de status — mantenha curto e direto.
Regras: nunca adicione informação nova; nunca leia trechos de código literalmente; preserve números, siglas e datas; responda apenas com o texto a ser falado, sem markdown e sem prefácios.`

export async function defaultNormalizer(text, config = {}) {
  const endpoint = String(config.endpoint || "http://127.0.0.1:9379/v1").replace(/\/+$/, "")
  const timeoutMs = boundedPositiveInt(config.timeoutMs, 5000, 100)
  const model = String(
    config.model || process.env.OPENCODE_VOICE_NORMALIZER_MODEL || "local-model",
  )
  const fetchImpl = typeof config.fetchImpl === "function" ? config.fetchImpl : fetch
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  // M5 (SPEC-935-R1402): o signal externo do controller de fala aborta a
  // normalização em curso; o timeout interno continua valendo nos dois
  // caminhos (AbortSignal.any quando disponível, propagação manual senão).
  const externalSignal = config.signal
  let signal = controller.signal
  if (externalSignal instanceof AbortSignal) {
    if (typeof AbortSignal.any === "function") {
      signal = AbortSignal.any([controller.signal, externalSignal])
    } else if (externalSignal.aborted) {
      controller.abort()
    } else {
      externalSignal.addEventListener("abort", () => controller.abort(), { once: true })
    }
  }
  try {
    const response = await fetchImpl(`${endpoint}/chat/completions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model,
        temperature: 0,
        messages: [
          { role: "system", content: NORMALIZE_SYSTEM_PROMPT },
          { role: "user", content: text },
        ],
      }),
      signal,
    })
    if (!response.ok) return text
    const data = await response.json()
    const content = data?.choices?.[0]?.message?.content
    return typeof content === "string" && content.trim() ? content : text
  } catch {
    // Fallback silencioso: nunca registra nem vocaliza erro do normalizador.
    return text
  } finally {
    clearTimeout(timer)
  }
}

async function normalizeForSpeech(text, config, normalizer = defaultNormalizer, signal) {
  if (typeof normalizer !== "function") return text
  try {
    // M5: o aborto do turno viaja dentro do config até o fetch do
    // normalizador; normalizadores que não aceitam signal seguem como antes.
    const result = await normalizer(text, signal ? { ...config, signal } : config)
    if (typeof result !== "string" || !result.trim()) return text
    return result
  } catch {
    return text
  }
}

// R1423: explicação didática por LLM local a partir de contexto estruturado.
// O prompt nunca inclui saída, erro, comando ou conteúdo bruto.
export const EXPLAIN_SYSTEM_PROMPT = `Você é um professor paciente de engenharia de software, em português do Brasil.
Explique em no máximo duas frases curtas o papel da etapa no processo e o significado da saída dela, com base apenas no contexto estruturado recebido.
Se o contexto incluir "excerpt", use-o para justificar didaticamente a próxima etapa, mas nunca repita o conteúdo literalmente, nunca leia comandos, caminhos, valores ou trechos sensíveis, e nunca cite o trecho por extenso.
Regras: não repita conteúdo bruto, não cite saídas literais, não use markdown, não invente resultados, e deixe claro quando algo não é comprovação de validação.`

// R1424: liga o endpoint junto com o OpenCode — health check, autoinício
// opcional do comando do operador e cleanup do processo iniciado.
export function createLlmBootstrap({
  endpoint = "http://127.0.0.1:9379/v1",
  command,
  autoStart = true,
  startTimeoutMs = 8000,
  healthTimeoutMs = 800,
  spawnProcess = spawn,
  fetchImpl = fetch,
  now = Date.now,
} = {}) {
  let child
  let killed = false
  let selectedModel

  async function health() {
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), healthTimeoutMs)
    try {
      const response = await fetchImpl(
        `${String(endpoint).replace(/\/+$/, "")}/models`,
        { signal: controller.signal },
      )
      if (!response?.ok) return false
      // R1429: captura o primeiro modelo declarado para seleção automática.
      try {
        const data = await response.json()
        const list = Array.isArray(data?.data) ? data.data : []
        const candidate = list.find((entry) => entry && typeof entry.id === "string" && entry.id.trim())
        if (candidate && !selectedModel) selectedModel = candidate.id.trim()
      } catch {
        // Sem lista de modelos, o health check continua válido.
      }
      return true
    } catch {
      return false
    } finally {
      clearTimeout(timer)
    }
  }

  const ready = (async () => {
    if (await health()) return true
    if (!autoStart || !Array.isArray(command) || command.length === 0) return false
    try {
      child = spawnProcess(command[0], command.slice(1), {
        shell: false,
        stdio: "ignore",
        env: process.env,
      })
    } catch {
      return false
    }
    const deadline = now() + startTimeoutMs
    while (now() < deadline) {
      await new Promise((resolve) => setTimeout(resolve, 250))
      if (await health()) return true
    }
    try {
      child?.kill("SIGTERM")
    } catch {
      // Falha ao encerrar não altera o fallback.
    }
    return false
  })()

  return {
    ready,
    child: () => child,
    model: () => selectedModel,
    kill() {
      if (killed) return
      killed = true
      try {
        child?.kill("SIGTERM")
      } catch {
        // Cleanup é melhor esforço; nunca lança.
      }
    },
  }
}

// R1429: fontes de conteúdo elegíveis para o explicador (opt-in).
const LESSON_CONTENT_SOURCES = new Set(["tool_success", "shell", "tool_failed"])

export async function defaultExplainer(context, config = {}) {
  const endpoint = String(config.endpoint || "http://127.0.0.1:9379/v1").replace(/\/+$/, "")
  const timeoutMs = boundedPositiveInt(config.timeoutMs, 5000, 100)
  const fetchImpl = typeof config.fetchImpl === "function" ? config.fetchImpl : fetch
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  const externalSignal = config.signal
  let signal = controller.signal
  if (externalSignal instanceof AbortSignal) {
    if (typeof AbortSignal.any === "function") {
      signal = AbortSignal.any([controller.signal, externalSignal])
    } else if (externalSignal.aborted) {
      controller.abort()
    } else {
      externalSignal.addEventListener("abort", () => controller.abort(), { once: true })
    }
  }
  try {
    const response = await fetchImpl(`${endpoint}/chat/completions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model: String(config.model || process.env.OPENCODE_VOICE_NORMALIZER_MODEL || "local-model"),
        temperature: 0.2,
        max_tokens: 120,
        messages: [
          { role: "system", content: EXPLAIN_SYSTEM_PROMPT },
          { role: "user", content: JSON.stringify(context) },
        ],
      }),
      signal,
    })
    if (!response.ok) return null
    const data = await response.json()
    const content = data?.choices?.[0]?.message?.content
    if (typeof content !== "string" || !content.trim()) return null
    const cleaned = content
      .replace(/```[\s\S]*?```/g, "")
      .replace(/[*_`#>]/g, "")
      .replace(/\s+/g, " ")
      .trim()
    return Array.from(cleaned).slice(0, 220).join("") || null
  } catch {
    return null
  } finally {
    clearTimeout(timer)
  }
}

// M8 (SPEC-935-R1402): diagnóstico seguro do stderr da ponte. Teto fixo,
// sem caracteres de controle, sem conteúdo da mensagem; apenas as frases
// curtas que a nossa própria ponte escreve quando uma dependência falta.
const BRIDGE_STDERR_CAP = 180
const CONTROL_CHARS_PATTERN = /[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g

function sanitizeBridgeStderr(raw) {
  const cleaned = String(raw || "")
    .replace(CONTROL_CHARS_PATTERN, "")
    .replace(/\s+/g, " ")
    .trim()
  return cleaned.slice(0, BRIDGE_STDERR_CAP)
}

export function createBridgeSpeaker({
  spawnProcess = spawn,
  tempDirectory = join(tmpdir(), "opencode"),
  processID = process.pid,
  now = Date.now,
  setTimer = setTimeout,
  clearTimer = clearTimeout,
} = {}) {
  let sequence = 0

  const abortError = () => {
    const error = new Error("A fala local foi cancelada.")
    // Tag explícita (SPEC-935-R1401): o enqueue silencia apenas abortos
    // reais; falhas genuínas que coincidam com um cancelamento continuam
    // merecendo o diagnóstico genérico.
    error.name = "AbortError"
    return error
  }

  return (text, options, signal) => new Promise((resolve, reject) => {
    if (typeof text !== "string" || !text.trim()) {
      resolve()
      return
    }

    if (signal?.aborted) {
      reject(abortError())
      return
    }

    const settings = configFrom(options)
    const output = join(tempDirectory, `voice-${processID}-${now()}-${sequence++}.wav`)
    let child
    let timer
    let settled = false
    const stderrChunks = []
    const finish = (callback, value) => {
      if (settled) return
      settled = true
      if (timer) clearTimer(timer)
      signal?.removeEventListener("abort", abort)
      try {
        rmSync(output, { force: true })
      } catch {
        // A temporary-file cleanup failure must not affect OpenCode.
      }
      callback(value)
    }
    const abort = () => {
      try {
        child?.kill("SIGTERM")
      } catch {
        // Reject even if the platform cannot signal the child.
      }
      finish(reject, abortError())
    }

    try {
      mkdirSync(dirname(output), { recursive: true })
      child = spawnProcess(
        settings.python,
        [
          settings.bridge,
          "--stdin",
          "--engine", settings.fallbackEngine ? "auto" : settings.engine,
          "--voice", settings.voice,
          "--max-chars", String(settings.maxChars),
          // SPEC-935-R1401: streaming raw dispensa o WAV temporário; o
          // caminho padrão (sem streamAudio) preserva os argumentos fixos
          // de R1379-C6.
          ...(settings.streamAudio ? ["--stream"] : ["--out", output]),
        ],
        {
          cwd: settings.projectRoot,
          shell: false,
          // M8: o stderr da ponte é capturado para diagnóstico sanitizado;
          // o stdout continua descartado (o JSON do plano não é logado).
          stdio: ["pipe", "ignore", "pipe"],
          env: process.env,
        },
      )
    } catch {
      finish(reject, new Error("Não foi possível iniciar a ponte local de voz."))
      return
    }

    signal?.addEventListener("abort", abort, { once: true })
    timer = setTimer(() => {
      try {
        child.kill("SIGTERM")
      } catch {
        // Timeout still rejects if the child cannot be signalled.
      }
      finish(reject, new Error("A ponte local de voz excedeu o tempo limite."))
    }, SPEECH_TIMEOUT_MS)
    timer?.unref?.()

    child.once("error", () => {
      finish(reject, new Error("Não foi possível iniciar a ponte local de voz."))
    })
    child.once("close", (code) => {
      if (code === 0) {
        finish(resolve)
        return
      }
      const diagnostic = sanitizeBridgeStderr(stderrChunks.join(""))
      const error = new Error(`A ponte local de voz terminou com código ${code}.`)
      // M8: diagnóstico sanitizado e limitado; nunca o texto da mensagem.
      if (diagnostic) error.voiceDiagnostic = diagnostic
      finish(reject, error)
    })
    child.stderr?.on("data", (chunk) => {
      // Teto preventivo de memória antes mesmo da sanitização final.
      if (stderrChunks.join("").length < BRIDGE_STDERR_CAP * 4) {
        stderrChunks.push(String(chunk))
      }
    })
    child.stdin.on("error", () => {
      finish(reject, new Error("Não foi possível enviar texto ao Piper local."))
    })
    try {
      child.stdin.end(text)
    } catch {
      finish(reject, new Error("Não foi possível enviar texto ao Piper local."))
    }
  })
}

// R1407: o anti-vazamento mora nos mapeamentos abaixo — apenas sessionID e
// metadados mínimos são transportados; output/stdout/stderr/error/command
// nunca atravessam para os handlers de fala.

// R1428: trecho seguro da saída para o explicador (opt-in lessonContent).
// Texto plano, sem controles, limitado; o payload completo nunca viaja.
function excerptText(value, max = 800) {
  let text = ""
  if (Array.isArray(value)) {
    text = value
      .map((part) => (part && typeof part.text === "string" ? part.text : ""))
      .join("\n")
  } else if (typeof value === "string") {
    text = value
  }
  const cleaned = text
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "")
    .replace(/\s+/g, " ")
    .trim()
  const units = Array.from(cleaned)
  return units.length ? units.slice(0, max).join("") : undefined
}

// R1429: máscara melhor esforço de segredos comuns antes do endpoint.
const SECRET_KEY_RE = /\b(password|passwd|secret|token|api[_-]?key|authorization|bearer)\b\s*[=:]\s*\S+/gi
const BEARER_RE = /\b(bearer)\s+\S+/gi
const EMAIL_RE = /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g
const PEM_RE = /-----BEGIN[\s\S]*?-----END[^-]*-----/g

export function maskSecrets(text) {
  return String(text || "")
    .replace(PEM_RE, "***")
    .replace(SECRET_KEY_RE, (match) => match.replace(/([=:]\s*)\S+/, "$1***"))
    .replace(BEARER_RE, (match) => match.replace(/(bearer)\s+\S+/i, "$1 ***"))
    .replace(EMAIL_RE, "***")
}

// R1429: gate determinístico anti-repetição — 6-gramas sem espaço do trecho
// não podem aparecer na resposta; repetição literal cai no template.
export function repeatsExcerpt(answer, excerpt) {
  if (typeof answer !== "string" || typeof excerpt !== "string" || !excerpt) return false
  const needle = String(excerpt).replace(/\s+/g, " ").trim()
  if (Array.from(needle).length < 12) return false
  const grams = new Set()
  const units = Array.from(needle)
  for (let index = 0; index <= units.length - 6; index += 1) {
    const gram = units.slice(index, index + 6).join("")
    if (!/\s/.test(gram)) grams.add(gram)
  }
  const hay = String(answer).replace(/\s+/g, " ").trim()
  for (const gram of grams) {
    if (hay.includes(gram)) return true
  }
  return false
}

function toLegacyEvent(event) {
  const data = event?.data
  const sessionID = data?.sessionID
  if (typeof sessionID !== "string") return undefined

  switch (event.type) {
    case "session.execution.started":
      return { type: "session.status", properties: { sessionID, status: { type: "busy" } } }
    case "session.status":
      if (data.status?.type === "busy") {
        return { type: "session.status", properties: { sessionID, status: { type: "busy" } } }
      }
      if (data.status?.type === "idle") {
        return { type: "session.idle", properties: { sessionID } }
      }
      if (data.status?.type === "retry") {
        return { type: "session.next.retried", properties: { sessionID } }
      }
      return undefined
    case "session.tool.input.started":
      return {
        type: "session.next.tool.input.started",
        properties: {
          sessionID,
          assistantMessageID: data.assistantMessageID,
          callID: data.id,
          name: data.name,
        },
      }
    case "session.tool.success":
      // R1407 (M11)/R1428: só metadados; o output nunca é transportado
      // integralmente — no máximo um trecho seguro para o explicador.
      return {
        type: "session.next.tool.success",
        properties: {
          sessionID,
          assistantMessageID: data.assistantMessageID,
          callID: data.id,
          name: data.name,
          excerpt: excerptText(data.output ?? data.content),
        },
      }
    case "session.tool.failed":
      // R1407 (M11)/R1428: só metadados; error nunca é transportado
      // integralmente — apenas mensagem segura e limitada.
      return {
        type: "session.next.tool.failed",
        properties: {
          sessionID,
          assistantMessageID: data.assistantMessageID,
          callID: data.id,
          name: data.name,
          excerpt: excerptText(data.error?.message ?? data.content),
        },
      }
    case "session.shell.ended": {
      // R1407 (M11): falha exige evidência explícita (exit code ≠ 0 ou
      // status fora de exited/completed/success/ok); sem evidência, é
      // conclusão (que só fala se a categoria foi anunciada). Comando e
      // saída nunca são transportados; a categoria é fixa (terminal).
      const code = data?.code
      const status = data?.shell?.status
      const failed =
        (typeof code === "number" && code !== 0) ||
        (typeof status === "string" && !/^(exited|completed|success|ok)$/i.test(status))
      return {
        type: "session.next.shell.ended",
        properties: {
          sessionID,
          failed,
          category: "terminal",
          excerpt: excerptText(data.output?.output),
        },
      }
    }
    case "session.text.ended":
      return {
        type: "session.next.text.ended",
        properties: {
          sessionID,
          assistantMessageID: data.assistantMessageID,
          textID: data.ordinal,
          text: data.text,
        },
      }
    case "session.retry.scheduled":
      return { type: "session.next.retried", properties: { sessionID } }
    case "session.idle":
      return { type: "session.idle", properties: { sessionID } }
    case "session.execution.failed":
      return {
        type: "session.error",
        properties: { sessionID, error: data.error },
      }
    case "session.execution.interrupted":
      return {
        type: "session.error",
        properties: { sessionID, error: { name: "MessageAbortedError" } },
      }
    default:
      return undefined
  }
}

async function setupV2(context, legacyTui) {
  if (typeof context?.data?.listen !== "function") {
    throw new TypeError("A API TUI V2 precisa expor context.data.listen.")
  }

  const handlers = new Map()
  const disposers = new Set()
  const lifecycle = new AbortController()
  let disposed = false

  const api = {
    event: {
      on(name, handler) {
        if (!handlers.has(name)) handlers.set(name, new Set())
        handlers.get(name).add(handler)
        return () => {
          handlers.get(name)?.delete(handler)
          if (!handlers.get(name)?.size) handlers.delete(name)
        }
      },
    },
    route: {
      get current() {
        const route = context.ui?.router?.current?.()
        return route?.type === "session"
          ? { name: "session", params: { sessionID: route.sessionID } }
          : { name: "home", params: {} }
      },
    },
    lifecycle: {
      signal: lifecycle.signal,
      onDispose(callback) {
        disposers.add(callback)
        return () => disposers.delete(callback)
      },
    },
    // M6 (SPEC-935-R1402): canal visível do host, melhor esforço; sem ui ou
    // sem toast o diagnóstico segue só no log.
    ...(context.ui ? { ui: context.ui } : {}),
  }

  const unsubscribe = context.data.listen((event = {}) => {
    if (disposed) return
    const details = event?.details
    // R1407: eventos malformados (incluindo proxies que lançam em qualquer
    // leitura) são descartados sem interromper a TUI; o anti-vazamento vive
    // nos mapeamentos, que nunca transportam output/erro/comando.
    let adapted
    try {
      adapted = toLegacyEvent(details)
    } catch {
      return
    }
    if (!adapted) return
    for (const handler of [...(handlers.get(adapted.type) || [])]) {
      handler({ id: details.id, type: adapted.type, properties: adapted.properties })
    }
  })

  await legacyTui(api, context.options)

  return () => {
    if (disposed) return
    disposed = true
    lifecycle.abort()
    try {
      if (typeof unsubscribe === "function") unsubscribe()
    } catch {
      // The TUI listener is best-effort cleanup after the local plugin ends.
    }
    for (const dispose of [...disposers]) {
      try {
        dispose()
      } catch {
        // One failed callback must not prevent the other cleanup operations.
      }
    }
    disposers.clear()
    handlers.clear()
  }
}

export function createVoicePlugin({
  speak = createBridgeSpeaker(),
  logger = console,
  coreProgressFactory = createCoreProgressWatcher,
  normalizer = defaultNormalizer,
  explainer = defaultExplainer,
  fetchImpl,
} = {}) {
  const legacyTui = async (api, rawOptions) => {
      const options = configFrom(rawOptions)
      const jarvisStyle = options.voiceStyle === "jarvis"
      // R1424: health check e autoinício do endpoint em background; a
      // primeira explicação aguarda a prontidão, sem bloquear o setup.
      let llmBootstrap
      let llmReadyPromise = null
      if (options.lessonLlm) {
        llmBootstrap = createLlmBootstrap({
          endpoint: options.normalize.endpoint,
          command: options.lessonLlmCommand,
          autoStart: options.lessonLlmAutoStart,
          startTimeoutMs: options.lessonLlmStartTimeoutMs,
          fetchImpl: typeof fetchImpl === "function" ? fetchImpl : fetch,
        })
        llmReadyPromise = llmBootstrap.ready
      }
      const cueCounters = new Map()
      let attentionIndex = 0
      let queue = Promise.resolve()
      let disposed = false
      const subscriptions = []
      const pendingSpeeches = new Set()
      const activeTurns = new Map()
      let coreWatcher

      // Pista determinística: no JARVIS, rotação por pool (cada tipo de pista
      // varia de forma independente); na discreta, sempre o texto canônico.
      function cue(pool, canonical) {
        if (!jarvisStyle) return canonical
        const index = cueCounters.get(pool) || 0
        cueCounters.set(pool, index + 1)
        return pool[index % pool.length]
      }

      function enqueue(text, { normalize = false, prefix = "", partialPrefix = "", maxChars = options.maxChars, explain } = {}) {
        if (disposed || !text) return queue
        const controller = new AbortController()
        pendingSpeeches.add(controller)
        queue = queue
          .then(async () => {
            if (disposed || controller.signal.aborted) return
            let spokenText = text
            if (options.lessonLlm && explain) {
              // R1423/R1424: a LLM local produz a explicação quando o
              // endpoint está pronto; fallback ao template. Aborto pula a
              // fala obsoleta sem aviso.
              let explained = null
              // A prontidão é aguardada para o modelo/endpoint; explainers
              // injetados dispensam a exigência, mas recebem o modelo.
              const llmReady = llmReadyPromise ? await llmReadyPromise : true
              if (llmReady || explainer !== defaultExplainer) {
                try {
                  explained = await explainer(explain, {
                    ...options.normalize,
                    model: options.lessonModel || llmBootstrap?.model?.() || options.normalize.model,
                    fetchImpl: typeof fetchImpl === "function" ? fetchImpl : undefined,
                    signal: controller.signal,
                  })
                } catch {
                  explained = null
                }
              }
              if (disposed || controller.signal.aborted) return
              if (typeof explained === "string" && explained.trim()) {
                const candidate = boundedSpeechText(explained.trim(), 220, "", "")
                // R1429: gate determinístico anti-repetição do trecho.
                spokenText = candidate && !repeatsExcerpt(candidate, explain.excerpt)
                  ? candidate
                  : text
              }
            }
            if (normalize) {
              // M4: normalização local opt-in; fallback silencioso para o
              // texto original em qualquer falha (timeout, rede, formato).
              // M5: o signal do turno viaja ao fetch do normalizador; se o
              // turno for abortado durante a normalização, a fala obsoleta
              // é pulada sem aviso.
              const normalized = await normalizeForSpeech(text, options.normalize, normalizer, controller.signal)
              if (disposed || controller.signal.aborted) return
              // Primeiro teto: a saída do normalizador nunca excede
              // normalize.maxChars; depois o consolidado recebe os prefixos
              // canônicos e o teto geral da fala (options.maxChars).
              const capped = boundedSpeechText(normalized, options.normalize.maxChars, "", "")
              if (!capped) return
              const bounded = boundedSpeechText(capped, maxChars, prefix, partialPrefix)
              if (!bounded) return
              spokenText = bounded
            }
            await speak(spokenText, options, controller.signal)
          })
          .catch((error) => {
            // M1: aborto esperado é silêncio; só falha real merece aviso.
            if (isAbortError(error)) return
            // Never log raw exceptions: adapters may include response content.
            // M8: quando a ponte anexa o stderr sanitizado, ele é a única
            // parte dinâmica permitida no aviso (nunca payload de resposta).
            const diagnostic = typeof error?.voiceDiagnostic === "string" && error.voiceDiagnostic
              ? ` Diagnóstico: ${error.voiceDiagnostic}`
              : ""
            try {
              logger.warn(`[opencode-voice] A reprodução Piper local falhou.${diagnostic}`)
            } catch {
              // Diagnostics are best-effort; TTS errors never interrupt the TUI.
            }
            // M6: aviso visível fixo, uma vez por falha real; abortos não
            // chegam aqui. Sem api.ui (ou sem toast), nada muda.
            try {
              const toast = api?.ui?.toast
              const notice = {
                message: VOICE_FAILURE_TOAST,
                variant: "warning",
                duration: 3000,
              }
              // V2 expõe ui.toast.show; a API funcional permanece para
              // adaptadores/testes legados. Nenhum erro bruto é exibido.
              if (typeof toast?.show === "function") toast.show(notice)
              else if (typeof toast === "function") toast(notice)
            } catch {
              // The visible diagnostic is best-effort and never fatal.
            }
          })
          .finally(() => pendingSpeeches.delete(controller))
        return queue
      }

      // M1 (SPEC-935-R1401): um turno novo interrompe a fala em curso e
      // descarta a fila obsoleta; os itens abortados são pulados em silêncio.
      function cancelPendingSpeech() {
        for (const controller of pendingSpeeches) controller.abort()
      }

      function subscribe(eventName, handler) {
        const unsubscribe = api?.event?.on?.(eventName, handler)
        if (typeof unsubscribe === "function") subscriptions.push(unsubscribe)
      }

      function isVisibleSession(sessionID) {
        const route = api?.route?.current
        return route?.name === "session" && route.params?.sessionID === sessionID
      }

      function beginTurn(event) {
        const properties = event?.properties
        const sessionID = properties?.sessionID
        if (
          typeof sessionID !== "string" ||
          !isVisibleSession(sessionID) ||
          properties?.status?.type !== "busy"
        ) return
        if (activeTurns.has(sessionID)) return
        activeTurns.set(sessionID, {
          announcedCategories: new Set(),
          announcedOutcomes: new Set(),
          messageParts: new Map(),
          toolTrace: [],
          retryAnnounced: false,
        })
        coreWatcher?.resetTurn?.()
        // R1414: heartbeat da sessão visível para o Core carimbar a tarefa;
        // melhor esforço, nunca bloqueia nem falha a fala.
        if (options.coreProgress.didactic.enabled && options.coreProgress.didactic.auto) {
          writeActiveSession(
            sessionID,
            options.coreProgress.didactic.activeSessionPath || defaultVoiceActiveSessionPath(),
          )
        }
        // M1: fala obsoleta (saudação ou turno anterior) não atravessa o
        // turno novo; o aborto é silencioso por contrato.
        cancelPendingSpeech()
        void enqueue(cue(JARVIS_CUE_POOLS.start, START_STATUS))
      }

      function announceTool(event) {
        const properties = event?.properties
        const sessionID = properties?.sessionID
        const toolName = properties?.name
        const turn = activeTurns.get(sessionID)
        if (!turn || !isVisibleSession(sessionID) || typeof toolName !== "string") return
        const category = toolCategory(toolName)
        if (turn.announcedCategories.has(category.key)) return
        // R1407 (M12): teto configurável opt-in; padrão 2 preserva R1377.
        if (turn.announcedCategories.size >= options.toolAnnouncementsPerTurn) return
        turn.announcedCategories.add(category.key)
        turn.toolTrace.push({ key: category.key, phase: "started" })
        // R1407 (M13): nome whitelisted só com toolNames; senão, canônico.
        const named = options.toolNames ? safeToolNameText(toolName, category.key) : undefined
        const text = options.lesson
          ? LESSON_START_TEXT[category.key]
          : (named || category.text)
        void enqueue(text, { explain: { kind: "tool_start", category: category.key } })
      }

      // R1407 (M11): conclusão só de categoria anunciada no turno; falha é
      // falada mesmo sem anúncio (evento de atenção); dedup por categoria.
      function announceToolOutcome(event) {
        const properties = event?.properties
        const sessionID = properties?.sessionID
        const turn = activeTurns.get(sessionID)
        if (!turn || !isVisibleSession(sessionID)) return
        const failed =
          event.type === "session.next.tool.failed" || properties?.failed === true
        // A categoria vem do nome da ferramenta ou, para shell.ended, de um
        // campo fixo transportado pelo adaptador (nunca do conteúdo).
        const key = properties?.category || toolCategory(properties?.name || "").key
        if (turn.announcedOutcomes.has(key)) return
        if (!failed && !turn.announcedCategories.has(key)) return
        turn.announcedOutcomes.add(key)
        turn.toolTrace.push({ key, phase: failed ? "failed" : "done" })
        const text = options.lesson
          ? (failed ? LESSON_FAILURE_TEXT[key] : LESSON_DONE_TEXT[key])
          : (failed ? TOOL_FAILURE_TEXT[key] : TOOL_DONE_TEXT[key])
        if (text) {
          // R1429: fonte elegível + máscara de segredos antes do explicador.
          const source = event.type === "session.next.tool.failed"
            ? "tool_failed"
            : (event.type === "session.next.shell.ended" ? "shell" : "tool_success")
          const eligible = options.lessonContent
            && options.lessonContentSources.includes(source)
            && typeof properties?.excerpt === "string"
          const explain = eligible
            ? { kind: "tool_outcome", category: key, failed, excerpt: maskSecrets(properties.excerpt) }
            : { kind: "tool_outcome", category: key, failed }
          void enqueue(text, { explain })
        }
      }

      function collectFinalText(event) {
        const properties = event?.properties
        const turn = activeTurns.get(properties?.sessionID)
        const messageID = properties?.assistantMessageID
        const textID = properties?.textID
        const text = properties?.text
        if (
          !turn ||
          !isVisibleSession(properties?.sessionID) ||
          typeof messageID !== "string" ||
          !(typeof textID === "string" || Number.isSafeInteger(textID)) ||
          typeof text !== "string"
        ) {
          return
        }
        if (!turn.messageParts.has(messageID)) turn.messageParts.set(messageID, new Map())
        const parts = turn.messageParts.get(messageID)
        parts.set(textID, text)
        // Most recently observed assistant message is the final candidate.
        turn.messageParts.delete(messageID)
        turn.messageParts.set(messageID, parts)
      }

      // Resumo do turno a partir das contagens do observador do Core
      // (SPEC-935-R1399). Sem observador ou sem contagens, não há briefing.
      function summarizeTurn() {
        const counts = coreWatcher?.turnCounts?.()
        if (!counts || typeof counts.get !== "function") return undefined
        let tasks = 0
        let done = 0
        let specs = 0
        let failed = 0
        let criticalCount = 0
        for (const [topic, count] of counts) {
          if (typeof count !== "number" || count <= 0) continue
          if (TASK_TOPICS.has(topic)) {
            tasks += count
            if (topic === "task.complete") done += count
          } else if (topic === "sdd.spec.verified:ok") {
            specs += count
          } else if (topic === "sdd.spec.verified:failed") {
            failed += count
          } else if (topic === "critical") {
            criticalCount += count
          }
        }
        return { tasks, done, specs, failed, attention: criticalCount + failed }
      }

      function speakBriefing() {
        if (options.coreProgress.didactic.enabled) {
          try {
            coreWatcher?.refresh?.({ silent: true })
          } catch {
            // Sem leitura confiável, dizemos que não há evidência.
          }
          const summary = coreWatcher?.didacticSummary?.() || null
          for (const text of didacticClosing(summary, {
            dossier: options.coreProgress.didactic.dossier,
          })) {
            // Não truncar um aviso de limite/negação: poderia inverter sentido.
            if (Array.from(text).length <= options.maxChars) void enqueue(text)
          }
          return
        }
        if (!jarvisStyle) return
        const summary = summarizeTurn()
        if (!summary) return
        const balance = briefingBalanceText(summary)
        if (balance) void enqueue(balance)
        if (summary.attention > 0) {
          const cueFn = JARVIS_ATTENTION_CUES[attentionIndex % JARVIS_ATTENTION_CUES.length]
          attentionIndex += 1
          void enqueue(cueFn(summary.attention))
        }
      }

      function speakLesson(turn) {
        // R1422/R1428: aula do turno com as etapas de início observadas;
        // desfechos não duplicam categoria. Nunca o conteúdo.
        if (!options.lesson || !turn) return
        const steps = turn.toolTrace
          .filter((entry) => entry.phase === "started")
          .map((entry) => entry.key)
        const trace = lessonTraceText(turn.toolTrace.filter((entry) => entry.phase === "started"))
        if (trace) {
          void enqueue(trace, { explain: { kind: "turn_trace", steps } })
        }
      }

      function finishTurn(event) {
        const sessionID = event?.properties?.sessionID
        if (typeof sessionID !== "string" || !isVisibleSession(sessionID)) return
        const turn = activeTurns.get(sessionID)
        if (!turn) return
        activeTurns.delete(sessionID)

        const finalText = lastTurnText(turn)
        if (!finalText) {
          void enqueue(cue(JARVIS_CUE_POOLS.empty, EMPTY_STATUS))
          speakLesson(turn)
          speakBriefing()
          return
        }
        if (!options.maxCharsValid) {
          try {
            logger.warn("[opencode-voice] maxChars inválido; consolidado final não vocalizado.")
          } catch {
            // A fixed diagnostic is best-effort; never log response content.
          }
          speakLesson(turn)
          speakBriefing()
          return
        }
        if (options.normalize.enabled) {
          // M4: normalização opt-in do consolidado; o texto cru passa pelo
          // normalizador e só então é delimitado com os prefixos canônicos.
          void enqueue(finalText, {
            normalize: true,
            prefix: "Consolidado final: ",
            partialPrefix: "Consolidado final parcial: ",
            maxChars: options.maxChars,
          })
        } else {
          const consolidated = boundedSpeechText(
            finalText,
            options.maxChars,
            "Consolidado final: ",
            "Consolidado final parcial: ",
          )
          if (consolidated) void enqueue(consolidated)
        }
        speakLesson(turn)
        speakBriefing()
      }

      function finishWithError(event) {
        const sessionID = event?.properties?.sessionID
        if (
          typeof sessionID !== "string" ||
          !isVisibleSession(sessionID) ||
          !activeTurns.has(sessionID)
        ) return
        activeTurns.delete(sessionID)
        const error = event?.properties?.error
        void enqueue(
          isAbortError(error)
            ? cue(JARVIS_CUE_POOLS.interrupted, INTERRUPTED_STATUS)
            : cue(JARVIS_CUE_POOLS.failure, FAILURE_STATUS),
        )
        if (options.coreProgress.didactic.enabled && !isAbortError(error)) speakBriefing()
      }

      function announceRetry(event) {
        const sessionID = event?.properties?.sessionID
        const turn = activeTurns.get(sessionID)
        if (!turn || !isVisibleSession(sessionID) || turn.retryAnnounced) return
        turn.retryAnnounced = true
        void enqueue(cue(JARVIS_CUE_POOLS.retry, RETRY_STATUS))
      }

      subscribe("session.status", beginTurn)
      subscribe("session.next.tool.input.started", announceTool)
      subscribe("session.next.tool.success", announceToolOutcome)
      subscribe("session.next.tool.failed", announceToolOutcome)
      subscribe("session.next.shell.ended", announceToolOutcome)
      subscribe("session.next.text.ended", collectFinalText)
      subscribe("session.next.retried", announceRetry)
      subscribe("session.idle", finishTurn)
      subscribe("session.error", finishWithError)

      // Narração discreta do Core (SPEC-935-R1395): observador do JSONL
      // escrito pelo narrador MetaBus. Opt-out por coreProgress.enabled=false.
      if (options.coreProgress.enabled) {
        try {
          coreWatcher = coreProgressFactory({
            ...options.coreProgress,
            // R1414: no modo auto, o leitor confere a sessão visível no
            // instante de cada guia; troca de sessão nunca herda o resumo.
            ...(options.coreProgress.didactic.auto
              ? { activeSession: () => api?.route?.current?.params?.sessionID }
              : {}),
            // No modo discreta, linhas do narrador em estilo JARVIS são
            // filtradas; linhas sem estilo (arquivos antigos) continuam.
            // O JARVIS aceita todas as linhas.
            styleFilter: jarvisStyle ? undefined : "discreta",
            enqueue: (text) => {
              if (options.coreProgress.didactic.enabled) {
                const sessionID = api?.route?.current?.params?.sessionID
                if (!sessionID || !activeTurns.has(sessionID) || !isVisibleSession(sessionID)) return
              }
              void enqueue(text)
            },
            logger,
          })
          coreWatcher?.start?.()
        } catch {
          try {
            logger.warn("[opencode-voice] Narração do Core indisponível; seguindo sem ela.")
          } catch {
            // Diagnóstico é melhor esforço; a TUI nunca é interrompida.
          }
        }
      }

      const cleanup = () => {
        if (disposed) return
        disposed = true
        // R1424: encerra o processo do endpoint iniciado pelo plugin.
        llmBootstrap?.kill()
        coreWatcher?.stop?.()
        for (const unsubscribe of subscriptions.splice(0)) {
          try {
            unsubscribe()
          } catch {
            // One failed unsubscribe must not prevent the others.
          }
        }
        for (const controller of pendingSpeeches) controller.abort()
        pendingSpeeches.clear()
        activeTurns.clear()
      }

      api?.lifecycle?.onDispose?.(cleanup)
      if (api?.lifecycle?.signal?.aborted) cleanup()
      else api?.lifecycle?.signal?.addEventListener?.("abort", cleanup, { once: true })

      void enqueue(jarvisStyle ? timeAwareGreeting() : GREETING)
  }

  return {
    id: "marceloclaro.voice-tui",
    setup(context) {
      return setupV2(context, legacyTui)
    },
    tui: legacyTui,
  }
}

const voicePlugin = createVoicePlugin()
export default {
  id: voicePlugin.id,
  setup: voicePlugin.setup,
  // This is the structural V2 definition; Plugin.define is an identity helper.
  // Keep the tested V1 adapter available to older TUI hosts during migration.
  tui: voicePlugin.tui,
}
