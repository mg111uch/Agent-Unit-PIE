"""Deterministic code generation for fitted mechanisms (H08).

`emit()` writes `generated/<link>_vN.py` exactly once. Re-emitting identical
content is reported as a no-op; different content at the same version is
refused. Generated code imports only NumPy and exposes `apply(...)`, so it can
be registered with the H03 forms registry without editing engine files.
"""
from __future__ import annotations

import hashlib
import importlib.util
import pprint
import re
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from modules.model_discovery import mechanisms

REPO_ROOT = Path(__file__).resolve().parents[3]
GENERATED_DIR = Path(__file__).resolve().parent / "generated"
VERSION_RE = re.compile(r"^v(\d+)$")


class CodegenError(ValueError):
    pass


def _slug(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9_]+", "_", str(text).lower()).strip("_")
    if not cleaned or cleaned[0].isdigit():
        cleaned = f"link_{cleaned}"
    return cleaned


def _ident(text: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", str(text)).strip("_")
    return cleaned or "x"


def _clean(value: Any) -> Any:
    if isinstance(value, float):
        return round(value, 10)
    if isinstance(value, Mapping):
        return {str(k): _clean(v) for k, v in sorted(value.items())}
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    return value


def _literal(value: Any) -> str:
    return pprint.pformat(_clean(value), sort_dicts=True, width=88)


def _signature(features: Sequence[str]) -> Tuple[str, List[str], List[str]]:
    names = [_ident(f) for f in features]
    first = names[0]
    rest = names[1:]
    args = [first] + [f"{name}=None" for name in rest]
    return first, rest, args


def _load_lines(features: Sequence[str], params: Mapping[str, Any],
                defaults: Mapping[str, float], form: str) -> Tuple[List[str], List[str]]:
    first, rest, _ = _signature(features)
    lines = [f"    f0 = np.asarray({first}, dtype=float)"]
    if form in ("saturating", "threshold"):
        lines.append("    f0 = np.clip(f0, 0.0, None)")
    if form == "log_log":
        lines.append("    f0 = np.clip(f0, 1e-12, None)")
    for i, name in enumerate(rest, start=1):
        default = defaults.get(name, 0.0)
        lines.append(f"    f{i} = FEATURE_DEFAULTS.get({name!r}, {float(default)!r}) if {name} is None else {name}")
        lines.append(f"    f{i} = np.asarray(f{i}, dtype=float)")
        if form == "log_log":
            lines.append(f"    f{i} = np.clip(f{i}, 1e-12, None)")
    return lines, [f"f{i}" for i in range(len(features))]


def _predict_expr(form: str, features: Sequence[str], params: Mapping[str, Any]) -> str:
    n = len(features)
    if form == "linear":
        terms = [f'p["b0"]'] + [f'p["b{i + 1}"]*f{i}' for i in range(n)]
        return " + ".join(terms)
    if form == "log_log":
        terms = [f'p["b0"]'] + [f'p["b{i + 1}"]*np.log(f{i})' for i in range(n)]
        return "np.exp(" + " + ".join(terms) + ")"
    if form == "saturating":
        terms = [f'p["b0"]', 'p["b1"]*(f0/(f0+p["half"]))']
        terms += [f'p["b{i + 2}"]*f{i}' for i in range(1, n)]
        return " + ".join(terms)
    if form == "threshold":
        terms = [f'p["b0"]',
                 'p["b1"]*(1.0/(1.0+np.exp(-np.clip((f0-p["threshold"])*p["sharpness"], -60.0, 60.0))))']
        terms += [f'p["b{i + 2}"]*f{i}' for i in range(1, n)]
        return " + ".join(terms)
    raise CodegenError(f"{form} cannot be emitted")


def _header(link_id: str, form: str, features: Sequence[str],
            metadata: Mapping[str, Any], params: Mapping[str, Any]) -> Dict[str, Any]:
    header = dict(metadata)
    header.update({"link": link_id, "form": form, "features": list(features),
                   "equation": mechanisms.equation(form, params, features)})
    return _clean(header)


def render(link_id: str, form: str, params: Mapping[str, Any], *,
           features: Sequence[str], metadata: Mapping[str, Any],
           defaults: Optional[Mapping[str, float]] = None) -> str:
    if form not in ("linear", "log_log", "saturating", "threshold"):
        raise CodegenError(f"{form} cannot be emitted")
    if not features:
        raise CodegenError("at least one feature is required")
    defaults = {str(k): float(v) for k, v in (defaults or {}).items()}
    clean = {k: v for k, v in _clean(dict(params)).items()
             if not str(k).startswith("_") and k != "tier_effects"}
    header = _header(link_id, form, features, metadata, clean)
    first, rest, args = _signature(features)
    load_lines, fnames = _load_lines(features, clean, defaults, form)
    expr = _predict_expr(form, features, clean)
    signature = ", ".join(args + ["**overrides"])
    body = "\n".join(load_lines)
    return (
        f'"""Generated mechanism {link_id} ({form}); do not edit by hand.\n\n'
        f'Source rows, truth tier, confidence, fit error and manifest version are in\n'
        f'HEADER. Generated by modules.model_discovery.codegen (H08).\n"""\n'
        "from __future__ import annotations\n\n"
        "import numpy as np\n\n"
        f"LINK = {link_id!r}\n"
        f"FORM = {form!r}\n"
        f"PARAMS = {_literal(clean)}\n"
        f"FEATURE_DEFAULTS = {_literal(defaults)}\n"
        f"HEADER = {_literal(header)}\n\n\n"
        f"def apply({signature}):\n"
        '    """Evaluate the fitted mechanism; first feature is positional."""\n'
        "    p = {**PARAMS, **overrides}\n"
        f"{body}\n"
        f"    return {expr}\n\n\n"
        f"def mechanism({signature}):\n"
        f'    return apply({", ".join([first] + [f"{n}={n}" for n in rest])}, **overrides)\n\n\n'
        '__all__ = ["LINK", "FORM", "PARAMS", "FEATURE_DEFAULTS", "HEADER", "apply", "mechanism"]\n'
    )


def _repo_relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path)


