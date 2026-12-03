import test from "node:test"
import assert from "node:assert/strict"

import {
  createCoreProgressWatcher,
  defaultCoreProgressPath,
} from "../integrations/opencode_voice_tui/core-progress.js"
import { createVoicePlugin } from "../integrations/opencode_voice_tui/tui.js"

function makeTimers() {
  let callback = null
  let cleared = false
  return {
    set(cb) {
      callback = cb
      cleared = false
      return { unref() {} }
    },
    clear() {
      cleared = true
      callback = null
    },
    get active() {
      return callback !== null
    },
    tick() {
      if (callback) callback()
    },
    get wasCleared() {
      return cleared
    },
  }
}

function makeStore() {
  let content = null
  return {
    set(lines) {
      content = lines
    },
    remove() {
      content = null
    },
    exists() {
      return content !== null
    },
    readLines() {
      if (content === null) throw new Error("arquivo ausente")
      return [...content]
    },
  }
}

function makeClock() {
  const state = { value: 0 }
  return {
    now() {
      return state.value
    },
    advance(ms) {
      state.value += ms
    },
  }
}

function record(queue) {
  return (text) => queue.push(text)
}

test("C5 core progress applies cooldown, per-turn cap, and truncation", () => {
  const store = makeStore()
  const timers = makeTimers()
  const clock = makeClock()
  const spoken = []
  const watcher = createCoreProgressWatcher({
    path: "/state/voice-core-progress.jsonl",
    minIntervalMs: 8000,
    maxPerTurn: 2,
    maxChars: 10,
    exists: store.exists,
    readLines: store.readLines,
    setTimer: timers.set,
    clearTimer: timers.clear,
    now: clock.now,
    enqueue: record(spoken),
    logger: { warn() {} },
  })

  watcher.start()
  store.set(['{"seq":1,"topic":"task.post","text":"primeira"}'])
  timers.tick()
  assert.deepEqual(spoken, ["primeira"])
  assert.equal(watcher.status().linesThisTurn, 1)

  // Dentro do cooldown: linhas novas são descartadas, sem falar.
  store.set([
    '{"seq":1,"topic":"task.post","text":"primeira"}',
    '{"seq":2,"topic":"memory.query","text":"segunda"}',
    '{"seq":3,"topic":"task.cfp","text":"terceira"}',
  ])
  clock.advance(2000)
  timers.tick()
  assert.deepEqual(spoken, ["primeira"])

  // Após o cooldown, a linha seguinte é falada.
  store.set([
    '{"seq":1,"topic":"task.post","text":"primeira"}',
    '{"seq":2,"topic":"memory.query","text":"segunda"}',
    '{"seq":3,"topic":"task.cfp","text":"terceira"}',
    '{"seq":4,"topic":"task.complete","text":"quarta"}',
  ])
  clock.advance(9000)
  timers.tick()
  assert.deepEqual(spoken, ["primeira", "quarta"])
  assert.equal(watcher.status().linesThisTurn, 2)

  // Teto por turno: quinta linha é descartada (linhas bloqueadas por
  // cooldown/teto não são recuperadas depois).
  store.set([
    '{"seq":1,"topic":"task.post","text":"primeira"}',
    '{"seq":2,"topic":"memory.query","text":"segunda"}',
    '{"seq":3,"topic":"task.cfp","text":"terceira"}',
    '{"seq":4,"topic":"task.complete","text":"quarta"}',
    '{"seq":5,"topic":"task.assigned","text":"quinta"}',
  ])
  clock.advance(9000)
  timers.tick()
  assert.deepEqual(spoken, ["primeira", "quarta"])

  watcher.resetTurn()
  store.set([
    '{"seq":1,"topic":"task.post","text":"primeira"}',
    '{"seq":2,"topic":"memory.query","text":"segunda"}',
    '{"seq":3,"topic":"task.cfp","text":"terceira"}',
    '{"seq":4,"topic":"task.complete","text":"quarta"}',
    '{"seq":5,"topic":"task.assigned","text":"quinta"}',
    '{"seq":6,"topic":"task.post","text":"sexta"}',
  ])
  clock.advance(9000)
  timers.tick()
  assert.deepEqual(spoken, ["primeira", "quarta", "sexta"])
  assert.equal(watcher.status().linesThisTurn, 1)

  // Truncamento em 10 caracteres + reticências.
  watcher.resetTurn()
  store.set([
    '{"seq":1,"topic":"task.post","text":"primeira"}',
    '{"seq":2,"topic":"memory.query","text":"segunda"}',
    '{"seq":3,"topic":"task.cfp","text":"terceira"}',
    '{"seq":4,"topic":"task.complete","text":"quarta"}',
    '{"seq":5,"topic":"task.assigned","text":"quinta"}',
    '{"seq":6,"topic":"task.post","text":"sexta"}',
    '{"seq":7,"topic":"task.post","text":"esta frase é bem mais longa que dez caracteres"}',
  ])
  clock.advance(9000)
  timers.tick()
  const last = spoken.at(-1)
  assert.ok(last.endsWith("…"))
  assert.ok(Array.from(last).length <= 11)
})

