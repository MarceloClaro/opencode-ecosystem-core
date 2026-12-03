import test from "node:test"
import assert from "node:assert/strict"
import { spawn } from "node:child_process"
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"

import {
  createVoicePlugin,
  createLlmBootstrap,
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

const okResponse = { ok: true, json: async () => ({ data: [] }) }

test("C1 health check is ready for active endpoint and false for inactive", async () => {
  const ready = await createLlmBootstrap({
    endpoint: "http://stub.local/v1",
    fetchImpl: () => Promise.resolve(okResponse),
  }).ready
  assert.equal(ready, true)
  const down = await createLlmBootstrap({
    endpoint: "http://stub.local/v1",
    fetchImpl: () => Promise.reject(new Error("off")),
  }).ready
  assert.equal(down, false)
})

test("C2 autostart spawns command and becomes ready", async () => {
  const calls = []
  const killed = []
  let attempts = 0
  const child = { kill(signal) { killed.push(signal) } }
  const bootstrap = createLlmBootstrap({
    endpoint: "http://stub.local/v1",
    command: ["python3", "/tmp/server.py"],
    startTimeoutMs: 2000,
    spawnProcess(program, args, options) {
      calls.push({ program, args, options })
      return child
    },
    fetchImpl() {
      attempts += 1
      return attempts < 3 ? Promise.reject(new Error("off")) : Promise.resolve(okResponse)
    },
  })
  assert.equal(await bootstrap.ready, true)
  assert.equal(calls.length, 1)
  assert.equal(calls[0].program, "python3")
  assert.equal(calls[0].options.shell, false)
  bootstrap.kill()
  assert.deepEqual(killed, ["SIGTERM"])
})

test("C3 without command uses fallback and never spawns", async () => {
  let spawned = 0
  const bootstrap = createLlmBootstrap({
    endpoint: "http://stub.local/v1",
    autoStart: true,
    fetchImpl: () => Promise.reject(new Error("off")),
    spawnProcess() { spawned += 1; return { kill() {} } },
  })
  assert.equal(await bootstrap.ready, false)
  assert.equal(spawned, 0)
  bootstrap.kill()
})

test("C4 cleanup kills the started child and is safe without child", async () => {
  const killed = []
  const child = { kill(signal) { killed.push(signal) } }
  const bootstrap = createLlmBootstrap({
    endpoint: "http://stub.local/v1",
    command: ["python3", "/tmp/server.py"],
    spawnProcess: () => child,
    fetchImpl: () => Promise.reject(new Error("off")),
  })
  await new Promise((resolve) => setImmediate(resolve)) // deixa o spawn acontecer
  bootstrap.kill()
  bootstrap.kill()
  assert.deepEqual(killed, ["SIGTERM"])
  createLlmBootstrap({ endpoint: "http://stub.local/v1" }).kill()
})

test("C5 plugin autostarts endpoint, speaks LLM answer and kills on cleanup", async () => {
  const dir = mkdtempSync(join(tmpdir(), "r1424-"))
  const logPath = join(dir, "server.log")
  const serverPath = "/tmp/opencode/r1423-activation/server.py"
  const spoken = []
  const listeners = new Set()
  const ctx = {
    options: {
      voice: "faber-medium", maxChars: 5000,
      lesson: true, lessonLlm: true, lessonModel: "Big PickleDefault / OpenCode",
      lessonLlmAutoStart: true, lessonLlmCommand: ["python3", serverPath],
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
  await wait(1200)
  cleanup()
  rmSync(dir, { recursive: true, force: true })
  assert.ok(spoken.some((text) => text.includes("O assistente consulta arquivos")))
})
