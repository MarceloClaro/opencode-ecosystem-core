import test from "node:test"
import assert from "node:assert/strict"

import { createCoreProgressWatcher } from "../integrations/opencode_voice_tui/core-progress.js"
import {
  createVoicePlugin,
  GREETING,
  JARVIS_ATTENTION_CUES,
  JARVIS_CUE_POOLS,
  briefingBalanceText,
  START_STATUS,
} from "../integrations/opencode_voice_tui/tui.js"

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
    speak,
    calls,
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

function makeTimers() {
  let callback = null
  return {
    set(cb) {
      callback = cb
      return { unref() {} }
    },
    clear() {
      callback = null
    },
    tick() {
      if (callback) callback()
    },
  }
}

test("C3 watcher turn counts and reset", () => {
  const store = {
    content: null,
    exists: () => store.content !== null,
    readLines: () => [...store.content],
  }
  const timers = makeTimers()
  const spoken = []
  const watcher = createCoreProgressWatcher({
    path: "/state/voice-core-progress.jsonl",
    minIntervalMs: 0,
    maxPerTurn: 10,
    exists: store.exists,
    readLines: store.readLines,
    setTimer: timers.set,
    clearTimer: timers.clear,
    now: () => 0,
    enqueue: (text) => spoken.push(text),
    logger: { warn() {} },
  })
  watcher.start()
  store.content = [
    '{"seq":1,"topic":"task.post","style":"jarvis","text":"tarefa um"}',
    '{"seq":2,"topic":"task.complete","style":"jarvis","text":"tarefa dois"}',
    '{"seq":3,"topic":"sdd.spec.verified","style":"jarvis","ok":true,"text":"spec três"}',
    '{"seq":4,"topic":"sdd.spec.verified","style":"jarvis","ok":false,"text":"spec quatro"}',
    '{"seq":5,"topic":"autonomous.executor_failed","style":"jarvis","critical":true,"text":"crítico cinco"}',
    '{"seq":6,"topic":"memory.query","style":"jarvis","text":"rotina seis"}',
  ]
  timers.tick()
  assert.equal(spoken.length, 6)

  const counts = watcher.turnCounts()
  assert.equal(counts.get("task.post"), 1)
  assert.equal(counts.get("task.complete"), 1)
  assert.equal(counts.get("sdd.spec.verified:ok"), 1)
  assert.equal(counts.get("sdd.spec.verified:failed"), 1)
  assert.equal(counts.get("autonomous.executor_failed"), 1)
  assert.equal(counts.get("critical"), 1)
  assert.equal(counts.get("memory.query"), 1)

  watcher.resetTurn()
  assert.equal(watcher.turnCounts().size, 0)
})

function makeCountingWatcher(counts) {
  return () => ({
    start() {},
    stop() {},
    resetTurn() {},
    turnCounts() {
      return new Map(Object.entries(counts))
    },
  })
}

