# 🗺️ Codebase Atlas

**AI-powered codebase mapping for intelligent agent navigation**

Generate compact, hierarchical documentation that helps LLM agents understand your codebase structure, dependencies, and impact analysis—without reading every file.

- **Generator entry point:** `codebase/modules/codebase_atlas/main.py:generate_atlas()` writes `code_atlas.md`, `children/*.md` and `graphdata.json`.

---

## 🎯 Why Codebase Atlas?

**The Problem:**
- Reading entire codebases eats 10,000+ tokens for medium projects
- LLM agents waste time scanning irrelevant files
- No impact analysis: "If I change X, what breaks?"
- Docstrings (the semantic source of function behavior) are locked inside source files

**The Solution:**
- **3-Layer Navigation**: code_atlas.md (100 LOC) → children/*.md (300 LOC) → source code
- **Measured atlas probe**: `get_index_info` = 404 bytes / 122 tokens (tiktoken est) in `generated_reports/context_economy.json`; the 60–70% reduction claim remains an estimate
- **Impact Analysis**: call-chain/risk data in `graphdata.json`; inline "what breaks if" matrix is partial, not every function
- **Docstrings Inline**: included when the parser extracts them; coverage varies by file
- **Multi-Language**: Python, JavaScript/TypeScript, React, HTML

---

## ⚡ Quick Start

### CLI Usage

```bash
# Generate atlas (markdown + graphdata.json for code_rag tools)
cd Agentic_Unit_PIE/codebase
python -m modules.codebase_atlas.main \
    --project-dir /path/to/your/project \
    --output-dir ./atlas_output \
    --ignore-dirs agent_tools cache data

# Generate atlas and launch interactive graph explorer - Default port 8080
python -m modules.codebase_atlas.main \
    --project-dir /path/to/your/project \
    --serve \
    --port 9090 --host 0.0.0.0 

# Serve a previously generated atlas (skips regeneration)
python -m modules.codebase_atlas.main \
    --output-dir ./atlas_output \
    --load

```

## 🛠️ Configuration

Settings live on the `AtlasConfig` dataclass in `codebase_atlas/config.py`:

```python
# Key fields (defaults)
max_files_per_child: int = 10   # Files per children/*.md
base_max_loc: int = 100         # code_atlas.md line limit
impact_depth: int = 3           # Track call chains 3 levels deep
risk_threshold_high: int = 3    # 3+ dependents = HIGH risk
risk_threshold_medium: int = 2  # 2 dependents = MEDIUM risk
```

### Ignore Directories

Additional directories can be ignored via CLI (from `codebase/`) or config:

```bash
python -m modules.codebase_atlas.main --ignore-dirs docs examples deprecated
```

```python
# config.py — ignore_dirs is a field on AtlasConfig
config.ignore_dirs.update({'docs', 'examples', 'deprecated'})
```

### Add custom entry point patterns

`ENTRY_POINT_PATTERNS['python']` is a real constant in `config.py`:

```python
ENTRY_POINT_PATTERNS['python'].append('app.run')
```

### Adjust impact depth (default: 3)

```python
config.impact_depth = 5  # Track deeper call chains (slower)
```

### Change risk thresholds

```python
config.risk_threshold_high = 5    # More lenient
config.risk_threshold_medium = 3  # default is 2
```

### Group Files by Functionality

Grouping is directory/heuristic-based via `get_file_category()` and `MODULE_CATEGORIES` in `config.py`. There is no `CUSTOM_GROUPING` override.

---

### Language Support
- ✅ Python (AST-based parsing)
- ✅ JavaScript/TypeScript (regex + pattern matching)
- ✅ React (JSX/TSX component detection)
- ✅ HTML (template engine detection)
- ✅ JSON/YAML (config file analysis)

---

## 🏗️ Architecture

```
project_dir/
├── atlas_output/
│   ├── code_atlas.md           # Layer 1: Project overview (~100 LOC, <1000 tokens) - Agent reads this FIRST                         
│   ├── children/
│   │   ├── core.md             # Layer 2: Core module details (200-400 LOC)
│   │   ├── api.md              # Layer 2: API module details
│   │   ├── utils.md            # Layer 2: Utils module details
│   │   └── tests.md            # Layer 2: Tests module details
│   ├── graphdata.json          # Always generated (not just --serve). Consumed by code_rag agent tools. Contains project_id in metadata.
│   ├── code_rag.db             # Auto-generated SQLite DB with FTS5 from graphdata.json + source code
│   └── node_positions.json     # Saved by the viewer (--serve or --load); module copies under atlas_l0_stage1/<module>/
└── codebase/                      # Layer 3: Agent reads only when implementing
```

## 📖 Output Format

A single unified format designed for both LLM agents and human readers.
Functions include a signature and, when available, impact analysis and docstring inline.

```markdown
F001│main.py│250│⚡
S: Application entry point and initialization
D: ►F002,F005 ●pygame,numpy
C: GameManager│[start,update,render,shutdown]
   S: Manages game state and lifecycle
F: calculate_damage(attacker,target,crit=False)→int
   ↳Called by: F012,F045 | Calls: F024,F025
   ↳Impact: 🔴HIGH (3 dependents) | Breaks: [F012,F045,F050]
   S: Calculates final damage after applying armor, resistances,
   S: and critical hit modifiers.
```

### Symbol Legend
```
│  = Separator
►  = Internal dependency
●  = External library
⚡ = Entry point
⚛  = React component
↔  = Circular dependency
↳  = Impact analysis
S:  = Summary / docstring
🔴 = HIGH risk (3+ dependents)
🟡 = MEDIUM risk (2 dependents)
🟢 = LOW risk (1 dependent)
⚪ = SAFE (0 dependents)
```

### Navigation Flow
```
1. Agent reads code_atlas.md → Gets overview, entry points, critical deps
2. Agent identifies relevant module → Reads specific children/X.md
3. Agent reads actual source file only when line-level implementation is needed
```

---

## 📊 Performance

> One measured probe is checked in (`generated_reports/context_economy.json`); the project-size table below remains illustrative estimates.

| Project Size | Atlas Generation | Context Saved | Agent Speed |
|--------------|------------------|---------------|-------------|
| 5K LOC | ~2 sec | 70% | 3x faster |
| 10K LOC | ~5 sec | 65% | 3x faster |
| 50K LOC | ~20 sec | 75% | 4x faster |

---

# 📚 Project Structure

```
codebase_atlas/
├── config.py                # Configuration & constants
├── models.py                # Data structures
├── scanner.py               # File discovery
├── parsers/
│   ├── base_parser.py       # Abstract parser
│   ├── python_parser.py     # AST-based Python
│   ├── javascript_parser.py # JS/TS/React
│   ├── config_parser.py     # JSON/YAML
│   └── html_parser.py       # HTML templates
├── analyzers/
│   ├── dependency_analyzer.py   # Build dep graph
│   ├── impact_analyzer.py       # What-breaks-if
│   └── entry_point_detector.py  # Entry points
├── generators/
│   ├── base_generator.py        # Generate code_atlas.md
│   ├── detail_generator.py      # Generate children/*.md
├── utils/
│   ├── formatting.py            # Unified format with docstrings
│   └── io_helpers.py            # File I/O
├── graph/
│   ├── backend/
│   │   ├── renderers/
│   │   │   └── interactive_renderer.py
│   │   ├── graph_models.py
│   │   ├── graph_builder.py
│   │   ├── graph_serializer.py
│   │   └── serve.py
│   └── web/
│       ├── core/
│       │   ├── types.js
│       │   ├── state.js         # Persistent state: Pinned nodes, Saved layouts, Bookmarks, Filters ,User preferences
│       │   ├── events.js
│       │   ├── constants.js
│       │   └── storage.js
│       │
│       ├── render/
│       │   ├── renderer.js
│       │   ├── nodes.js
│       │   ├── edges.js
│       │   ├── clusters.js
│       │   └── styles.js
│       │
│       ├── viewport/
│       │   ├── viewport.js         # Provides: mouse wheel zoom,trackpad zoom,middle mouse pan,space+drag pan,fit to view,center on node, coordinate transforms
│       │   └── navigation.js       # Responsibilities:focus node, go to node, jump to cluster, zoom to selection, zoom to bounds, fitGraph. Consumes: viewport, state, renderer
│       │
│       ├── interaction/            # Reason: These consume renderer + viewport + state.
│       │   ├── drag.js             # Provides: node dragging,multi-node dragging,position updates,state updates. Uses:events,selection,viewport,state
│       │   ├── selection.js        # Almost every interaction starts with selection.Purpose: click node, shift-click, ctrl-click, multi-select, box selection, clear selection
│       │   ├── events.js           # Unified DOM→State event translation.Handles: SVG click, node click,edge click,cluster click,background click,hover,selection, pointerdown, pointermove, pointerup, wheel, keyboard
│       │   └── interaction.js      # Composition layer. Wires together: selection, drag, navigation, viewport, events
│       │
│       ├── layout/
│       │   └── layout.js           # Only if backend positions are missing or poor. Provides: force layout, hierarchical layout, cluster layout
│       │
│       ├── utils/
│       │   └── geometry.js
│       │
│       ├── bootstrap.js
│       ├── graph_viewer.html
│       └── graph_viewer.js
└── main.py                      # CLI entry point
```

---

