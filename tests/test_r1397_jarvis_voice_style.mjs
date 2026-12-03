import test from "node:test"
import assert from "node:assert/strict"

import {
  createCoreProgressWatcher,
} from "../integrations/opencode_voice_tui/core-progress.js"
import {
  createVoicePlugin,
  GREETING,
  JARVIS_CUE_POOLS,
  START_STATUS,
  FAILURE_STATUS,
  INTERRUPTED_STATUS,
  RETRY_STATUS,
  EMPTY_STATUS,
  timeAwareGreeting,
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

test("C3 time aware greeting", () => {
  assert.equal(
    timeAwareGreeting(new Date(2026, 3, 10, 8, 30)),
    "Bom dia, professor Marcelo Claro!",
  )
  assert.equal(
    timeAwareGreeting(new Date(2026, 3, 10, 14, 0)),
    "Boa tarde, professor Marcelo Claro!",
  )
  assert.equal(
    timeAwareGreeting(new Date(2026, 3, 10, 21, 0)),
    "Boa noite, professor Marcelo Claro!",
  )
  // Fronteiras: 5h é dia; 12h é tarde; 18h é noite.
  assert.equal(
    timeAwareGreeting(new Date(2026, 3, 10, 5, 0)),
    "Bom dia, professor Marcelo Claro!",
  )
  assert.equal(
    timeAwareGreeting(new Date(2026, 3, 10, 12, 0)),
    "Boa tarde, professor Marcelo Claro!",
  )
  assert.equal(
    timeAwareGreeting(new Date(2026, 3, 10, 18, 0)),
    "Boa noite, professor Marcelo Claro!",
  )
})

async function runSequence(plugin, context, events) {
  const cleanup = await plugin.setup(context)
  for (const [type, data] of events) {
    await context.emit(type, data)
    // SPEC-935-R1401 (M1): um turno novo descarta a fila obsoleta; deixar
    // cada anúncio falar antes do próximo evento preserva a sequência e a
    // rotação determinística esperadas sem abrandar o M1.
    await new Promise((resolve) => setImmediate(resolve))
  }
  return cleanup
}

const JARVIS_SEQUENCE = [
  ["session.execution.started", { sessionID: "s1" }],
  ["session.execution.failed", { sessionID: "s1", error: { name: "Error" } }],
  ["session.execution.started", { sessionID: "s1" }],
  ["session.execution.interrupted", { sessionID: "s1" }],
  ["session.execution.started", { sessionID: "s1" }],
  ["session.retry.scheduled", { sessionID: "s1" }],
  ["session.status", { sessionID: "s1", status: { type: "idle" } }],
]

test("C4 varied cues and discreta canon", async () => {
  // JARVIS (padrão): saudação temporal, pistas variadas por rotação e
  // nenhuma pista canônica do modo discreto.
  const speaker = makeSpeaker()
  const context = makeContext()
  const plugin = createVoicePlugin({
    speak: speaker.speak,
    logger: { warn() {} },
    coreProgressFactory: NOOP_WATCHER,
  })
  const cleanup = await runSequence(plugin, context, JARVIS_SEQUENCE)
  await speaker.waitFor(8)
  cleanup()

  const texts = speaker.calls.map((call) => call.text)
  assert.equal(texts.length, 8)
  assert.match(texts[0], /^(Bom dia|Boa tarde|Boa noite), professor Marcelo Claro!$/)
  assert.notEqual(texts[0], GREETING)

  const startCues = texts.filter((text) => JARVIS_CUE_POOLS.start.includes(text))
  assert.deepEqual(startCues, [
    JARVIS_CUE_POOLS.start[0],
    JARVIS_CUE_POOLS.start[1],
    JARVIS_CUE_POOLS.start[2],
  ])
  assert.ok(JARVIS_CUE_POOLS.failure.includes(texts[2]))
  assert.ok(JARVIS_CUE_POOLS.interrupted.includes(texts[4]))
  assert.ok(JARVIS_CUE_POOLS.retry.includes(texts[6]))
  assert.ok(JARVIS_CUE_POOLS.empty.includes(texts[7]))

  for (const canonical of [START_STATUS, FAILURE_STATUS, INTERRUPTED_STATUS, RETRY_STATUS, EMPTY_STATUS]) {
    assert.ok(!texts.includes(canonical), `JARVIS não deve usar a pista canônica: ${canonical}`)
  }

  // Determinismo: um segundo plugin com a mesma sequência produz as mesmas
  // pistas (excluindo a saudação, que depende do relógio).
  const speaker2 = makeSpeaker()
  const context2 = makeContext()
  const plugin2 = createVoicePlugin({
    speak: speaker2.speak,
    logger: { warn() {} },
    coreProgressFactory: NOOP_WATCHER,
  })
  const cleanup2 = await runSequence(plugin2, context2, JARVIS_SEQUENCE)
  await speaker2.waitFor(8)
  cleanup2()
  const texts2 = speaker2.calls.map((call) => call.text)
  assert.deepEqual(texts2.slice(1), texts.slice(1))

  // Discreta: textos canônicos exatos, sem nenhuma pista JARVIS.
  const discreetSpeaker = makeSpeaker()
  const discreetContext = makeContext()
  discreetContext.options.voiceStyle = "discreta"
  const discreetPlugin = createVoicePlugin({
    speak: discreetSpeaker.speak,
    logger: { warn() {} },
    coreProgressFactory: NOOP_WATCHER,
  })
  const discreetCleanup = await runSequence(discreetPlugin, discreetContext, JARVIS_SEQUENCE)
  await discreetSpeaker.waitFor(8)
  discreetCleanup()

  const discreetTexts = discreetSpeaker.calls.map((call) => call.text)
  assert.deepEqual(discreetTexts, [
    GREETING,
    START_STATUS,
    FAILURE_STATUS,
    START_STATUS,
    INTERRUPTED_STATUS,
    START_STATUS,
    RETRY_STATUS,
    EMPTY_STATUS,
  ])
  for (const pool of Object.values(JARVIS_CUE_POOLS)) {
    for (const cue of pool) assert.ok(!discreetTexts.includes(cue))
  }
})

test("C5 default style and safe fallback", async () => {
  const cases = [
    { voiceStyle: undefined, exact: null, pattern: /^(Bom dia|Boa tarde|Boa noite), professor Marcelo Claro!$/ },
    { voiceStyle: "discreta", exact: GREETING, pattern: null },
    { voiceStyle: "jarbas", exact: null, pattern: /^(Bom dia|Boa tarde|Boa noite), professor Marcelo Claro!$/ },
    { voiceStyle: 42, exact: null, pattern: /^(Bom dia|Boa tarde|Boa noite), professor Marcelo Claro!$/ },
  ]
  for (const entry of cases) {
    const speaker = makeSpeaker()
    const context = makeContext()
    if (entry.voiceStyle !== undefined) context.options.voiceStyle = entry.voiceStyle
    const plugin = createVoicePlugin({
      speak: speaker.speak,
      logger: { warn() {} },
      coreProgressFactory: NOOP_WATCHER,
    })
    const cleanup = await plugin.setup(context)
    await speaker.waitFor(1)
    cleanup()
    const text = speaker.calls[0].text
    if (entry.exact) assert.equal(text, entry.exact)
    else assert.match(text, entry.pattern)
  }
})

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

test("C5b core watcher style filter", () => {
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
    styleFilter: "discreta",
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
    '{"seq":1,"topic":"task.post","style":"jarvis","text":"Nova tarefa publicada."}',
    '{"seq":2,"topic":"task.post","style":"discreta","text":"O orquestrador publicou uma tarefa."}',
    '{"seq":3,"topic":"memory.query","text":"linha legada sem estilo"}',
  ]
  timers.tick()
  assert.deepEqual(spoken, [
    "O orquestrador publicou uma tarefa.",
    "linha legada sem estilo",
  ])

  const spokenAll = []
  const watcherAll = createCoreProgressWatcher({
    path: "/state/voice-core-progress.jsonl",
    minIntervalMs: 0,
    exists: store.exists,
    readLines: store.readLines,
    setTimer: timers.set,
    clearTimer: timers.clear,
    now: () => 0,
    enqueue: (text) => spokenAll.push(text),
    logger: { warn() {} },
  })
  watcherAll.start()
  timers.tick()
  assert.equal(spokenAll.length, 3)
})
