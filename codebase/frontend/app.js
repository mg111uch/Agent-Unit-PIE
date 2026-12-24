const AgentComponents = {}

const scripts = [
  'extensions.js',
  'components/Markdown.js',
  'components/AgentHeader.js',
  'components/ExtensionBar.js',
  'components/ExtensionFrame.js',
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
  const done = () => {
    loaded++
    if (loaded === scripts.length) mountApp()
  }
  s.onload = done
  s.onerror = () => { console.error('[app] failed to load', src); done() }
  document.body.appendChild(s)
})

async function mountApp() {
  // Mount the shell immediately; plugin discovery hydrates statuses afterwards.
  try {
    const app = Vue.createApp({
      setup() {
        return {
          store: AgentStore,
          builtinViews: PIE_BUILTIN_EXTENSIONS.filter(e => e.url),
        }
      }
    })
    Object.entries(AgentComponents).forEach(([name, comp]) => app.component(name, comp))
    app.mount('#app')
  } catch (e) {
    console.error('[app] mount failed:', e)
    return
  }
  AgentStore.loadPlugins()
}
