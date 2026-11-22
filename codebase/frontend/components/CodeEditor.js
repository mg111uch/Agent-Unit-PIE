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

AgentComponents.CodeEditor = {
  template: '#code-editor-tmpl',
  setup() {
    const store = AgentStore
    const hostRef = Vue.ref(null)
    let cm = null
    let applying = false
    let currentPath = null
    let ro = null

    function activeTab() { return store.tabFor(store.activeFile) }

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

    // Scroll/cursor memory lives on the open tab, so retiring or closing the
    // tab also forgets it; a freshly opened file still starts at the top.
    function captureView(path) {
      if (!cm || !path) return
      const tab = store.tabFor(path)
      if (!tab || tab.kind === 'db') return
      const cur = cm.getCursor()
      const info = cm.getScrollInfo()
      tab.view = { line: cur.line, ch: cur.ch, left: info.left, top: info.top }
    }

    function restoreView(tab) {
      if (!cm || !tab || !tab.view) return
      const lastLine = Math.max(0, cm.lineCount() - 1)
      const line = Math.max(0, Math.min(tab.view.line || 0, lastLine))
      const ch = Math.max(0, Math.min(tab.view.ch || 0, cm.getLine(line).length))
      cm.setCursor({ line, ch })
      cm.scrollTo(tab.view.left || 0, tab.view.top || 0)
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
        cm.setValue(tab ? tab.content : '')
        cm.clearHistory()
        applying = false
      }
      cm.setOption('mode', cmModeOption(currentPath))
      cm.refresh()
      const goto = store.pendingGoto
      if (goto && goto.path === currentPath) {
        store.pendingGoto = null
        const lastLine = Math.max(0, cm.lineCount() - 1)
        const line = Math.max(0, Math.min((goto.line || 1) - 1, lastLine))
        cm.setCursor({ line, ch: 0 })
        cm.scrollIntoView({ line, ch: 0 }, 80)
        cm.focus()
      } else if (!sameDoc) {
        restoreView(tab)
      }
    }

    Vue.watch(() => store.activeFile, () => Vue.nextTick(loadActive))
    Vue.watch(() => store.editorVersion, () => Vue.nextTick(loadActive))
    Vue.watch(() => store.wordWrap, (v) => { if (cm) cm.setOption('lineWrapping', !!v) })
    Vue.watch(() => store.mdPreview, () => Vue.nextTick(() => { if (cm) cm.refresh() }))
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
