import test from "node:test"
import assert from "node:assert/strict"
import { readFileSync } from "node:fs"

import {
  createVoicePlugin,
  createLlmBootstrap,
  maskSecrets,
  repeatsExcerpt,
} from "../integrations/opencode_voice_tui/tui.js"

const NOOP_WATCHER = () => ({
  start() {}, stop() {}, resetTurn() {},
  turnCounts() { return new Map() },
})

function makeContext(options = {}) {
  const listeners = new Set()
  return {
    options: { voice: "faber-medium", maxChars: 5000, ...options },
    data: { listen(handler) { listeners.add(handler); return () => listeners.delete(handler) } },
    ui: { router: { current: () => ({ type: "session", sessionID: "s1" }) } },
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

test("C1 repeat gate rejects answers echoing the excerpt", () => {
  assert.equal(repeatsExcerpt("transmutação-interna-12345", "explicação limpa"), false)
  assert.equal(repeatsExcerpt("A saída mostra transmutação-interna-12345 no log.", "transmutação-interna-12345"), true)
  assert.equal(repeatsExcerpt("explicação curta", "curta"), false) // trecho < 12 chars
  assert.equal(repeatsExcerpt("texto limpo", ""), false)
})

test("C2 secret mask hides keys, tokens and emails before the endpoint", () => {
  const masked = maskSecrets("password=supersecreto token: abc123 email x@y.com authorization bearer zzzz")
  assert.doesNotMatch(masked, /supersecreto|abc123|x@y\.com|zzzz/)
  assert.match(masked, /password=\*\*\*/)
  const pem = maskSecrets("chave -----BEGIN PRIVATE KEY-----\nabcdef\n-----END PRIVATE KEY----- fim")
  assert.doesNotMatch(pem, /abcdef|PRIVATE KEY/)
})

test("C3 lessonContentSources filter which outputs reach the explainer", async () => {
  const speaker = makeSpeaker()
  const seen = []
  const plugin = createVoicePlugin({
    speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER,
    explainer: (context) => { seen.push(context); return "Explicação." },
  })
  const context = makeContext({
    lesson: true, lessonLlm: true, lessonContent: true,
    lessonContentSources: ["shell"], // apenas terminal
  })
  const cleanup = await plugin.setup(context)
  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(2)
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await speaker.waitFor(3)
  await context.emit("session.tool.success", {
    sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read",
    content: [{ type: "text", text: "SEGREDO-FILES" }],
  })
  await speaker.waitFor(4)
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c2", name: "bash" })
  await speaker.waitFor(5)
  await context.emit("session.shell.ended", {
    sessionID: "s1", assistantMessageID: "a1", id: "c2",
    shell: { id: "sh", status: "exited", command: "private" },
    output: { output: "SAIDA-SHELL" },
  })
  await speaker.waitFor(6)
  cleanup()
  const success = seen.find((entry) => entry.kind === "tool_outcome" && entry.category === "files")
  const shell = seen.find((entry) => entry.kind === "tool_outcome" && entry.category === "terminal")
  assert.equal("excerpt" in success, false)
  assert.match(shell.excerpt, /SAIDA-SHELL/)
})

test("C4 bootstrap selects the first model when lessonModel is absent", async () => {
  const seen = []
  const fetchImpl = (url, options) => {
    seen.push({ url, options })
    return Promise.resolve({
      ok: true,
      json: () => Promise.resolve({ data: [{ id: "Big PickleDefault / OpenCode", object: "model" }] }),
    })
  }
  const bootstrap = createLlmBootstrap({ endpoint: "http://stub.local/v1", fetchImpl })
  assert.equal(await bootstrap.ready, true)
  assert.equal(bootstrap.model(), "Big PickleDefault / OpenCode")

  const speaker = makeSpeaker()
  const plugin = createVoicePlugin({
    speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER,
    explainer: (context, config) => config.model,
    fetchImpl: () => Promise.resolve({
      ok: true,
      json: () => Promise.resolve({ data: [{ id: "Big PickleDefault / OpenCode", object: "model" }] }),
    }),
  })
  const context = makeContext({ lesson: true, lessonLlm: true, lessonModel: undefined })
  const cleanup = await plugin.setup(context)
  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(2)
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await speaker.waitFor(3)
  cleanup()
  assert.equal(speaker.calls.at(-1).text, "Big PickleDefault / OpenCode")
})

test("C5 E2E: masked secret never reaches stub log; echoing answer falls back", async () => {
  // (a) explainer que repete o trecho → fallback ao template, sem vazar.
  const speakerA = makeSpeaker()
  const seenA = []
  const pluginA = createVoicePlugin({
    speak: speakerA.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER,
    explainer: (context) => { seenA.push(context); return `resultado: ${context.excerpt}` },
  })
  const contextA = makeContext({ lesson: true, lessonLlm: true, lessonContent: true })
  const cleanupA = await pluginA.setup(contextA)
  await contextA.emit("session.execution.started", { sessionID: "s1" })
  await speakerA.waitFor(2)
  await contextA.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await speakerA.waitFor(3)
  await contextA.emit("session.tool.success", {
    sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read",
    content: [{ type: "text", text: "transmutação-interna-12345" }],
  })
  await speakerA.waitFor(4)
  cleanupA()
  assert.equal(speakerA.calls.at(-1).text, "A consulta terminou; agora posso avaliar o conteúdo encontrado e decidir a próxima etapa.")

  // (b) stub real com segredo: o log do endpoint não recebe o valor original.
  const spoken = []
  const listeners = new Set()
  const ctx = {
    options: {
      voice: "faber-medium", maxChars: 5000,
      lesson: true, lessonLlm: true, lessonContent: true, lessonModel: "Big PickleDefault / OpenCode",
      lessonLlmAutoStart: true, lessonLlmCommand: ["python3", "/tmp/opencode/r1423-activation/server.py"],
      normalize: { endpoint: "http://127.0.0.1:9379/v1", timeoutMs: 3000 },
    },
    data: { listen(h) { listeners.add(h); return () => listeners.delete(h) } },
    ui: { router: { current: () => ({ type: "session", sessionID: "s1" }) } },
  }
  const tick = () => new Promise((r) => setImmediate(r))
  const emit = async (type, data) => { for (const l of [...listeners]) l({ details: { type, data } }); await tick(); await tick() }
  const wait = (ms) => new Promise((r) => setTimeout(r, ms))
  const plugin = createVoicePlugin({ speak: async (text) => spoken.push(text), logger: { warn() {} } })
  const cleanup = await plugin.setup(ctx)
  await emit("session.execution.started", { sessionID: "s1" })
  await emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await emit("session.tool.success", {
    sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read",
    content: [{ type: "text", text: "password=supersecreto-987" }],
  })
  await wait(1500)
  cleanup()
  const log = readFileSync("/tmp/opencode/r1423-activation/server.log", "utf8")
  assert.doesNotMatch(log, /supersecreto-987/)
  assert.ok(spoken.some((text) => text.includes("O assistente consulta arquivos")))
})
