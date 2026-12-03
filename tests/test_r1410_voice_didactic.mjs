import test from "node:test"
import assert from "node:assert/strict"

import { createCoreProgressWatcher, didacticClosing } from "../integrations/opencode_voice_tui/core-progress.js"
import { createVoicePlugin } from "../integrations/opencode_voice_tui/tui.js"

const record = (topic, stage, task_id, extra = {}) => JSON.stringify({
  topic, text: "INJETAR-SEGREDO-NAO-FALAR", guide_only: true,
  guide: { stage, task_id, ...extra },
})
const RECEIPT = "f65a0361-33fb-4b46-b75a-5d09417b5bd5"

test("C3 guide reads only correlated enums; skipped live entries still count in closing", () => {
  let rows = []
  const spoken = []
  let clock = 0
  const watcher = createCoreProgressWatcher({
    path: "/tmp/fake.jsonl", didactic: { enabled: true, taskId: "t-1" },
    exists: () => true, readLines: () => rows, now: () => clock,
    minIntervalMs: 8000, maxPerTurn: 1, maxChars: 200,
    setTimer: () => ({ unref() {} }), clearTimer() {},
    enqueue: (line) => spoken.push(line), logger: { warn() {} },
  })
  watcher.start()
  rows = [
    record("task.assigned", "assigned", "t-2", { agent_id: "other" }),
    record("task.assigned", "assigned", "t-1", { agent_id: "coder-agent" }),
    record("task.complete", "failed", "t-1", { agent_id: "coder-agent" }),
    record("metacognition.reflected", "memory", "t-1", { learning_code: "corrigir_bloqueio_sdd", receipt_id: RECEIPT }),
    record("task.complete", "completed", "t-1", { agent_id: "invalid agent!" }),
    record("task.assigned", "assigned", "t-1", { agent_id: "evil.\nPAYLOAD" }),
    record("sdd.spec.loaded", "memory", "t-1", { learning_code: "revisar_criterios" }),
    '{"topic":"task.complete","text":"INJETAR-SEGREDO-NAO-FALAR"}',
  ]
  watcher.refresh()
  assert.equal(spoken.length, 1)
  assert.equal(spoken[0], "O agente coder-agent foi designado para a tarefa; a execução ainda não está confirmada.")
  assert.ok(!spoken.join(" ").includes("INJETAR"))
  // R1416: o snapshot ganhou campos SDD (null quando não há dossier).
  assert.deepEqual(watcher.didacticSummary(), {
    stage: "failed", agent_id: "coder-agent", learning_code: "corrigir_bloqueio_sdd", blocked: false,
    sdd_verified: null, sdd_passed: null, sdd_total: null,
    spec_id: null, artifacts_count: null, artifact_names: [],
  })
  watcher.stop()
})

test("C3 no taskId/no mode is fail closed and preserves legacy watcher", () => {
  const spoken = []
  const readLines = () => [record("task.assigned", "assigned", "t-1", { agent_id: "coder" })]
  const make = (didactic) => createCoreProgressWatcher({
    path: "/tmp/fake.jsonl", didactic, exists: () => true, readLines,
    now: () => 0, setTimer: () => ({ unref() {} }), clearTimer() {},
    enqueue: (line) => spoken.push(line), logger: { warn() {} },
  })
  const missing = make({ enabled: true }); missing.start(); missing.refresh()
  assert.deepEqual(spoken, [])
  assert.equal(missing.didacticSummary(), null)
  missing.stop()
  const legacy = make(undefined); legacy.start(); legacy.refresh()
  assert.deepEqual(spoken, []) // guide_only não é fala livre no modo legado
  legacy.stop()
})

