import test from "node:test"
import assert from "node:assert/strict"
import { existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"

import {
  createCoreProgressWatcher,
  defaultVoiceActiveSessionPath,
  writeActiveSession,
} from "../integrations/opencode_voice_tui/core-progress.js"
import { createVoicePlugin } from "../integrations/opencode_voice_tui/tui.js"

const record = (topic, stage, task_id, extra = {}) => JSON.stringify({
  topic, text: "INJETAR-SEGREDO", guide_only: true,
  guide: { stage, task_id, ...extra },
})

test("C4 auto mode follows the visible session and latest task only", () => {
  const spoken = []
  let rows = []
  let active = "s1"
  let clock = 0
  const watcher = createCoreProgressWatcher({
    path: "/tmp/fake.jsonl", didactic: { enabled: true, auto: true },
    activeSession: () => active,
    exists: () => true, readLines: () => rows, now: () => clock,
    minIntervalMs: 0, maxPerTurn: 50,
    setTimer: () => ({ unref() {} }), clearTimer() {},
    enqueue: (line) => spoken.push(line), logger: { warn() {} },
  })
  watcher.start()
  rows = [
    record("task.assigned", "assigned", "t-1", { agent_id: "coder", session_id: "s1" }),
    record("task.assigned", "assigned", "t-2", { agent_id: "other", session_id: "s2" }),
    record("task.complete", "completed", "t-2", { agent_id: "other", session_id: "s2" }),
    record("task.post", "posted", "t-3", { session_id: "s1" }),
  ]
  watcher.refresh()
  assert.ok(!spoken.join(" ").includes("INJETAR"))
  assert.ok(spoken.some((line) => line.includes("coder")))
  assert.ok(!spoken.some((line) => line.includes("other")))
  // R1416: o snapshot ganhou campos SDD (null quando não há dossier).
  assert.deepEqual(watcher.didacticSummary(), {
    stage: "posted", agent_id: null, learning_code: null, blocked: false,
    sdd_verified: null, sdd_passed: null, sdd_total: null,
    spec_id: null, artifacts_count: null, artifact_names: [],
  })
  // Troca de sessão: novo turno reseta o resumo; só eventos novos contam.
  active = "s2"
  watcher.resetTurn()
  rows = [...rows, record("task.complete", "completed", "t-2", { agent_id: "other", session_id: "s2" })]
  watcher.refresh({ silent: true })
  assert.deepEqual(watcher.didacticSummary(), {
    stage: "completed", agent_id: "other", learning_code: null, blocked: false,
    sdd_verified: null, sdd_passed: null, sdd_total: null,
    spec_id: null, artifacts_count: null, artifact_names: [],
  })

  const blind = createCoreProgressWatcher({
    path: "/tmp/fake.jsonl", didactic: { enabled: true, auto: true },
    activeSession: () => undefined, exists: () => true, readLines: () => rows,
    now: () => 0, setTimer: () => ({ unref() {} }), clearTimer() {},
    enqueue: (line) => spoken.push(line), logger: { warn() {} },
  })
  blind.start(); blind.refresh()
  assert.equal(blind.didacticSummary(), null)
  blind.stop(); watcher.stop()
})

function context(options) {
  const listeners = new Set()
  let route = { type: "session", sessionID: "s1" }
  return {
    options,
    data: { listen(handler) { listeners.add(handler); return () => listeners.delete(handler) } },
    ui: { router: { current: () => route } },
    setRoute(value) { route = value },
    async emit(type, data) { for (const listener of [...listeners]) listener({ details: { type, data } }) },
  }
}

const tick = () => new Promise((resolve) => setImmediate(resolve))

test("C5 plugin writes heartbeat only for visible active sessions and never blocks", async () => {
  const dir = mkdtempSync(join(tmpdir(), "r1414-"))
  const heartbeat = join(dir, "voice-active-session.json")
  try {
    const ctx = context({
      coreProgress: { enabled: false, didactic: { enabled: true, auto: true, activeSessionPath: heartbeat } },
    })
    const plugin = createVoicePlugin({ speak: async () => {}, logger: { warn() {} } })
    const cleanup = await plugin.setup(ctx)
    await tick()
    ctx.setRoute({ type: "home" })
    await ctx.emit("session.execution.started", { sessionID: "s1" })
    assert.equal(existsSync(heartbeat), false) // rota não visível
    ctx.setRoute({ type: "session", sessionID: "s1" })
    await ctx.emit("session.execution.started", { sessionID: "s1" })
    const data = JSON.parse(readFileSync(heartbeat, "utf8"))
    assert.equal(data.session_id, "s1")
    assert.equal(typeof data.pid, "number")
    // Falha de escrita não interrompe: caminho é um diretório.
    const ctx2 = context({
      coreProgress: { enabled: false, didactic: { enabled: true, auto: true, activeSessionPath: dir } },
    })
    const plugin2 = createVoicePlugin({ speak: async () => {}, logger: { warn() {} } })
    const cleanup2 = await plugin2.setup(ctx2)
    await tick()
    await ctx2.emit("session.execution.started", { sessionID: "s1" })
    await tick()
    cleanup2(); cleanup()
  } finally {
    rmSync(dir, { recursive: true, force: true })
  }
  assert.equal(defaultVoiceActiveSessionPath({ XDG_STATE_HOME: "/tmp/x" }).endsWith(
    "opencode-ecosystem-core/voice-active-session.json"), true)
  assert.equal(writeActiveSession("bad session!", "/tmp/x.json"), false)
})
