// Observador discreto do progresso do Core (SPEC-935-R1395).
// Lê um arquivo JSONL escrito pelo narrador Python e injeta linhas novas na
// fila de voz. Sem arquivo: silêncio. Sem rede, sem payload bruto.
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs"
import { homedir } from "node:os"
import { dirname, join } from "node:path"

function stateRootFrom(env = process.env) {
  return typeof env?.XDG_STATE_HOME === "string" && env.XDG_STATE_HOME.trim()
    ? env.XDG_STATE_HOME.trim()
    : join(env?.HOME || homedir() || "/tmp", ".local", "state")
}

export function defaultCoreProgressPath(env = process.env) {
  const override = env?.OPENCODE_VOICE_CORE_PROGRESS
  if (typeof override === "string" && override.trim()) return override.trim()
  return join(stateRootFrom(env), "opencode-ecosystem-core", "voice-core-progress.jsonl")
}

// R1414: heartbeat da sessão TUI visível, lido pelo Core no delegate().
export function defaultVoiceActiveSessionPath(env = process.env) {
  const override = env?.OPENCODE_VOICE_ACTIVE_SESSION
  if (typeof override === "string" && override.trim()) return override.trim()
  return join(stateRootFrom(env), "opencode-ecosystem-core", "voice-active-session.json")
}

const SAFE_SESSION_ID = /^[a-zA-Z0-9._-]{1,96}$/

export function writeActiveSession(sessionID, path = defaultVoiceActiveSessionPath(), {
  mkdir = mkdirSync,
  write = writeFileSync,
  rename = renameSync,
  now = Date.now,
  pid = process.pid,
} = {}) {
  if (typeof sessionID !== "string" || !SAFE_SESSION_ID.test(sessionID)) return false
  const target = String(path)
  const payload = JSON.stringify({
    session_id: sessionID,
    pid,
    updated_at: new Date(now()).toISOString(),
  }) + "\n"
  try {
    mkdir(dirname(target), { recursive: true })
    const temporary = `${target}.${pid}.${Math.random().toString(36).slice(2)}.tmp`
    write(temporary, payload, "utf8")
    rename(temporary, target)
    return true
  } catch {
    // Melhor esforço: o vínculo é opcional e nunca interrompe a fala.
    return false
  }
}

function defaultReadLines(path) {
  return readFileSync(path, "utf8").split(/\r?\n/)
}

// Feed didático R1410: nunca vocalizar record.text. Reconstruir a fala
// somente de enums/tópicos e identificadores conferidos, por taskId explícito.
const GUIDE_TOPICS = Object.freeze({
  "task.post": "posted",
  "task.cfp": "selecting",
  "task.assigned": "assigned",
  "task.complete": ["completed", "failed"],
  "task.dossier": "dossier",
  "task.supervision_required": "supervision",
  "scientific_pipeline.gate.blocked": "blocked",
  "autonomous.executor_failed": "executor_failed",
  "metacognition.reflected": "memory",
  "metacognition.failed": "memory_failed",
})
const GUIDE_LESSONS = Object.freeze({
  revisar_criterios: "conferir a próxima etapa contra seus critérios",
  corrigir_bloqueio_sdd: "corrigir o bloqueio da especificação antes de repetir",
  investigar_falha: "investigar a falha antes de repetir a tarefa",
})
const SAFE_TASK_ID = /^[a-zA-Z0-9._-]{1,80}$/
const SAFE_AGENT_ID = /^[a-zA-Z0-9._-]{1,48}$/
const SAFE_SPEC_ID = /^[a-zA-Z0-9._-]{1,80}$/
const SAFE_ARTIFACT_NAME = /^[a-zA-Z0-9._-]{1,64}$/
const SAFE_RECEIPT_ID = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/

