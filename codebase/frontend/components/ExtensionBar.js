// Left activity bar. Built-in extensions come from the shared registry;
// extension plugins are discovered from /api/plugins.
AgentComponents.ExtensionBar = {
  template: '#extension-bar-tmpl',
  setup() {
    const store = AgentStore
    const items = Vue.computed(() => [
      ...PIE_BUILTIN_EXTENSIONS,
      ...store.plugins.map(p => ({ ...p, plugin: true })),
    ])

    function trustedFrame(source) {
      if (!source) return false
      return [...document.querySelectorAll('iframe')].some(f => f.contentWindow === source)
    }
    function allowedView(view) {
      if (typeof view !== 'string' || !view) return false
      if (PIE_EXTENSION_BY_ID[view]) return true
      const plugin = store.plugins.find(p => p.id === view)
      return !!(plugin && store.pluginIsEnabled(view))
    }
    // Embedded views (twin iframe) can ask the shell to switch views.
    function onMessage(e) {
      if (!trustedFrame(e.source)) return
      const data = e.data || {}
      if (data.type === 'pie:extension' && allowedView(data.view)) {
        store.setExtensionView(data.view)
      }
    }
    // Alt+Shift+P stops every plugin owned by this server (F-09).
    function onKeydown(e) {
      if (e.altKey && e.shiftKey && e.key.toLowerCase() === 'p') {
        e.preventDefault()
        store.stopAllPlugins()
      }
    }
    function toggleEnabled(ext) {
      if (ext.plugin) store.setPluginEnabled(ext.id, !store.pluginIsEnabled(ext.id))
    }
    Vue.onMounted(() => {
      window.addEventListener('message', onMessage)
      window.addEventListener('keydown', onKeydown)
    })
    Vue.onBeforeUnmount(() => {
      window.removeEventListener('message', onMessage)
      window.removeEventListener('keydown', onKeydown)
    })

    return { store, items, toggleEnabled }
  },
}
