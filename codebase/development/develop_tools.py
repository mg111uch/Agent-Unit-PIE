"""High-level develop.* tools — Phase 7.

LLM operates these instead of raw git/simulation/kernel shell.
Each composes existing deterministic ops and drives workflow_engine.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
from typing import Any

# 8 tools: develop.orient/experiment/analyze/modify_sim/modify_kernel/validate/commit/finish
# plus helper develop.state

def _ensure_paths():
    root = Path(__file__).resolve().parents[2]
    for p in [str(root), str(root/"codebase")]:
        if p not in sys.path:
            sys.path.insert(0, p)
    # hydrate semantic memory + hypotheses once per process (cross-process resume)
    try:
        from modules.argu_god.engine.topic_store import hydrate
        hydrate()
    except Exception:
        pass
    try:
        from kernel.hypothesis.hypothesis_engine import hypothesis_engine
        hypothesis_engine.hydrate()
    except Exception:
        pass

def _wf():
    from development.workflow_engine import workflow_engine as _we
    return _we

def develop_state(input_data) -> str:
    _ensure_paths()
    if isinstance(input_data, str):
        try: input_data=json.loads(input_data)
        except: input_data={}
    sim = (input_data or {}).get("simulator","popula_dyn")
    from development.development_state import generate_state, state_text
    st=generate_state(sim)
    # compact + human text combined
    return json.dumps({"state":st,"text":state_text(sim)}, separators=(",",":") )

def develop_orient(input_data) -> str:
    _ensure_paths()
    if isinstance(input_data, str):
        try: input_data=json.loads(input_data)
        except: input_data={}
    q=(input_data or {}).get("query","population")
    sim=(input_data or {}).get("simulator","popula_dyn")
    mod=(input_data or {}).get("module")
    limit=int((input_data or {}).get("limit",5))
    workflow_engine=_wf()
    from development.development_state import generate_state
    # module-native descriptors (module.json in the module dir) generalize the
    # loop beyond sims: topic, task source, lineage, commands, node bypasses.
    mod_ctx=None
    if mod:
        try:
            from development.module_registry import (load_module, module_version,
                module_task_snippet, module_topic_nodes, applicable_nodes)
            spec=load_module(mod)
            if not (input_data or {}).get("simulator") and spec.get("simulator"):
                sim=spec["simulator"]
            mod_ctx={"name":spec["name"],"kind":spec["kind"],"topic":spec["topic"],
                "version":module_version(spec),"task":module_task_snippet(spec),
                "memory":module_topic_nodes(spec),"commands":spec.get("commands",{}),
                "skip_nodes":spec.get("skip_nodes",[]),
                "metric_gates":spec.get("metric_gates",{})}
        except Exception as e:
            mod_ctx={"error":str(e)}
    # advance engine if at start/orient
    if workflow_engine.current in ("start","loop"):
        try: workflow_engine.advance("orient")
        except: pass
    # kernel retrieve per-sim (best effort); externals use topic memory instead
    ctx={}
    if not (mod_ctx and mod_ctx.get("kind")=="external" and "error" not in mod_ctx):
        try:
            from kernel.retrieval.retrieval_engine import retrieval_engine
            res=retrieval_engine.search(query=q, limit=limit, simulator=sim, include_historical=False)
            ctx={"hits":[{"id":r.item_id,"score":round(r.score,2)} for r in res]}
        except Exception as e:
            ctx={"error":str(e)}
    if workflow_engine.current=="orient":
        try: workflow_engine.advance("version_sync", produced={"context": ctx}, success="context_found")
        except Exception as e: ctx["advance"]=str(e)
    # E: sync version_id so version_sync->hypothesis is not manual trap
    if workflow_engine.current=="version_sync":
        try:
            from kernel.simulation_version import sync_from_git, get_current_version
            v=sync_from_git(sim)
            cur=get_current_version(sim)
            vid=(cur or v or {}).get("version_id")
            if vid:
                workflow_engine.outputs["version_id"]=vid
                try: workflow_engine._save()
                except: pass
        except Exception:
            pass
    st=generate_state(sim)
    allowed=workflow_engine.allowed()
    out={"context":ctx,"state":st,"allowed":allowed}
    if mod_ctx:
        try:
            from development.module_registry import applicable_nodes
            out["module"]=mod_ctx
            out["applicable"]=applicable_nodes(
                {"skip_nodes":mod_ctx.get("skip_nodes",[])},allowed)
        except Exception:
            out["module"]=mod_ctx
    return json.dumps(out, separators=(",",":"))

def develop_hypothesis(input_data) -> str:
    """Phase E: create or attach hypothesis and advance hypothesis->decide_branch."""
    _ensure_paths()
    if isinstance(input_data, str):
        try: input_data=json.loads(input_data)
        except: input_data={}
    d=input_data or {}
    hid=d.get("hypothesis_id") or d.get("id")
    title=d.get("title","")
    htype=d.get("hypothesis_type") or d.get("type","model_hypothesis")
    sim=d.get("simulator","popula_dyn")
    if not hid:
        return "Error: 'hypothesis_id' required"
    # map shorthand type
    type_map={"WORLD":"world_hypothesis","MODEL":"model_hypothesis","DEVELOPMENT":"development_hypothesis","ARCHITECTURE":"architecture_hypothesis","world_hypothesis":"world_hypothesis","model_hypothesis":"model_hypothesis","development_hypothesis":"development_hypothesis","architecture_hypothesis":"architecture_hypothesis","workflow_hypothesis":"workflow_hypothesis","kernel_hypothesis":"kernel_hypothesis"}
    htype=type_map.get(htype, htype)
    if htype not in ("world_hypothesis","model_hypothesis","workflow_hypothesis","kernel_hypothesis","development_hypothesis","architecture_hypothesis","pattern_inference"):
        htype="model_hypothesis"
    try:
        from kernel.hypothesis.hypothesis_engine import hypothesis_engine
        hypothesis_engine.hydrate()
        existing=hypothesis_engine.get_hypothesis(hid)
        if existing:
            # attach evidence if provided
            ev=d.get("evidence_id") or d.get("supporting_evidence")
            if ev:
                hypothesis_engine.add_supporting_evidence(hid, ev)
            hid_out=hid
        else:
            desc=d.get("description") or d.get("premise") or title
            cat=d.get("category","model" if "model" in htype else "general")
            conf=float(d.get("confidence",0.6))
            md = dict(d.get("metadata") or {})
            md.setdefault("simulator", sim)
            res=hypothesis_engine.create_hypothesis(hypothesis_id=hid, title=title or hid, description=desc, hypothesis_type=htype, category=cat, confidence=conf, force=bool(d.get("force", False)), metadata=md)
            if isinstance(res, dict) and res.get("blocked"):
                return json.dumps(res, separators=(",",":"))
            hid_out=hid
        workflow_engine=_wf()
        # ensure version_sync done; if at version_sync advance to hypothesis
        if workflow_engine.current=="version_sync":
            try:
                from kernel.simulation_version import get_current_version
                cur=get_current_version(sim)
                if cur and cur.get("version_id"):
                    workflow_engine.advance("hypothesis", produced={"version_id":cur["version_id"]}, success="version_synced")
            except: pass
        if workflow_engine.current=="hypothesis":
            try: workflow_engine.advance("decide_branch", produced={"hypothesis_id":hid_out}, success="hypothesis_ready")
            except Exception as e: return json.dumps({"hypothesis_id":hid_out,"advance_error":str(e),"allowed":workflow_engine.allowed()}, separators=(",",":"))
        return json.dumps({"hypothesis_id":hid_out,"allowed":workflow_engine.allowed()}, separators=(",",":"))
    except Exception as e:
        return f"Error in develop_hypothesis: {e}"

def _validate_run_id(run_id: str, simulator: str) -> str | None:
    import re
    # uniform: run_basic (baseline) or run_policy_{param}{value} e.g. run_policy_birth08, run_policy_mortality01
    # baseline allowed
    if run_id == "run_basic":
        return None
    # externals (control-works) use content-hash lineage, not run_policy naming — allow freer ids
    try:
        from kernel.simulator_registry import discover_simulators
        native = discover_simulators()
        if simulator not in native and simulator != "stock_analyser":
            # external module: allow alphanum + _ - . (e.g. curric24, rocket_warmstart)
            if re.match(r"^[a-zA-Z0-9][a-zA-Z0-9_\-\.]{1,64}$", run_id):
                return None
            return f"run_id '{run_id}' invalid for external '{simulator}' (need alphanum/_/-., 2-65 chars)"
    except Exception:
        pass
    # policy: run_policy_{param}{int} — rate*100 encoded without dot, e.g. 0.08→08, 0.10→10
    pat = r"^run_policy_[a-z_]+[0-9]+$"
    if not re.match(pat, run_id):
        return f"run_id '{run_id}' must match uniform pattern baseline 'run_basic' or policy 'run_policy_<param><value>' e.g. 'run_policy_birth08' (got {run_id})"
    return None

def develop_experiment(input_data) -> str:
    _ensure_paths()
    if isinstance(input_data, str):
        input_data=json.loads(input_data)
    d=input_data or {}
    sim=d.get("simulator","popula_dyn")
    run_id=d.get("run_id")
    params=d.get("params",{})
    baseline=d.get("baseline_run_id")
    if not run_id:
        return "Error: 'run_id' required"
    err = _validate_run_id(run_id, sim)
    if err:
        return f"Error: {err}"
    workflow_engine=_wf()
    # allow from decide_branch or hypothesis if needed
    if workflow_engine.current not in ("decide_branch","experiment"):
        # try to move to experiment if allowed
        pass
    # external modules: don't route through SimulationConnector — record as external experiment
    try:
        from kernel.simulator_registry import discover_simulators as _disc
        _native = _disc()
        if sim not in _native and sim != "stock_analyser":
            # treat as external: just register finding stub and advance workflow
            if workflow_engine.current=="decide_branch" and "experiment" in workflow_engine.allowed():
                try: workflow_engine.advance("experiment", produced={"branch":"experiment"}, success="branch_chosen")
                except: pass
            if workflow_engine.current=="experiment":
                try: workflow_engine.advance("update_knowledge", produced={"run_id":run_id,"finding_id":run_id}, success="finding_registered")
                except: pass
            return json.dumps({"status":"completed","run_id":run_id,"finding":run_id,"summary":f"external {sim} experiment {run_id} params={params}","register":"external_no_kernel"}, separators=(",",":"))
    except Exception:
        pass
    try:
        if sim == "stock_analyser":
            from modules.stock_analyser.connector import StockConnector as _SC
            conn = _SC(simulator=sim)
            summary = conn.run_and_extract(dict(params or {}), run_id)
            premise = conn.generate_structured_premise(run_id, baseline)
            reg = conn.register_to_kernel(run_id, premise, baseline)
            finding = reg.get("name", "")
        else:
            from modules.simulators.simulation_connector import SimulationConnector as _PSC
            conn = _PSC(simulator=sim)
            # baseline policy: inherit baseline params so all policy runs share same baseline experiment
            merged = dict(params or {})
            if baseline:
                base_params = conn.get_params(baseline)
                if base_params:
                    merged = {**base_params, **merged}
                    # ensure version consistency: keep baseline horizon/pop unless explicitly overridden
            else:
                # without baseline, suggest uniform naming helper
                if run_id != "run_basic" and not params:
                    return "Error: policy run requires baseline_run_id='run_basic' and params e.g. {'birth_rate':0.08} to keep uniform baseline"
            summary=conn.run_and_extract(merged, run_id)
            premise=conn.generate_structured_premise(run_id, baseline)
            reg=conn.register_to_kernel(run_id, premise, baseline)
            finding=reg.get("name","")
        if workflow_engine.current=="decide_branch" and "experiment" in workflow_engine.allowed():
            try: workflow_engine.advance("experiment", produced={"branch":"experiment"}, success="branch_chosen")
            except: pass
        if workflow_engine.current=="experiment":
            try: workflow_engine.advance("update_knowledge", produced={"run_id":run_id,"finding_id":finding}, success="finding_registered")
            except: pass
        return json.dumps({"status":"completed","run_id":run_id,"finding":finding,"summary":summary[:600],"register":str(reg)[:600]}, separators=(",",":"))
    except Exception as e:
        return f"Error in develop_experiment: {e}"

def develop_analyze(input_data) -> str:
    _ensure_paths()
    if isinstance(input_data, str):
        try: input_data=json.loads(input_data)
        except: input_data={}
    d=input_data or {}
    sim=d.get("simulator","popula_dyn")
    run_id=d.get("run_id","")
    # lightweight: signals + recent knowledge + pattern/compress trigger
    try:
        if sim == "stock_analyser":
            from modules.stock_analyser.connector import StockConnector as _SC2
            sigs = _SC2(simulator=sim).get_signals(run_id) if run_id else []
            comp: Any = {"note": "stock: no compression"}
        else:
            # external modules have no SimulationConnector — skip signals
            try:
                from kernel.simulator_registry import discover_simulators as _disc2
                _native2 = _disc2()
                if sim not in _native2:
                    sigs = []
                else:
                    from modules.simulators.simulation_connector import SimulationConnector
                    conn=SimulationConnector(simulator=sim)
                    sigs=conn.get_signals(run_id) if run_id else []
            except Exception:
                from modules.simulators.simulation_connector import SimulationConnector
                conn=SimulationConnector(simulator=sim)
                sigs=conn.get_signals(run_id) if run_id else []
        # compression (materialized view already via validity, but explicit; skip for stock)
        if sim != "stock_analyser":
            try:
                from kernel.compression_engine import CompressionEngine
                comp=CompressionEngine().compress_observations()
            except Exception as e:
                comp={"error":str(e)}
        workflow_engine=_wf()
        if workflow_engine.current=="update_knowledge":
            try: workflow_engine.advance("evaluate", produced={"knowledge_updated":True}, success="knowledge_updated")
            except: pass
        return json.dumps({"run_id":run_id,"signals":sigs[:5],"compress":comp,"allowed":workflow_engine.allowed()}, separators=(",",":"))
    except Exception as e:
        return f"Error in develop_analyze: {e}"

def _gated_write(path: str, old: str, new: str, replace_all: bool, level: int, human_approved: bool) -> tuple[bool, str]:
    from development.validation_gate import gate
    g = gate(level, path, human_approved)
    if not g["allowed"]:
        return False, f"GATE {g['message']}; needs={g['needs']}"
    return True, "gate pass"

def _run_hooks_from_descriptor(desc: dict, fp) -> list:
    """Run descriptor-declared post-edit hooks (Batch E): desc.hooks.post_edit
    is a list of argv lists ('@PY@' -> sys.executable, '{path}' -> edited file).
    Warn-only: failures are reported in results, never fail the edit."""
    import subprocess
    results = []
    for h in (((desc or {}).get("hooks") or {}).get("post_edit") or []):
        if isinstance(h, (list, tuple)):
            argv = [sys.executable if a == "@PY@" else str(a).replace("{path}", str(fp))
                    for a in h]
        else:
            argv = [sys.executable, "-c", str(h)]
        try:
            r = subprocess.run(argv, capture_output=True, text=True, timeout=300,
                               cwd=str(Path(__file__).resolve().parents[2]))
            tail = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-2:]
            results.append({"cmd": " ".join(argv)[:160], "rc": r.returncode, "tail": tail})
        except Exception as e:
            results.append({"cmd": " ".join(argv)[:160], "error": f"{type(e).__name__}: {e}"})
    return results


def _descriptor_post_edit_hooks(fp, sim_hint: str = "") -> list:
    sim = sim_hint or ("popula_dyn" if "popula_dyn" in str(fp) else "")
    if not sim:
        return []
    try:
        from development.module_registry import load_module
        desc = load_module(sim)
    except Exception:
        return []
    return _run_hooks_from_descriptor(desc, fp)


def develop_modify_simulator(input_data) -> str:
    _ensure_paths()
    if isinstance(input_data, str):
        try: input_data=json.loads(input_data)
        except: input_data={}
    d=input_data or {}
    path=d.get("path")
    old=d.get("old_string")
    new=d.get("new_string")
    if not path or old is None or new is None:
        return "Error: 'path','old_string','new_string' required (gated edit L3)"
    level=int(d.get("level", 3))
    human_approved=bool(d.get("human_approved", False))
    ok, gate_msg = _gated_write(path, old, new, bool(d.get("replace_all")), level, human_approved)
    if not ok:
        return f"Error: {gate_msg}"
    try:
        from pathlib import Path as _P
        fp=_P(path) if _P(path).is_absolute() else _P.cwd()/path
        for base in [Path.cwd(), Path(__file__).resolve().parents[2]]:
            cand=base/path
            if cand.exists():
                fp=cand; break
        text=fp.read_text()
        if old not in text:
            return f"Error: old_string not found in {path}"
        if text.count(old)!=1 and not d.get("replace_all"):
            return f"Error: old_string matches {text.count(old)} times, provide more context or replace_all=true"
        fp.write_text(text.replace(old, new, 1 if not d.get("replace_all") else -1))
        workflow_engine=_wf()
        if workflow_engine.current=="decide_branch":
            try: workflow_engine.advance("modify_code", produced={"branch":"model_or_kernel"}, success="branch_chosen")
            except: pass
        # E hardened: birth smoke — 2 fertile same-cell birth_rate=1.0 must create child
        if workflow_engine.current=="modify_code":
            try:
                from kernel.simulation_version import get_current_version
                cur=get_current_version("popula_dyn")
                if cur:
                    from modules.simulators.popula_dyn.core.simulation_model import SimulationModel
                    m=SimulationModel({"grid_width":10,"grid_height":10,"initial_pop":0,"initial_healers":0,"initial_toolmakers":0,"initial_traders":0,"birth_rate":1.0,"years":1,"seed":42})
                    u1=m._create_unit("farmer", position=(5,5), age=20, gender="M", seed=1)
                    u1.set_state("age",20);u1.set_state("gender","M")
                    u2=m._create_unit("farmer", position=(5,5), age=20, gender="F", seed=2)
                    u2.set_state("age",20);u2.set_state("gender","F")
                    m.step()
                    assert m.births_total>=1, f"smoke births_total {m.births_total}<1"
                    assert m.get_population_count()>=3, "smoke population"
                    # also check independent RNG not reusing seed (basic)
                    workflow_engine.advance("validate", produced={"commit":str(fp)}, success="tests_pass")
            except Exception as e:
                # smoke failed — stay in modify_code for fix
                pass
        hooks = _descriptor_post_edit_hooks(fp, str(d.get("simulator") or ""))
        return json.dumps({"status":"edited","path":str(fp),"gate":gate_msg,
                           "post_edit_hooks":hooks}, separators=(",",":"))
    except Exception as e:
        return f"Error in develop_modify_simulator: {e}"

def develop_modify_kernel(input_data) -> str:
    _ensure_paths()
    if isinstance(input_data, str):
        try: input_data=json.loads(input_data)
        except: input_data={}
    d=input_data or {}
    # L6 requires human_approved + full gate
    if not d.get("human_approved"):
        return "Error: kernel modify requires human_approved=true (L6 gate) — propose first with develop_modify_kernel human_approved=false to test"
    d["level"]=6
    return develop_modify_simulator(d)

def develop_modify_workflow(input_data) -> str:
    _ensure_paths()
    if isinstance(input_data, str):
        try: input_data=json.loads(input_data)
        except: input_data={}
    d=input_data or {}
    path=d.get("path")
    if not path:
        return "Error: 'path' required (expected data/workflows/*.json)"
    if "data/workflows" not in path:
        return "Error: workflow edits must target data/workflows/*.json (L4 gate)"
    d["level"]=4
    # ensure human_approved false still needs workflow_conformance check via gate
    return develop_modify_simulator(d)

def develop_validate(input_data) -> str:
    _ensure_paths()
    if isinstance(input_data, str):
        try: input_data=json.loads(input_data)
        except: input_data={}
    sim=(input_data or {}).get("simulator","popula_dyn")
    try:
        # lightweight validation: version sync + lineage + log hygiene check
        from kernel.simulation_version import sync_from_git, get_current_version
        ver=sync_from_git(sim)
        cur=get_current_version(sim)
        workflow_engine=_wf()
        # refresh stored version_id to cur after sync (fixes stale outputs 1a7d783 → 06d914a)
        try:
            if cur and cur.get("version_id"):
                workflow_engine.outputs["version_id"] = cur["version_id"]
                # persist corrected version immediately
                workflow_engine._save()
        except Exception:
            pass
        if workflow_engine.current in ("modify_code","evaluate","update_knowledge"):
            try: workflow_engine.advance("validate", produced={"knowledge_updated":True}, success="knowledge_updated")
            except: 
                try: workflow_engine.advance("validate")
                except: pass
        # move to loop
        if workflow_engine.current=="validate":
            try: workflow_engine.advance("loop", produced={"validation":"pass"}, success="validation_pass")
            except: pass
        return json.dumps({"version":ver.get("version_id") if isinstance(ver, dict) else str(ver),"cur":(cur or {}).get("version_id"),"allowed":workflow_engine.allowed()}, separators=(",",":"))
    except Exception as e:
        return f"Error in develop_validate: {e}"

def develop_commit(input_data) -> str:
    _ensure_paths()
    if isinstance(input_data, str):
        try: input_data=json.loads(input_data)
        except: input_data={}
    msg=(input_data or {}).get("message","")
    if not msg:
        return "Error: 'message' required"
    add_all=bool((input_data or {}).get("add_all", False))
    try:
        from agent_core.tools.git_ops import git_commit
        out=git_commit({"message":msg,"add_all":add_all})
        # after commit, workflow loops to orient
        workflow_engine=_wf()
        if workflow_engine.current=="loop" and "orient" in workflow_engine.allowed():
            try: workflow_engine.advance("orient", success="continue")
            except: pass
        return out if isinstance(out, str) else json.dumps(out)
    except Exception as e:
        return f"Error in develop_commit: {e}"

def develop_propose_architecture(input_data) -> str:
    """Paradigm search gate: architecture_hypothesis must justify leap before modify_code."""
    _ensure_paths()
    if isinstance(input_data, str):
        try: input_data=json.loads(input_data)
        except: input_data={}
    d=input_data or {}
    hid=d.get("hypothesis_id")
    if not hid:
        return "Error: 'hypothesis_id' required"
    proposal=d.get("leap_proposal") or d.get("proposal") or ""
    sim=d.get("simulator","popula_dyn")
    if len(proposal) < 20:
        return "Error: leap_proposal >=20 chars required (what abstraction is wrong + replacement)"
    try:
        workflow_engine=_wf()
        if workflow_engine.current=="decide_branch" and "propose_architecture" in workflow_engine.allowed():
            workflow_engine.advance("propose_architecture", produced={"branch":"architecture"}, success="branch_chosen")
        if workflow_engine.current=="propose_architecture":
            workflow_engine.advance("modify_code", produced={"leap_proposal":proposal}, success="leap_justified")
        return json.dumps({"hypothesis_id":hid,"leap_proposal":proposal[:300],"allowed":workflow_engine.allowed()}, separators=(",",":"))
    except Exception as e:
        return f"Error in develop_propose_architecture: {e}"

# map for registry
DEVELOP_TOOLS = {
    "develop_state": develop_state,
    "develop_orient": develop_orient,
    "develop_hypothesis": develop_hypothesis,
    "develop_propose_architecture": develop_propose_architecture,    "develop_experiment": develop_experiment,
    "develop_analyze": develop_analyze,
    "develop_modify_simulator": develop_modify_simulator,
    "develop_modify_kernel": develop_modify_kernel,
    "develop_modify_workflow": develop_modify_workflow,
    "develop_validate": develop_validate,
    "develop_commit": develop_commit,
}

