// web/bootstrap.js

import { createGraphViewer } from "./graph_viewer.js";

let viewer = null;
function hideLoadingOverlay() {
    const overlay =
        document.getElementById(
            "loading-overlay"
        );
    if (overlay) {
        overlay.classList.add("hidden");
    }
}
function showLoading(message) {
    const overlay =
        document.getElementById(
            "loading-overlay"
        );
    if (overlay) {
        overlay.classList.remove("hidden");
        overlay.textContent = message;
    }
}
function showLoadError(message) {
    const overlay =
        document.getElementById(
            "loading-overlay"
        );
    const status =
        document.getElementById(
            "status-bar"
        );
    if (overlay) {
        overlay.classList.remove("hidden");
        overlay.textContent = message;
    }
    if (status) {
        status.textContent = message;
    }
    console.error(message);
}
function updateSummary(graphData) {
    const summary =
        document.getElementById(
            "graph-summary"
        );
    if (!summary) {
        return;
    }
    const nodes = graphData?.nodes?.length ?? 0;
    const edges = graphData?.edges?.length ?? 0;
    summary.textContent =
        `${nodes} nodes \u00b7 ${edges} edges`;
}
async function setupSourceSelector(current) {
    const select = document.getElementById("graph-source");
    if (!select) {
        return;
    }
    try {
        const response = await fetch("/api/graphs");
        if (!response.ok) {
            return;
        }
        const data = await response.json();
        select.innerHTML = "";
        for (const source of data.sources || []) {
            const option = document.createElement("option");
            option.value = source.id;
            option.textContent = source.label;
            select.appendChild(option);
        }
        select.value = current || data.current || "unified";
        select.addEventListener("change", () => {
            const url = new URL(window.location.href);
            if (select.value === "unified") {
                url.searchParams.delete("graph");
            } else {
                url.searchParams.set("graph", select.value);
            }
            window.location.assign(url.toString());
        });
    } catch (error) {
        console.warn("Could not load graph sources", error);
    }
}

async function bootstrap() {
    const source =
        window.GRAPH_CONFIG?.source || "unified";
    await setupSourceSelector(source);
    const graphData = window.GRAPH_DATA;
    if (!graphData) {
        showLoadError(
            "Failed to load graph: no data provided"
        );
        return;
    }
    try {
        const childData =
            graphData.children_by_parent || {};
        viewer = await createGraphViewer(
            graphData,
            { childData, source }
        );
        updateSummary(graphData);
        hideLoadingOverlay();
    } catch (error) {
        hideLoadingOverlay();
        showLoadError(
            "Failed to render graph: " +
            (error?.message ?? String(error))
        );
    }
}

if (
    document.readyState === "loading"
) {
    document.addEventListener(
        "DOMContentLoaded",
        bootstrap
    );
} else {
    bootstrap();
}