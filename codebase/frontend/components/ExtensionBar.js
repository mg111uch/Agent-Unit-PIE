// Left activity bar. Built-in views are listed here; extension plugins are
// discovered from /api/plugins and appended (see frontend/plugins/*.json).
AgentComponents.ExtensionBar = {
  template: '#extension-bar-tmpl',
  setup() {
    const store = AgentStore
    const extensions = [
      {
        id: 'editor',
        label: 'Code editor',
        icon: 'M8 6l-5 6 5 6M16 6l5 6-5 6',
      },
      {
        id: 'twin',
        label: 'Sim twin',
        icon: 'M12 3a9 9 0 100 18 9 9 0 000-18zm0 0c2.5 2.4 4 5.4 4 9s-1.5 6.6-4 9m0-18c-2.5 2.4-4 5.4-4 9s1.5 6.6 4 9M3.5 9h17M3.5 15h17',
      },
      {
        id: 'approvals',
        label: 'Approval inbox',
        icon: 'M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4',
      },
      {
        id: 'paper',
        label: 'Paper league',
        icon: 'M3 3v18h18M7 15l4-5 3 3 5-7',
      },
    ]
    const items = Vue.computed(() => [
      ...extensions,
      ...store.plugins.map(p => ({ ...p, plugin: true })),
    ])

    // Embedded views (twin iframe) can ask the shell to switch views.
    function onMessage(e) {
      if (e.origin !== window.location.origin) return
      const data = e.data || {}
      if (data.type === 'pie:extension' && data.view) store.setExtensionView(data.view)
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
