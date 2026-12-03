import test from "node:test"
import assert from "node:assert/strict"

import {
  createCoreProgressWatcher,
  didacticClosing,
} from "../integrations/opencode_voice_tui/core-progress.js"
import { createVoicePlugin } from "../integrations/opencode_voice_tui/tui.js"

const record = (topic, stage, task_id, extra = {}) => JSON.stringify({
  topic, text: "INJETAR-SEGREDO", guide_only: true,
  guide: { stage, task_id, ...extra },
})

test("C4 watcher stores dossier SDD and closing has fixed five lines", () => {
  const spoken = []
  const rows = [
    record("task.assigned", "assigned", "t-1", { agent_id: "coder" }),
    record("task.complete", "completed", "t-1", { agent_id: "coder" }),
    record("task.dossier", "dossier", "t-1", { agent_id: "coder", sdd_verified: true, sdd_passed: 6, sdd_total: 6 }),
    record("task.complete", "completed", "t-2", { agent_id: "other", session_id: "s2" }),
    record("task.dossier", "dossier", "t-2", { agent_id: "other", sdd_verified: true, sdd_passed: 2, sdd_total: 2 }),
  ]
  const watcher = createCoreProgressWatcher({
    path: "/tmp/fake.jsonl", didactic: { enabled: true, taskId: "t-1" },
    exists: () => true, readLines: () => rows, now: () => 0, minIntervalMs: 0, maxPerTurn: 50,
    setTimer: () => ({ unref() {} }), clearTimer() {}, enqueue: (line) => spoken.push(line), logger: { warn() {} },
  })
  watcher.start(); watcher.refresh(); watcher.stop()
  const summary = watcher.didacticSummary()
  assert.deepEqual(summary, {
    stage: "completed", agent_id: "coder", learning_code: null, blocked: false,
    sdd_verified: true, sdd_passed: 6, sdd_total: 6,
    spec_id: null, artifacts_count: null, artifact_names: [],
  })
  const lines = didacticClosing(summary, { dossier: true })
  assert.equal(lines.length, 5)
  assert.match(lines[1], /aprovou 6 de 6 critérios/)
  assert.match(lines[4], /dossiê completo/)
  const noSdd = didacticClosing({ ...summary, sdd_verified: null, sdd_passed: null, sdd_total: null }, { dossier: true })
  assert.equal(noSdd.length, 5)
  assert.match(noSdd[1], /Não há verificação SDD registrada/)
  assert.equal(didacticClosing(summary).length, 3)
})

test("C4 inconsistent dossier counts are rejected, not rounded", () => {
  const rows = [record("task.dossier", "dossier", "t-1", { agent_id: "coder", sdd_verified: true, sdd_passed: 9, sdd_total: 3 })]
  const watcher = createCoreProgressWatcher({
    path: "/tmp/fake.jsonl", didactic: { enabled: true, taskId: "t-1" },
    exists: () => true, readLines: () => rows, now: () => 0, minIntervalMs: 0, maxPerTurn: 50,
    setTimer: () => ({ unref() {} }), clearTimer() {}, enqueue: () => {}, logger: { warn() {} },
  })
  watcher.start(); watcher.refresh(); watcher.stop()
  assert.equal(watcher.didacticSummary(), null)
})

function context(options) {
  const listeners = new Set()
  return {
    options,
    data: { listen(handler) { listeners.add(handler); return () => listeners.delete(handler) } },
    ui: { router: { current: () => ({ type: "session", sessionID: "s1" }) } },
    async emit(type, data) { for (const listener of [...listeners]) listener({ details: { type, data } }) },
  }
}
const tick = () => new Promise((resolve) => setImmediate(resolve))

async function closeTurn(options) {
  const spoken = []
  const summary = {
    stage: "completed", agent_id: "coder-agent", learning_code: "revisar_criterios",
    blocked: false, sdd_verified: true, sdd_passed: 6, sdd_total: 6,
  }
  const plugin = createVoicePlugin({
    speak: async (text) => spoken.push(text), logger: { warn() {} },
    coreProgressFactory: () => ({
      start() {}, stop() {}, resetTurn() {}, turnCounts: () => new Map(), refresh() {},
      didacticSummary: () => summary,
    }),
  })
  const ctx = context({ coreProgress: { didactic: options }, voiceStyle: "jarvis" })
  const cleanup = await plugin.setup(ctx)
  await tick()
  await ctx.emit("session.execution.started", { sessionID: "s1" })
  await tick()
  await ctx.emit("session.text.ended", { sessionID: "s1", assistantMessageID: "a1", ordinal: 0, text: "Entrega concluída." })
  await ctx.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await tick(); await tick(); await tick()
  cleanup()
  return spoken
}

test("C5 dossier opt-in adds two lines; default keeps three; no payload", async () => {
  const withDossier = await closeTurn({ enabled: true, taskId: "t-1", dossier: true })
  assert.equal(withDossier.slice(-5).length, 5)
  assert.match(withDossier.join(" "), /aprovou 6 de 6/)
  assert.match(withDossier.at(-1), /dossiê completo/)
  const without = await closeTurn({ enabled: true, taskId: "t-1" })
  assert.equal(without.slice(-3).length, 3)
  assert.doesNotMatch(without.join(" "), /aprovou 6 de 6/)
  assert.doesNotMatch(withDossier.join(" "), /INJETAR-SEGREDO/)
})
