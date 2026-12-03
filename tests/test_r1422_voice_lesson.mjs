import test from "node:test"
import assert from "node:assert/strict"

import {
  createVoicePlugin,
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
    data: {
      listen(handler) { listeners.add(handler); return () => listeners.delete(handler) },
    },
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

async function startTurn(context, speaker) {
  const plugin = createVoicePlugin({
    speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER,
  })
  const cleanup = await plugin.setup(context)
  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(2)
  return { plugin, cleanup }
}

test("C1 lesson mode explains why each category starts; default unchanged", async () => {
  const speaker = makeSpeaker()
  const context = makeContext({ lesson: true })
  const { cleanup } = await startTurn(context, speaker)
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c2", name: "bash" })
  await speaker.waitFor(4)
  cleanup()
  const texts = speaker.calls.map(({ text }) => text)
  assert.deepEqual(texts, [
    JARVIS_GREETING,
    JARVIS_CUE_POOLS.start[0],
    "Vou consultar arquivos para entender o que já existe antes de alterar qualquer coisa.",
    "Vou executar um comando no terminal para verificar o comportamento do sistema.",
  ])

  const plainSpeaker = makeSpeaker()
  const plainContext = makeContext()
  const { cleanup: plainCleanup } = await startTurn(plainContext, plainSpeaker)
  await plainContext.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await plainSpeaker.waitFor(3)
  plainCleanup()
  assert.equal(plainSpeaker.calls.at(-1).text, "Estou consultando arquivos locais.")
})

test("C2 lesson mode justifies each outcome without raw output", async () => {
  const speaker = makeSpeaker()
  const context = makeContext({ lesson: true })
  const { cleanup } = await startTurn(context, speaker)
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c2", name: "bash" })
  await speaker.waitFor(4)
  await context.emit("session.tool.success", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read", output: "SEGREDO-ARQUIVO" })
  await speaker.waitFor(5)
  await context.emit("session.shell.ended", { sessionID: "s1", assistantMessageID: "a1", id: "c2", code: 7, output: { output: "SEGREDO-TERMINAL" } })
  await speaker.waitFor(6)
  cleanup()
  const texts = speaker.calls.map(({ text }) => text)
  assert.deepEqual(texts, [
    JARVIS_GREETING,
    JARVIS_CUE_POOLS.start[0],
    "Vou consultar arquivos para entender o que já existe antes de alterar qualquer coisa.",
    "Vou executar um comando no terminal para verificar o comportamento do sistema.",
    "A consulta terminou; agora posso avaliar o conteúdo encontrado e decidir a próxima etapa.",
    "A etapa falhou; vou ajustar a abordagem e conferir a causa no terminal.",
  ])
  assert.doesNotMatch(texts.join(" "), /SEGREDO/)
})

test("C3 lesson mode narrates the observed turn chain at close", async () => {
  const speaker = makeSpeaker()
  const context = makeContext({ lesson: true, toolAnnouncementsPerTurn: 3 })
  const { cleanup } = await startTurn(context, speaker)
  for (const [id, name] of [["c1", "read"], ["c2", "edit"], ["c3", "bash"]]) {
    await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id, name })
  }
  await speaker.waitFor(5)
  await context.emit("session.text.ended", { sessionID: "s1", assistantMessageID: "a1", ordinal: 0, text: "resposta final do teste." })
  await context.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await speaker.waitFor(7) // greeting, start, 3 justificativas, consolidado, aula
  cleanup()
  const texts = speaker.calls.map(({ text }) => text)
  const lesson = texts.at(-1)
  assert.match(lesson, /Como processamos: primeiro consultei arquivos; depois atualizei os arquivos; por fim executei um comando no terminal\./)
  assert.match(lesson, /falo o papel de cada etapa, não o conteúdo/)
  assert.equal(texts.at(-2), "Consolidado final: resposta final do teste.")
})
