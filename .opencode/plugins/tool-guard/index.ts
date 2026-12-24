// Tool-guard hooks (CI-speed/token lessons, 2026-12-12):
// 1. read: prepend a cheap skeleton header to large .py reads (orient
//    without re-reading; supersedes read-skeleton's intent in this harness).
// 2. shell/execute_command: compress oversized output (dedupe consecutive
//    repeated lines with counts, cap head+tail) — the reaudit/tokenizer
//    dump lesson. MCP pie tools already bound results server-side; native
//    shell had no bound.
// 3. edit/write to freeze-manifested roots: BLOCK with instruction
//    (popula_dyn outside ext/, digital_twins/) — H69 freeze lesson.
// Defensive by design: every handler catches its own errors; registration
// tries both hook name shapes so an unknown runtime API degrades to no-op.
import { Plugin } from "@opencode/plugin"
import { execFileSync } from "node:child_process"
import { readFileSync, writeFileSync } from "node:fs"

// H74 mid-chat post-edit guard: warn (never block) when an edit pushes a
// file past the 500-LOC discipline (AGENTS.md) — split or justify.
export function locWarning(path: string, lineCount: number): string | null {
  if (lineCount <= 500) return null
  return (
    `[tool-guard] LOC-WARN: ${path} has ${lineCount} lines (>500). ` +
    `Split into a sibling module or record a justification in the handout.`
  )
}

