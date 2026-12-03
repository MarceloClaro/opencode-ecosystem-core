import test from "node:test"
import assert from "node:assert/strict"

import {
  createVoicePlugin,
  defaultExplainer,
  timeAwareGreeting,
  JARVIS_CUE_POOLS,
} from "../integrations/opencode_voice_tui/tui.js"

const JARVIS_GREETING = timeAwareGreeting()
const NOOP_WATCHER = () => ({
  start() {}, stop() {}, resetTurn() {},
  turnCounts() { return new Map() },
})

function makeContext(options = {}) {
  const listeners = new Set()
  let route = { type: "session", sessionID: "s1" }
  return {
    options: { voice: "faber-medium", maxChars: 5000, ...options },
    data: { listen(handler) { listeners.add(handler); return () => listeners.delete(handler) } },
    ui: { router: { current: () => route } },
    listeners,
    async emit(type, data) {
      for (const listener of [...listeners]) listener({ details: { type, data } })
    },
  }
}

function makeSpeaker() {
  const calls = []
  const waiters = []
  let completed = 0
  const speak = async (text) => {
    calls.push({ text })
    completed += 1
    for (const waiter of [...waiters]) {
      if (completed >= waiter.count) {
        waiters.splice(waiters.indexOf(waiter), 1)
        waiter.resolve()
      }
    }
  }
  return {
    calls, speak,
    waitFor(count, timeoutMs = 1000) {
      if (completed >= count) return Promise.resolve()
      return new Promise((resolve) => {
        const waiter = { count, resolve() { clearTimeout(timer); resolve() } }
        const timer = setTimeout(() => {
          waiters.splice(waiters.indexOf(waiter), 1)
          resolve()
        }, timeoutMs)
        waiters.push(waiter)
      })
    },
  }
}

test("C1 defaultExplainer sanitizes, bounds and returns null on failure/abort", async () => {
  const seen = []
  const fetchImpl = (url, options) => {
    seen.push({ url, options })
    return Promise.resolve({
      ok: true,
      json: () => Promise.resolve({ choices: [{ message: { content: "Explicação curta da LLM." } }] }),
    })
  }
  const text = await defaultExplainer({ kind: "tool_start", category: "files" }, { fetchImpl })
  assert.equal(text, "Explicação curta da LLM.")
  const body = JSON.parse(seen[0].options.body)
  assert.match(body.messages[0].content, /professor/i)
  assert.doesNotMatch(seen[0].options.body, /SEGREDO|output/)

  const failing = await defaultExplainer({ kind: "tool_start" }, { fetchImpl: () => Promise.reject(new Error("off")) })
  assert.equal(failing, null)

  const controller = new AbortController()
  const aborting = defaultExplainer({ kind: "tool_start" }, {
    signal: controller.signal,
    fetchImpl: (url, options) => new Promise((resolve, reject) => {
      options.signal.addEventListener("abort", () => {
        const error = new Error("aborted"); error.name = "AbortError"; reject(error)
      })
    }),
  })
  controller.abort()
  assert.equal(await aborting, null)
})

test("C2 lessonLlm speaks the explainer answer for tool start", async () => {
  const speaker = makeSpeaker()
  const seen = []
  const plugin = createVoicePlugin({
    speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER,
    explainer: (context) => { seen.push(context); return "A LLM explica a consulta de arquivos." },
  })
  const context = makeContext({ lesson: true, lessonLlm: true })
  const cleanup = await plugin.setup(context)
  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(2)
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await speaker.waitFor(3)
  cleanup()
  assert.equal(speaker.calls.at(-1).text, "A LLM explica a consulta de arquivos.")
  assert.deepEqual(seen, [{ kind: "tool_start", category: "files" }])
  assert.equal(JSON.stringify(seen).includes("output"), false)
})