test("C3 prototype keys cannot create fictitious lessons or agent names", () => {
  const lines = didacticClosing({ stage: "completed", agent_id: "INJETAR SEGREDO", learning_code: "__proto__", blocked: false })
  assert.doesNotMatch(lines.join(" "), /INJETAR|\[object Object\]/)
  assert.match(lines.at(-1), /não há recibo de reflexão persistida/)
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

test("C4 didactic closing describes evidence and limits after final answer without blocking", async () => {
  const spoken = []
  let current = { stage: "completed", agent_id: "coder-agent", learning_code: "revisar_criterios", blocked: false }
  let refreshed = false
  const plugin = createVoicePlugin({
    speak: async (text) => spoken.push(text),
    logger: { warn() {} },
    coreProgressFactory(config) {
      assert.equal(config.didactic.taskId, "t-1")
      return {
        start() {}, stop() {}, resetTurn() {}, turnCounts: () => new Map(),
        refresh({ silent } = {}) { refreshed = silent === true },
        didacticSummary() { return current },
      }
    },
  })
  const ctx = context({ coreProgress: { didactic: { enabled: true, taskId: "t-1" } }, voiceStyle: "jarvis" })
  const cleanup = await plugin.setup(ctx)
  await tick()
  await ctx.emit("session.execution.started", { sessionID: "s1" })
  await tick()
  await ctx.emit("session.text.ended", { sessionID: "s1", assistantMessageID: "a1", ordinal: 0, text: "Entrega local realizada." })
  await ctx.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await tick(); await tick(); await tick()
  cleanup()
  assert.equal(refreshed, true)
  assert.deepEqual(spoken.slice(-4), [
    "Consolidado final: Entrega local realizada.",
    "O Core registrou a tarefa como concluída. Agente designado: coder-agent. Isso não comprova validação externa.",
    "Limite: não há comprovação de validação externa só por este registro; confira evidências e pendências na resposta escrita.",
    "Na memória da tarefa, registrei a orientação de conferir a próxima etapa contra seus critérios; não é prova de validade geral.",
  ])
  assert.equal(spoken.some((s) => s.includes("INJETAR")), false)
})

test("C4 pending and absent receipt never claim learning or execution", async () => {
  const spoken = []
  const plugin = createVoicePlugin({
    speak: async (text) => spoken.push(text), logger: { warn() {} },
    coreProgressFactory: () => ({
      start() {}, stop() {}, resetTurn() {}, turnCounts: () => new Map(), refresh() {},
      didacticSummary() { return { stage: "assigned", agent_id: "coder-agent", learning_code: null, blocked: true } },
    }),
  })
  const ctx = context({ coreProgress: { didactic: { enabled: true, taskId: "t-1" } } })
  const cleanup = await plugin.setup(ctx)
  await tick()
  await ctx.emit("session.execution.started", { sessionID: "s1" })
  await tick()
  await ctx.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await tick(); await tick(); await tick()
  cleanup()
  assert.match(spoken.join(" "), /designado/)
  assert.match(spoken.join(" "), /não há recibo de reflexão persistida/)
  assert.doesNotMatch(spoken.join(" "), /aprendeu|concluída/)
})

test("C4 progress speaks only in active visible session and remains non-blocking", async () => {
  const spoken = []
  let pushProgress
  const plugin = createVoicePlugin({
    speak: async (text) => spoken.push(text), logger: { warn() {} },
    coreProgressFactory: ({ enqueue }) => {
      pushProgress = enqueue
      return { start() {}, stop() {}, resetTurn() {}, refresh() {}, didacticSummary: () => null }
    },
  })
  const ctx = context({ coreProgress: { didactic: { enabled: true, taskId: "t-1" } } })
  const cleanup = await plugin.setup(ctx)
  await tick()
  pushProgress("fato da tarefa")
  await tick()
  assert.equal(spoken.includes("fato da tarefa"), false)
  await ctx.emit("session.execution.started", { sessionID: "s1" })
  await tick()
  pushProgress("fato da tarefa")
  await tick()
  assert.equal(spoken.includes("fato da tarefa"), true)
  await ctx.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await tick(); await tick()
  const before = spoken.length
  pushProgress("fato tardio de outra sessão")
  await tick()
  cleanup()
  assert.equal(spoken.length, before)
})

test("C4 real V2 toast.show reports voice failure without payload", async () => {
  const toasts = []
  const ctx = context({ coreProgress: { enabled: false } })
  ctx.ui.toast = { show(options) { toasts.push(options) } }
  const plugin = createVoicePlugin({
    speak: async () => { throw new Error("private payload / SEGREDO") },
    logger: { warn() {} },
  })
  const cleanup = await plugin.setup(ctx)
  await tick(); await tick()
  cleanup()
  assert.equal(toasts.length, 1)
  assert.match(toasts[0].message, /voz local/i)
  assert.doesNotMatch(toasts[0].message, /SEGREDO|private payload/)
})
