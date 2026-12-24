AgentComponents.AgentHeader = {
  template: '#agent-header-tmpl',
  setup() {
    const store = AgentStore
    const catalog = Vue.ref({ active: null })
    const open = Vue.ref(false)
    const settingsOpen = Vue.ref(false)
    const switchError = Vue.ref(null)
    const exportError = Vue.ref(null)
    const exporting = Vue.ref(false)
    const projectError = Vue.ref(null)

    const noProviders = Vue.computed(() => {
      const c = catalog.value
      return c.catalog && Object.keys(c.catalog).length === 0
    })

    const providerList = Vue.computed(() => catalog.value.catalog || {})

    const activePlugin = Vue.computed(() =>
      store.plugins.find(p => p.id === store.extensionView) || null)
    const activeExtension = Vue.computed(() => {
      if (activePlugin.value) return { id: activePlugin.value.id, label: activePlugin.value.label }
      const ext = typeof PIE_EXTENSION_BY_ID !== 'undefined' ? PIE_EXTENSION_BY_ID[store.extensionView] : null
      return { id: store.extensionView, label: ext ? ext.label : store.extensionView }
    })

    const dismissedNotices = Vue.ref({})
    const pluginNotices = Vue.computed(() => {
      const out = []
      const add = (id, label, msg) => {
        const text = String(msg || 'Failed')
        const key = id + ':' + text
        if (!dismissedNotices.value[key]) out.push({ key, label, msg: text })
      }
      if (store.pluginError.discovery) add('discovery', 'Plugin discovery', store.pluginError.discovery)
      for (const p of store.plugins) {
        if (store.pluginStatus[p.id] === 'error') add(p.id, p.label, store.pluginError[p.id])
      }
      if (store.pluginError['stop-all']) add('stop-all', 'Plugins', store.pluginError['stop-all'])
      return out
    })

    function dismissNotice(n) {
      dismissedNotices.value = { ...dismissedNotices.value, [n.key]: true }
    }

    function pluginAction(plugin) {
      return store.pluginStatus[plugin.id] === 'stopped'
        ? store.startPlugin(plugin)
        : store.restartPlugin(plugin)
    }

    const canChange = Vue.computed(() => !store.sessionActive && !store.isBusy)

    function toggle() { if (canChange.value) { settingsOpen.value = false; open.value = !open.value } }

    function toggleSettings() { open.value = false; settingsOpen.value = !settingsOpen.value }

    function toggleFileMode() {
      exportError.value = null
      store.toggleFileSelectMode()
    }

    function isActive(name, model) {
      const a = catalog.value.active
      return a && a.provider === name && a.model === model
    }

    async function switchModel(provider, model) {
      switchError.value = null
      try {
        const res = await fetch('/api/switch-provider', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ provider, model })
        })
        if (!res.ok) { const d = await res.json(); throw new Error(d.detail) }
        const data = await res.json()
        catalog.value.active = data.active
        if (data.context_window) store.contextWindow = data.context_window
        open.value = false
      } catch (e) { switchError.value = e.message }
    }

    async function addProject() {
      projectError.value = null
      const path = window.prompt('Project folder (absolute path):', '/home/')
      if (!path || !path.trim()) return
      try {
        const res = await fetch('/api/projects', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ path: path.trim() }),
        })
        const data = await res.json().catch(() => ({}))
        if (!res.ok) throw new Error(data.detail || 'Add project failed')
        store.projectsVersion++
        settingsOpen.value = false
      } catch (e) {
        projectError.value = String(e.message || e)
      }
    }

    async function exportFiles() {
      exportError.value = null
      exporting.value = true
      try {
        await store.exportSelectedFiles()
        settingsOpen.value = false
      } catch (e) {
        exportError.value = String(e.message || e)
      } finally {
        exporting.value = false
      }
    }

    Vue.onMounted(async () => {
      try {
        const res = await fetch('/api/providers')
        catalog.value = await res.json()
      } catch (_) {}
    })

    function closeDropdown(e) {
      if (open.value && !e.target.closest('.model-menu')) open.value = false
      if (settingsOpen.value && !e.target.closest('.settings-menu')) settingsOpen.value = false
    }
    if (typeof document !== 'undefined') {
      document.addEventListener('mousedown', closeDropdown)
      Vue.onBeforeUnmount(() => document.removeEventListener('mousedown', closeDropdown))
    }

    return { store, catalog, open, settingsOpen, switchError, noProviders, providerList, canChange, activePlugin, activeExtension, pluginNotices, dismissNotice, pluginAction, toggle, toggleSettings, toggleFileMode, addProject, projectError, isActive, switchModel, exportFiles, exportError, exporting }
  }
}
