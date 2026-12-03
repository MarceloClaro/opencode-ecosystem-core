import test from "node:test"
import assert from "node:assert/strict"
import { EventEmitter } from "node:events"
import { PassThrough } from "node:stream"

import {
  createVoicePlugin,
  createBridgeSpeaker,
  defaultNormalizer,
  JARVIS_CUE_POOLS,
  VOICE_FAILURE_TOAST,
  timeAwareGreeting,
} from "../integrations/opencode_voice_tui/tui.js"

const JARVIS_GREETING = timeAwareGreeting()

function tick() {
  return new Promise((resolve) => setImmediate(resolve))
}

function makeContext(options = {}, { ui } = {}) {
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
    ui: ui || {
      router: { current: () => route },
    },
    listeners,
    async emit(type, data) {
      for (const listener of [...listeners]) listener({ details: { type, data } })
    },
  }
  return context
}

const NOOP_WATCHER = () => ({
  start() {},
  stop() {},
  resetTurn() {},
  turnCounts() {
    return new Map()
  },
})

function makeImmediateSpeaker() {
  const calls = []
  const speak = async (text) => {
    calls.push(text)
  }
  return { calls, speak }
}

// ---------------------------------------------------------------------------
// M5: aborto da normalização
// ---------------------------------------------------------------------------

test("C1 defaultNormalizer aborts fetch on external signal", async () => {
  const external = new AbortController()
  let seenSignal
  let aborted = false
  const fetchImpl = (url, options) =>
    new Promise((resolve, reject) => {
      seenSignal = options.signal
      options.signal.addEventListener("abort", () => {
        aborted = true
        const error = new Error("aborted")
        error.name = "AbortError"
        reject(error)
      })
    })

  const promise = defaultNormalizer("texto original", {
    endpoint: "http://127.0.0.1:9379/v1",
    timeoutMs: 5000,
    signal: external.signal,
    fetchImpl,
  })
  external.abort()
  const result = await promise

  assert.equal(result, "texto original") // fallback silencioso
  assert.equal(aborted, true)
  assert.ok(seenSignal instanceof AbortSignal)
})

test("C1 turn start aborts in-flight normalization and skips stale speech", async () => {
  const warnings = []
  const blockingNormalizer = (text, config) =>
    new Promise((resolve, reject) => {
      config.signal.addEventListener("abort", () => {
        const error = new Error("A fala local foi cancelada.")
        error.name = "AbortError"
        reject(error)
      })
    })
  const speaker = makeImmediateSpeaker()
  const context = makeContext({
    normalize: { enabled: true, maxChars: 5000 },
  })
  const plugin = createVoicePlugin({
    speak: speaker.speak,
    logger: { warn: (message) => warnings.push(message) },
    coreProgressFactory: NOOP_WATCHER,
    normalizer: blockingNormalizer,
  })
  const cleanup = await plugin.setup(context)
  await tick()

  await context.emit("session.execution.started", { sessionID: "s1" })
  await context.emit("session.text.ended", {
    sessionID: "s1",
    assistantMessageID: "m1",
    ordinal: 0,
    text: "resposta do turno um",
  })
  await context.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await tick() // consolidado entra na normalização (bloqueada)

  // Novo turno chega com a normalização em curso: aborta e segue.
  await context.emit("session.execution.started", { sessionID: "s1" })
  await tick()
  await tick()
  cleanup()

  const texts = speaker.calls
  assert.equal(texts[0], JARVIS_GREETING)
  assert.ok(JARVIS_CUE_POOLS.start.includes(texts[1]))
  assert.ok(JARVIS_CUE_POOLS.start.includes(texts[2]))
  assert.ok(!texts.some((text) => text.includes("turno um")))
  assert.equal(warnings.length, 0)
})

// ---------------------------------------------------------------------------
// M8: diagnóstico da ponte
// ---------------------------------------------------------------------------