test("C3 lessonLlm aborts explainer fetch and skips stale speech", async () => {
  const speaker = makeSpeaker()
  const plugin = createVoicePlugin({
    speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER,
    explainer: (context, config) => new Promise((resolve, reject) => {
      config.signal.addEventListener("abort", () => {
        const error = new Error("cancelada"); error.name = "AbortError"; reject(error)
      })
    }),
  })
  const context = makeContext({ lesson: true, lessonLlm: true })
  const cleanup = await plugin.setup(context)
  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(2)
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  // Fecha o turno antes do novo busy (dedup de busy ativo); o novo turno
  // aborta a explicação em curso e a fila obsoleta.
  await context.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(3)
  cleanup()
  const texts = speaker.calls.map(({ text }) => text)
  assert.equal(texts.length, 3) // greeting, start, start do novo turno
  assert.ok(!texts.some((t) => /LLM/.test(t)))
})

test("C4 lessonLlm explains the observed turn chain at close", async () => {
  const speaker = makeSpeaker()
  const seen = []
  const plugin = createVoicePlugin({
    speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER,
    explainer: (context) => { seen.push(context); return "A LLM explica a cadeia do turno." },
  })
  const context = makeContext({ lesson: true, lessonLlm: true, toolAnnouncementsPerTurn: 3 })
  const cleanup = await plugin.setup(context)
  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(2)
  for (const [id, name] of [["c1", "read"], ["c2", "edit"], ["c3", "bash"]]) {
    await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id, name })
  }
  await speaker.waitFor(5)
  await context.emit("session.text.ended", { sessionID: "s1", assistantMessageID: "a1", ordinal: 0, text: "resposta final." })
  await context.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await speaker.waitFor(7)
  cleanup()
  assert.equal(speaker.calls.at(-1).text, "A LLM explica a cadeia do turno.")
  const trace = seen.find((entry) => entry.kind === "turn_trace")
  assert.deepEqual(trace.steps, ["files", "edit", "terminal"])
})

test("C5 fallback to templates without explainer or opt-in; no payload", async () => {
  const speaker = makeSpeaker()
  const plugin = createVoicePlugin({
    speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER,
    explainer: () => null, // endpoint indisponível
  })
  const context = makeContext({ lesson: true, lessonLlm: true })
  const cleanup = await plugin.setup(context)
  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(2)
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await speaker.waitFor(3)
  cleanup()
  assert.equal(speaker.calls.at(-1).text, "Vou consultar arquivos para entender o que já existe antes de alterar qualquer coisa.")

  const plainSpeaker = makeSpeaker()
  const plainPlugin = createVoicePlugin({
    speak: plainSpeaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER,
  })
  const plainContext = makeContext()
  const plainCleanup = await plainPlugin.setup(plainContext)
  await plainContext.emit("session.execution.started", { sessionID: "s1" })
  await plainSpeaker.waitFor(2)
  await plainContext.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await plainSpeaker.waitFor(3)
  plainCleanup()
  assert.equal(plainSpeaker.calls.at(-1).text, "Estou consultando arquivos locais.")
})

test("C6 lessonModel is sent to the local endpoint (Big PickleDefault / OpenCode)", async () => {
  const seen = []
  const fetchImpl = (url, options) => {
    seen.push({ url, options })
    return Promise.resolve({
      ok: true,
      json: () => Promise.resolve({ choices: [{ message: { content: "Explicação produzida pelo modelo configurado." } }] }),
    })
  }
  const text = await defaultExplainer(
    { kind: "tool_start", category: "files" },
    { fetchImpl, model: "Big PickleDefault / OpenCode" },
  )
  assert.equal(text, "Explicação produzida pelo modelo configurado.")
  assert.equal(JSON.parse(seen[0].options.body).model, "Big PickleDefault / OpenCode")

  // O plugin propaga options.lessonModel ao explainer.
  const speaker = makeSpeaker()
  const captured = []
  const plugin = createVoicePlugin({
    speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER,
    explainer: (context, config) => {
      captured.push(config.model)
      return "Texto do Big PickleDefault / OpenCode."
    },
  })
  const context = makeContext({ lesson: true, lessonLlm: true, lessonModel: "Big PickleDefault / OpenCode" })
  const cleanup = await plugin.setup(context)
  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(2)
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await speaker.waitFor(3)
  cleanup()
  assert.deepEqual(captured, ["Big PickleDefault / OpenCode"])
  assert.equal(speaker.calls.at(-1).text, "Texto do Big PickleDefault / OpenCode.")
})