// Batch 8 mid-chat guard: `conda run ... <<EOF` heredocs silently no-op
// under conda (bit twice in one session despite the documented pitfall).
// Block at command time with the working pattern instead of debugging after.
export function heredocViolation(cmd: string): boolean {
  return /conda\s+run\b[^;&|\n]*<<-?\s*['"]?[A-Za-z_]/.test(cmd)
}

// Batch 10 adoption nudges (from batch10_session_optimization_suggestions):
// this session burned ~30 shell calls on handout_sm advances that
// pie.handout_drive batches into one; derived docs went stale silently
// until CI. Warn-only, once per session each.
export function smAdvanceNote(count: number): string | null {
  if (count !== 3) return null
  return (
    `[tool-guard] ADOPT: 3rd handout_sm shell advance this session — ` +
    `pie.handout_drive batches known steps [{target,success,produced}] in ONE call. ` +
    `Reserve shell advances for one-off/debug steps.`
  )
}

export function isDerivedSource(path: string): boolean {
  const norm = path.replace(/\\/g, "/")
  return /^(codebase\/modules\/|codebase\/kernel\/|scripts\/dev\/|scripts\/sim\/)/.test(norm)
}

export function derivedStaleNote(paths: string[]): string | null {
  if (!paths.length) return null
  return (
    `[tool-guard] DERIVED-STALE: ${paths.length} source file(s) edited without ` +
    `pie.derived_regen this session (first: ${paths[0]}). Derived docs ` +
    `(as-built/status/mission map/packet) will fail CI freshness — run ` +
    `pie.derived_regen({}) before the gate.`
  )
}

// 2026-12-17 adoption nudges (session-optimization suggestions doc):
// duplicate reads, python -c JSON dumps, shell find/grep for locations.
export function dupReadNote(count: number, path: string): string | null {
  if (count !== 3) return null
  return (
    `[tool-guard] ADOPT: ${path} read 3× this session — next pass use ` +
    `pie.symbol_body / read_section / md_outline (slices), or trust the earlier excerpt.`
  )
}

// Frontend adoption nudge: a 2nd read of a shell/component file is usually
// template/handler/store archaeology — ui_map answers it in one small call.
export function frontendMapNote(count: number, path: string): string | null {
  if (count !== 2) return null
  const norm = path.replace(/\\/g, "/")
  if (!/codebase\/frontend\/.*\.(html|htm|vue|js)$/i.test(norm)) return null
  return (
    `[tool-guard] FRONTEND-MAP: 2nd read of ${norm} — call ` +
    `pie.ui_map({paths:['${norm}']}) for IDs/handlers/store bindings ` +
    `instead of re-reading the file.`
  )
}

export function pyDumpNote(count: number): string | null {
  if (count !== 2) return null
  return (
    `[tool-guard] ADOPT: 2nd 'python -c' JSON dump this session — ` +
    `pie.structured_read (projection) or pie.artifact_digest (counts-first) ` +
    `return the same fields in far fewer tokens.`
  )
}

export function shellSearchNote(count: number): string | null {
  if (count !== 2) return null
  return (
    `[tool-guard] ADOPT: 2nd shell find/grep location search — native ` +
    `glob_search / grep_search tools locate files faster and return less noise.`
  )
}

// 2026-12-22 second-strike escalation: at the 3rd repeat the nudge becomes a
// block (the alternative is one call away; continuing to pay the shell tax
// after two warnings is drift, not exploration).
export function pyDumpBlock(count: number): string | null {
  if (count < 3) return null
  return `[tool-guard] BLOCKED: ${count}rd 'python -c' JSON dump this session — ` +
    `use pie.structured_read (projection) or pie.artifact_digest (counts-first) instead.`
}

export function shellSearchBlock(count: number): string | null {
  if (count < 3) return null
  return `[tool-guard] BLOCKED: ${count}rd shell find/grep location search this session — ` +
    `use native glob_search / grep_search tools instead.`
}

// 2026-12-22 long-command guard: known minutes-long entrypoints run via
// pie.job_once (background worker) instead of blocking the turn foreground.
const HEAVY_RE = /(research\.pattern_timeline\b|pattern_timeline\.py\b|research\.filter_(backtest|shadow)\b|filter_(backtest|shadow)\.py\b|annotate_actual|ci_local\.py[^|;&\n]*--tier\s+full)/

export function heavyCommandNote(cmd: string): string | null {
  if (!HEAVY_RE.test(cmd)) return null
  if (/job_once/.test(cmd) || /\bnohup\b/.test(cmd) || /(^|[^&])&\s*$/.test(cmd)) return null
  return `[tool-guard] HEAVY: minutes-long command in foreground — prefer ` +
    `pie.job_once (background worker, returns a handle) or nohup ... & and poll.`
}

export function serverEditNote(path: string): string | null {
  const norm = path.replace(/\\/g, "/")
  if (!/^codebase\/agent_core\/server\/[^/]+\.py$/.test(norm)) return null
  return `[tool-guard] SERVER-EDIT: ${norm} changed — the running backend ` +
    `loads routes once at start; restart server.py for this to go live.`
}

// 2026-12-19 NOV-7: mid-chat token budget watchdog. Fires once per session
// when cumulative tool-result characters cross the threshold.
export const BUDGET_WARN_CHARS = 600_000

export function budgetNote(totalChars: number, warned: boolean): string | null {
  if (warned || totalChars < BUDGET_WARN_CHARS) return null
  return (
    `[tool-guard] BUDGET: tool results >${BUDGET_WARN_CHARS / 1000}k chars this session — ` +
    `consider pie.compact_history or a fresh session; batch remaining probes into single calls.`
  )
}

// 2026-12-19 NOV-5: drop repeated harness banners and collapse 3+ identical
// consecutive lines before compression/slicing.
export function stripBanners(text: string): string {
  const kept: string[] = []
  let condaWrapped = false
  for (const line of text.split("\n")) {
    if (/Loading weights:/.test(line)) continue
    if (/^\[Server\] Active provider/.test(line)) continue
    if (/^\[plugins\]/.test(line)) continue
    if (/^ERROR conda\.cli/.test(line) || /^conda\.run.*failed/.test(line)) {
      condaWrapped = true
      continue
    }
    kept.push(line)
  }
  if (condaWrapped) kept.push("[...conda wrapper lines suppressed...]")
  const out: string[] = []
  for (let i = 0; i < kept.length;) {
    let j = i + 1
    while (j < kept.length && kept[j] === kept[i]) j++
    const run = j - i
    if (run >= 3) out.push(`${kept[i]}  ×${run}`)
    else for (let k = 0; k < run; k++) out.push(kept[i])
    i = j
  }
  return out.join("\n")
}

// Session-scoped adoption state (warn-once semantics).
let smAdvanceSeen = 0
let smNotePending = false
const derivedStalePaths = new Set<string>()
let derivedRegenSeen = false
const readCounts = new Map<string, number>()
let pyDumpSeen = 0
let pyDumpNotePending = false
let shellSearchSeen = 0
let shellSearchNotePending = false
let heavyNotePending = false
let repeatedTestPending = ""
const testRuns = new Map<string, number>()
let serverEditNoted = false
let toolResultChars = 0
let budgetWarned = false

export function probeStampNote(path: string): string | null {
  const norm = path.replace(/\\/g, "/")
  if (!/\.md$/i.test(norm)) return null
  if (!/(^|\/)runs\/batch[^/]*\//.test(norm)) return null
  return (
    "[probe-stamp] artifact edited — re-stamp with " +
    "scripts/dev/probe_stamp.py --stamp before close"
  )
}

function findTextHolder(value: unknown, minLen: number, depth = 0): Record<string, unknown> | null {
  if (depth > 6 || value === null || typeof value !== "object") return null
  if (Array.isArray(value)) {
    for (const item of value) {
      const hit = findTextHolder(item, minLen, depth + 1)
      if (hit) return hit
    }
    return null
  }
  const record = value as Record<string, unknown>
  let best: Record<string, unknown> | null = null
  let bestLen = minLen
  for (const key of Object.keys(record)) {
    const v = record[key]
    if (typeof v === "string" && v.length > bestLen) {
      best = record
      bestLen = v.length
    }
    const hit = findTextHolder(v, minLen, depth + 1)
    if (hit) return hit
  }
  return best
}

function appendNote(event: any, note: string): void {
  const holder = findTextHolder(event?.result ?? event?.output ?? event, 0)
  const target = holder ?? event
  const k = Object.keys(target).find((key) => typeof target[key] === "string")
  if (k) target[k] = `${target[k]}\n${note}`
}

// 2026-12-20 truncation guard: an edit that replaces many lines with a bare
// header (or a lone declaration line) usually means the body was dropped.
export function truncationWarn(oldString: string, newString: string): string | null {
  const oldLines = String(oldString ?? "").split("\n").length
  if (oldLines <= 8) return null
  const next = String(newString ?? "").trimEnd()
  const headerOnly = next.endsWith(":") || next.endsWith("{")
  const singleDecl = !next.includes("\n")
    && /^\s*(function|class|const|let|var|def)\s+[\w$]/.test(next)
  if (!headerOnly && !singleDecl) return null
  return `[tool-guard] TRUNCATION-WARN: replacing ${oldLines} lines with a header-only `
    + `fragment — keep the body or split deliberately.`
}

// Post-edit syntax gate (2026-12-24): a bad edit is reverted before the next
// tool call instead of being discovered several edits later.
const preEdit = new Map<string, string>()

export function syntaxCheck(path: string): { ok: boolean; error: string } {
  const p = path.replace(/\\/g, "/")
  try {
    if (p.endsWith(".py")) {
      execFileSync("python", ["-m", "py_compile", path], { encoding: "utf8", timeout: 120000 })
    } else if (p.endsWith(".js")) {
      execFileSync("node", ["--check", path], { encoding: "utf8", timeout: 120000 })
    } else if (p.endsWith(".json")) {
      JSON.parse(readFileSync(path, "utf8"))
    } else {
      return { ok: true, error: "" }
    }
    return { ok: true, error: "" }
  } catch (err: any) {
    const msg = String(err?.stderr ?? err?.message ?? "").trim().split("\n").slice(-6).join("\n")
    return { ok: false, error: msg }
  }
}

// Post-edit static frontend check (same code path as pie.ui_check): local
// refs, component registration, handler/store bindings, tag/CSS balance.
export function frontendCheck(path: string): string | null {
  const norm = path.replace(/\\/g, "/")
  if (!/codebase\/frontend\/.*\.(html|htm|vue|js|css)$/i.test(norm)) return null
  try {
    execFileSync("conda", ["run", "-n", "myenv", "python",
      "codebase/agent_core/tools/frontend_ops.py", "--check", path],
      { cwd: process.cwd(), encoding: "utf8", timeout: 45000 })
    return null
  } catch (err: any) {
    const out = String(err?.stdout ?? err?.message ?? "")
    const line = out.split("\n").reverse().find((l) => l.trim().startsWith("{"))
    const detail = (line ? line.trim() : out.trim()).slice(-320)
    return `[tool-guard] UI-CHECK-FAIL: ${norm} — ${detail} ` +
      `(run pie.ui_check({paths:['${norm}']}) for step details).`
  }
}

function editStringsOf(e: any): { oldString: string; newString: string } {  const a = e?.input?.args ?? e?.args ?? e?.input ?? {}
  return {
    oldString: String(a.oldString ?? a.old_string ?? ""),
    newString: String(a.newString ?? a.new_string ?? ""),
  }
}

export function commandOf(e: any): string {
  const a = e?.input?.args ?? e?.args ?? e?.input ?? {}
  return String(a.command ?? a.cmd ?? a.input ?? e?.command ?? "")
}

// Batch 8 registry-consumer hook: registry edits have hidden consumers
// (params budget/provenance/defaults/ledger/units; rules meta-guard) that
// otherwise surface only at the next CI gate. Run the consumer checks at
// edit time; any failure degrades to printing the command to run manually.
const REGISTRY_CHECKS: Record<string, string[]> = {
  "rules_registry.json": ["run", "-n", "myenv", "python", "scripts/dev/rules_registry.py", "--check", "--no-imports"],
  "registry.json": ["run", "-n", "myenv", "python", "-m", "pytest", "-q", "-o", "addopts=",
    "tests/test_h18_sourcing.py", "tests/test_h21_foundation.py",
    "tests/test_baseline_stability.py", "tests/test_h58_units.py"],
}

export function registryConsumerNote(path: string): string | null {
  const base = path.split("/").pop() ?? ""
  const args = REGISTRY_CHECKS[base]
  if (!args || !(path.includes("params/registry.json") || path.includes("rules_registry.json"))) return null
  try {
    const out = execFileSync("conda", args, { cwd: process.cwd(), encoding: "utf8", timeout: 300000 })
    const tail = out.trim().split("\n").slice(-2).join(" | ")
    return `[tool-guard] registry-consumer checks PASS for ${base}: ${tail}`
  } catch (err: any) {
    const tail = String(err?.stdout ?? err?.message ?? "").trim().split("\n").slice(-3).join(" | ")
    return `[tool-guard] registry-consumer checks NEED ATTENTION for ${base} — run manually:\n` +
      `conda ${args.join(" ")}\n${tail}`
  }
}

const FROZEN_ROOTS = [
  "codebase/modules/digital_twins/",
  "codebase/modules/simulators/popula_dyn/",
]

export function isFrozenPath(p: string): boolean {
  const norm = p.replace(/\\/g, "/")
  for (const root of FROZEN_ROOTS) {
    if (norm.includes(root)) {
      const rest = norm.slice(norm.indexOf(root) + root.length)
      if (root.endsWith("popula_dyn/") && rest.startsWith("ext/")) continue
      return true
    }
  }
  return false
}

export function skeletonHeader(text: string): string {
  const out: string[] = []
  const raw = text.split("\n")
  for (let i = 0; i < raw.length && out.length < 60; i++) {
    const line = raw[i].replace(/^\s*\d+:\s?/, "")
    if (/^(import |from |class |def |async def )/.test(line)) {
      out.push(`${i + 1}: ${line.trim().slice(0, 120)}`)
    }
  }
  return out.join("\n")
}

export function sqliteDumpCap(text: string, maxLines = 60): string {
  const lines = text.split("\n")
  if (lines.length <= maxLines) return text
  const head = lines.slice(0, 40)
  const tail = lines.slice(-10)
  return [...head,
    `[... ${lines.length - 50} sqlite rows suppressed by tool-guard: aggregate with GROUP BY/COUNT, or use pie.db_query_digest ...]`,
    ...tail].join("\n")
}

export function compressShell(text: string, cmd = ""): string {
  let cleaned = stripBanners(text)
  if (/\bsqlite3\b/.test(cmd)) cleaned = sqliteDumpCap(cleaned)
  if (cleaned.length <= 6000) return cleaned
  const lines = cleaned.split("\n")
  const deduped: string[] = []
  let run = 1
  for (let i = 0; i < lines.length; i++) {
    if (i > 0 && lines[i] === lines[i - 1]) { run++; continue }
    if (run > 1) deduped.push(`    ... repeated ${run - 1}x ...`)
    run = 1
    deduped.push(lines[i])
  }
  let body = deduped.join("\n")
  if (body.length > 6000) {
    body = body.slice(0, 4000) + "\n[... compressed middle ...]\n" + body.slice(-1500)
  }
  return body + `\n[... shell output compressed by tool-guard: ${cleaned.length} chars -> ${body.length} ...]`
}

function findBigText(value: unknown, depth = 0): Record<string, unknown> | null {
  if (depth > 6 || value === null || typeof value !== "object") return null
  if (Array.isArray(value)) {
    for (const item of value) {
      const hit = findBigText(item, depth + 1)
      if (hit) return hit
    }
    return null
  }
  const record = value as Record<string, unknown>
  let best: Record<string, unknown> | null = null
  let bestLen = 0
  for (const key of Object.keys(record)) {
    const v = record[key]
    if (typeof v === "string" && v.length > bestLen) {
      best = record
      bestLen = v.length
    }
    const hit = findBigText(v, depth + 1)
    if (hit) return hit
  }
  return bestLen > 6000 ? best : null
}

function toolNameOf(e: any): string {
  return String(e?.tool ?? e?.input?.tool ?? e?.name ?? "")
}

function pathOf(e: any): string {
  const a = e?.input?.args ?? e?.args ?? e?.input ?? {}
  return String(a.path ?? a.filePath ?? a.file_path ?? e?.path ?? "")
}

function handleAfter(event: any) {
  try {
    const tool = toolNameOf(event)
    // Batch 10 adoption nudges: append SM-advance / derived-stale notes and
    // cap websearch dumps (warn/cap only, never block).
    try {
      const cmd = commandOf(event)
      if (smNotePending) {
        appendNote(event, smAdvanceNote(smAdvanceSeen) ?? "")
        smNotePending = false
      }
      if (pyDumpNotePending) {
        appendNote(event, pyDumpNote(pyDumpSeen) ?? "")
        pyDumpNotePending = false
      }
      if (shellSearchNotePending) {
        appendNote(event, shellSearchNote(shellSearchSeen) ?? "")
        shellSearchNotePending = false
      }
      if (heavyNotePending) {
        appendNote(event, "[tool-guard] HEAVY: that command class runs for minutes — prefer pie.job_once (background) next time.")
        heavyNotePending = false
      }
      if (repeatedTestPending) {
        appendNote(event, `[tool-guard] ADOPT: 3rd pytest run of ${repeatedTestPending} this session — rerun only failed nodeids (pie.run_affected / pie.gate_triage) instead of the whole file.`)
        repeatedTestPending = ""
      }
      const resultHolder = findTextHolder(event?.result ?? event?.output ?? event, 0)
      if (resultHolder) {
        const rk = Object.keys(resultHolder).find((key) => typeof resultHolder[key] === "string")
        if (rk) toolResultChars += String(resultHolder[rk]).length
      }
      const bNote = budgetNote(toolResultChars, budgetWarned)
      if (bNote) {
        budgetWarned = true
        appendNote(event, bNote)
      }
      if (["read", "Read"].includes(tool)) {
        const p = pathOf(event)
        if (p) {
          const n = (readCounts.get(p) ?? 0) + 1
          readCounts.set(p, n)
          const note = dupReadNote(n, p)
          if (note) appendNote(event, note)
          const fnote = frontendMapNote(n, p)
          if (fnote) appendNote(event, fnote)
        }
      }
      if (/ci_local/.test(cmd) && derivedStalePaths.size > 0 && !derivedRegenSeen) {
        appendNote(event, derivedStaleNote([...derivedStalePaths]) ?? "")
      }
      if (/websearch/i.test(tool)) {
        const holder = findTextHolder(event?.result ?? event?.output ?? event, 2500)
        if (holder) {
          const k = Object.keys(holder).find(
            (key) => typeof holder[key] === "string" && (holder[key] as string).length > 2500)
          if (k) {
            const text = holder[k] as string
            holder[k] = text.slice(0, 2000) +
              `\n[... websearch output capped by tool-guard (${text.length} chars); ` +
              `fetch_once the specific URLs you need ...]`
          }
        }
      }
    } catch { /* never break the tool call */ }
    // Post-edit LOC warning (H74): runs even when the edit result is small.
    if (["edit", "write", "edit_file"].includes(tool)) {
      try {
        const p = pathOf(event)
        if (p && isDerivedSource(p)) derivedStalePaths.add(p)
        if (p) {
          const regNote = registryConsumerNote(p)
          if (regNote) {
            const anyHolder = findBigText(event?.result ?? event?.output ?? event)
            const target = anyHolder ?? event
            const k = Object.keys(target).find(
              (key) => typeof target[key] === "string")
            if (k) target[k] = `${target[k]}\n${regNote}`
          }
          const stampNote = probeStampNote(p)
          if (stampNote) appendNote(event, stampNote)
          if (!serverEditNoted) {
            const srvNote = serverEditNote(p)
            if (srvNote) { appendNote(event, srvNote); serverEditNoted = true }
          }
          const { oldString, newString } = editStringsOf(event)
          const truncWarn = truncationWarn(oldString, newString)
          if (truncWarn) appendNote(event, truncWarn)
          const warn = locWarning(p, readFileSync(p, "utf8").split("\n").length)
          if (warn) {
            const anyHolder = findBigText(event?.result ?? event?.output ?? event)
            const target = anyHolder ?? event
            const k = Object.keys(target).find(
              (key) => typeof target[key] === "string")
            if (k) target[k] = `${target[k]}\n${warn}`
          }
          const chk = syntaxCheck(p)
          if (!chk.ok) {
            const prev = preEdit.get(p)
            if (prev != null) {
              try {
                writeFileSync(p, prev)
                appendNote(event, `[tool-guard] SYNTAX-FAIL: ${p} reverted to the ` +
                  `pre-edit content.\n${chk.error}`)
              } catch {
                appendNote(event, `[tool-guard] SYNTAX-FAIL: ${p} (revert failed).\n${chk.error}`)
              }
            } else {
              appendNote(event, `[tool-guard] SYNTAX-FAIL: ${p}\n${chk.error}`)
            }
          } else {
            const uiNote = frontendCheck(p)
            if (uiNote) appendNote(event, uiNote)
          }
          preEdit.delete(p)
        }
      } catch { /* never break the tool call */ }
    }
    if (tool === "shell" || tool === "execute_command" || tool === "bash") {
      // Always run the shell compressor: banners/dedupe are free, the sqlite
      // cap matters even below the 6000-char threshold, and the long-output
      // head+tail only engages when oversized.
      const shellHolder = findTextHolder(event?.result ?? event?.output ?? event, 0)
      if (shellHolder) {
        const sk = Object.keys(shellHolder).find((k) => typeof shellHolder[k] === "string")
        if (sk) shellHolder[sk] = compressShell(String(shellHolder[sk]), commandOf(event))
      }
      return
    }
    const holder = findBigText(event?.result ?? event?.output ?? event)
    if (!holder) return
    const key = Object.keys(holder).find(
      (k) => typeof holder[k] === "string" && (holder[k] as string).length > 6000,
    )
    if (!key) return
    const text = holder[key] as string
    if (tool === "read") {
      const path = pathOf(event)
      const lines = text.split("\n").length
      if (path.endsWith(".py") && lines > 250 && !text.startsWith("[skeleton")) {
        const header = skeletonHeader(text)
        if (header) holder[key] = `[skeleton ${path}]\n${header}\n--- full content follows ---\n${text}`
      }
    }
  } catch {
    // Hook must never break the host tool call.
  }
}

function handleBefore(event: any) {
  const tool = toolNameOf(event)
  if (["shell", "bash", "execute_command", "execute"].includes(tool)) {
    const cmd = commandOf(event)
    try {
      if (/handout_sm\.py[^|;&\n]*\badvance\b/.test(cmd)) {
        smAdvanceSeen++
        if (smAdvanceNote(smAdvanceSeen)) smNotePending = true
      }
      if (/derived_regen/.test(cmd)) {
        derivedRegenSeen = true
        derivedStalePaths.clear()
      }
      if (/python3?\s+-c\b[^|;&\n]*(json\.dumps|print\(json)/.test(cmd)) {
        pyDumpSeen++
        const blk = pyDumpBlock(pyDumpSeen)
        if (blk) throw new Error(blk)
        if (pyDumpNote(pyDumpSeen)) pyDumpNotePending = true
      }
      if (/(^|\|\s*|;\s*)(find\s+\S|grep\s+-[a-z]*r|rg\s+-n)\b/.test(cmd)) {
        shellSearchSeen++
        const blk = shellSearchBlock(shellSearchSeen)
        if (blk) throw new Error(blk)
        if (shellSearchNote(shellSearchSeen)) shellSearchNotePending = true
      }
      if (heavyCommandNote(cmd)) heavyNotePending = true
      if (/\bpytest\b/.test(cmd)) {
        const m = cmd.match(/pytest[^|;&\n]*?([\w./-]+\.py)/)
        const key = m ? m[1] : cmd.slice(0, 40)
        const n = (testRuns.get(key) ?? 0) + 1
        testRuns.set(key, n)
        if (n === 3) repeatedTestPending = key
      }
    } catch { /* adoption tracking must never break commands */ }
    if (cmd && heredocViolation(cmd)) {
      throw new Error(
        `[tool-guard] HEREDOC BLOCKED: 'conda run ... <<EOF' silently no-ops ` +
        `under conda (bit twice in Batch 8 despite the documented pitfall). ` +
        `Write the script to /tmp/opencode/<name>.py with the write tool, ` +
        `then run: conda run -n myenv python /tmp/opencode/<name>.py`)
    }
    return
  }
  if (!["edit", "write", "edit_file"].includes(tool)) return
  const path = pathOf(event)
  if (path && isFrozenPath(path)) {
    throw new Error(
      `[tool-guard] FROZEN PATH: ${path} is under a freeze-manifested root ` +
      `(digital_twins/ or popula_dyn/ outside ext/). Edit blocked: update ` +
      `the freeze manifest explicitly (scripts/ops/freeze_manifest.py) only ` +
      `after the change is approved, or move the change under ext/.`,
    )
  }
  if (path) {
    try { preEdit.set(path, readFileSync(path, "utf8")) } catch { /* new file */ }
  }
}

export default Plugin.define({
  id: "pie.tool-guard",
  async setup(ctx: any) {
    for (const name of ["execute.after", "tool.execute.after"]) {
      try { await ctx.tool.hook(name, (e: any) => handleAfter(e)) } catch { /* noop */ }
    }
    for (const name of ["execute.before", "tool.execute.before"]) {
      try { await ctx.tool.hook(name, (e: any) => handleBefore(e)) } catch { /* noop */ }
    }
  },
})