def next_version(link_id: str, generated_dir: Optional[Path] = None) -> str:
    folder = Path(generated_dir) if generated_dir is not None else GENERATED_DIR
    slug = _slug(link_id)
    numbers = []
    for path in folder.glob(f"{slug}_v*.py") if folder.is_dir() else []:
        match = VERSION_RE.match(path.stem[len(slug) + 1:])
        if match:
            numbers.append(int(match.group(1)))
    return f"v{(max(numbers) + 1) if numbers else 1}"


def emit(link_id: str, form: str, params: Mapping[str, Any], *,
         features: Sequence[str], metadata: Mapping[str, Any],
         defaults: Optional[Mapping[str, float]] = None,
         version: str = "v1",
         generated_dir: Optional[Path] = None) -> Dict[str, Any]:
    if not VERSION_RE.match(str(version)):
        raise CodegenError("version must look like v1, v2, ...")
    folder = Path(generated_dir) if generated_dir is not None else GENERATED_DIR
    folder.mkdir(parents=True, exist_ok=True)
    slug = _slug(link_id)
    path = folder / f"{slug}_{version}.py"
    content = render(link_id, form, params, features=features,
                     metadata=metadata, defaults=defaults)
    clean = {k: v for k, v in _clean(dict(params)).items()
             if not str(k).startswith("_") and k != "tier_effects"}
    header = _header(link_id, form, features, metadata, clean)
    if path.exists():
        existing = path.read_text()
        if existing == content:
            return {"path": str(path), "relative": _repo_relative(path),
                    "written": False, "identical": True, "version": version,
                    "form": form, "params": clean, "header": header}
        raise CodegenError(f"refusing to overwrite {path}; emit a new version")
    tmp = path.with_suffix(".py.tmp")
    tmp.write_text(content)
    tmp.replace(path)
    digest = hashlib.sha256(content.encode()).hexdigest()
    return {"path": str(path), "relative": _repo_relative(path),
            "written": True, "identical": False, "version": version,
            "form": form, "params": clean, "header": header, "sha256": digest}


def register_candidate(registry, report: Mapping[str, Any], emitted: Mapping[str, Any],
                       *, version: Optional[str] = None) -> Dict[str, Any]:
    version = version or emitted.get("version") or "v1"
    model_id = str(report["link_id"])
    existing = registry.record(model_id, version)
    if existing is not None:
        return {"registered": False, "record": existing,
                "reason": "already registered; registry is immutable"}
    header = emitted.get("header") or {}
    spec = {"code_path": emitted.get("relative"), "equations": header.get("equation")}
    provenance = {"manifest_version": header.get("manifest_version"),
                  "rows_used": report.get("n_rows"),
                  "cities": report.get("cities"),
                  "source_rows": header.get("source_rows")}
    record = registry.register(
        model_id, version, specification=spec, provenance=provenance,
        assumptions=header.get("assumptions") or [],
        limitations=header.get("limitations") or [],
        train_set={"cities": report.get("cities"), "rows": report.get("n_rows")},
        validation_set={"status": report.get("validation_status"),
                        "selected_by": report.get("selected_by"),
                        "loco": (report.get("winner") or {}).get("loco")},
        parameters=emitted.get("params") or {},
        prediction_error=header.get("fit_error"),
        uncertainty=header.get("uncertainty"),
        experiment_log_ids=header.get("experiment_log_ids") or [],
        status="candidate")
    return {"registered": True, "record": record}


def load_generated(path: str | Path):
    path = Path(path)
    spec = importlib.util.spec_from_file_location(f"generated_{_slug(path.stem)}", path)
    if spec is None or spec.loader is None:
        raise CodegenError(f"cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def register_with_forms(name: str, path: Optional[str | Path] = None, *,
                        module=None, overwrite: bool = False) -> str:
    """Register a generated `apply` through the H03 forms registry."""
    from modules.simulators.popula_dyn.ext import forms

    module = module or load_generated(path)
    forms.register(name, module.apply, overwrite=overwrite)
    return name


__all__ = ["CodegenError", "GENERATED_DIR", "render", "emit", "next_version",
           "register_candidate", "load_generated", "register_with_forms"]
