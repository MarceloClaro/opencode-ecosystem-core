import test from "node:test"
import assert from "node:assert/strict"
import { EventEmitter } from "node:events"
import { mkdtempSync, rmSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { PassThrough } from "node:stream"

import {
  createBridgeSpeaker,
  createVoicePlugin,
  GREETING,
} from "../integrations/opencode_voice_tui/tui.js"
import voicePlugin from "../integrations/opencode_voice_tui/tui.js"

const NOOP_WATCHER = () => ({ start() {}, stop() {}, resetTurn() {} })

function makeApi() {
  const handlers = new Map()
  const disposers = new Set()
  const removedEvents = []
  let currentRoute = { name: "session", params: { sessionID: "s1" } }
  return {
    event: {
      on(name, handler) {
        if (!handlers.has(name)) handlers.set(name, new Set())
        handlers.get(name).add(handler)
        return () => {
          removedEvents.push(name)
          handlers.get(name)?.delete(handler)
          if (!handlers.get(name)?.size) handlers.delete(name)
        }
      },
    },
    lifecycle: {
      signal: new AbortController().signal,
      onDispose(callback) {
        disposers.add(callback)
        return () => disposers.delete(callback)
      },
    },
    route: {
      get current() { return currentRoute },
    },
    client: {},
    handlers,
    disposers,
    removedEvents,
    setCurrentSession(sessionID) {
      currentRoute = { name: "session", params: { sessionID } }
    },
    async emit(name, properties) {
      const current = [...(handlers.get(name) || [])]
      for (const handler of current) {
        await handler({ id: `event-${name}`, type: name, properties })
      }
      return current.length > 0
    },
    async dispose() {
      for (const callback of [...disposers]) await callback()
      disposers.clear()
    },
  }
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
    if (calls.length === failAt) throw new Error("deliberately sensitive failure")
  }

  return {
    speak,
    calls,
    get maxActive() { return maxActive },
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

const opts = {
  python: "/venv/bin/python",
  bridge: "/project/integrations/opencode_voice_bridge.py",
  projectRoot: "/project",
  voice: "faber-medium",
  maxChars: 5000,
  // Fixa o estilo discreta para preservar os textos canônicos históricos
  // (R1377/R1379). O novo padrão JARVIS é coberto por R1397.
  voiceStyle: "discreta",
}

async function start(plugin, api, options = opts) {
  await plugin.tui(api, options, { id: plugin.id, state: "first" })
}

test("C1 exports the OpenCode 1.19.5 TUI shape and greets once per load", async () => {
  assert.equal(voicePlugin.id, "marceloclaro.voice-tui")
  assert.equal(typeof voicePlugin.tui, "function")
  const speaker = makeSpeaker()
  const api = makeApi()
  const plugin = createVoicePlugin({ speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  assert.equal(plugin.id, "marceloclaro.voice-tui")
  assert.equal(typeof plugin.tui, "function")

  await start(plugin, api)
  await speaker.waitFor(1)
  assert.deepEqual(speaker.calls.map((call) => call.text), [GREETING])
  assert.equal(api.disposers.size, 1)

  await api.dispose()
  assert.equal(api.handlers.size, 0)
  assert.ok(api.removedEvents.includes("session.status"))
})

test("C2 uses actual V1 event properties and announces bounded tool categories", async () => {
  const speaker = makeSpeaker()
  const api = makeApi()
  const plugin = createVoicePlugin({ speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  await start(plugin, api)
  await api.emit("session.status", { sessionID: "s1", status: { type: "busy" } })
  await api.emit("session.next.tool.input.started", {
    sessionID: "s1", assistantMessageID: "a1", callID: "c1", name: "read",
  })
  await api.emit("session.next.tool.input.started", {
    sessionID: "s1", assistantMessageID: "a1", callID: "c2", name: "grep",
  })
  await api.emit("session.next.tool.input.started", {
    sessionID: "s1", assistantMessageID: "a1", callID: "c3", name: "edit",
  })
  await api.emit("session.next.tool.input.started", {
    sessionID: "s1", assistantMessageID: "a1", callID: "c4", name: "websearch",
  })
  await speaker.waitFor(4)

  const texts = speaker.calls.map((call) => call.text)
  assert.deepEqual(texts, [
    GREETING,
    "Estou trabalhando na sua solicitação.",
    "Estou consultando arquivos locais.",
    "Estou atualizando arquivos do projeto.",
  ])
  assert.equal(texts.some((text) => /read|grep|edit|websearch|c1|secret/.test(text)), false)
  await api.dispose()
})

test("C2 ignores background and subagent sessions outside the visible TUI route", async () => {
  const speaker = makeSpeaker()
  const api = makeApi()
  const plugin = createVoicePlugin({ speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  await start(plugin, api)
  await speaker.waitFor(1)
  await api.emit("session.status", { sessionID: "s1", status: { type: "busy" } })
  await api.emit("session.status", { sessionID: "child-session", status: { type: "busy" } })
  await api.emit("session.next.text.ended", {
    sessionID: "child-session", assistantMessageID: "child-answer", textID: "t1",
    text: "Mensagem interna do agente auxiliar.",
  })
  await api.emit("session.idle", { sessionID: "child-session" })
  await speaker.waitFor(2)
  await new Promise((resolve) => setImmediate(resolve))

  assert.deepEqual(speaker.calls.map((call) => call.text), [
    GREETING,
    "Estou trabalhando na sua solicitação.",
  ])
  await api.dispose()
})

test("C3 speaks only the latest assistant text after session.idle", async () => {
  const speaker = makeSpeaker()
  const api = makeApi()
  const plugin = createVoicePlugin({ speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  await start(plugin, api)
  await speaker.waitFor(1)
  await api.emit("session.status", { sessionID: "s1", status: { type: "busy" } })

  await api.emit("session.next.text.ended", {
    sessionID: "s1", assistantMessageID: "a-intermediate", textID: "t0",
    text: "Intermediary text before a tool.",
  })
  await api.emit("session.next.reasoning.ended", {
    sessionID: "s1", assistantMessageID: "a-final", reasoningID: "r1",
    text: "private chain of thought",
  })
  await api.emit("session.next.tool.input.started", {
    sessionID: "s1", assistantMessageID: "a-tool", callID: "c1", name: "bash",
  })
  await api.emit("session.next.text.ended", {
    sessionID: "s1", assistantMessageID: "a-final", textID: "t1",
    text: "Resposta final **para o usuário**.",
  })
  await api.emit("session.next.text.ended", {
    sessionID: "s1", assistantMessageID: "a-final", textID: "t2",
    text: "Mais uma frase.",
  })

  // Text is buffered during the turn and is not spoken before the idle event.
  assert.equal(speaker.calls.some((call) => call.text.includes("Resposta final")), false)
  await api.emit("session.idle", { sessionID: "s1" })
  await speaker.waitFor(4)
  await api.emit("session.idle", { sessionID: "s1" })

  const answerCalls = speaker.calls.filter((call) => call.text.includes("Resposta final"))
  assert.equal(answerCalls.length, 1)
  assert.match(answerCalls[0].text, /Mais uma frase/)
  assert.doesNotMatch(answerCalls[0].text, /private chain|Intermediary|bash|tool/)
  await api.dispose()
})

test("C4 only reports observed failures or aborts for an active session", async () => {
  const speaker = makeSpeaker()
  const api = makeApi()
  const plugin = createVoicePlugin({ speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  await start(plugin, api)
  await speaker.waitFor(1)

  await api.emit("session.error", {
    sessionID: "unrelated", error: { name: "UnknownError", message: "do not log this" },
  })
  assert.equal(speaker.calls.length, 1)

  await api.emit("session.status", { sessionID: "s1", status: { type: "busy" } })
  await speaker.waitFor(2) // início do turno s1
  await api.emit("session.error", {
    sessionID: "s1", error: { name: "MessageAbortedError", message: "sensitive detail" },
  })
  await speaker.waitFor(3) // anúncio de interrupção
  // SPEC-935-R1401 (M1): o novo turno em s2 descarta a fila obsoleta; o
  // anúncio acima já foi falado antes do busy de s2 chegar.
  api.setCurrentSession("s2")
  await api.emit("session.status", { sessionID: "s2", status: { type: "busy" } })
  await speaker.waitFor(4) // início do turno s2
  await api.emit("session.error", {
    sessionID: "s2", error: { name: "UnknownError", message: "private failure" },
  })
  await speaker.waitFor(5) // anúncio de falha

  const texts = speaker.calls.map((call) => call.text)
  assert.ok(texts.includes("A execução foi interrompida."))
  assert.ok(texts.includes("O OpenCode encontrou um erro; confira os detalhes no terminal."))
  assert.equal(texts.some((text) => /sensitive detail|private failure|do not log/.test(text)), false)
  await api.dispose()
})

test("C4 TTS failure is non-fatal and never logs raw exception text", async () => {
  const warnings = []
  const speaker = makeSpeaker({ failAt: 1 })
  const api = makeApi()
  const plugin = createVoicePlugin({
    speak: speaker.speak,
    logger: { warn: (message) => warnings.push(message) },
    coreProgressFactory: NOOP_WATCHER,
  })
  await start(plugin, api)
  await api.emit("session.status", { sessionID: "s1", status: { type: "busy" } })
  await speaker.waitFor(2)

  assert.equal(speaker.calls.length, 2)
  assert.equal(speaker.calls[1].text, "Estou trabalhando na sua solicitação.")
  assert.equal(warnings.some((message) => /deliberately sensitive failure/.test(message)), false)
  await api.dispose()
})

test("C5 queues speech serially and passes local Piper options", async () => {
  const speaker = makeSpeaker({ delayMs: 2 })
  const api = makeApi()
  const plugin = createVoicePlugin({ speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER })
  await start(plugin, api, opts)
  await api.emit("session.status", { sessionID: "s1", status: { type: "busy" } })
  await speaker.waitFor(2)

  assert.equal(speaker.maxActive, 1)
  assert.equal(speaker.calls[0].options.engine, "piper")
  assert.equal(speaker.calls[0].options.voice, "faber-medium")
  assert.equal(speaker.calls[0].options.python, "/venv/bin/python")
  assert.equal(speaker.calls[0].options.bridge, "/project/integrations/opencode_voice_bridge.py")
  assert.equal(speaker.calls[0].options.maxChars, 5000)
  await api.dispose()
})

test("C5 bridge uses an argument-safe local subprocess and sends text on stdin", async (t) => {
  const captured = {}
  const tempDirectory = mkdtempSync(join(tmpdir(), "r1377-"))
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

  await speaker("somente texto final", opts)

  assert.equal(captured.program, "/venv/bin/python")
  assert.equal(captured.stdin, "somente texto final")
  assert.equal(captured.options.shell, false)
  assert.deepEqual(captured.args.slice(1, 5), ["--stdin", "--engine", "piper", "--voice"])
  assert.ok(captured.args.includes("faber-medium"))
  assert.ok(captured.args.includes("/project/integrations/opencode_voice_bridge.py"))
  assert.match(captured.args.at(-1), /voice-123-456-0\.wav$/)
})
