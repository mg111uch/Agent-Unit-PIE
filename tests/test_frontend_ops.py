"""Frontend static tools: ui_map structure + ui_check pass/fail steps."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))

from agent_core.tools.frontend_ops import ui_check, ui_map  # noqa: E402


def _data(result):
    return json.loads(result.data) if isinstance(result.data, str) else {}


def _fixture(tmp_path):
    store = tmp_path / "store.js"
    store.write_text(
        "const AgentStore = Vue.reactive({\n"
        "  chatVisible: true,\n"
        "})\n"
        "AgentStore.toggleChat = () => {}\n", encoding="utf-8")
    app = tmp_path / "app.js"
    app.write_text(
        "const AgentComponents = {}\n"
        "AgentComponents.ExtensionFrame = { template: '#frame-tmpl', setup() { return {} } }\n"
        "function rootHandler() {}\n", encoding="utf-8")
    html = tmp_path / "index.html"
    html.write_text(
        "<div id=\"app\">\n"
        "  <button @click=\"store.toggleChat()\">x</button>\n"
        "  <button @click=\"rootHandler()\">y</button>\n"
        "  <extension-frame></extension-frame>\n"
        "</div>\n"
        "<script src=\"app.js\"></script>\n"
        "<script src=\"store.js\"></script>\n", encoding="utf-8")
    return html, store, app


def test_ui_map_extracts_handlers_store_and_components(tmp_path):
    html, store, app = _fixture(tmp_path)
    r = ui_map({"paths": [str(html), str(store), str(app)]})
    assert r.ok, r.message
    d = _data(r)
    assert d["summary"]["files"] == 3
    h = d["files"][0]
    assert "app" in h["ids"] and "extension-frame" in h["components"]
    assert any(x["expr"] == "store.toggleChat()" for x in h["handlers"])
    assert "toggleChat" in h["store_refs"]
    assert "toggleChat" in d["files"][1]["store_members"]


def test_ui_check_passes_fixture_and_reports_failures(tmp_path):
    html, store, app = _fixture(tmp_path)
    ok = _data(ui_check({"paths": [str(html), str(store), str(app)]}))
    assert ok["ok"] is True, ok["failures"]

    html.write_text(
        "<div id=\"app\"><div id=\"app\">\n"
        "  <button @click=\"store.missingMethod()\">x</button>\n"
        "  <missing-widget></missing-widget>\n"
        "</div>\n"
        "<script src=\"nope.js\"></script>\n", encoding="utf-8")
    bad = _data(ui_check({"paths": [str(html), str(store), str(app)]}))
    assert bad["ok"] is False
    names = {c["check"] for c in bad["checks"] if c["status"] == "fail"}
    assert {"duplicate_ids", "local_refs", "components",
            "store_bindings", "html_balance"} <= names

    app.write_text("function broken( {\n", encoding="utf-8")
    js_bad = _data(ui_check({"paths": [str(app)]}))
    assert not js_bad["ok"]
    assert any(c["check"] == "node_check" and c["status"] == "fail"
               for c in js_bad["checks"])


def test_ui_check_css_and_vue_script(tmp_path):
    css = tmp_path / "style.css"
    css.write_text(".a { color: red;\n", encoding="utf-8")
    d = _data(ui_check({"paths": [str(css)]}))
    assert not d["ok"] and "css_balance" in d["failed"]

    vue = tmp_path / "Widget.vue"
    vue.write_text("<template><div>{{ n }}</div></template>\n"
                   "<script>const n = 1</script>\n", encoding="utf-8")
    d2 = _data(ui_check({"paths": [str(vue)]}))
    assert d2["ok"], d2["failures"]
