import test from "node:test"
import assert from "node:assert/strict"

import {
  createVoicePlugin,
  timeAwareGreeting,
  JARVIS_CUE_POOLS,
} from "../integrations/opencode_voice_tui/tui.js"

const JARVIS_GREETING = timeAwareGreeting()

const NOOP_WATCHER = () => ({
  start() {},
  stop() {},
  resetTurn() {},
  turnCounts() {
    return new Map()
  },
})

function makeContext(options = {}) {
  const listeners = new Set()
  let route = { type: "session", sessionID: "s1" }
  const context = {
    options: {
      voice: "faber-medium",
      maxChars: 5000,
      ...options,
    },
    data: {
      listen(handler) {
        listeners.add(handler)
        return () => listeners.delete(handler)
      },
    },
    ui: {
      router: { current: () => route },
    },
    listeners,
    setCurrentSession(sessionID) {
      route = { type: "session", sessionID }
    },
    async emit(type, data) {
      for (const listener of [...listeners]) listener({ details: { type, data } })
    },
  }
  return context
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
    calls,
    speak,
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

async function startTurn(context, speaker, options = {}) {
  const plugin = createVoicePlugin({
    speak: speaker.speak,
    logger: { warn() {} },
    coreProgressFactory: NOOP_WATCHER,
  })
  const cleanup = await plugin.setup(context)
  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(2) // saudação + início do turno
  return { plugin, cleanup }
}

const flush = () => new Promise((resolve) => setImmediate(resolve))

// ---------------------------------------------------------------------------
// M11: conclusão e falha
// ---------------------------------------------------------------------------

test("C1 completion speaks only for announced categories and never leaks payload", async () => {
  const speaker = makeSpeaker()
  const context = makeContext()
  const { cleanup } = await startTurn(context, speaker)

  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c2", name: "bash" })
  await speaker.waitFor(4)
  await context.emit("session.tool.success", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read", output: "SEGREDO-ARQUIVO" })
  await context.emit("session.tool.success", { sessionID: "s1", assistantMessageID: "a1", id: "c9", name: "websearch", output: "SEGREDO-WEB" })
  await context.emit("session.shell.ended", { sessionID: "s1", assistantMessageID: "a1", id: "c2", shell: { status: "exited", command: "private command" }, output: { output: "SEGREDO-TERMINAL" } })
  await speaker.waitFor(6)
  await context.emit("session.tool.success", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read", output: "SEGREDO-REPETIDO" })
  await flush()
  cleanup()

  const texts = speaker.calls.map(({ text }) => text)
  assert.deepEqual(texts, [
    JARVIS_GREETING,
    JARVIS_CUE_POOLS.start[0],
    "Estou consultando arquivos locais.",
    "Vou executar um comando no terminal.",
    "Concluí a consulta dos arquivos.",
    "Concluí o comando no terminal.",
  ])
  assert.doesNotMatch(texts.join(" "), /SEGREDO|private command|web/)
})

test("C1 failure speaks even for unannounced tools with dedup", async () => {
  const speaker = makeSpeaker()
  const context = makeContext()
  const { cleanup } = await startTurn(context, speaker)

  await context.emit("session.tool.failed", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "grep", error: { message: "SEGREDO-ERRO" } })
  await speaker.waitFor(3)
  await context.emit("session.tool.failed", { sessionID: "s1", assistantMessageID: "a1", id: "c2", name: "glob", error: { message: "SEGREDO-ERRO-2" } })
  await flush()
  await context.emit("session.shell.ended", { sessionID: "s1", assistantMessageID: "a1", id: "c3", code: 7, output: { output: "SEGREDO-TERMINAL" } })
  await speaker.waitFor(4)
  await context.emit("session.shell.ended", { sessionID: "s1", assistantMessageID: "a1", id: "c4", code: 2, output: { output: "SEGREDO-TERMINAL-2" } })
  await flush()
  cleanup()

  const texts = speaker.calls.map(({ text }) => text)
  assert.deepEqual(texts, [
    JARVIS_GREETING,
    JARVIS_CUE_POOLS.start[0],
    "A consulta dos arquivos falhou; confira o terminal.",
    "O comando no terminal falhou; confira o terminal.",
  ])
  assert.doesNotMatch(texts.join(" "), /SEGREDO/)
})

// ---------------------------------------------------------------------------
// M12: teto configurável
// ---------------------------------------------------------------------------

test("C2 toolAnnouncementsPerTurn opt-in raises the cap", async () => {
  const speaker = makeSpeaker()
  const context = makeContext({ toolAnnouncementsPerTurn: 4 })
  const { cleanup } = await startTurn(context, speaker)

  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c2", name: "edit" })
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c3", name: "bash" })
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c4", name: "websearch" })
  await speaker.waitFor(6)
  cleanup()

  const texts = speaker.calls.map(({ text }) => text)
  assert.deepEqual(texts.slice(2), [
    "Estou consultando arquivos locais.",
    "Estou atualizando arquivos do projeto.",
    "Vou executar um comando no terminal.",
    "Estou pesquisando informações externas.",
  ])
})

test("C2 invalid cap falls back to two", async () => {
  const speaker = makeSpeaker()
  const context = makeContext({ toolAnnouncementsPerTurn: "muitos" })
  const { cleanup } = await startTurn(context, speaker)

  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c2", name: "edit" })
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c3", name: "bash" })
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c4", name: "websearch" })
  await speaker.waitFor(4)
  cleanup()

  const texts = speaker.calls.map(({ text }) => text)
  assert.deepEqual(texts.slice(2), [
    "Estou consultando arquivos locais.",
    "Estou atualizando arquivos do projeto.",
  ])
})

// ---------------------------------------------------------------------------
// M13: nome da ferramenta
// ---------------------------------------------------------------------------

test("C3 toolNames opt-in speaks whitelisted names", async () => {
  const speaker = makeSpeaker()
  const context = makeContext({ toolNames: true })
  const { cleanup } = await startTurn(context, speaker)

  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c2", name: "bash" })
  await speaker.waitFor(4)
  cleanup()

  const texts = speaker.calls.map(({ text }) => text)
  assert.deepEqual(texts.slice(2), [
    "Estou consultando arquivos com a ferramenta read.",
    "Vou executar a ferramenta bash no terminal.",
  ])
})

test("C3 unsafe names keep canonical text", async () => {
  const speaker = makeSpeaker()
  const context = makeContext({ toolNames: true })
  const { cleanup } = await startTurn(context, speaker)

  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "bash -c" })
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c2", name: "grep; rm *" })
  await speaker.waitFor(4)
  cleanup()

  const texts = speaker.calls.map(({ text }) => text)
  assert.deepEqual(texts.slice(2), [
    "Vou executar um comando no terminal.",
    "Estou consultando arquivos locais.",
  ])
  assert.doesNotMatch(texts.join(" "), /bash -c|grep; rm/)
})

// ---------------------------------------------------------------------------
// M11/M13: eventos malformados
// ---------------------------------------------------------------------------

test("C4 malformed and proxied events are discarded without breaking", async () => {
  const speaker = makeSpeaker()
  const context = makeContext()
  const { cleanup } = await startTurn(context, speaker)

  await context.emit("session.tool.failed", new Proxy({}, {
    get(_target, property) { throw new Error(`raw tool property read: ${String(property)}`) },
  }))
  await context.emit("session.shell.ended", new Proxy({}, {
    get(_target, property) { throw new Error(`raw shell property read: ${String(property)}`) },
  }))
  await context.emit("session.tool.success", { sessionID: "s1" }) // sem name
  await flush()
  // O plugin segue vivo: um evento válido depois ainda produz fala.
  await context.emit("session.tool.failed", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "bash", error: { message: "boom" } })
  await speaker.waitFor(3)
  cleanup()

  const texts = speaker.calls.map(({ text }) => text)
  assert.deepEqual(texts, [
    JARVIS_GREETING,
    JARVIS_CUE_POOLS.start[0],
    "O comando no terminal falhou; confira o terminal.",
  ])
})
