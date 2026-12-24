const CM_MODE_BY_EXT = {
  py: 'python', pyw: 'python',
  js: 'javascript', mjs: 'javascript', cjs: 'javascript', jsx: 'javascript',
  ts: 'javascript', tsx: 'javascript',
  html: 'htmlmixed', htm: 'htmlmixed', vue: 'htmlmixed',
  css: 'css', scss: 'css', less: 'css',
  json: 'javascript', md: 'markdown', markdown: 'markdown',
  xml: 'xml', svg: 'xml', yaml: 'yaml', yml: 'yaml',
  sh: 'shell', bash: 'shell', zsh: 'shell',
  c: 'clike', h: 'clike', cpp: 'clike', cc: 'clike', hpp: 'clike',
  java: 'clike', go: 'clike', rs: 'clike', kt: 'clike',
  sql: 'sql',
}

function cmModeFor(path) {
  if (!path) return null
  const ext = path.split('.').pop().toLowerCase()
  return CM_MODE_BY_EXT[ext] || null
}

// Modes are fetched on demand; htmlmixed requires its dependencies first.
const CM_BASE = 'https://cdn.jsdelivr.net/npm/codemirror@5.65.16'
const CM_MODE_SCRIPTS = {
  python: ['mode/python/python.min.js'],
  javascript: ['mode/javascript/javascript.min.js'],
  xml: ['mode/xml/xml.min.js'],
  css: ['mode/css/css.min.js'],
  htmlmixed: [
    'mode/xml/xml.min.js',
    'mode/javascript/javascript.min.js',
    'mode/css/css.min.js',
    'mode/htmlmixed/htmlmixed.min.js',
  ],
  markdown: ['mode/markdown/markdown.min.js'],
  yaml: ['mode/yaml/yaml.min.js'],
  shell: ['mode/shell/shell.min.js'],
  clike: ['mode/clike/clike.min.js'],
  sql: ['mode/sql/sql.min.js'],
}
const cmModeLoads = new Map()
function loadCmScript(file) {
  if (cmModeLoads.has(file)) return cmModeLoads.get(file)
  const promise = new Promise((resolve, reject) => {
    const s = document.createElement('script')
    s.src = `${CM_BASE}/${file}`
    s.async = false
    s.dataset.cmMode = file
    s.onload = resolve
    s.onerror = () => {
      cmModeLoads.delete(file)
      s.remove()
      reject(new Error(`Could not load ${file.split('/').pop()}`))
    }
    document.head.appendChild(s)
  })
  cmModeLoads.set(file, promise)
  return promise
}
async function ensureCmMode(mode) {
  if (!mode || window.CodeMirror?.modes?.[mode]) return
  for (const file of CM_MODE_SCRIPTS[mode] || []) await loadCmScript(file)
}

// Markdown gets VS Code-like rich highlighting: separate spans for the
// markers (`#`, `**`, `>`) instead of one flat token per line.
function cmModeOption(path) {
  const mode = cmModeFor(path)
  if (mode === 'markdown') {
    return {
      name: 'markdown',
      highlightFormatting: true,
      // Lists use variable-2/-3/keyword by default, which colours the whole
      // bullet line. Give list text its own neutral token instead so only the
      // marker stays accented.
      tokenTypeOverrides: { list1: 'md-list-item', list2: 'md-list-item', list3: 'md-list-item' },
    }
  }
  return mode
}

// Keyed by path so a view survives closing/reopening a tab.
const viewMemory = new Map()

