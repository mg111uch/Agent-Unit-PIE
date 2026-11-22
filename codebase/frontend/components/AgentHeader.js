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
    if (typeof document !== 'undefined') document.addEventListener('mousedown', closeDropdown)

    return { store, catalog, open, settingsOpen, switchError, noProviders, providerList, canChange, toggle, toggleSettings, toggleFileMode, addProject, projectError, isActive, switchModel, exportFiles, exportError, exporting }
  }
}
