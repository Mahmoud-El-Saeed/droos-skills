#!/usr/bin/env bun
// droos-pdf installer — interactive TUI (OpenTUI) over tools/install.sh.
//
// Interactive:  bun run index.ts
// Headless:     bun run index.ts --agent opencode --scope project [--version v1.0.0]
//               [--dir /path/to/project] [--force] [--dry-run]
// The interactive flow asks agent -> scope -> version -> confirm, then runs the
// same install.sh used by the CLI path. Press f on the confirm screen to toggle
// --force (replace an existing install, keeping a backup).

import { BoxRenderable, TextRenderable, createCliRenderer } from "@opentui/core"
import { existsSync, readFileSync } from "node:fs"
import { join, resolve } from "node:path"

const HERE = import.meta.dir
const REPO_ROOT = resolve(HERE, "..", "..")
const INSTALL_SH = join(REPO_ROOT, "tools", "install.sh")
const SKILL_NAME = "droos-pdf"

// ---------- options ----------
type Opts = {
  agent?: string
  scope?: string
  version?: string
  dir?: string
  force: boolean
  dryRun: boolean
  yes: boolean
}

function parseArgs(argv: string[]): Opts {
  const o: Opts = { force: false, dryRun: false, yes: false }
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i]
    const next = () => {
      const v = argv[++i]
      if (v === undefined) throw new Error(`missing value for ${a}`)
      return v
    }
    switch (a) {
      case "--agent": o.agent = next(); break
      case "--scope": o.scope = next(); break
      case "--version": o.version = next(); break
      case "--dir": o.dir = next(); break
      case "--force": o.force = true; break
      case "--dry-run": o.dryRun = true; break
      case "--yes": case "-y": o.yes = true; break
      case "-h": case "--help":
        console.log(`droos-pdf installer (OpenTUI)

Usage:
  bun run index.ts                        interactive TUI
  bun run index.ts --agent opencode --scope project [--dir PATH]
  bun run index.ts --agent claude-code --scope global --version v1.0.0 [--force]
  bun run index.ts --agent opencode --scope project --dry-run

Options:
  --agent   opencode|claude-code|cursor|codex|github-copilot|gemini-cli|agents
  --scope   project (this project only) | global (all projects)
  --version latest | vX.Y.Z
  --dir     project root for --scope project (default: current directory)
  --force   replace an existing install (keeps a backup)
  --dry-run show the plan, write nothing
`)
        process.exit(0)
      default:
        throw new Error(`unknown option: ${a} (try --help)`)
    }
  }
  return o
}

// ---------- installer ----------
async function runInstall(o: Required<Pick<Opts, "agent" | "scope">> & Opts): Promise<number> {
  if (!existsSync(INSTALL_SH)) {
    console.error(`[droos-pdf tui] ERROR: install.sh not found at ${INSTALL_SH}`)
    return 1
  }
  const args = ["bash", INSTALL_SH, "--local", REPO_ROOT, "--agent", o.agent, "--scope", o.scope]
  if (o.version) args.push("--version", o.version)
  if (o.force) args.push("--force")
  if (o.dryRun) args.push("--dry-run")
  if (o.dir) args.push("--dir", o.dir)
  const proc = Bun.spawn(args, { stdout: "pipe", stderr: "pipe" })
  const [out, err] = await Promise.all([
    new Response(proc.stdout).text(),
    new Response(proc.stderr).text(),
  ])
  const code = await proc.exited
  process.stdout.write(out)
  if (err) process.stderr.write(err)
  return code
}

// ---------- main ----------
const opts = parseArgs(process.argv.slice(2))

// Headless path: everything needed was given on the command line.
if (opts.agent && opts.scope) {
  const code = await runInstall({ ...opts, agent: opts.agent, scope: opts.scope })
  process.exit(code)
}
if (opts.yes) {
  console.error("[droos-pdf tui] ERROR: --yes needs both --agent and --scope")
  process.exit(1)
}

// ---------- interactive TUI ----------
const AGENTS = [
  { id: "opencode", label: "OpenCode" },
  { id: "claude-code", label: "Claude Code" },
  { id: "cursor", label: "Cursor" },
  { id: "codex", label: "Codex" },
  { id: "github-copilot", label: "GitHub Copilot" },
  { id: "gemini-cli", label: "Gemini CLI" },
  { id: "agents", label: "Generic (.agents)" },
]
const SCOPES = [
  { id: "project", label: "Project only (this project)" },
  { id: "global", label: "Global (all projects)" },
]
let pinned = "latest"
try {
  const v = readFileSync(join(REPO_ROOT, "VERSION"), "utf8").trim()
  if (v) pinned = `v${v.replace(/^v/, "")}`
} catch {}
const VERSIONS = [
  { id: "latest", label: "Latest release (recommended)" },
  { id: pinned, label: `Pinned: ${pinned}` },
]