test("C4 jarvis turn briefing after consolidated final", async () => {
  const speaker = makeSpeaker()
  const context = makeContext()
  const plugin = createVoicePlugin({
    speak: speaker.speak,
    logger: { warn() {} },
    coreProgressFactory: makeCountingWatcher({
      "task.post": 2,
      "task.complete": 1,
      "sdd.spec.verified:ok": 1,
      "critical": 1,
    }),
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
  await speaker.waitFor(5)
  cleanup()

  const texts = speaker.calls.map((call) => call.text)
  assert.equal(texts.length, 5)
  assert.ok(texts[2].startsWith("Consolidado final"))
  assert.equal(
    texts[3],
    briefingBalanceText({ tasks: 3, done: 1, specs: 1, failed: 0 }),
  )
  assert.equal(texts[3], "Resumo da rodada: 3 tarefas movimentadas, 1 concluída, 1 especificação verificada.")
  assert.equal(texts[4], JARVIS_ATTENTION_CUES[0](1))
  assert.equal(texts[4], "Um ponto exige a sua atenção.")

  // Reprovração conta como atenção mesmo sem tópico crítico.
  const speaker2 = makeSpeaker()
  const context2 = makeContext()
  const plugin2 = createVoicePlugin({
    speak: speaker2.speak,
    logger: { warn() {} },
    coreProgressFactory: makeCountingWatcher({
      "sdd.spec.verified:failed": 1,
    }),
  })
  const cleanup2 = await plugin2.setup(context2)
  await context2.emit("session.execution.started", { sessionID: "s1" })
  await context2.emit("session.text.ended", {
    sessionID: "s1",
    assistantMessageID: "m1",
    ordinal: 0,
    text: "resposta final",
  })
  await context2.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await speaker2.waitFor(5)
  cleanup2()

  const texts2 = speaker2.calls.map((call) => call.text)
  assert.equal(texts2.length, 5)
  assert.equal(
    texts2[3],
    briefingBalanceText({ tasks: 0, done: 0, specs: 0, failed: 1 }),
  )
  assert.equal(texts2[4], JARVIS_ATTENTION_CUES[0](1))

  // Determinismo: um plugin novo com os mesmos contadores reproduz as
  // mesmas linhas (rotação reinicia em zero).
  const speaker3 = makeSpeaker()
  const context3 = makeContext()
  const plugin3 = createVoicePlugin({
    speak: speaker3.speak,
    logger: { warn() {} },
    coreProgressFactory: makeCountingWatcher({
      "task.post": 2,
      "task.complete": 1,
      "sdd.spec.verified:ok": 1,
      "critical": 1,
    }),
  })
  const cleanup3 = await plugin3.setup(context3)
  await context3.emit("session.execution.started", { sessionID: "s1" })
  await context3.emit("session.text.ended", {
    sessionID: "s1",
    assistantMessageID: "m1",
    ordinal: 0,
    text: "resposta final",
  })
  await context3.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await speaker3.waitFor(5)
  cleanup3()
  const texts3 = speaker3.calls.map((call) => call.text)
  assert.deepEqual(texts3.slice(1), texts.slice(1))
})

test("C5 discreta silence and no activity silence", async () => {
  // Discreta: nenhuma linha de briefing, sequência canônica intacta.
  const discreetSpeaker = makeSpeaker()
  const discreetContext = makeContext()
  discreetContext.options.voiceStyle = "discreta"
  const discreetPlugin = createVoicePlugin({
    speak: discreetSpeaker.speak,
    logger: { warn() {} },
    coreProgressFactory: makeCountingWatcher({
      "task.post": 1,
      "critical": 1,
    }),
  })
  const discreetCleanup = await discreetPlugin.setup(discreetContext)
  await discreetContext.emit("session.execution.started", { sessionID: "s1" })
  await discreetContext.emit("session.text.ended", {
    sessionID: "s1",
    assistantMessageID: "m1",
    ordinal: 0,
    text: "resposta final",
  })
  await discreetContext.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await discreetSpeaker.waitFor(3)
  discreetCleanup()
  const discreetTexts = discreetSpeaker.calls.map((call) => call.text)
  assert.equal(discreetTexts.length, 3)
  assert.equal(discreetTexts[0], GREETING)
  assert.equal(discreetTexts[1], START_STATUS)
  assert.ok(discreetTexts[2].startsWith("Consolidado final"))
  assert.ok(!discreetTexts.some((text) => text.includes("Resumo da rodada")))

  // JARVIS sem atividade narrada: silêncio (nenhuma linha de briefing).
  const emptySpeaker = makeSpeaker()
  const emptyContext = makeContext()
  const emptyPlugin = createVoicePlugin({
    speak: emptySpeaker.speak,
    logger: { warn() {} },
    coreProgressFactory: makeCountingWatcher({}),
  })
  const emptyCleanup = await emptyPlugin.setup(emptyContext)
  await emptyContext.emit("session.execution.started", { sessionID: "s1" })
  await emptyContext.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await emptySpeaker.waitFor(3)
  emptyCleanup()
  const emptyTexts = emptySpeaker.calls.map((call) => call.text)
  assert.equal(emptyTexts.length, 3)
  assert.ok(JARVIS_CUE_POOLS.empty.includes(emptyTexts[2])) // sem texto final, sem briefing

  // Pluralização e contagem de atenção > 1.
  const pluralSpeaker = makeSpeaker()
  const pluralContext = makeContext()
  const pluralPlugin = createVoicePlugin({
    speak: pluralSpeaker.speak,
    logger: { warn() {} },
    coreProgressFactory: makeCountingWatcher({
      "task.post": 1,
      "task.complete": 2,
      "critical": 3,
    }),
  })
  const pluralCleanup = await pluralPlugin.setup(pluralContext)
  await pluralContext.emit("session.execution.started", { sessionID: "s1" })
  await pluralContext.emit("session.text.ended", {
    sessionID: "s1",
    assistantMessageID: "m1",
    ordinal: 0,
    text: "resposta final",
  })
  await pluralContext.emit("session.status", { sessionID: "s1", status: { type: "idle" } })
  await pluralSpeaker.waitFor(5)
  pluralCleanup()
  const pluralTexts = pluralSpeaker.calls.map((call) => call.text)
  assert.equal(
    pluralTexts[3],
    briefingBalanceText({ tasks: 3, done: 2, specs: 0, failed: 0 }),
  )
  assert.equal(
    pluralTexts[3],
    "Resumo da rodada: 3 tarefas movimentadas, 2 concluídas.",
  )
  assert.equal(pluralTexts[4], JARVIS_ATTENTION_CUES[0](3))
  assert.equal(pluralTexts[4], "3 pontos exigem a sua atenção.")
})
