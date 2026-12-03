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

test("C4 dossier with spec and artifacts closes in six honest lines", () => {
  const rows = [
    record("task.assigned", "assigned", "t-1", { agent_id: "coder" }),
    record("task.complete", "completed", "t-1", { agent_id: "coder" }),
    record("task.dossier", "dossier", "t-1", {
      agent_id: "coder", sdd_verified: true, sdd_passed: 6, sdd_total: 6,
      spec_id: "SPEC-935-R1420", artifacts_count: 2, artifact_names: ["a.wav", "b.md"],
    }),
  ]
  const watcher = createCoreProgressWatcher({
    path: "/tmp/fake.jsonl", didactic: { enabled: true, taskId: "t-1" },
    exists: () => true, readLines: () => rows, now: () => 0, minIntervalMs: 0, maxPerTurn: 50,
    setTimer: () => ({ unref() {} }), clearTimer() {}, enqueue: () => {}, logger: { warn() {} },
  })
  watcher.start(); watcher.refresh(); watcher.stop()
  const summary = watcher.didacticSummary()
  assert.equal(summary.spec_id, "SPEC-935-R1420")
  assert.equal(summary.artifacts_count, 2)
  assert.deepEqual(summary.artifact_names, ["a.wav", "b.md"])
  const lines = didacticClosing(summary, { dossier: true })
  assert.equal(lines.length, 6)
  assert.match(lines[1], /especificação SPEC-935-R1420 foi verificada: aprovou 6 de 6/)
  assert.match(lines[2], /registra 2 artefatos: a\.wav e b\.md/)
  assert.match(lines[5], /hashes e detalhes/)
})

test("C4 without spec/artifacts keeps five lines; malformed names rejected", () => {
  const rows = [
    record("task.dossier", "dossier", "t-1", {
      agent_id: "coder", sdd_verified: false, sdd_passed: 1, sdd_total: 4,
      artifact_names: ["a.wav"], artifacts_count: 0,
    }),
  ]
  const watcher = createCoreProgressWatcher({
    path: "/tmp/fake.jsonl", didactic: { enabled: true, taskId: "t-1" },
    exists: () => true, readLines: () => rows, now: () => 0, minIntervalMs: 0, maxPerTurn: 50,
    setTimer: () => ({ unref() {} }), clearTimer() {}, enqueue: () => {}, logger: { warn() {} },
  })
  watcher.start(); watcher.refresh(); watcher.stop()
  assert.equal(watcher.didacticSummary(), null) // count 0 com nome é inconsistente
  const lines = didacticClosing({
    stage: "failed", agent_id: "coder", learning_code: null, blocked: false,
    sdd_verified: false, sdd_passed: 1, sdd_total: 4, spec_id: null, artifacts_count: 0, artifact_names: [],
  }, { dossier: true })
  assert.equal(lines.length, 5)
  assert.match(lines[1], /reprovou a entrega: 1 de 4/)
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

test("C5 plugin speaks six lines with dossier opt-in and no payload", async () => {
  const spoken = []
  const summary = {
    stage: "completed", agent_id: "coder-agent", learning_code: "revisar_criterios", blocked: false,
    sdd_verified: true, sdd_passed: 6, sdd_total: 6,
    spec_id: "SPEC-935-R1420", artifacts_count: 1, artifact_names: ["dossie.wav"],
  }
  const plugin = createVoicePlugin({
    speak: async (text) => spoken.push(text), logger: { warn() {} },
    coreProgressFactory: () => ({
      start() {}, stop() {}, resetTurn() {}, turnCounts: () => new Map(), refresh() {},
      didacticSummary: () => summary,
    }),
  })
  const ctx = context({ coreProgress: { didactic: { enabled: true, taskId: "t-1", dossier: true } } })
  const cleanup = await plugin.setup(ctx)
  await tick()
  await ctx.emit("session.execution.started", { sessionID: "s1" })
  await tick()
  await ctx.emit("session.text.ended", { sessionID: "s1", assistantMessageID: "a1", ordinal: 0, text: "Entrega." })
  await ctx.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await tick(); await tick(); await tick()
  cleanup()
  assert.equal(spoken.slice(-6).length, 6)
  assert.match(spoken.join(" "), /registra 1 artefato: dossie\.wav/)
  assert.doesNotMatch(spoken.join(" "), /INJETAR-SEGREDO/)
})
