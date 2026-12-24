// Session-start digest (H74 pre-chat hook): on the FIRST prompt of each
// session, inject a <=1400-char digest (CI records, safeguards, burndown,
// last handouts) via ctx.session.instructions.entry so the agent does not
// spend its first turns re-deriving state (session_delta by push, not pull).
// Pure builder is exported for tests; every host interaction is guarded —
// a broken hook must never break prompt admission.
import { Plugin } from "@opencode/plugin"
import { readFileSync, readdirSync, statSync } from "node:fs"
import { join } from "node:path"

export interface DigestInputs {
  ciRecords: { file: string; overall?: string; failed?: string[]; generated_at?: string }[]
  burndown?: { verified?: number; partial?: number; failed?: number; unverified?: number; total?: number }
  safeguardsSummary?: { PASS?: number; RED?: number; AMBER?: number; red_names?: string[] }
  planTail: string[]
  pitfalls?: string[]
  staleServer?: string
  censusLine?: string
  dupAppendLine?: string
  tmpScriptsLine?: string
}

// 2026-12-22: journal duplicate rows (re-stepped auto-replace appends before
// server dedupe) + tmp scripts at risk of vanishing on reboot.
export function journalDupLine(csvText: string): string | undefined {
  try {
    const lines = csvText.split("\n").filter((l) => l.trim() && !l.startsWith("recorded_at,"))
    if (!lines.length) return undefined
    const seen = new Set<string>()
    let dups = 0
    for (const ln of lines) {
      const c = ln.split(",")
      const thesis = (c[9] ?? "").split(" [run:")[0].trim()
      const key = [c[1], c[2], c[3], c[4], c[5], c[6], thesis].join("|")
      if (seen.has(key)) dups++
      else seen.add(key)
    }
    return dups ? `journal dup rows: ${dups}/${lines.length} (dedupe clean now; old rows remain)` : undefined
  } catch { return undefined }
}

export function tmpScriptsLine(names: string[]): string | undefined {
  const py = names.filter((n) => n.endsWith(".py"))
  return py.length ? `tmp scripts at risk: ${py.length} in /tmp/opencode — promote reusable ones to scripts/dev/scratch/` : undefined
}

// 2026-12-17 H-a: server-staleness probe. The PIE server (server.py) loads
// routes/tool schemas once at start; edits after that are invisible until
// restart — this session burned a round rediscovering that. Compare the
// server process start (/proc/<pid> dir mtime) against the newest mtime of
// route/tool-registration sources; warn once in the digest when stale.
export function serverStaleNote(root: string): string | undefined {
  try {
    const { readdirSync: rd, readFileSync: rf, statSync: st } = require("node:fs")
    let startMs = 0
    for (const pid of rd("/proc")) {
      if (!/^\d+$/.test(pid)) continue
      try {
        const cmd = rf(`/proc/${pid}/cmdline`, "utf8")
        if (cmd.includes("codebase/server.py") || cmd.includes("codebase\\server.py")) {
          startMs = st(`/proc/${pid}`).mtimeMs
          break
        }
      } catch { /* next pid */ }
    }
    if (!startMs) return undefined
    const newer: string[] = []
    const dirs = [join(root, "codebase/agent_core/server"),
                  join(root, "codebase/agent_core/tools")]
    for (const d of dirs) {
      for (const f of rd(d)) {
        if (!f.endsWith(".py")) continue
        try {
          if (st(join(d, f)).mtimeMs > startMs + 1000) newer.push(f)
        } catch { /* optional */ }
      }
    }
    if (!newer.length) return undefined
    return `server stale since ${new Date(startMs).toISOString()} (${newer.length} route/tool file(s) newer, e.g. ${newer[0]}) — restart server.py once`
  } catch { return undefined }
}