test("C6 core progress is silent on missing file, skips malformed, survives restarts, stops on dispose", () => {
  const store = makeStore()
  const timers = makeTimers()
  const clock = makeClock()
  const spoken = []
  const warnings = []
  const watcher = createCoreProgressWatcher({
    path: "/state/voice-core-progress.jsonl",
    exists: store.exists,
    readLines: store.readLines,
    setTimer: timers.set,
    clearTimer: timers.clear,
    now: clock.now,
    enqueue: record(spoken),
    logger: { warn: (message) => warnings.push(message) },
  })

  watcher.start()
  timers.tick()
  assert.deepEqual(spoken, [])
  assert.equal(watcher.status().stopped, false)

  store.set([
    "linha inválida",
    '{"seq":1,"topic":"task.post","text":"olá"}',
    "",
    '{"seq":2,"text":"sem tópico"}',
  ])
  timers.tick()
  assert.deepEqual(spoken, ["olá"])

  // Linha anexada depois do cooldown é falada normalmente.
  clock.advance(9000)
  store.set([
    "linha inválida",
    '{"seq":1,"topic":"task.post","text":"olá"}',
    "",
    '{"seq":2,"text":"sem tópico"}',
    '{"seq":3,"topic":"memory.query","text":"segunda"}',
  ])
  timers.tick()
  assert.deepEqual(spoken, ["olá", "segunda"])

  // Recomeço do arquivo (ex.: novo processo do narrador): reinicia a leitura.
  store.remove()
  timers.tick()
  store.set(['{"seq":1,"topic":"task.post","text":"reiniciou"}'])
  clock.advance(9000)
  timers.tick()
  assert.deepEqual(spoken, ["olá", "segunda", "reiniciou"])

  watcher.stop()
  assert.equal(timers.wasCleared, true)
  assert.equal(watcher.status().stopped, true)
  store.set([
    '{"seq":1,"topic":"task.post","text":"reiniciou"}',
    '{"seq":2,"topic":"task.post","text":"depois do dispose"}',
  ])
  timers.tick()
  assert.deepEqual(spoken, ["olá", "segunda", "reiniciou"])
})

test("C6b core progress disabled never polls", () => {
  const store = makeStore()
  const timers = makeTimers()
  const spoken = []
  const watcher = createCoreProgressWatcher({
    path: "/state/voice-core-progress.jsonl",
    enabled: false,
    exists: store.exists,
    readLines: store.readLines,
    setTimer: timers.set,
    clearTimer: timers.clear,
    now: () => 0,
    enqueue: record(spoken),
    logger: { warn() {} },
  })
  watcher.start()
  assert.equal(timers.active, false)
  store.set(['{"seq":1,"topic":"task.post","text":"nunca"}'])
  timers.tick()
  assert.deepEqual(spoken, [])
})

test("C6c default progress path resolves override and state home", () => {
  const override = defaultCoreProgressPath({ OPENCODE_VOICE_CORE_PROGRESS: "/tmp/custom.jsonl" })
  assert.equal(override, "/tmp/custom.jsonl")
  const stateHome = defaultCoreProgressPath({
    XDG_STATE_HOME: "/home/teste/.state",
    HOME: "/home/teste",
  })
  assert.equal(
    stateHome,
    "/home/teste/.state/opencode-ecosystem-core/voice-core-progress.jsonl",
  )
})

function makeV2Context(options = {}) {
  const listeners = new Set()
  let route = { type: "session", sessionID: "s1" }
  return {
    options,
    data: {
      listen(handler) {
        listeners.add(handler)
        return () => listeners.delete(handler)
      },
    },
    ui: { router: { current: () => route } },
    listeners,
  }
}

test("C7 core progress default enabled with opt-out and safe fallbacks", async () => {
  const seen = []
  const factory = (settings) => {
    seen.push(settings)
    return { start() {}, stop() {}, resetTurn() {} }
  }
  const plugin = createVoicePlugin({
    speak: async () => {},
    logger: { warn() {} },
    coreProgressFactory: factory,
  })
  const context = makeV2Context({
    python: "/venv/bin/python",
    bridge: "/project/bridge.py",
    projectRoot: "/project",
  })
  const cleanup = await plugin.setup(context)
  assert.equal(seen.length, 1)
  assert.equal(seen[0].enabled, true)
  assert.equal(typeof seen[0].path, "string")
  assert.ok(seen[0].path.length > 0)
  assert.equal(seen[0].minIntervalMs, 8000)
  assert.equal(seen[0].maxPerTurn, 5)
  assert.equal(seen[0].maxChars, 200)
  assert.equal(seen[0].pollIntervalMs, 2000)
  cleanup()

  const offContext = makeV2Context({
    python: "/venv/bin/python",
    bridge: "/project/bridge.py",
    projectRoot: "/project",
    coreProgress: { enabled: false },
  })
  const offCleanup = await plugin.setup(offContext)
  assert.equal(seen.length, 1) // fábrica não invocada com narração desligada
  offCleanup()

  const invalidContext = makeV2Context({
    python: "/venv/bin/python",
    bridge: "/project/bridge.py",
    projectRoot: "/project",
    coreProgress: {
      enabled: true,
      minIntervalMs: "ruim",
      maxPerTurn: 0,
      maxChars: 3,
      pollIntervalMs: 100,
    },
  })
  const invalidCleanup = await plugin.setup(invalidContext)
  assert.equal(seen.length, 2)
  assert.equal(seen[1].minIntervalMs, 8000)
  assert.equal(seen[1].maxPerTurn, 5)
  assert.equal(seen[1].maxChars, 200)
  assert.equal(seen[1].pollIntervalMs, 2000)
  invalidCleanup()
})