AgentComponents.CodeEditor = {
  template: '#code-editor-tmpl',
  setup() {
    const store = AgentStore
    const hostRef = Vue.ref(null)
    let cm = null
    let applying = false
    let suppressCapture = false
    let currentPath = null
    let restoreToken = 0
    let ro = null

    function activeTab() { return store.tabFor(store.activeFile) }

    // CodeMirror cannot scroll a hidden editor (clientHeight is zero), so
    // deferring the restore avoids clamping it to the top.
    function editorVisible() {
      return store.extensionView === 'editor' && !isDb.value && !showPreview.value &&
        !!hostRef.value && hostRef.value.clientHeight > 0
    }

    const isDb = Vue.computed(() => {
      const tab = activeTab()
      return !!(tab && tab.kind === 'db')
    })

    const isMarkdown = Vue.computed(() => !isDb.value && cmModeFor(store.activeFile) === 'markdown')
    const showPreview = Vue.computed(() => store.mdPreview && isMarkdown.value)
    const activeContent = Vue.computed(() => {
      const tab = activeTab()
      return tab && tab.kind !== 'db' ? tab.content : ''
    })

    function stashCurrent() {
      if (!cm || !currentPath) return
      const tab = store.tabFor(currentPath)
      if (!tab || tab.kind === 'db') return
      const val = cm.getValue()
      if (tab.content !== val) {
        tab.content = val
        tab.dirty = val !== tab.saved
      }
      captureView(currentPath)
    }

    function captureView(path, withCursor = true) {
      if (!cm || !path || !editorVisible()) return
      const prev = viewMemory.get(path) || {}
      const cur = withCursor ? cm.getCursor() : null
      const info = cm.getScrollInfo()
      viewMemory.set(path, {
        line: cur ? cur.line : (prev.line || 0),
        ch: cur ? cur.ch : (prev.ch || 0),
        left: info.left,
        top: info.top,
      })
    }

    function restoreView(path) {
      if (!cm || !path) return false
      const view = viewMemory.get(path)
      if (!view || !editorVisible()) return false
      const lastLine = Math.max(0, cm.lineCount() - 1)
      const line = Math.max(0, Math.min(view.line || 0, lastLine))
      const ch = Math.max(0, Math.min(view.ch || 0, cm.getLine(line).length))
      suppressCapture = true
      try {
        // Keep the cursor from scrolling itself into view over saved scroll.
        cm.setCursor({ line, ch }, { scroll: false })
        cm.scrollTo(view.left || 0, view.top || 0)
      } finally {
        suppressCapture = false
      }
      return true
    }

    function scheduleRestore(path) {
      if (!path) return
      const token = ++restoreToken
      let tries = 0
      const attempt = () => {
        if (token !== restoreToken || store.activeFile !== path) return
        if (!restoreView(path) && ++tries < 120) requestAnimationFrame(attempt)
      }
      requestAnimationFrame(attempt)
    }

    function applyMode(path) {
      if (!cm) return
      const mode = cmModeOption(path)
      if (!mode) { cm.setOption('mode', null); return }
      const name = typeof mode === 'string' ? mode : mode.name
      if (window.CodeMirror?.modes?.[name]) { cm.setOption('mode', mode); return }
      cm.setOption('mode', null)
      ensureCmMode(name).then(() => {
        if (!cm || currentPath !== path) return
        cm.setOption('mode', cmModeOption(path))
        cm.refresh()
      }).catch((e) => {
        if (!cm || currentPath !== path) return
        store.editorError = String(e.message || e)
      })
    }

    function create() {
      if (cm || !hostRef.value || !window.CodeMirror) return
      cm = window.CodeMirror(hostRef.value, {
        value: '',
        mode: null,
        lineNumbers: true,
        lineWrapping: !!store.wordWrap,
        indentUnit: 4,
        tabSize: 4,
        indentWithTabs: false,
        viewportMargin: 20,
        extraKeys: {
          'Ctrl-S': () => store.saveFile(),
          'Cmd-S': () => store.saveFile(),
          Tab: (editor) => editor.replaceSelection('    '),
        },
      })
      cm.on('change', () => {
        if (applying) return
        const tab = store.tabFor(currentPath)
        if (!tab) return
        tab.content = cm.getValue()
        tab.dirty = tab.content !== tab.saved
      })
      cm.on('scroll', () => {
        if (!suppressCapture && currentPath) captureView(currentPath, false)
      })
      cm.setSize('100%', '100%')
    }

    function loadActive() {
      create()
      if (!cm) return
      if (currentPath !== store.activeFile) stashCurrent()
      const tab = activeTab()
      const nextPath = tab ? tab.path : null
      if (tab && tab.kind === 'db') {
        // SQLite tabs are rendered by <db-table>, not CodeMirror.
        currentPath = nextPath
        if (store.pendingGoto && store.pendingGoto.path === nextPath) store.pendingGoto = null
        return
      }
      const sameDoc = currentPath === nextPath && cm.getValue() === (tab ? tab.content : '')
      if (!sameDoc && currentPath === nextPath) captureView(currentPath)
      currentPath = nextPath
      if (!sameDoc) {
        applying = true
        suppressCapture = true
        try {
          cm.setValue(tab ? tab.content : '')
          cm.clearHistory()
        } finally {
          suppressCapture = false
          applying = false
        }
      }
      applyMode(currentPath)
      cm.refresh()
      const goto = store.pendingGoto
      if (goto && goto.path === currentPath) {
        store.pendingGoto = null
        const lastLine = Math.max(0, cm.lineCount() - 1)
        const line = Math.max(0, Math.min((goto.line || 1) - 1, lastLine))
        cm.setCursor({ line, ch: 0 })
        cm.scrollIntoView({ line, ch: 0 }, 80)
        cm.focus()
        captureView(currentPath)
      } else if (!sameDoc && !restoreView(currentPath)) {
        scheduleRestore(currentPath)
      }
    }

    Vue.watch(() => store.activeFile, () => Vue.nextTick(loadActive))
    Vue.watch(() => store.editorVersion, () => Vue.nextTick(loadActive))
    Vue.watch(() => store.wordWrap, (v) => { if (cm) cm.setOption('lineWrapping', !!v) })
    Vue.watch(() => store.mdPreview, () => Vue.nextTick(() => {
      if (cm) cm.refresh()
      if (store.mdPreview) restoreToken++
      else scheduleRestore(store.activeFile)
    }))
    Vue.watch(() => store.extensionView, (v) => Vue.nextTick(() => {
      if (v === 'editor') scheduleRestore(store.activeFile)
    }))
    Vue.onMounted(() => {
      Vue.nextTick(() => {
        if (store.activeFile) loadActive()
        if (window.ResizeObserver && hostRef.value) {
          ro = new ResizeObserver(() => { if (cm) cm.refresh() })
          ro.observe(hostRef.value)
        }
      })
      window.addEventListener('keydown', onKeydown)
    })
    Vue.onBeforeUnmount(() => {
      restoreToken++
      stashCurrent()
      window.removeEventListener('keydown', onKeydown)
      if (ro) { ro.disconnect(); ro = null }
      if (cm) { cm.toTextArea?.(); cm = null }
    })

    function onKeydown(e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
        e.preventDefault()
        store.saveFile()
        return
      }
      if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === 'v' && isMarkdown.value) {
        const el = document.activeElement
        if (el && /^(INPUT|TEXTAREA)$/.test(el.tagName)) return
        e.preventDefault()
        store.toggleMdPreview()
      }
    }

    const language = Vue.computed(() => (isDb.value ? 'sqlite' : cmModeFor(store.activeFile) || 'text'))

    function tabName(path) {
      return path ? path.split('/').pop() : ''
    }

    function close(e, path) {
      e.stopPropagation()
      store.closeTab(path)
    }

    return { store, hostRef, language, isDb, isMarkdown, showPreview, activeContent, tabName, close }
  }
}