type Step = "agent" | "scope" | "version" | "confirm"
const state = {
  step: "agent" as Step,
  agentIdx: 0,
  scopeIdx: 0,
  versionIdx: 0,
  force: opts.force,
  running: false,
}

const renderer = await createCliRenderer({ exitOnCtrlC: true, backgroundColor: "#0B2027" })
const ui = new TextRenderable(renderer, { content: "", fg: "#E8F1F2" })
const panel = new BoxRenderable(renderer, {
  width: 64,
  height: 18,
  backgroundColor: "#0F2B33",
  alignItems: "center",
  justifyContent: "center",
  border: true,
  borderColor: "#2E7D6B",
})
const content = new BoxRenderable(renderer, {
  width: 58,
  height: 14,
  backgroundColor: "#0F2B33",
  padding: 1,
  flexDirection: "column",
})
content.add(ui)
panel.add(content)
renderer.root.add(panel)

function optionsFor(step: Step) {
  if (step === "agent") return AGENTS.map((a) => a.label)
  if (step === "scope") return SCOPES.map((s) => s.label)
  if (step === "version") return VERSIONS.map((v) => v.label)
  return []
}
function indexFor(step: Step) {
  return step === "agent" ? state.agentIdx : step === "scope" ? state.scopeIdx : state.versionIdx
}
function setIndex(step: Step, i: number) {
  if (step === "agent") state.agentIdx = i
  else if (step === "scope") state.scopeIdx = i
  else state.versionIdx = i
}
function summary() {
  const a = AGENTS[state.agentIdx].id
  const s = SCOPES[state.scopeIdx].id
  const v = VERSIONS[state.versionIdx].id
  const where = s === "global" ? "global" : `project: ${opts.dir ?? process.cwd()}`
  return `agent=${a}  scope=${where}  version=${v}  force=${state.force ? "yes" : "no"}`
}
function render() {
  if (state.running) {
    ui.content = "Installing droos-pdf …"
    return
  }
  const titles: Record<Step, string> = {
    agent: "1/4 · Choose your agent",
    scope: "2/4 · Install scope",
    version: "3/4 · Version",
    confirm: "4/4 · Confirm install",
  }
  const lines: string[] = []
  lines.push("droos-pdf installer — Mahmoud-El-Saeed/droos-skills")
  lines.push("")
  lines.push(SKILL_NAME + "  ·  " + summary())
  lines.push("")
  lines.push(titles[state.step])
  if (state.step === "confirm") {
    lines.push("")
    lines.push("  Press Enter to install, f to toggle --force, Esc to go back.")
    lines.push(`  Command: install.sh --local <repo> --agent ${AGENTS[state.agentIdx].id}` +
      ` --scope ${SCOPES[state.scopeIdx].id} --version ${VERSIONS[state.versionIdx].id}` +
      `${state.force ? " --force" : ""}`)
  } else {
    const items = optionsFor(state.step)
    const idx = indexFor(state.step)
    items.forEach((label, i) => {
      lines.push(`  ${i === idx ? ">" : " "} ${label}`)
    })
    lines.push("")
    lines.push("  Up/Down (or j/k) to move · Enter to confirm · q to quit")
  }
  ui.content = lines.join("\n")
}
render()

renderer.keyInput.on("keypress", async (key) => {
  if (state.running) return
  const name = key.name
  if (name === "q") {
    renderer.destroy()
    process.exit(0)
  }
  if (name === "escape") {
    if (state.step === "scope") state.step = "agent"
    else if (state.step === "version") state.step = "scope"
    else if (state.step === "confirm") state.step = "version"
    render()
    return
  }
  if (name === "up" || name === "k") {
    if (state.step !== "confirm") {
      const n = optionsFor(state.step).length
      setIndex(state.step, (indexFor(state.step) + n - 1) % n)
    }
    render()
    return
  }
  if (name === "down" || name === "j") {
    if (state.step !== "confirm") {
      const n = optionsFor(state.step).length
      setIndex(state.step, (indexFor(state.step) + 1) % n)
    }
    render()
    return
  }
  if (name === "f" && state.step === "confirm") {
    state.force = !state.force
    render()
    return
  }
  if (name === "return" || name === "enter") {
    if (state.step === "agent") state.step = "scope"
    else if (state.step === "scope") state.step = "version"
    else if (state.step === "version") state.step = "confirm"
    else {
      state.running = true
      render()
      renderer.destroy()
      const code = await runInstall({
        ...opts,
        agent: AGENTS[state.agentIdx].id,
        scope: SCOPES[state.scopeIdx].id,
        version: VERSIONS[state.versionIdx].id === "latest" ? undefined : VERSIONS[state.versionIdx].id,
        force: state.force,
      })
      process.exit(code)
    }
    render()
  }
})
