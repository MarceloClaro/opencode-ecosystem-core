import test from "node:test"
import assert from "node:assert/strict"
import { readFileSync } from "node:fs"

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

test("C1 adapters extract bounded control-free excerpt from outputs", async () => {
  const speaker = makeSpeaker()
  const seen = []
  const plugin = createVoicePlugin({
    speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER,
    explainer: (context) => { seen.push(context); return "Explicação baseada no trecho." },
  })
  const context = makeContext({ lesson: true, lessonLlm: true, lessonContent: true })
  const cleanup = await plugin.setup(context)
  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(2)
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await speaker.waitFor(3)
  const big = "x".repeat(3000)
  await context.emit("session.tool.success", {
    sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read",
    content: [{ type: "text", text: `in\u0001\u0002ício SEGREDO ${big}` }],
  })
  await speaker.waitFor(4)
  cleanup()
  const outcome = seen.find((entry) => entry.kind === "tool_outcome")
  assert.ok(outcome)
  assert.ok(outcome.excerpt.includes("SEGREDO"))
  assert.equal(Array.from(outcome.excerpt).length, 800)
  assert.doesNotMatch(outcome.excerpt, /[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/)
  assert.equal(speaker.calls.at(-1).text, "Explicação baseada no trecho.")
  assert.ok(!speaker.calls.some(({ text }) => text.includes(big.slice(0, 900))))
})

test("C2 shell and failure excerpts reach the explainer", async () => {
  const speaker = makeSpeaker()
  const seen = []
  const plugin = createVoicePlugin({
    speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER,
    explainer: (context) => { seen.push(context); return "Justificativa da saída." },
  })
  const context = makeContext({ lesson: true, lessonLlm: true, lessonContent: true })
  const cleanup = await plugin.setup(context)
  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(2)
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c2", name: "bash" })
  await speaker.waitFor(3)
  await context.emit("session.shell.ended", {
    sessionID: "s1", assistantMessageID: "a1", id: "c2",
    shell: { id: "sh", status: "exited", command: "comando privado" },
    output: { output: "SAIDA-TERMINAL-123" },
  })
  await speaker.waitFor(4)
  await context.emit("session.tool.failed", {
    sessionID: "s1", assistantMessageID: "a1", id: "c3", name: "glob",
    error: { type: "ToolError", message: "ERRO-INTERNO-456" },
  })
  await speaker.waitFor(5)
  cleanup()
  const shellOutcome = seen.find((entry) => entry.kind === "tool_outcome" && entry.category === "terminal")
  const failed = seen.find((entry) => entry.kind === "tool_outcome" && entry.failed === true)
  assert.match(shellOutcome.excerpt, /SAIDA-TERMINAL-123/)
  assert.match(failed.excerpt, /ERRO-INTERNO-456/)
  assert.doesNotMatch(JSON.stringify(seen), /comando privado/)
})

test("C3 without lessonContent the context stays content-free", async () => {
  const speaker = makeSpeaker()
  const seen = []
  const plugin = createVoicePlugin({
    speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER,
    explainer: (context) => { seen.push(context); return "Explicação sem trecho." },
  })
  const context = makeContext({ lesson: true, lessonLlm: true })
  const cleanup = await plugin.setup(context)
  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(2)
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await speaker.waitFor(3)
  await context.emit("session.tool.success", {
    sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read",
    content: [{ type: "text", text: "SEGREDO" }],
  })
  await speaker.waitFor(4)
  cleanup()
  const outcome = seen.find((entry) => entry.kind === "tool_outcome")
  assert.ok(outcome)
  assert.equal("excerpt" in outcome, false)
})

test("C4 turn chain uses only started steps, no outcome duplication", async () => {
  const speaker = makeSpeaker()
  const plugin = createVoicePlugin({
    speak: speaker.speak, logger: { warn() {} }, coreProgressFactory: NOOP_WATCHER,
    explainer: (context) => "Aula da cadeia.",
  })
  const context = makeContext({ lesson: true, lessonLlm: true })
  const cleanup = await plugin.setup(context)
  await context.emit("session.execution.started", { sessionID: "s1" })
  await speaker.waitFor(2)
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read" })
  await speaker.waitFor(3)
  await context.emit("session.tool.success", { sessionID: "s1", assistantMessageID: "a1", id: "c1", name: "read", content: [{ type: "text", text: "x" }] })
  await speaker.waitFor(4)
  await context.emit("session.tool.input.started", { sessionID: "s1", assistantMessageID: "a1", id: "c2", name: "bash" })
  await speaker.waitFor(5)
  await context.emit("session.text.ended", { sessionID: "s1", assistantMessageID: "a1", ordinal: 0, text: "final." })
  await context.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await speaker.waitFor(7)
  cleanup()
  assert.equal(speaker.calls.at(-1).text, "Aula da cadeia.")
})

test("C5 E2E stub endpoint consumes excerpt and speaks without leaking", async () => {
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
    content: [{ type: "text", text: "resultado da consulta: estrutura local" }],
  })
  await wait(1500)
  cleanup()
  const log = readFileSync("/tmp/opencode/r1423-activation/server.log", "utf8")
  assert.match(log, /resultado da consulta: estrutura local/)
  assert.ok(spoken.some((text) => text.includes("O assistente consulta arquivos")))
  assert.ok(!spoken.some((text) => text.includes("estrutura local")))
})