// 2026-12-17 H-d: last session's shell-pattern census (post-chat sidecar
// written by kernel.session_log) rendered as one adoption line.
export function censusLine(census: any): string | undefined {
  const counts = census?.counts
  if (!counts) return undefined
  const top = Object.entries(counts)
    .filter(([, v]: any) => Number(v) > 0)
    .sort((a: any, b: any) => Number(b[1]) - Number(a[1]))
    .slice(0, 2)
  if (!top.length) return undefined
  return `last-session shell census: ${top.map(([k, v]: any) => `${k}=${v}`).join(", ")} — prefer pie tools (structured_read / handout_drive / glob_search)`
}

const STOP = new Set(["the", "and", "with", "from", "that", "this", "please", "make", "implement", "change", "changes", "file", "files"])

// 2026-12-19 NOV-6: fixed subagent roster (operator-set) + limit-awareness.
export const SUBAGENT_ROSTER =
  "Subagents: D ses_d7dbf240affeV9O529szn91C4m · Savant(ses_d72904472ffe5PfkuoH9aHKh6n, subq-savant-1.4-free) — roster fixed 2026-12-19, no third w/o operator ask."
export const SUBAGENT_LIMIT =
  "limit: if a subagent returns free-limit error, M continues solo and records it in HANDOVER"

// Batch 8 pre-chat addition: retrieve the pitfalls whose text matches the
// first prompt's keywords (static text search over the numbered pitfall
// lists in batch_execution.md) so documented lessons fire at relevance time.
export function pitfallDigest(promptText: string, mdText: string, max = 3): string[] {
  if (!promptText || !mdText) return []
  const words = new Set(promptText.toLowerCase().split(/[^a-z0-9_]+/)
    .filter((w) => w.length > 4 && !STOP.has(w)))
  if (!words.size) return []
  const items = mdText.split(/\n(?=\d+\. \*\*)/g)
    .filter((s) => /^\d+\. \*\*/.test(s.trim()))
  const scored = items.map((s) => {
    const low = s.toLowerCase()
    let score = 0
    for (const w of words) if (low.includes(w)) score++
    return { score, text: s.replace(/\s+/g, " ").trim().slice(0, 160) }
  }).filter((x) => x.score > 0).sort((a, b) => b.score - a.score)
  return scored.slice(0, max).map((x) => x.text)
}

export function buildDigest(inputs: DigestInputs): string {
  const lines: string[] = ["[pie session digest — pre-chat, do not re-fetch unless stale]"]
  for (const r of inputs.ciRecords) {
    lines.push(`ci ${r.file}: overall=${r.overall ?? "?"} at=${r.generated_at ?? "?"} failed=${(r.failed ?? []).join(",") || "none"}`)
  }
  const b = inputs.burndown
  if (b) lines.push(`closures: verified=${b.verified ?? "?"} partial=${b.partial ?? "?"} failed=${b.failed ?? "?"} unverified=${b.unverified ?? "?"}/${b.total ?? "?"}`)
  const s = inputs.safeguardsSummary
  if (s) lines.push(`safeguards: PASS=${s.PASS ?? "?"} RED=${s.RED ?? "?"} AMBER=${s.AMBER ?? "?"}${s.red_names?.length ? ` red=${s.red_names.join(",")}` : ""}`)
  if (inputs.staleServer) lines.push(`⚠ ${inputs.staleServer}`)
  if (inputs.censusLine) lines.push(inputs.censusLine)
  if (inputs.dupAppendLine) lines.push(inputs.dupAppendLine)
  if (inputs.tmpScriptsLine) lines.push(inputs.tmpScriptsLine)
  if (inputs.planTail.length) lines.push(`latest handouts: ${inputs.planTail.join(" · ")}`)
  lines.push(SUBAGENT_ROSTER)
  if (lines.join("\n").length + SUBAGENT_LIMIT.length + 1 <= 1400) lines.push(SUBAGENT_LIMIT)
  lines.push("tools: pie.handout_kickoff{handout,handout_path} · pie.handout_drive (batch SM advances) · pie.job_once · pie.ci_run · pie.close_handout dry-run->confirm · pie.derived_regen · pie.gate_triage")
  for (const p of inputs.pitfalls ?? []) lines.push(`pitfall: ${p}`)
  lines.push("next: pie.handout_kickoff for the active handout; pie.gate_triage on any CI failure; close via pie.close_handout")
  const text = lines.join("\n")
  return text.length > 1400 ? text.slice(0, 1400) + "…" : text
}

