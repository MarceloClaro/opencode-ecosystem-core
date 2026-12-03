import test from "node:test"
import assert from "node:assert/strict"
import { EventEmitter } from "node:events"
import { PassThrough } from "node:stream"
import { mkdtempSync, rmSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"

import {
  createVoicePlugin,
  createBridgeSpeaker,
  JARVIS_CUE_POOLS,
  timeAwareGreeting,
} from "../integrations/opencode_voice_tui/tui.js"

const JARVIS_GREETING = timeAwareGreeting()

function makeContext(options = {}) {
  const listeners = new Set()
  let route = { type: "session", sessionID: "s1" }
  const context = {
    options: {
      python: "/venv/bin/python",
      bridge: "/project/integrations/opencode_voice_bridge.py",
      projectRoot: "/project",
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
    async emit(type, data) {
      for (const listener of [...listeners]) listener({ details: { type, data } })
    },
  }
  return context
}

function tick() {
  return new Promise((resolve) => setImmediate(resolve))
}

const NOOP_WATCHER = () => ({
  start() {},
  stop() {},
  resetTurn() {},
  turnCounts() {
    return new Map()
  },
})

function makeAbortAwareSpeaker() {
  const calls = []
  const abortError = () => {
    const error = new Error("A fala local foi cancelada.")
    error.name = "AbortError"
    return error
  }
  const speak = (text, options, signal) =>
    new Promise((resolve, reject) => {
      calls.push(text)
      if (signal?.aborted) {
        reject(abortError())
        return
      }
      signal?.addEventListener("abort", () => reject(abortError()), { once: true })
    })
  return { calls, speak }
}

function makeGatedSpeaker() {
  const calls = []
  const gates = []
  const speak = (text) => {
    calls.push(text)
    return new Promise((resolve) => gates.push({ text, resolve }))
  }
  return { calls, gates, speak }
}

test("C1 in-flight speech aborts silently at turn start", async () => {
  const warnings = []
  const speaker = makeAbortAwareSpeaker()
  const context = makeContext()
  const plugin = createVoicePlugin({
    speak: speaker.speak,
    logger: { warn: (message) => warnings.push(message) },
    coreProgressFactory: NOOP_WATCHER,
  })
  const cleanup = await plugin.setup(context)
  await tick()
  assert.deepEqual(speaker.calls, [JARVIS_GREETING])

  // Novo turno começa enquanto a saudação ainda fala: aborta sem aviso.
  await context.emit("session.execution.started", { sessionID: "s1" })
  await tick()
  await tick()
  assert.equal(speaker.calls.length, 2)
  assert.equal(speaker.calls[0], JARVIS_GREETING)
  assert.ok(JARVIS_CUE_POOLS.start.includes(speaker.calls[1]))
  assert.equal(warnings.length, 0)
  cleanup()
})

test("C1 queued stale speech is skipped", async () => {
  const warnings = []
  const speaker = makeGatedSpeaker()
  const context = makeContext()
  const plugin = createVoicePlugin({
    speak: speaker.speak,
    logger: { warn: (message) => warnings.push(message) },
    coreProgressFactory: NOOP_WATCHER,
  })
  const cleanup = await plugin.setup(context)
  await tick()
  assert.deepEqual(speaker.calls, [JARVIS_GREETING])

  // Turno 1: START e consolidado ficam enfileirados atrás da saudação.
  await context.emit("session.execution.started", { sessionID: "s1" })
  await context.emit("session.text.ended", {
    sessionID: "s1",
    assistantMessageID: "m1",
    ordinal: 0,
    text: "Resposta do turno um.",
  })
  await context.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await tick()

  // Turno 2 chega antes da fila andar: tudo obsoleto é abortado e pulado.
  await context.emit("session.execution.started", { sessionID: "s1" })

  speaker.gates[0].resolve()
  await tick()
  await tick()
  assert.equal(speaker.calls.length, 2)
  assert.equal(speaker.calls[0], JARVIS_GREETING)
  assert.ok(JARVIS_CUE_POOLS.start.includes(speaker.calls[1]))
  assert.ok(!speaker.calls.some((text) => text.includes("turno um")))
  assert.equal(warnings.length, 0)
  cleanup()
})

test("C2 streamAudio opt-in adds --stream only when enabled", async () => {
  const captured = []
  const tempDirectory = mkdtempSync(join(tmpdir(), "r1401-"))
  try {
    const speaker = createBridgeSpeaker({
      tempDirectory,
      processID: 123,
      now: () => 456,
      spawnProcess(program, args, options) {
        captured.push({ program, args, options })
        const child = new EventEmitter()
        child.stdin = new PassThrough()
        child.stderr = new PassThrough()
        child.stdout = new PassThrough()
        child.stdin.on("data", () => {})
        child.stdin.on("end", () => setImmediate(() => child.emit("close", 0)))
        return child
      },
    })

    // Caminho padrão: sem --stream; ordem fixa preservada (R1379-C6).
    await speaker("texto", {
      python: "/venv/bin/python",
      bridge: "/project/bridge.py",
      projectRoot: "/project",
      voice: "faber-medium",
      maxChars: 5000,
    })
    assert.ok(!captured[0].args.includes("--stream"))
    assert.deepEqual(captured[0].args.slice(1, 5), ["--stdin", "--engine", "piper", "--voice"])
    assert.match(captured[0].args.at(-1), /voice-123-456-0\.wav$/)

    // Opt-in: streamAudio liga --stream e dispensa o --out temporário.
    await speaker("texto", {
      python: "/venv/bin/python",
      bridge: "/project/bridge.py",
      projectRoot: "/project",
      voice: "faber-medium",
      maxChars: 5000,
      streamAudio: true,
    })
    assert.ok(captured[1].args.includes("--stream"))
    assert.ok(!captured[1].args.includes("--out"))
    assert.equal(captured[1].options.shell, false)
  } finally {
    rmSync(tempDirectory, { recursive: true, force: true })
  }
})

test("C3 fallbackEngine opt-in passes --engine auto", async () => {
  const captured = []
  const tempDirectory = mkdtempSync(join(tmpdir(), "r1401-"))
  try {
    const speaker = createBridgeSpeaker({
      tempDirectory,
      processID: 7,
      now: () => 8,
      spawnProcess(program, args, options) {
        captured.push({ args })
        const child = new EventEmitter()
        child.stdin = new PassThrough()
        child.stderr = new PassThrough()
        child.stdout = new PassThrough()
        child.stdin.on("data", () => {})
        child.stdin.on("end", () => setImmediate(() => child.emit("close", 0)))
        return child
      },
    })

    await speaker("texto", {
      python: "/venv/bin/python",
      bridge: "/project/bridge.py",
      projectRoot: "/project",
      voice: "faber-medium",
      maxChars: 5000,
      fallbackEngine: true,
    })
    assert.deepEqual(captured[0].args.slice(1, 5), ["--stdin", "--engine", "auto", "--voice"])
  } finally {
    rmSync(tempDirectory, { recursive: true, force: true })
  }
})

function makeImmediateSpeaker() {
  const calls = []
  const speak = async (text) => {
    calls.push(text)
  }
  return { calls, speak }
}

test("C4 normalizer applied only when enabled", async () => {
  const warnings = []
  const normalizer = async (text) => `NORMALIZADO: ${text}`
  const speaker = makeImmediateSpeaker()
  const context = makeContext({
    normalize: { enabled: true, endpoint: "http://127.0.0.1:9379/v1", maxChars: 5000 },
  })
  const plugin = createVoicePlugin({
    speak: speaker.speak,
    logger: { warn: (message) => warnings.push(message) },
    coreProgressFactory: NOOP_WATCHER,
    normalizer,
  })
  const cleanup = await plugin.setup(context)
  await context.emit("session.execution.started", { sessionID: "s1" })
  await context.emit("session.text.ended", {
    sessionID: "s1",
    assistantMessageID: "m1",
    ordinal: 0,
    text: "resposta final",
  })
  await context.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await tick()
  await tick()
  cleanup()

  const texts = speaker.calls.map((call) => call)
  assert.equal(texts[0], JARVIS_GREETING)
  assert.ok(JARVIS_CUE_POOLS.start.includes(texts[1]))
  assert.equal(texts[2], "Consolidado final: NORMALIZADO: resposta final")

  // Normalizador falho: texto original em silêncio, sem conteúdo em log.
  const failingNormalizer = async () => {
    throw new Error("private normalization failure detail")
  }
  const speaker2 = makeImmediateSpeaker()
  const context2 = makeContext({
    normalize: { enabled: true, maxChars: 5000 },
  })
  const plugin2 = createVoicePlugin({
    speak: speaker2.speak,
    logger: { warn: (message) => warnings.push(message) },
    coreProgressFactory: NOOP_WATCHER,
    normalizer: failingNormalizer,
  })
  const cleanup2 = await plugin2.setup(context2)
  await context2.emit("session.execution.started", { sessionID: "s1" })
  await context2.emit("session.text.ended", {
    sessionID: "s1",
    assistantMessageID: "m1",
    ordinal: 0,
    text: "resposta intacta",
  })
  await context2.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await tick()
  await tick()
  cleanup2()
  assert.equal(speaker2.calls[2], "Consolidado final: resposta intacta")
  assert.ok(!warnings.some((message) => message.includes("private")))

  // Normalizador retornando não-string: original.
  const speaker3 = makeImmediateSpeaker()
  const context3 = makeContext({ normalize: { enabled: true, maxChars: 5000 } })
  const plugin3 = createVoicePlugin({
    speak: speaker3.speak,
    logger: { warn: (message) => warnings.push(message) },
    coreProgressFactory: NOOP_WATCHER,
    normalizer: async () => ({ not: "text" }),
  })
  const cleanup3 = await plugin3.setup(context3)
  await context3.emit("session.execution.started", { sessionID: "s1" })
  await context3.emit("session.text.ended", {
    sessionID: "s1",
    assistantMessageID: "m1",
    ordinal: 0,
    text: "resposta direta",
  })
  await context3.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await tick()
  await tick()
  cleanup3()
  assert.equal(speaker3.calls[2], "Consolidado final: resposta direta")
})

test("C5 bounded and no raw logs", async () => {
  const warnings = []
  const normalizer = async () => "palavra ".repeat(1000) // 7000 chars
  const speaker = makeImmediateSpeaker()
  const context = makeContext({
    normalize: { enabled: true, maxChars: 64 },
  })
  const plugin = createVoicePlugin({
    speak: speaker.speak,
    logger: { warn: (message) => warnings.push(message) },
    coreProgressFactory: NOOP_WATCHER,
    normalizer,
  })
  const cleanup = await plugin.setup(context)
  await context.emit("session.execution.started", { sessionID: "s1" })
  await context.emit("session.text.ended", {
    sessionID: "s1",
    assistantMessageID: "m1",
    ordinal: 0,
    text: "resposta",
  })
  await context.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await tick()
  await tick()
  cleanup()

  const spoken = speaker.calls[2]
  assert.ok(spoken.startsWith("Consolidado final: "))
  assert.ok(
    spoken.length - "Consolidado final: ".length <= 64,
    `conteúdo ${spoken.length - "Consolidado final: ".length} > 64`,
  )
  assert.ok(!spoken.includes("palavra palavra palavra palavra palavra palavra palavra palavra palavra palavra palavra palavra"))
  assert.ok(!warnings.some((message) => message.length > 120))
})
