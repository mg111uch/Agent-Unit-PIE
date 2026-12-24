// Shared iframe host for built-in and plugin extensions: sandbox, loading,
// timeout/error + retry, and idle unload when another view is active.
AgentComponents.ExtensionFrame = {
  template: `<div class="relative w-full h-full min-h-0">
    <iframe v-if="loaded" :key="nonce" :src="url" :title="title" :sandbox="sandbox"
      class="w-full h-full border-0 transition-opacity"
      :class="ready ? 'opacity-100' : 'opacity-0'" @load="onLoad"></iframe>
    <div v-if="!ready && !error" class="absolute inset-0 flex items-center justify-center text-xs text-zinc-600">
      Loading {{ title }}…
    </div>
    <div v-if="error" class="absolute inset-0 z-10 flex flex-col items-center justify-center gap-2 bg-zinc-950/95 px-4 text-center">
      <span class="text-sm text-red-400">{{ title }} failed to load</span>
      <span class="text-xs text-zinc-500">{{ error }}</span>
      <button type="button" @click="retry"
        class="text-xs px-3 py-1 rounded border border-zinc-700 text-zinc-300 hover:bg-zinc-800">↻ Retry</button>
    </div>
  </div>`,
  props: {
    id: { type: String, required: true },
    url: { type: String, required: true },
    title: { type: String, default: 'Extension' },
    active: { type: Boolean, default: false },
    sandbox: {
      type: String,
      default: 'allow-scripts allow-same-origin allow-forms allow-popups allow-downloads allow-modals',
    },
  },
  setup(props) {
    const loaded = Vue.ref(false)
    const ready = Vue.ref(false)
    const error = Vue.ref(null)
    const nonce = Vue.ref(0)
    const LOAD_TIMEOUT_MS = 15000
    const IDLE_UNLOAD_MS = 60000
    let loadTimer = null
    let idleTimer = null

    function clearLoadTimer() { if (loadTimer) { clearTimeout(loadTimer); loadTimer = null } }
    function clearIdleTimer() { if (idleTimer) { clearTimeout(idleTimer); idleTimer = null } }
    function armLoadTimeout() {
      clearLoadTimer()
      loadTimer = setTimeout(() => {
        if (!ready.value) error.value = `Timed out after ${LOAD_TIMEOUT_MS / 1000}s`
      }, LOAD_TIMEOUT_MS)
    }
    function mountFrame() {
      clearLoadTimer()
      clearIdleTimer()
      ready.value = false
      error.value = null
      loaded.value = true
      nonce.value++
      armLoadTimeout()
    }
    function unload() {
      clearLoadTimer()
      clearIdleTimer()
      loaded.value = false
      ready.value = false
      error.value = null
    }
    function onLoad() {
      clearLoadTimer()
      error.value = null
      ready.value = true
    }
    function retry() {
      ready.value = false
      error.value = null
      if (!loaded.value) { mountFrame(); return }
      nonce.value++
      armLoadTimeout()
    }
    function onActiveChange(active) {
      if (active) {
        clearIdleTimer()
        if (!loaded.value) mountFrame()
      } else if (loaded.value) {
        clearIdleTimer()
        idleTimer = setTimeout(() => { if (!props.active) unload() }, IDLE_UNLOAD_MS)
      }
    }
    Vue.watch(() => props.active, onActiveChange)
    Vue.onMounted(() => { if (props.active) mountFrame() })
    Vue.onBeforeUnmount(() => { clearLoadTimer(); clearIdleTimer() })

    return { loaded, ready, error, nonce, sandbox: props.sandbox, onLoad, retry }
  },
}
