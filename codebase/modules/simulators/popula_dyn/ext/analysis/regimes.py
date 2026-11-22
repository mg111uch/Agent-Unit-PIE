"""Binder regimes and readable rules (H10).

Binder sequences are compressed to an ordered token list (`materials>capital`),
clustered by normalized edit distance, and labelled by first/final binder. A
small deterministic CART-style tree (sklearn is not installed) then predicts the
regime from numeric parameters, and the tree is rendered as if/then rules.
Clustering is seeded and reproducible.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

MAX_THRESHOLDS = 32


def encode(sequence: Sequence[Any], names: Optional[Sequence[str]] = None) -> str:
    tokens: List[str] = []
    for value in sequence or []:
        if isinstance(value, (int, np.integer)) and names is not None:
            token = str(names[int(value)])
        else:
            token = str(value)
        if not tokens or tokens[-1] != token:
            tokens.append(token)
    return ">".join(tokens) if tokens else "none"


def tokens(code: str) -> List[str]:
    return [part for part in str(code).split(">") if part and part != "none"]


def edit_distance(a: Sequence[str], b: Sequence[str]) -> float:
    """Normalized Levenshtein distance between two token sequences."""
    a, b = list(a), list(b)
    if not a and not b:
        return 0.0
    previous = list(range(len(b) + 1))
    for i, left in enumerate(a, start=1):
        current = [i]
        for j, right in enumerate(b, start=1):
            current.append(min(previous[j] + 1, current[j - 1] + 1,
                               previous[j - 1] + (left != right)))
        previous = current
    return previous[-1] / max(len(a), len(b), 1)


def _medoid(codes: Sequence[str]) -> str:
    best = None
    for candidate in sorted(codes):
        total = sum(edit_distance(tokens(candidate), tokens(other))
                    for other in codes)
        if best is None or total < best[0]:
            best = (total, candidate)
    return best[1] if best else "none"


def cluster(codes: Sequence[str], k: int = 4, *,
            seed: int = 0, max_distance: float = 0.75) -> Dict[str, Any]:
    """Agglomerative clustering on unique codes; returns code→cluster mapping."""
    unique = sorted(set(str(code) for code in codes))
    if not unique:
        raise ValueError("no binder codes to cluster")
    order = list(np.random.default_rng(int(seed)).permutation(unique))
    groups: List[List[str]] = [[code] for code in order]
    while len(groups) > max(1, int(k)):
        best: Optional[Tuple[float, int, int]] = None
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                distance = edit_distance(tokens(_medoid(groups[i])),
                                         tokens(_medoid(groups[j])))
                if best is None or distance < best[0]:
                    best = (distance, i, j)
        if best is None or best[0] > float(max_distance):
            break
        _, i, j = best
        groups[i] = groups[i] + groups[j]
        groups.pop(j)
    mapping: Dict[str, int] = {}
    clusters = []
    for index, group in enumerate(groups):
        for code in group:
            mapping[code] = index
        clusters.append({"id": index, "medoid": _medoid(group),
                         "codes": sorted(group)})
    return {"mapping": mapping, "clusters": clusters, "seed": int(seed),
            "requested_k": int(k)}


def regime_labels(clusters: Sequence[Mapping[str, Any]]) -> Dict[int, str]:
    labels: Dict[int, str] = {}
    used: Dict[str, int] = {}
    for cluster in clusters:
        parts = tokens(str(cluster["medoid"]))
        first = parts[0] if parts else "none"
        last = parts[-1] if parts else "none"
        base = (f"{first}-bound" if first == last
                else f"{first}-bound then {last}-bound")
        used[base] = used.get(base, 0) + 1
        labels[int(cluster["id"])] = base if used[base] == 1 else f"{base} #{used[base]}"
    return labels


# --- decision tree -------------------------------------------------------
def _gini(y: np.ndarray) -> float:
    if len(y) == 0:
        return 0.0
    _, counts = np.unique(y, return_counts=True)
    share = counts / len(y)
    return float(1.0 - np.sum(share ** 2))


def _thresholds(values: np.ndarray) -> List[float]:
    unique = np.unique(values)
    if len(unique) <= 1:
        return []
    if len(unique) > MAX_THRESHOLDS:
        unique = np.unique(np.quantile(unique, np.linspace(0, 1, MAX_THRESHOLDS)))
    mids = (unique[:-1] + unique[1:]) / 2.0
    return [float(v) for v in np.unique(mids)]


def fit_tree(X: Any, y: Any, feature_names: Sequence[str], *,
             max_depth: int = 4, min_leaf: int = 5) -> Dict[str, Any]:
    X = np.asarray(X, dtype=float)
    y = np.asarray(y)
    if X.ndim != 2 or len(X) != len(y):
        raise ValueError("X and y disagree")
    classes = sorted(set(str(v) for v in y))
    y_codes = np.asarray([classes.index(str(v)) for v in y])

    def leaf(indices: np.ndarray) -> Dict[str, Any]:
        values, counts = np.unique(y_codes[indices], return_counts=True)
        label = classes[int(values[int(np.argmax(counts))])]
        return {"leaf": label, "n": int(len(indices)),
                "purity": round(float(counts.max() / counts.sum()), 4)}

    def build(indices: np.ndarray, depth: int) -> Dict[str, Any]:
        if (depth >= int(max_depth) or len(indices) < 2 * int(min_leaf)
                or len(np.unique(y_codes[indices])) == 1):
            return leaf(indices)
        parent = _gini(y_codes[indices])
        best: Optional[Tuple[float, int, float]] = None
        for feature in range(X.shape[1]):
            for threshold in _thresholds(X[indices, feature]):
                mask = X[indices, feature] <= threshold
                if mask.sum() < int(min_leaf) or (~mask).sum() < int(min_leaf):
                    continue
                gain = parent - (mask.sum() * _gini(y_codes[indices][mask])
                                 + (~mask).sum() * _gini(y_codes[indices][~mask])) / len(indices)
                if best is None or gain > best[0] + 1e-12:
                    best = (gain, feature, threshold)
        if best is None or best[0] <= 1e-12:
            return leaf(indices)
        _, feature, threshold = best
        mask = X[indices, feature] <= threshold
        return {"feature": str(feature_names[feature]),
                "feature_index": int(feature), "threshold": float(threshold),
                "gain": round(float(best[0]), 6), "n": int(len(indices)),
                "left": build(indices[mask], depth + 1),
                "right": build(indices[~mask], depth + 1)}

    return {"tree": build(np.arange(len(y)), 0), "classes": classes,
            "features": list(feature_names)}


def predict(tree: Mapping[str, Any], row: Mapping[str, float]) -> str:
    node = dict(tree or {})
    if "feature" not in node and "leaf" not in node and node.get("tree"):
        node = dict(node["tree"])
    while "leaf" not in node:
        value = float(row.get(node["feature"], 0.0))
        node = dict(node["left"] if value <= node["threshold"]
                    else node["right"])
    return str(node["leaf"])


def render_rules(model: Mapping[str, Any]) -> List[str]:
    lines: List[str] = []

    def walk(node: Mapping[str, Any], conditions: List[str]) -> None:
        if "leaf" in node:
            prefix = " and ".join(conditions) if conditions else "always"
            lines.append(f"if {prefix} -> {node['leaf']} "
                         f"(n={node['n']}, purity={node['purity']})")
            return
        test = f"{node['feature']} <= {node['threshold']:.6g}"
        walk(node["left"], conditions + [test])
        walk(node["right"], conditions + [f"{node['feature']} > {node['threshold']:.6g}"])

    walk(model["tree"], [])
    return lines


# --- analysis ------------------------------------------------------------
def _frame(records: Sequence[Mapping[str, Any]]):
    codes = [encode(record.get("binder_sequence") or []) for record in records]
    numeric_keys = None
    for record in records:
        keys = {k for k, v in (record.get("params") or {}).items()
                if isinstance(v, (int, float, np.number))}
        numeric_keys = keys if numeric_keys is None else numeric_keys & keys
    features = sorted(numeric_keys or [])
    X = np.asarray([[float(record["params"][k]) for k in features]
                    for record in records], dtype=float)
    return codes, features, X


def analyse(records: Sequence[Mapping[str, Any]], *, k: int = 4, seed: int = 0,
            max_depth: int = 4, min_leaf: int = 5,
            targets: Sequence[int] = (100, 1000)) -> Dict[str, Any]:
    if not records:
        raise ValueError("regime analysis needs at least one record")
    codes, features, X = _frame(records)
    clustered = cluster(codes, k=k, seed=seed)
    labels = [clustered["mapping"][code] for code in codes]
    names = regime_labels(clustered["clusters"])
    tree = fit_tree(X, labels, features, max_depth=max_depth,
                    min_leaf=min_leaf)
    table = []
    for entry in clustered["clusters"]:
        mask = np.asarray(labels) == entry["id"]
        row: Dict[str, Any] = {
            "id": entry["id"], "label": names[entry["id"]],
            "n": int(mask.sum()), "share": round(float(mask.mean()), 4),
            "medoid": entry["medoid"], "codes": entry["codes"],
            "median_final_multiple": round(float(np.median(
                [r["final_multiple"] for r, keep in zip(records, mask) if keep])), 4)}
        for target in targets:
            key = f"dual_pass_{int(target)}x"
            row[key] = round(float(np.mean([bool(r.get(key)) for r, keep
                                            in zip(records, mask) if keep])), 4)
        table.append(row)
    return {"n": len(records), "k": len(clustered["clusters"]), "seed": int(seed),
            "features": features, "regimes": table,
            "assignments": [names[label] for label in labels],
            "codes": codes,
            "rules": render_rules(tree),
            "tree": tree["tree"], "targets": [int(t) for t in targets]}


def render(report: Mapping[str, Any]) -> str:
    lines = [f"REGIMES — {report['n']} scenarios, k={report['k']} "
             f"(seed {report['seed']})",
             f"{'id':>2} {'regime':38} {'n':>5} {'share':>6} {'100x':>6} {'1000x':>6}",
             "-" * 70]
    for row in report["regimes"]:
        lines.append(f"{row['id']:>2} {row['label']:38} {row['n']:>5} "
                     f"{row['share']:>6.2f} {row.get('dual_pass_100x', 0):>6.2f} "
                     f"{row.get('dual_pass_1000x', 0):>6.2f}")
    lines += ["", "RULES"] + [f"  {line}" for line in report["rules"]]
    return "\n".join(lines)


__all__ = ["encode", "tokens", "edit_distance", "cluster", "regime_labels",
           "fit_tree", "predict", "render_rules", "analyse", "render"]
