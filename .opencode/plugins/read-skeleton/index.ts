// Read-hook: prepend a cheap skeleton header to large .py reads so the
// agent orients without re-reading. Defensive: any unexpected event shape
// is a no-op. Skeleton = class/def/import lines with line numbers,
// extracted by regex from the read text itself (no subprocess).
import { Plugin } from "@opencode/plugin"

function stripPrefix(line: string): string {
  return line.replace(/^\s*\d+:\s?/, "")
}

function skeleton(text: string): string {
  const out: string[] = []
  const raw = text.split("\n")
  for (let i = 0; i < raw.length && out.length < 60; i++) {
    const line = stripPrefix(raw[i])
    if (/^(import |from |class |def |async def )/.test(line)) {
      out.push(`${i + 1}: ${line.trim().slice(0, 120)}`)
    }
  }
  return out.join("\n")
}

const _hashByPath = new Map<string, number>()

export function contentHash(text: string): number {
  let h = 5381
  for (let i = 0; i < text.length; i++) h = ((h << 5) + h + text.charCodeAt(i)) >>> 0
  return h
}

function findBigText(value: unknown, depth: number): Record<string, unknown> | null {
  if (depth > 6 || value === null || typeof value !== "object") return null
  if (Array.isArray(value)) {
    for (const item of value) {
      const hit = findBigText(item, depth + 1)
      if (hit) return hit
    }
    return null
  }
  const record = value as Record<string, unknown>
  for (const key of Object.keys(record)) {
    const v = record[key]
    if (typeof v === "string" && v.split("\n").length > 250) return record
    const hit = findBigText(v, depth + 1)
    if (hit) return hit
  }
  return null
}

export default Plugin.define({
  id: "pie.read-skeleton",
  async setup(ctx) {
    await ctx.tool.hook("execute.after", (event: any) => {
      try {
        if (event?.tool !== "read" || event?.status !== "completed") return
        const input = event.input ?? {}
        const path = String(input.path ?? input.filePath ?? input.file_path ?? "")
        if (!path.endsWith(".py")) return
        const holder = findBigText(event.result, 0)
        if (!holder) return
        const key = Object.keys(holder).find(
          (k) => typeof holder[k] === "string" && (holder[k] as string).split("\n").length > 250,
        )
        if (!key) return
        const text = holder[key] as string
        const header = skeleton(text)
        if (!header) return
        const h = contentHash(text)
        const prev = _hashByPath.get(path)
        _hashByPath.set(path, h)
        const changed = prev !== undefined && prev !== h
          ? `\n[skeleton] ${path} changed since your last read this session — section lines above are current.`
          : ""
        holder[key] = `[skeleton ${path}]\n${header}${changed}\n--- full content follows ---\n${text}`
      } catch {
        // Hook must never break the host tool call.
      }
    })
  },
})