export function didacticClosing(summary, { dossier = false } = {}) {
  if (!summary) {
    return ["Não recebi eventos do Core vinculados a esta tarefa; não posso atribuir responsável, desfecho ou aprendizagem."]
  }
  const lines = []
  const actor = typeof summary.agent_id === "string" && SAFE_AGENT_ID.test(summary.agent_id)
    ? ` Agente designado: ${summary.agent_id}.`
    : " Responsável não confirmado."
  if (summary.stage === "completed") {
    lines.push(`O Core registrou a tarefa como concluída.${actor} Isso não comprova validação externa.`)
  } else if (summary.stage === "failed") {
    lines.push(`O Core registrou falha na tarefa.${actor} A causa específica não foi verificada pela voz.`)
  } else {
    lines.push(`A tarefa ainda não tem desfecho registrado.${actor} Designação não comprova execução.`)
  }
  if (dossier) {
    const passed = summary.sdd_passed
    const total = summary.sdd_total
    const hasSdd = Number.isInteger(passed) && Number.isInteger(total) && passed >= 0 && passed <= total
    const spec = typeof summary.spec_id === "string" && SAFE_SPEC_ID.test(summary.spec_id)
      ? summary.spec_id : null
    if (spec) {
      lines.push(hasSdd
        ? (summary.sdd_verified === true
          ? `A especificação ${spec} foi verificada: aprovou ${passed} de ${total} critérios.`
          : `A especificação ${spec} foi verificada: reprovou a entrega com ${passed} de ${total} critérios.`)
        : `A especificação ${spec} foi registrada; não há contagem SDD validada.`)
    } else if (hasSdd) {
      lines.push(summary.sdd_verified === true
        ? `A verificação SDD aprovou ${passed} de ${total} critérios.`
        : `A verificação SDD reprovou a entrega: ${passed} de ${total} critérios.`)
    } else {
      lines.push("Não há verificação SDD registrada para esta tarefa.")
    }
    const artifactCount = summary.artifacts_count
    if (Number.isInteger(artifactCount) && artifactCount > 0) {
      const names = Array.isArray(summary.artifact_names) ? summary.artifact_names : []
      const list = names.length <= 1 ? names.join("")
        : `${names.slice(0, -1).join(", ")} e ${names.at(-1)}`
      lines.push(`O dossiê registra ${artifactCount} ${artifactCount === 1 ? "artefato" : "artefatos"}${list ? `: ${list}` : ""}.`)
    }
  }
  lines.push(summary.blocked
    ? "Limite: há bloqueio ou supervisão registrados; verifique a pendência e os critérios antes de prosseguir."
    : "Limite: não há comprovação de validação externa só por este registro; confira evidências e pendências na resposta escrita.")
  const lesson = typeof summary.learning_code === "string"
    && Object.hasOwn(GUIDE_LESSONS, summary.learning_code)
    ? GUIDE_LESSONS[summary.learning_code] : undefined
  lines.push(lesson
    ? `Na memória da tarefa, registrei a orientação de ${lesson}; não é prova de validade geral.`
    : "Até agora, não há recibo de reflexão persistida para esta tarefa; não posso afirmar uma aprendizagem.")
  if (dossier) {
    lines.push("O dossiê completo, com evidências, hashes e detalhes, está na resposta escrita.")
  }
  return lines
}

function safeGuide(record, { taskId, autoSession, activeSession } = {}) {
  if (record?.guide_only !== true) return null
  if (!taskId && !autoSession) return null
  const guide = record.guide
  if (!guide) return null
  if (taskId && guide.task_id !== taskId) return null
  if (autoSession) {
    const visible = typeof activeSession === "function" ? activeSession() : undefined
    if (typeof guide.session_id !== "string" || !SAFE_SESSION_ID.test(guide.session_id)
        || guide.session_id !== visible) return null
  }
  const expected = GUIDE_TOPICS[record.topic]
  if (!expected || !(Array.isArray(expected) ? expected.includes(guide.stage) : expected === guide.stage)) return null
  if ("agent_id" in guide && (typeof guide.agent_id !== "string" || !SAFE_AGENT_ID.test(guide.agent_id))) return null
  if (guide.stage === "assigned" && !guide.agent_id) return null
  if (guide.stage === "memory" && (!Object.hasOwn(GUIDE_LESSONS, guide.learning_code)
      || typeof guide.receipt_id !== "string" || !SAFE_RECEIPT_ID.test(guide.receipt_id))) return null
  if (guide.stage === "dossier") {
    if ("sdd_verified" in guide && typeof guide.sdd_verified !== "boolean") return null
    const hasPassed = "sdd_passed" in guide
    const hasTotal = "sdd_total" in guide
    if (hasPassed !== hasTotal) return null
    if (hasPassed && (!Number.isInteger(guide.sdd_passed) || !Number.isInteger(guide.sdd_total)
        || guide.sdd_passed < 0 || guide.sdd_total < 0 || guide.sdd_passed > guide.sdd_total)) return null
    if ("spec_id" in guide && (typeof guide.spec_id !== "string" || !SAFE_SPEC_ID.test(guide.spec_id))) return null
    if ("artifacts_count" in guide) {
      if (!Number.isInteger(guide.artifacts_count) || guide.artifacts_count < 0 || guide.artifacts_count > 99) return null
      const names = guide.artifact_names
      if (!Array.isArray(names) || names.length > 3) return null
      if (!names.every((name) => typeof name === "string" && SAFE_ARTIFACT_NAME.test(name))) return null
      if (names.length > guide.artifacts_count) return null
    } else if ("artifact_names" in guide) {
      return null
    }
  }
  return guide
}