test("C2 bridge stderr diagnostic is sanitized and payload-free", async () => {
  const tempDirectory = "/tmp/opencode/r1402-c2-test"
  const captured = {}
  const speaker = createBridgeSpeaker({
    tempDirectory,
    processID: 42,
    now: () => 7,
    spawnProcess(program, args, options) {
      captured.options = options
      const child = new EventEmitter()
      child.stdin = new PassThrough()
      child.stderr = new PassThrough()
      child.stdout = new PassThrough()
      child.stdin.on("data", () => {})
      child.stdin.on("end", () => {
        child.stderr.write("\x01espeak-ng não instalado; instale espeak-ng para o fallback local\x02")
        child.stderr.write(" ".repeat(400)) // ruído longo pós-sanitização
        setImmediate(() => child.emit("close", 3))
      })
      return child
    },
  })

  let rejected
  await speaker("SEGREDO-PAYLOAD-123", {
    python: "/venv/bin/python",
    bridge: "/project/bridge.py",
    projectRoot: "/project",
    voice: "faber-medium",
    maxChars: 5000,
  }).then(
    () => {
      rejected = null
    },
    (error) => {
      rejected = error
    },
  )

  assert.ok(rejected instanceof Error)
  assert.match(rejected.message, /código 3/)
  assert.ok(typeof rejected.voiceDiagnostic === "string")
  assert.ok(rejected.voiceDiagnostic.includes("espeak-ng não instalado"))
  assert.ok(rejected.voiceDiagnostic.length <= 180)
  assert.doesNotMatch(rejected.voiceDiagnostic, /[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/)
  assert.ok(!rejected.voiceDiagnostic.includes("SEGREDO-PAYLOAD"))
  assert.equal(captured.options.stdio[0], "pipe")
  assert.equal(captured.options.stdio[2], "pipe") // stderr capturado
  assert.equal(captured.options.shell, false)
})

test("C2 plugin warn carries bridge diagnostic without payload", async () => {
  const warnings = []
  const tempDirectory = "/tmp/opencode/r1402-c2-warn-test"
  const bridgeSpeaker = createBridgeSpeaker({
    tempDirectory,
    processID: 43,
    now: () => 8,
    spawnProcess() {
      const child = new EventEmitter()
      child.stdin = new PassThrough()
      child.stderr = new PassThrough()
      child.stdout = new PassThrough()
      child.stdin.on("data", () => {})
      child.stdin.on("end", () => {
        child.stderr.write("voz piper desconhecida: bogus")
        setImmediate(() => child.emit("close", 2))
      })
      return child
    },
  })
  const context = makeContext()
  const plugin = createVoicePlugin({
    speak: bridgeSpeaker,
    logger: { warn: (message) => warnings.push(message) },
    coreProgressFactory: NOOP_WATCHER,
  })
  const cleanup = await plugin.setup(context)
  await tick()
  await tick()
  cleanup()

  assert.equal(warnings.length, 1)
  assert.match(warnings[0], /A reprodução Piper local falhou\./)
  assert.ok(warnings[0].includes("voz piper desconhecida"))
  assert.ok(!warnings[0].includes("SEGREDO"))
})

// ---------------------------------------------------------------------------
// M6: aviso visível
// ---------------------------------------------------------------------------

test("C3 real failure toasts fixed message once; abort stays silent", async () => {
  const toasts = []
  const speaker = makeImmediateSpeaker()
  const failingSpeaker = {
    speak: async (text) => {
      if (text === JARVIS_GREETING) throw new Error("private synthetic TTS failure")
      failingSpeaker.calls = [...(failingSpeaker.calls || []), text]
    },
  }
  const context = makeContext(
    {},
    {
      ui: {
        router: { current: () => ({ type: "session", sessionID: "s1" }) },
        toast: (options) => toasts.push(options),
      },
    },
  )
  const plugin = createVoicePlugin({
    speak: failingSpeaker.speak,
    logger: { warn() {} },
    coreProgressFactory: NOOP_WATCHER,
  })
  const cleanup = await plugin.setup(context)
  await tick()
  await tick()
  cleanup()

  assert.equal(toasts.length, 1)
  assert.equal(toasts[0].message, VOICE_FAILURE_TOAST)
  assert.equal(toasts[0].variant, "warning")
  assert.ok(!toasts[0].message.includes("private"))

  // Aborto (M1) não dispara toast.
  const abortAwareSpeaker = {
    speak: (text, options, signal) =>
      new Promise((resolve, reject) => {
        if (signal?.aborted) {
          const error = new Error("A fala local foi cancelada.")
          error.name = "AbortError"
          reject(error)
          return
        }
        signal?.addEventListener("abort", () => {
          const error = new Error("A fala local foi cancelada.")
          error.name = "AbortError"
          reject(error)
        })
      }),
  }
  const toasts2 = []
  const context2 = makeContext(
    {},
    {
      ui: {
        router: { current: () => ({ type: "session", sessionID: "s1" }) },
        toast: (options) => toasts2.push(options),
      },
    },
  )
  const plugin2 = createVoicePlugin({
    speak: abortAwareSpeaker.speak,
    logger: { warn() {} },
    coreProgressFactory: NOOP_WATCHER,
  })
  const cleanup2 = await plugin2.setup(context2)
  await tick()
  await context2.emit("session.execution.started", { sessionID: "s1" })
  await tick()
  await tick()
  cleanup2()
  assert.equal(toasts2.length, 0)
})

test("C3 without api.ui the current flow is preserved", async () => {
  const warnings = []
  const failingSpeaker = {
    speak: async (text) => {
      if (text === JARVIS_GREETING) throw new Error("private synthetic TTS failure")
    },
  }
  const context = makeContext()
  const plugin = createVoicePlugin({
    speak: failingSpeaker.speak,
    logger: { warn: (message) => warnings.push(message) },
    coreProgressFactory: NOOP_WATCHER,
  })
  const cleanup = await plugin.setup(context)
  await tick()
  await tick()
  cleanup()
  assert.equal(warnings.length, 1)
  assert.doesNotMatch(warnings[0], /private/)
})