function readJson(p: string): any {
  try { return JSON.parse(readFileSync(p, "utf8")) } catch { return null }
}

function collectDigest(root: string, promptText = ""): string {
  const ciRecords: DigestInputs["ciRecords"] = []
  try {
    const dir = join(root, "system_devpt_reports/sim_twn")
    const files = readdirSync(dir)
      .filter((f) => f.startsWith("ci_local_run") && f.endsWith(".json"))
      .sort()
    for (const f of files.slice(0, 4)) {
      const rec = readJson(join(dir, f))
      if (rec) ciRecords.push({ file: f, overall: rec.overall, failed: rec.failed, generated_at: rec.generated_at })
    }
  } catch { /* optional */ }
  let burndown: DigestInputs["burndown"]
  let safeguardsSummary: DigestInputs["safeguardsSummary"]
  try {
    const brief = readJson(join(root, "generated_reports/state_brief.json"))
    burndown = brief?.sections?.rules?.burndown?.value
    safeguardsSummary = brief?.sections?.safeguards?.inventory?.value?.summary
  } catch { /* optional */ }
  let planTail: string[] = []
  try {
    const plan = readFileSync(join(root, "system_devpt_reports/sim_twn/PLAN_STATE.md"), "utf8")
    const ids = plan.split("\n")
      .map((l) => l.match(/^\| H(\d+) \|/)?.[1])
      .filter((x): x is string => !!x)
      .map((n) => parseInt(n, 10))
    planTail = [...new Set(ids)].sort((a, b) => b - a).slice(0, 3).map((n) => `H${n}`)
  } catch { /* optional */ }
  let pitfalls: string[] = []
  try {
    const md = readFileSync(join(root, "data/workflows/batch_execution.md"), "utf8")
    pitfalls = pitfallDigest(promptText, md)
  } catch { /* optional */ }
  const staleServer = serverStaleNote(root)
  const census = readJson(join(root, "data/reports/shell_pattern_census.json"))
  let dupLine: string | undefined
  let tmpLine: string | undefined
  try {
    dupLine = journalDupLine(readFileSync(join(root, "data/manual_journal.csv"), "utf8"))
  } catch { /* optional */ }
  try {
    tmpLine = tmpScriptsLine(readdirSync("/tmp/opencode"))
  } catch { /* optional */ }
  return buildDigest({ ciRecords, burndown, safeguardsSummary, planTail, pitfalls,
                       staleServer, censusLine: censusLine(census),
                       dupAppendLine: dupLine, tmpScriptsLine: tmpLine })
}

export default Plugin.define({
  id: "pie.session-digest",
  async setup(ctx: any) {
    const root = String(ctx?.location?.directory ?? process.cwd())
    const onPrompt = async (event: any) => {
      try {
        const sessionID = String(event?.sessionID ?? event?.sessionId ?? "")
        if (!sessionID) return
        const key = `digest:${sessionID}`
        if (await ctx.storage.get(key)) return
        const promptText = [event?.prompt, event?.input?.text, event?.text,
          event?.message?.content, event?.input?.prompt]
          .filter((x) => typeof x === "string").join(" ")
        const digest = collectDigest(root, promptText)
        await ctx.storage.set(key, true)
        await ctx.session.instructions.entry.put({
          sessionID, key: "pie-session-digest", value: digest,
        })
      } catch { /* hook must never break prompt admission */ }
    }
    for (const register of [
      () => ctx.session.hook("prompt", onPrompt),
      () => ctx.session.hook("context", onPrompt),
    ]) {
      try { await register() } catch { /* unknown hook name: degrade to no-op */ }
    }
  },
})
