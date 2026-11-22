const AgentComponents = {}

const scripts = [
  'components/Markdown.js',
  'components/AgentHeader.js',
  'components/ExtensionBar.js',
  'components/FileTree.js',
  'components/MarkdownPreview.js',
  'components/CodeEditor.js',
  'components/DbTable.js',
  'components/AgentChat.js',
  'components/AgentInput.js',
  'components/QuestionPanel.js',
]
let loaded = 0
scripts.forEach(src => {
  const s = document.createElement('script')
  s.src = src
  s.onload = () => {
    loaded++
    if (loaded === scripts.length) mountApp()
  }
  document.body.appendChild(s)
})

async function mountApp() {
  // Plugins are discovered from frontend/plugins/*.json via the server.
  try {
    const res = await fetch('/api/plugins')
    if (res.ok) AgentStore.plugins = (await res.json()).plugins || []
  } catch (e) {
    console.warn('[app] plugin discovery failed:', e)
  }
  try {
    const app = Vue.createApp({
      setup() {
        return { store: AgentStore }
      }
    })
    Object.entries(AgentComponents).forEach(([name, comp]) => app.component(name, comp))
    app.mount('#app')
  } catch (e) {
    console.error('[app] mount failed:', e)
  }
}