function guideSpeech(guide) {
  switch (guide.stage) {
    case "posted": return "O Core registrou uma tarefa; vou acompanhar apenas as etapas confirmadas."
    case "selecting": return "O Core está selecionando um responsável; ainda não há agente designado."
    case "assigned": return `O agente ${guide.agent_id} foi designado para a tarefa; a execução ainda não está confirmada.`
    case "completed": return "O Core registrou a tarefa como concluída; o resultado específico está na resposta escrita."
    case "failed": return "O Core registrou falha na tarefa; ainda é preciso verificar a causa."
    case "supervision": return "Uma etapa exige supervisão humana antes de avançar."
    case "blocked": return "Um bloqueio foi registrado; os critérios devem ser conferidos antes de prosseguir."
    case "executor_failed": return "Um executor falhou; a tarefa precisa de revisão ou alternativa."
    case "memory": return `Foi persistida uma orientação na memória da tarefa: ${GUIDE_LESSONS[guide.learning_code]}.`
    case "memory_failed": return "A reflexão não foi persistida; não há aprendizagem confirmada para esta etapa."
    default: return undefined
  }
}

export function createCoreProgressWatcher({
  path,
  enabled = true,
  didactic,
  activeSession,
  pollIntervalMs = 2000,
  minIntervalMs = 8000,
  maxPerTurn = 5,
  maxChars = 200,
  styleFilter,
  exists = existsSync,
  readLines = defaultReadLines,
  setTimer = setInterval,
  clearTimer = clearInterval,
  now = Date.now,
  enqueue = () => {},
  logger = console,
} = {}) {
  let timer
  let stopped = false
  let disabled = false
  let lastIndex = -1
  let previousLength = -1
  let linesThisTurn = 0
  let lastSpokenAt = Number.NEGATIVE_INFINITY
  let lastText = ""
  let warned = false
  const turnTopicCounts = new Map()
  const guideRequested = didactic?.enabled === true
  const autoSession = guideRequested && didactic?.auto === true
  const taskId = guideRequested && typeof didactic.taskId === "string"
    && SAFE_TASK_ID.test(didactic.taskId) ? didactic.taskId : null
  // R1414: no modo auto o resumo pertence à tarefa mais recente da sessão
  // visível; no modo manual, ao taskId declarado.
  const guideSnapshots = new Map()
  let latestTaskId = null

  function warnOnce(message) {
    if (warned) return
    warned = true
    try {
      logger.warn(`[opencode-voice] ${message}`)
    } catch {
      // Diagnóstico é melhor esforço; nunca interrompe a TUI.
    }
  }

  function truncate(text) {
    const units = Array.from(text)
    if (units.length <= maxChars) return text
    return units.slice(0, maxChars).join("") + "…"
  }

  function tick({ silent = false } = {}) {
    if (stopped || disabled) return
    if (typeof path !== "string" || !path.trim()) return
    if (!exists(path)) return
    let lines
    try {
      lines = readLines(path)
    } catch {
      disabled = true
      warnOnce("Observação do progresso do Core desativada (arquivo ilegível).")
      return
    }
    if (!Array.isArray(lines)) return
    // Arquivo recomeçado (substituído/truncado pelo narrador): reinicia a
    // leitura. O contrato do narrador é apenas acrescentar linhas; um arquivo
    // menor do que o observado antes indica reinício.
    if (lines.length < previousLength) lastIndex = -1
    previousLength = lines.length
    for (let index = 0; index < lines.length; index += 1) {
      if (index <= lastIndex) continue
      const line = lines[index]
      if (!line || !line.trim()) {
        lastIndex = index
        continue
      }
      let record
      try {
        record = JSON.parse(line)
      } catch {
        lastIndex = index
        continue
      }
      lastIndex = index
      if (guideRequested) {
        const guide = safeGuide(record, { taskId, autoSession, activeSession })
        if (!guide) continue
        latestTaskId = guide.task_id
        let snapshot = guideSnapshots.get(guide.task_id)
        if (!snapshot) {
          snapshot = {
            stage: null, agent_id: null, learning_code: null, blocked: false,
            sdd_verified: null, sdd_passed: null, sdd_total: null,
            spec_id: null, artifacts_count: null, artifact_names: [],
          }
          guideSnapshots.set(guide.task_id, snapshot)
        }
        if (["assigned", "completed", "failed"].includes(guide.stage) && guide.agent_id) {
          snapshot.agent_id = guide.agent_id
        }
        if (guide.stage === "dossier") {
          if (typeof guide.sdd_verified === "boolean") snapshot.sdd_verified = guide.sdd_verified
          if (Number.isInteger(guide.sdd_passed) && Number.isInteger(guide.sdd_total)) {
            snapshot.sdd_passed = guide.sdd_passed
            snapshot.sdd_total = guide.sdd_total
          }
          if (typeof guide.spec_id === "string" && SAFE_SPEC_ID.test(guide.spec_id)) {
            snapshot.spec_id = guide.spec_id
          }
          if (Number.isInteger(guide.artifacts_count)) {
            snapshot.artifacts_count = guide.artifacts_count
            snapshot.artifact_names = Array.isArray(guide.artifact_names) ? [...guide.artifact_names] : []
          }
        }
        if (["completed", "failed"].includes(guide.stage)) snapshot.stage = guide.stage
        else if (!snapshot.stage && ["posted", "selecting", "assigned"].includes(guide.stage)) {
          snapshot.stage = guide.stage
        }
        if (["blocked", "supervision", "executor_failed", "memory_failed"].includes(guide.stage)) {
          snapshot.blocked = true
        }
        if (guide.stage === "memory") snapshot.learning_code = guide.learning_code
        const speech = guideSpeech(guide)
        if (!silent && speech && linesThisTurn < maxPerTurn && speech !== lastText
            && now() - lastSpokenAt >= minIntervalMs) {
          linesThisTurn += 1
          lastText = speech
          lastSpokenAt = now()
          enqueue(speech)
        }
        continue
      }
      // O formato guide_only é estruturado: não vocalizar seu campo text,
      // mesmo no leitor legado sem opt-in.
      if (record?.guide_only === true) continue
      const topic = record?.topic
      const text = typeof record?.text === "string" ? record.text.trim() : ""
      const style = typeof record?.style === "string" ? record.style : undefined
      if (typeof topic !== "string" || !topic.trim()) continue
      if (!text) continue
      // Filtro de estilo (R1397): a discreta pula linhas marcadas como
      // JARVIS; linhas sem estilo (legado) passam sempre.
      if (styleFilter && style && style !== styleFilter) continue
      if (linesThisTurn >= maxPerTurn) continue
      if (text === lastText) continue
      if (now() - lastSpokenAt < minIntervalMs) continue
      linesThisTurn += 1
      lastText = text
      lastSpokenAt = now()
      // Contagens por turno (R1399): apenas linhas efetivamente faladas;
      // críticos e verificação reprovada alimentam os pontos de atenção.
      turnTopicCounts.set(topic, (turnTopicCounts.get(topic) || 0) + 1)
      if (record?.critical === true) {
        turnTopicCounts.set("critical", (turnTopicCounts.get("critical") || 0) + 1)
      }
      if (topic === "sdd.spec.verified") {
        if (record?.ok === true) {
          turnTopicCounts.set(
            "sdd.spec.verified:ok",
            (turnTopicCounts.get("sdd.spec.verified:ok") || 0) + 1,
          )
        } else if (record?.ok === false) {
          turnTopicCounts.set(
            "sdd.spec.verified:failed",
            (turnTopicCounts.get("sdd.spec.verified:failed") || 0) + 1,
          )
        }
      }
      enqueue(truncate(text))
    }
  }

  function start() {
    if (stopped || !enabled || timer !== undefined) return
    timer = setTimer(tick, pollIntervalMs)
    timer?.unref?.()
  }

  function stop() {
    if (stopped) return
    stopped = true
    if (timer !== undefined) {
      try {
        clearTimer(timer)
      } catch {
        // Limpeza melhor esforço.
      }
      timer = undefined
    }
  }

  function resetTurn() {
    linesThisTurn = 0
    lastText = ""
    turnTopicCounts.clear()
    guideSnapshots.clear()
    latestTaskId = null
  }

  function didacticSummary() {
    const snapshot = latestTaskId ? guideSnapshots.get(latestTaskId) : null
    return snapshot ? { ...snapshot } : null
  }

  function turnCounts() {
    return new Map(turnTopicCounts)
  }

  function status() {
    return { enabled, stopped, disabled, lastIndex, linesThisTurn, lastText }
  }

  return { start, stop, resetTurn, turnCounts, didacticSummary, refresh: tick, status }
}
