import test from "node:test"
import assert from "node:assert/strict"
import { EventEmitter } from "node:events"
import { mkdtempSync, readdirSync, rmSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { PassThrough } from "node:stream"

import voicePlugin, {
  createBridgeSpeaker,
  createVoicePlugin,
  GREETING,
} from "../integrations/opencode_voice_tui/tui.js"

const NOOP_WATCHER = () => ({ start() {}, stop() {}, resetTurn() {} })

function makeContext() {
  const listeners = new Set()
  let route = { type: "session", sessionID: "s1" }
  const context = {
    options: {
      python: "/venv/bin/python",
      bridge: "/project/integrations/opencode_voice_bridge.py",
      projectRoot: "/project",
      voice: "faber-medium",
      maxChars: 5000,
      // Fixa o estilo discreta para preservar os textos canônicos históricos
      // (R1377/R1379). O novo padrão JARVIS é coberto por R1397.
      voiceStyle: "discreta",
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

function makeSpeaker({ delayMs = 0, failAt = 0 } = {}) {
  const calls = []
  const waiters = []
  let completed = 0
  let active = 0
  let maxActive = 0

  function notify() {
    for (const waiter of [...waiters]) {
      if (completed >= waiter.count) {
        waiters.splice(waiters.indexOf(waiter), 1)
        waiter.resolve()
      }
    }
  }

  const speak = async (text, options) => {
    active += 1
    maxActive = Math.max(maxActive, active)
    calls.push({ text, options })
    if (delayMs) await new Promise((resolve) => setTimeout(resolve, delayMs))
    active -= 1
    completed += 1
    notify()
    if (calls.length === failAt) throw new Error("private synthetic TTS failure")
  }

  return {
    speak,
    calls,
    get maxActive() { return maxActive },
    waitFor(count, timeoutMs = 1000) {
      if (completed >= count) return Promise.resolve()
      return new Promise((resolve) => {
        const waiter = {
          count,
          resolve() {
            clearTimeout(timer)
            resolve()
          },
        }
        const timer = setTimeout(() => {
          waiters.splice(waiters.indexOf(waiter), 1)
          resolve()
        }, timeoutMs)
        waiters.push(waiter)
      })
    },
  }
}

test("C1 default export is a V2 TUI definition", () => {
  assert.equal(voicePlugin.id, "marceloclaro.voice-tui")
  assert.equal(typeof voicePlugin.setup, "function")
  assert.equal(typeof voicePlugin.tui, "function")
  assert.equal(typeof createVoicePlugin().setup, "function")
})

test("C2 setup greets once, reads V2 options, and disposes its subscription", async () => {
  const speaker = makeSpeaker()
  const context = makeContext()
  const plugin = createVoicePlugin({ speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })

  const cleanup = await plugin.setup(context)
  await speaker.waitFor(1)

  assert.deepEqual(speaker.calls.map((call) => call.text), [GREETING])
  assert.equal(speaker.calls[0].options.python, "/venv/bin/python")
  assert.equal(speaker.calls[0].options.bridge, "/project/integrations/opencode_voice_bridge.py")
  assert.equal(context.listeners.size, 1)
  for (const listener of context.listeners) {
    assert.doesNotThrow(() => listener())
  }

  cleanup()
  assert.equal(context.listeners.size, 0)

  let startedResolve
  let abortedResolve
  let capturedSignal
  const started = new Promise((resolve) => { startedResolve = resolve })
  const aborted = new Promise((resolve) => { abortedResolve = resolve })
  const blockingContext = makeContext()
  const blockingPlugin = createVoicePlugin({
    speak(_text, _options, signal) {
      capturedSignal = signal
      startedResolve()
      return new Promise((_resolve, reject) => {
        signal.addEventListener("abort", () => {
          abortedResolve()
          reject(new Error("cancelled by cleanup"))
        }, { once: true })
      })
    },
    logger: { warn() {} },
    coreProgressFactory: NOOP_WATCHER,
  })
  const stopBlockingSpeech = await blockingPlugin.setup(blockingContext)
  await started
  stopBlockingSpeech()
  await aborted
  assert.equal(capturedSignal.aborted, true)
})

test("C3 uses V2 session events and limits progress to the visible session", async () => {
  const speaker = makeSpeaker()
  const context = makeContext()
  const plugin = createVoicePlugin({ speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  const cleanup = await plugin.setup(context)

  await context.emit("session.execution.started", { sessionID: "s1" })
  await context.emit("session.execution.started", { sessionID: "background" })
  await context.emit("session.tool.input.started", {
    sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read",
  })
  await context.emit("session.tool.input.started", {
    sessionID: "s1", assistantMessageID: "a1", id: "c2", name: "edit",
  })
  await context.emit("session.tool.input.started", {
    sessionID: "s1", assistantMessageID: "a1", id: "c3", name: "websearch",
  })
  await speaker.waitFor(4)

  assert.deepEqual(speaker.calls.map((call) => call.text), [
    GREETING,
    "Estou trabalhando na sua solicitação.",
    "Estou consultando arquivos locais.",
    "Estou atualizando arquivos do projeto.",
  ])
  assert.equal(speaker.calls.some(({ text }) => /read|edit|websearch|c1|background/.test(text)), false)

  context.setCurrentSession("s2")
  await context.emit("session.execution.started", { sessionID: "s2" })
  await context.emit("session.tool.input.started", {
    sessionID: "s2", assistantMessageID: "a2", id: "c4", name: "thread",
  })
  await speaker.waitFor(2)
  await new Promise((resolve) => setImmediate(resolve))
  assert.deepEqual(speaker.calls.slice(4).map((call) => call.text), [
    "Estou trabalhando na sua solicitação.",
    "Estou usando uma ferramenta para avançar.",
  ])
  cleanup()
})

test("C4 speaks only the latest visible assistant text after session.idle", async () => {
  const speaker = makeSpeaker()
  const context = makeContext()
  const plugin = createVoicePlugin({ speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  const cleanup = await plugin.setup(context)

  await context.emit("session.execution.started", { sessionID: "s1" })
  await context.emit("session.text.ended", {
    sessionID: "s1", assistantMessageID: "intermediate", ordinal: 0,
    text: "Intermediate output before a tool.",
  })
  await context.emit("session.reasoning.ended", {
    sessionID: "s1", assistantMessageID: "private", ordinal: 0,
    text: "private reasoning must never be spoken",
  })
  await context.emit("session.tool.input.started", {
    sessionID: "s1", assistantMessageID: "tool", id: "c1", name: "bash",
  })
  await context.emit("session.text.ended", {
    sessionID: "s1", assistantMessageID: "final", ordinal: 2, text: "World.",
  })
  await context.emit("session.text.ended", {
    sessionID: "s1", assistantMessageID: "final", ordinal: 1, text: "Hello ",
  })
  await context.emit("session.text.ended", {
    sessionID: "background", assistantMessageID: "child", ordinal: 0,
    text: "Background response.",
  })

  assert.equal(speaker.calls.some(({ text }) => text.includes("Hello")), false)
  // V2's status event is the current idle signal; keep the deprecated event
  // below as a compatibility check, and ensure it cannot double-speak.
  await context.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await speaker.waitFor(4)
  await context.emit("session.idle", { sessionID: "s1" })

  const answers = speaker.calls.filter(({ text }) => text.includes("Hello"))
  assert.equal(answers.length, 1)
  assert.equal(answers[0].text, "Consolidado final: Hello World.")
  assert.doesNotMatch(answers[0].text, /Intermediate|reasoning|Background|bash/)

  // Reuse of a message ID in a later turn is a new response, and the legacy
  // idle signal works on its own. Sending the current idle signal afterward
  // must not speak that turn twice.
  await context.emit("session.status", { sessionID: "s1", status: { type: "busy" } })
  await context.emit("session.text.ended", {
    sessionID: "s1", assistantMessageID: "final", ordinal: 0, text: "Reused ID works.",
  })
  await context.emit("session.idle", { sessionID: "s1" })
  await speaker.waitFor(6)
  await context.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  const laterAnswers = speaker.calls.filter(({ text }) => text.includes("Reused ID works."))
  assert.equal(laterAnswers.length, 1)
  assert.equal(laterAnswers[0].text, "Consolidado final: Reused ID works.")
  cleanup()
})

test("C5 V2 failures, interruption, retry, and Piper errors are safe", async () => {
  const speaker = makeSpeaker()
  const context = makeContext()
  const plugin = createVoicePlugin({ speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  const cleanup = await plugin.setup(context)

  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(2) // saudação + início
  await context.emit("session.status", {
    sessionID: "s1", status: { type: "retry", attempt: 1, message: "private retry details", next: 10 },
  })
  await context.emit("session.retry.scheduled", { sessionID: "s1", attempt: 1 })
  await speaker.waitFor(3) // anúncio de retry (uma única vez)
  await context.emit("session.execution.failed", {
    sessionID: "s1", error: { message: "private failure details" },
  })
  await speaker.waitFor(4) // anúncio de falha
  // SPEC-935-R1401 (M1): um novo turno descarta a fila obsoleta; os
  // anúncios acima já foram falados antes do novo busy chegar.
  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(5) // início do novo turno
  await context.emit("session.execution.interrupted", { sessionID: "s1", reason: "user" })
  await speaker.waitFor(6) // anúncio de interrupção

  const texts = speaker.calls.map(({ text }) => text)
  assert.ok(texts.includes("A solicitação será tentada novamente."))
  assert.equal(texts.filter((text) => text === "A solicitação será tentada novamente.").length, 1)
  assert.ok(texts.includes("O OpenCode encontrou um erro; confira os detalhes no terminal."))
  assert.ok(texts.includes("A execução foi interrompida."))
  assert.equal(texts.some((text) => /private failure details/.test(text)), false)
  cleanup()

  const warnings = []
  const failingSpeaker = makeSpeaker({ failAt: 1 })
  const secondContext = makeContext()
  const resilient = createVoicePlugin({
    speak: failingSpeaker.speak,
    logger: { warn: (message) => warnings.push(message) },
    coreProgressFactory: NOOP_WATCHER,
  })
  const stop = await resilient.setup(secondContext)
  await secondContext.emit("session.execution.started", { sessionID: "s1" })
  await failingSpeaker.waitFor(2)
  assert.equal(failingSpeaker.calls.length, 2)
  assert.equal(warnings.length, 1)
  assert.doesNotMatch(warnings[0], /private synthetic TTS failure/)
  stop()
})

test("C6 local Piper subprocess remains argument-safe and receives text on stdin", async (t) => {
  const captured = {}
  const tempDirectory = mkdtempSync(join(tmpdir(), "r1379-"))
  t.after(() => rmSync(tempDirectory, { recursive: true, force: true }))
  const speaker = createBridgeSpeaker({
    tempDirectory,
    processID: 123,
    now: () => 456,
    spawnProcess(program, args, options) {
      captured.program = program
      captured.args = args
      captured.options = options
      const child = new EventEmitter()
      child.stdin = new PassThrough()
      child.stderr = new PassThrough()
      child.stdout = new PassThrough()
      const input = []
      child.stdin.on("data", (chunk) => input.push(chunk.toString()))
      child.stdin.on("end", () => {
        captured.stdin = input.join("")
        setImmediate(() => child.emit("close", 0))
      })
      return child
    },
  })

  await speaker("only final assistant text", {
    python: "/venv/bin/python", bridge: "/project/bridge.py", projectRoot: "/project",
    engine: "piper", voice: "faber-medium", maxChars: 5000,
  })

  assert.equal(captured.program, "/venv/bin/python")
  assert.equal(captured.stdin, "only final assistant text")
  assert.equal(captured.options.shell, false)
  assert.deepEqual(captured.args.slice(1, 5), ["--stdin", "--engine", "piper", "--voice"])
  assert.ok(captured.args.includes("faber-medium"))
  assert.ok(captured.args.includes("/project/bridge.py"))
  assert.match(captured.args.at(-1), /voice-123-456-0\.wav$/)

  const failingDirectory = mkdtempSync(join(tmpdir(), "r1379-stdin-error-"))
  t.after(() => rmSync(failingDirectory, { recursive: true, force: true }))
  let timerCleared = false
  const brokenStdinSpeaker = createBridgeSpeaker({
    tempDirectory: failingDirectory,
    setTimer() { return "timer" },
    clearTimer(timer) { timerCleared = timer === "timer" },
    spawnProcess() {
      const child = new EventEmitter()
      child.stdin = {
        on() {},
        end() { throw new Error("private stdin failure") },
      }
      return child
    },
  })
  await assert.rejects(
    brokenStdinSpeaker("test", { python: "python", bridge: "bridge.py" }),
    /Não foi possível enviar texto ao Piper local/,
  )
  assert.equal(timerCleared, true)
  assert.deepEqual(readdirSync(failingDirectory), [])
})

test("C8 never vocalizes raw success or failed tool outputs", async () => {
  const speaker = makeSpeaker()
  const context = makeContext()
  const plugin = createVoicePlugin({ speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  const cleanup = await plugin.setup(context)

  await context.emit("session.execution.started", { sessionID: "s1" })
  await context.emit("session.tool.success", {
    sessionID: "s1",
    assistantMessageID: "a1",
    id: "call-success",
    executed: true,
    content: [
      { type: "text", text: "aaaaaaaaaa" },
      { type: "file", uri: "file:///private/secret.txt", mime: "text/plain", name: "secret.txt" },
      { type: "text", text: "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbb" },
    ],
    metadata: { private: "metadata must not be spoken" },
  })
  await context.emit("session.tool.failed", {
    sessionID: "s1",
    assistantMessageID: "a1",
    id: "call-failed",
    executed: true,
    content: [{ type: "text", text: "tool produced an error" }],
    error: { type: "ToolError", message: "private structured failure details" },
  })
  context.setCurrentSession("s2")
  await context.emit("session.tool.success", {
    sessionID: "s1",
    assistantMessageID: "a1",
    id: "call-hidden",
    executed: true,
    content: [{ type: "text", text: "hidden visible-session mismatch" }],
  })
  await context.emit("session.tool.success", {
    sessionID: "background",
    assistantMessageID: "a2",
    id: "call-background",
    executed: true,
    content: [{ type: "text", text: "background output must remain silent" }],
  })
  await context.emit("session.tool.failed", new Proxy({}, {
    get(_target, property) { throw new Error(`raw tool property read: ${String(property)}`) },
  }))
  // R1407 (M11): tool.failed visível agora fala uma frase fixa de falha
  // (sem payload); o contrato anti-vazamento abaixo permanece idêntico.
  await speaker.waitFor(3)
  await new Promise((resolve) => setImmediate(resolve))

  const spoken = speaker.calls.map(({ text }) => text)
  assert.deepEqual(spoken, [
    GREETING,
    "Estou trabalhando na sua solicitação.",
    "A ferramenta falhou; confira o terminal.",
  ])
  assert.doesNotMatch(spoken.join(" "), /aaaa|bbbb|tool produced|secret|private|background|ToolError/)
  cleanup()
})

test("C9 never vocalizes raw terminal output or shell metadata", async () => {
  const speaker = makeSpeaker()
  const context = makeContext()
  const plugin = createVoicePlugin({ speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  const cleanup = await plugin.setup(context)

  await context.emit("session.execution.started", { sessionID: "s1" })
  await context.emit("session.shell.ended", {
    sessionID: "s1",
    shell: { id: "sh_1", status: "exited", command: "private command", cwd: "/private" },
    output: { output: "shell output: 12345678901234567890", cursor: 40, size: 40, truncated: true },
  })
  await context.emit("session.shell.ended", {
    sessionID: "background",
    shell: { id: "sh_2", status: "exited", command: "ignored", cwd: "/" },
    output: { output: "background terminal output", cursor: 27, size: 27, truncated: false },
  })
  await context.emit("session.shell.ended", {
    sessionID: "s1",
    shell: { id: "sh_3", status: "exited", command: "ignored", cwd: "/" },
    output: { output: "", cursor: 0, size: 0, truncated: false },
  })
  await context.emit("session.shell.ended", new Proxy({}, {
    get(_target, property) { throw new Error(`raw shell property read: ${String(property)}`) },
  }))
  await speaker.waitFor(2)

  context.setCurrentSession("s2")
  await context.emit("session.shell.ended", {
    sessionID: "s1",
    shell: { id: "sh_4", status: "exited", command: "ignored", cwd: "/" },
    output: { output: "hidden session output", cursor: 21, size: 21, truncated: false },
  })
  await new Promise((resolve) => setImmediate(resolve))

  const spoken = speaker.calls.map(({ text }) => text)
  assert.deepEqual(spoken, [
    GREETING,
    "Estou trabalhando na sua solicitação.",
  ])
  assert.doesNotMatch(spoken.join(" "), /shell output|background terminal|hidden session|private command|sh_1|truncated/)
  cleanup()
})

test("C10 speaks one consolidated final answer and marks local truncation", async () => {
  const speaker = makeSpeaker()
  const context = makeContext()
  const plugin = createVoicePlugin({ speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  const cleanup = await plugin.setup(context)

  await context.emit("session.execution.started", { sessionID: "s1" })
  await context.emit("session.tool.success", {
    sessionID: "s1", assistantMessageID: "a1", id: "tool-ok", executed: true,
    content: [{ type: "text", text: "resultado pronto" }],
  })
  await context.emit("session.tool.failed", {
    sessionID: "s1", assistantMessageID: "a1", id: "tool-failed", executed: true,
    content: [{ type: "text", text: "texto do erro" }],
    error: { type: "ToolError", message: "detalhe interno" },
  })
  await context.emit("session.shell.ended", {
    sessionID: "s1",
    shell: { id: "sh_5", status: "exited", command: "private", cwd: "/private" },
    output: { output: "terminal pronto", cursor: 15, size: 15, truncated: false },
  })
  await context.emit("session.shell.ended", {
    sessionID: "s1",
    shell: { id: "sh_6", status: "exited", command: "private", cwd: "/private" },
    output: { output: "somente parte", cursor: 13, size: 100, truncated: true },
  })
  const summary = "Concluí a atualização e validei os testes locais. Em termos simples, os testes confirmam que o plugin fala uma resposta final, em vez de ler cada saída. Limitação importante: não foi testado num OpenCode V2 real e nenhuma pessoa ouviu o áudio; portanto, isto não comprova o funcionamento da voz no host."
  await context.emit("session.text.ended", {
    sessionID: "s1", assistantMessageID: "final-summary", ordinal: 0, text: summary,
  })
  // R1407 (M11): o tool.failed visível acima já falou uma frase fixa de
  // falha; as contagens abaixo consideram as três falas antes do idle.
  await speaker.waitFor(3)
  await context.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await speaker.waitFor(4)
  await new Promise((resolve) => setImmediate(resolve))
  await context.emit("session.idle", { sessionID: "s1" })

  const spoken = speaker.calls.map(({ text }) => text)
  assert.deepEqual(spoken, [
    GREETING,
    "Estou trabalhando na sua solicitação.",
    "A ferramenta falhou; confira o terminal.",
    `Consolidado final: ${summary}`,
  ])
  assert.equal(spoken.filter((text) => text.startsWith("Consolidado final:")).length, 1)
  assert.doesNotMatch(spoken.join(" "), /resultado pronto|texto do erro|terminal pronto|somente parte|detalhe interno|private|sh_5|sh_6/)
  cleanup()

  const shortSpeaker = makeSpeaker()
  const shortContext = makeContext()
  shortContext.options.maxChars = 64
  const shortPlugin = createVoicePlugin({ speak: shortSpeaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  const stopShort = await shortPlugin.setup(shortContext)
  await shortContext.emit("session.execution.started", { sessionID: "s1" })
  await shortContext.emit("session.text.ended", {
    sessionID: "s1", assistantMessageID: "long-final", ordinal: 0, text: "conteúdo final longo ".repeat(30),
  })
  await shortContext.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await shortSpeaker.waitFor(3)
  assert.ok(shortSpeaker.calls.at(-1).text.startsWith("Consolidado final parcial: "))
  assert.ok(Array.from(shortSpeaker.calls.at(-1).text).length <= 64)
  stopShort()

  const tinySpeaker = makeSpeaker()
  const tinyContext = makeContext()
  tinyContext.options.maxChars = 8
  const tinyPlugin = createVoicePlugin({ speak: tinySpeaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  const stopTiny = await tinyPlugin.setup(tinyContext)
  await tinyContext.emit("session.execution.started", { sessionID: "s1" })
  await tinyContext.emit("session.text.ended", {
    sessionID: "s1", assistantMessageID: "tiny-final", ordinal: 0, text: "resposta longa demais",
  })
  await tinyContext.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await tinySpeaker.waitFor(3)
  assert.equal(tinySpeaker.calls.at(-1).text, "Parcial…")
  assert.equal(Array.from(tinySpeaker.calls.at(-1).text).length, 8)
  stopTiny()

  const exactSpeaker = makeSpeaker()
  const exactContext = makeContext()
  exactContext.options.maxChars = 28
  const exactPlugin = createVoicePlugin({ speak: exactSpeaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  const stopExact = await exactPlugin.setup(exactContext)
  await exactContext.emit("session.execution.started", { sessionID: "s1" })
  await exactContext.emit("session.text.ended", {
    sessionID: "s1", assistantMessageID: "exact-final", ordinal: 0, text: "long content ".repeat(20),
  })
  await exactContext.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await exactSpeaker.waitFor(3)
  assert.equal(exactSpeaker.calls.at(-1).text, "Consolidado final parcial: …")
  assert.equal(Array.from(exactSpeaker.calls.at(-1).text).length, 28)
  stopExact()

  const shortCompleteSpeaker = makeSpeaker()
  const shortCompleteContext = makeContext()
  shortCompleteContext.options.maxChars = 20
  const shortCompletePlugin = createVoicePlugin({ speak: shortCompleteSpeaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  const stopShortComplete = await shortCompletePlugin.setup(shortCompleteContext)
  await shortCompleteContext.emit("session.execution.started", { sessionID: "s1" })
  await shortCompleteContext.emit("session.text.ended", {
    sessionID: "s1", assistantMessageID: "short-final", ordinal: 0, text: "Hi",
  })
  await shortCompleteContext.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await shortCompleteSpeaker.waitFor(3)
  assert.equal(shortCompleteSpeaker.calls.at(-1).text, "Final: Hi")
  stopShortComplete()

  const invalidSpeaker = makeSpeaker()
  const invalidContext = makeContext()
  const warnings = []
  invalidContext.options.maxChars = 4
  const invalidPlugin = createVoicePlugin({
    speak: invalidSpeaker.speak,
    logger: { warn: (message) => warnings.push(message) },
    coreProgressFactory: NOOP_WATCHER,
  })
  const stopInvalid = await invalidPlugin.setup(invalidContext)
  await invalidContext.emit("session.execution.started", { sessionID: "s1" })
  await invalidContext.emit("session.text.ended", {
    sessionID: "s1", assistantMessageID: "invalid-cap", ordinal: 0, text: "never speak this final response",
  })
  await invalidContext.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await invalidSpeaker.waitFor(2)
  assert.equal(invalidSpeaker.calls.some(({ text }) => text.includes("never speak this")), false)
  assert.equal(warnings.at(-1), "[opencode-voice] maxChars inválido; consolidado final não vocalizado.")
  stopInvalid()
})

test("C11 voice is a non-blocking side channel for core event dispatch", async () => {
  const calls = []
  let releaseSpeech
  const pendingSpeech = new Promise((resolve) => { releaseSpeech = resolve })
  const speaker = async (text) => {
    calls.push(text)
    await pendingSpeech
  }
  const context = makeContext()
  const plugin = createVoicePlugin({ speak: speaker, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  const cleanup = await plugin.setup(context)
  const [dispatch] = context.listeners
  await new Promise((resolve) => setImmediate(resolve))
  assert.deepEqual(calls, [GREETING])

  const send = (type, data) => dispatch({ details: { type, data } })
  assert.equal(send("session.execution.started", { sessionID: "s1" }), undefined)
  assert.equal(send("session.text.ended", {
    sessionID: "s1", assistantMessageID: "final", ordinal: 0,
    text: "Resposta consolidada final.",
  }), undefined)
  assert.equal(send("session.status", { sessionID: "s1", status: { type: "idle" } }), undefined)
  assert.deepEqual(calls, [GREETING], "TTS permanece pendente enquanto o callback de eventos retorna")

  releaseSpeech()
  await new Promise((resolve) => setImmediate(resolve))
  assert.deepEqual(calls, [
    GREETING,
    "Estou trabalhando na sua solicitação.",
    "Consolidado final: Resposta consolidada final.",
  ], "os eventos enviados durante a pendência foram aceitos e enfileirados")
  cleanup()
})
