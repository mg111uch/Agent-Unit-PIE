/* Tiny dependency-free SVG chart toolkit for the Sim Twin UI. */
(function (global) {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";
  const C = {
    cyan: "#5ee7ff", mint: "#7cf2c8", amber: "#ffcf70", pink: "#ff7ab6",
    violet: "#a78bfa", red: "#ff8a8a", blue: "#7fb2e5", dim: "#5d6b80",
  };

  const esc = (v) => String(v ?? "").replace(/[&<>"]/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  const num = (v, d = 1) => {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
    const n = Number(v);
    if (Math.abs(n) >= 1e6) return compact(n);
    return n.toLocaleString(undefined, { maximumFractionDigits: d });
  };
  const compact = (v) => {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
    const n = Number(v), a = Math.abs(n);
    const sign = n < 0 ? "-" : "";
    if (a >= 1e9) return sign + (a / 1e9).toFixed(2) + "B";
    if (a >= 1e6) return sign + (a / 1e6).toFixed(2) + "M";
    if (a >= 1e3) return sign + (a / 1e3).toFixed(1) + "k";
    return a < 1 ? a.toFixed(2) : (a < 10 ? a.toFixed(1) : a.toFixed(0));
  };
  const pct = (v, d = 1) => (v === null || v === undefined ||
    Number.isNaN(Number(v))) ? "—" : (Number(v) * 100).toFixed(d) + "%";
  const date = (v) => {
    if (!v) return "—";
    const d = new Date(v);
    if (Number.isNaN(d.getTime())) return String(v).slice(0, 16);
    return d.toISOString().slice(0, 16).replace("T", " ") + "Z";
  };

  function svgEl(name, attrs, parent) {
    const node = document.createElementNS(NS, name);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v !== null && v !== undefined) node.setAttribute(k, v);
    }
    if (parent) parent.appendChild(node);
    return node;
  }

  function frame(container, height) {
    const width = Math.max(300, Math.round(container.clientWidth || 640));
    container.innerHTML = "";
    const tip = document.createElement("div");
    tip.className = "chart-tip";
    container.appendChild(tip);
    const svg = svgEl("svg", {
      viewBox: `0 0 ${width} ${height}`, width: "100%", height,
      role: "img", "aria-label": "chart",
    }, container);
    return { svg, tip, width, height };
  }

  function scales(series, opts, width, height) {
    const pad = { l: 58, r: 20, t: 18, b: 36 };
    const xs = [], ys = [];
    series.forEach((s) => (s.values || []).forEach(([x, y]) => {
      xs.push(+x);
      if (opts.logY) { if (+y > 0) ys.push(+y); } else ys.push(+y);
    }));
    if (!xs.length) return null;
    let xMin = Math.min(...xs), xMax = Math.max(...xs);
    if (xMin === xMax) { xMin -= 0.5; xMax += 0.5; }
    let yMin = opts.yMin != null ? +opts.yMin : Math.min(...ys);
    let yMax = opts.yMax != null ? +opts.yMax : Math.max(...ys);
    if (opts.logY) {
      yMin = Math.max(yMin, 1e-9);
      if (yMax <= yMin) yMax = yMin * 10;
    } else {
      if (yMin === yMax) { yMin -= 1; yMax += 1; }
      const padY = (yMax - yMin) * 0.06;
      yMin = opts.yMin != null ? +opts.yMin : yMin - padY;
      yMax = opts.yMax != null ? +opts.yMax : yMax + padY;
    }
    const sx = (x) => pad.l + (x - xMin) / (xMax - xMin) * (width - pad.l - pad.r);
    const sy = (y) => {
      if (opts.logY) {
        const a = Math.log10(Math.max(+y, yMin));
        const b = Math.log10(yMax), c = Math.log10(yMin);
        return pad.t + (b - a) / ((b - c) || 1) * (height - pad.t - pad.b);
      }
      return pad.t + (yMax - y) / ((yMax - yMin) || 1) * (height - pad.t - pad.b);
    };
    return { pad, xMin, xMax, yMin, yMax, sx, sy, xs };
  }

  function yTicks(sc, opts) {
    if (!opts.logY) {
      const out = [];
      for (let i = 0; i <= 4; i++) out.push(sc.yMin + i * (sc.yMax - sc.yMin) / 4);
      return out;
    }
    const lo = Math.floor(Math.log10(sc.yMin));
    const hi = Math.ceil(Math.log10(sc.yMax));
    const out = [];
    for (let k = lo; k <= hi; k++) {
      for (const m of [1, 2, 5]) {
        const v = m * Math.pow(10, k);
        if (v >= sc.yMin * 0.999 && v <= sc.yMax * 1.001) out.push(v);
      }
    }
    return out.slice(0, 8);
  }

  function axes(sc, g, opts, width, height) {
    const { pad } = sc;
    const ticks = yTicks(sc, opts);
    ticks.forEach((v) => {
      const y = sc.sy(v);
      svgEl("line", { x1: pad.l, x2: width - pad.r, y1: y, y2: y,
        stroke: "rgba(126,196,255,.10)", "stroke-width": 1 }, g);
      svgEl("text", { x: pad.l - 9, y: y + 3.5, "text-anchor": "end",
        fill: "#5d6b80", "font-size": 9, "font-family": "ui-monospace,monospace" },
        g).textContent = opts.yFormat ? opts.yFormat(v) : compact(v);
    });
    for (let i = 0; i <= 4; i++) {
      const x = sc.xMin + i * (sc.xMax - sc.xMin) / 4;
      const px = sc.sx(x);
      svgEl("line", { x1: px, x2: px, y1: pad.t, y2: height - pad.b,
        stroke: "rgba(126,196,255,.045)", "stroke-width": 1 }, g);
      svgEl("text", { x: px, y: height - pad.b + 15, "text-anchor": "middle",
        fill: "#5d6b80", "font-size": 9, "font-family": "ui-monospace,monospace" },
        g).textContent = opts.xFormat ? opts.xFormat(x) : num(x, 2);
    }
    if (opts.yLabel) {
      svgEl("text", { x: pad.l, y: 10, fill: "#5d6b80", "font-size": 9,
        "font-family": "ui-monospace,monospace" }, g).textContent = opts.yLabel;
    }
    if (opts.xLabel) {
      svgEl("text", { x: width - pad.r, y: height - 4, "text-anchor": "end",
        fill: "#5d6b80", "font-size": 9, "font-family": "ui-monospace,monospace" },
        g).textContent = opts.xLabel;
    }
  }

  function tipRows(tip, x, title, rows) {
    tip.innerHTML = `<b>${esc(title)}</b>` + rows.map(([k, v]) =>
      `<div class="row"><span>${esc(k)}</span><span>${esc(v)}</span></div>`).join("");
    tip.style.left = x + "px";
    tip.style.top = "14px";
    tip.style.opacity = "1";
  }

  function line(container, opts) {
    const all = (opts.series || []).filter((s) => s && !s.hidden &&
      (s.values || []).length);
    const { svg, tip, width, height } = frame(container, opts.height || 290);
    if (!all.length) {
      container.innerHTML = `<div class="empty" style="height:${height}px">` +
        "<b>No visible series</b>Toggle a legend item to draw a line.</div>";
      return;
    }
    const sc = scales(all, opts, width, height);
    if (!sc) return;
    const g = svgEl("g", {}, svg);
    axes(sc, g, opts, width, height);
    const base = height - sc.pad.b;
    all.forEach((s, idx) => {
      const color = s.color || C.cyan;
      const d = s.values.map(([x, y], i) =>
        `${i ? "L" : "M"}${sc.sx(+x).toFixed(2)},${sc.sy(+y).toFixed(2)}`).join(" ");
      if (opts.area !== false && all.length === 1) {
        const id = `grad-${Math.random().toString(36).slice(2, 8)}`;
        const defs = svgEl("defs", {}, svg);
        const grad = svgEl("linearGradient", { id, x1: 0, y1: 0, x2: 0, y2: 1 }, defs);
        svgEl("stop", { offset: "0%", "stop-color": color, "stop-opacity": .28 }, grad);
        svgEl("stop", { offset: "100%", "stop-color": color, "stop-opacity": 0 }, grad);
        const area = `${d} L${sc.sx(+s.values[s.values.length - 1][0])},${base} ` +
          `L${sc.sx(+s.values[0][0])},${base} Z`;
        svgEl("path", { d: area, fill: `url(#${id})`, stroke: "none" }, g);
      }
      svgEl("path", { d, fill: "none", stroke: color, "stroke-width": s.width || 2,
        "stroke-linecap": "round", "stroke-linejoin": "round",
        "stroke-dasharray": s.dash || null,
        style: `filter:drop-shadow(0 0 5px ${color}55)` }, g);
      if (opts.points !== false && s.values.length <= 90) {
        s.values.forEach(([x, y]) => svgEl("circle", {
          cx: sc.sx(+x), cy: sc.sy(+y), r: 2.2, fill: color, opacity: .9 }, g));
      }
    });

    (opts.markers || []).forEach((m) => {
      const x = sc.sx(+m.x);
      svgEl("line", { x1: x, x2: x, y1: sc.pad.t, y2: base,
        stroke: m.color || "rgba(255,207,112,.55)", "stroke-width": 1,
        "stroke-dasharray": "3 4" }, g);
      const dot = svgEl("circle", { cx: x, cy: sc.pad.t + 2, r: 3,
        fill: m.color || C.amber }, g);
      const title = svgEl("title", {}, dot);
      title.textContent = m.label || "";
    });

    const hover = svgEl("g", { opacity: 0 }, g);
    const cross = svgEl("line", { y1: sc.pad.t, y2: base,
      stroke: "rgba(232,238,247,.35)", "stroke-width": 1 }, hover);
    const dots = all.map((s) => svgEl("circle", { r: 4, fill: s.color || C.cyan,
      stroke: "#05070b", "stroke-width": 1.5 }, hover));
    const overlay = svgEl("rect", { x: sc.pad.l, y: sc.pad.t,
      width: width - sc.pad.l - sc.pad.r, height: base - sc.pad.t,
      fill: "transparent", style: "cursor:crosshair" }, svg);
    const xIndex = (px) => {
      const target = sc.xMin + (px - sc.pad.l) /
        ((width - sc.pad.l - sc.pad.r) || 1) * (sc.xMax - sc.xMin);
      let best = 0, dist = Infinity;
      const first = all[0].values;
      first.forEach(([x], i) => {
        const d = Math.abs(+x - target);
        if (d < dist) { dist = d; best = i; }
      });
      return best;
    };
    const move = (ev) => {
      const rect = svg.getBoundingClientRect();
      const px = (ev.clientX - rect.left) / rect.width * width;
      if (px < sc.pad.l || px > width - sc.pad.r) return hide();
      const i = xIndex(px);
      const xv = +all[0].values[i][0];
      const cx = sc.sx(xv);
      cross.setAttribute("x1", cx); cross.setAttribute("x2", cx);
      all.forEach((s, j) => {
        const pair = s.values[i] || s.values[s.values.length - 1];
        dots[j].setAttribute("cx", sc.sx(+pair[0]));
        dots[j].setAttribute("cy", sc.sy(+pair[1]));
      });
      hover.setAttribute("opacity", 1);
      tipRows(tip, (cx / width) * container.clientWidth,
        opts.xFormat ? opts.xFormat(xv) : num(xv, 2),
        all.map((s) => [s.name, (opts.yFormat || compact)(s.values[i] ? s.values[i][1] : null)]));
    };
    const hide = () => { hover.setAttribute("opacity", 0); tip.style.opacity = 0; };
    overlay.addEventListener("mousemove", move);
    overlay.addEventListener("mouseleave", hide);
  }

  function scatter(container, opts) {
    const points = (opts.points || []).filter((p) => Number.isFinite(+p.x) &&
      Number.isFinite(+p.y) && (!opts.logY || +p.y > 0));
    const { svg, tip, width, height } = frame(container, opts.height || 300);
    if (!points.length) {
      container.innerHTML = `<div class="empty" style="height:${height}px">` +
        "<b>No sample records</b>This run stores a summary only.</div>";
      return;
    }
    const series = [{ values: points.map((p) => [+p.x, +p.y]) }];
    const sc = scales(series, opts, width, height);
    const g = svgEl("g", {}, svg);
    axes(sc, g, opts, width, height);
    const groups = {};
    points.forEach((p) => {
      const key = p.group || "point";
      groups[key] = groups[key] || [];
      groups[key].push(p);
    });
    Object.entries(groups).forEach(([key, rows]) => {
      const color = (opts.colors || {})[key] || C.cyan;
      rows.forEach((p) => {
        const dot = svgEl("circle", {
          cx: sc.sx(+p.x), cy: sc.sy(+p.y), r: opts.r || 3.4,
          fill: color, opacity: .62, stroke: "#05070b", "stroke-width": 1,
          style: `filter:drop-shadow(0 0 5px ${color}66)` }, g);
        dot.addEventListener("mouseenter", () => {
          tip.innerHTML = `<b>${esc(p.label || key)}</b>` + (p.rows || []).map(
            ([k, v]) => `<div class="row"><span>${esc(k)}</span><span>${esc(v)}</span></div>`).join("");
          tip.style.left = (sc.sx(+p.x) / width) * container.clientWidth + "px";
          tip.style.top = (sc.sy(+p.y) / height) * (container.clientHeight || height) + "px";
          tip.style.opacity = 1;
        });
        dot.addEventListener("mouseleave", () => { tip.style.opacity = 0; });
      });
    });
  }

  function bars(container, opts) {
    const items = (opts.items || []).filter((i) => i && Number.isFinite(+i.value));
    const max = opts.max != null ? +opts.max :
      Math.max(1e-9, ...items.map((i) => +i.value));
    if (!items.length) {
      container.innerHTML = `<div class="empty">No values.</div>`;
      return;
    }
    const fmt = opts.format || ((v) => num(v, 0));
    container.innerHTML = `<div class="bars">` + items.map((it, idx) => {
      const color = it.color || (opts.colors || [])[idx] || C.cyan;
      return `<div class="bar-row" title="${esc(it.label)}: ${esc(fmt(it.value))}">
        <span class="bl">${esc(it.label)}</span>
        <span class="bar-track"><span class="bar-fill"
          style="--c:${color};width:${(+it.value / max * 100).toFixed(1)}%"></span></span>
        <span class="bv">${esc(fmt(it.value))}</span></div>`;
    }).join("") + "</div>";
  }

  function rangeBars(container, envelope, opts) {
    const rows = Object.entries(envelope || {}).filter(([, v]) =>
      v && v.min != null && v.median != null && v.max != null
    ).map(([k, v]) => ({
      key: k, min: +v.min, med: +v.median, max: +v.max,
    })).filter((r) => [r.min, r.med, r.max].every(Number.isFinite));
    if (!rows.length) {
      container.innerHTML = `<div class="empty">No parameter envelope stored.</div>`;
      return;
    }
    rows.sort((a, b) => (b.max - b.min) - (a.max - a.min));
    const shown = rows.slice(0, opts && opts.limit ? opts.limit : 12);
    const lo = Math.min(...shown.map((r) => r.min));
    const hi = Math.max(...shown.map((r) => r.max));
    const fmt = (opts && opts.format) || ((v) => compact(v));
    container.innerHTML = `<div class="range-list">` + shown.map((r) => {
      const left = (r.min - lo) / ((hi - lo) || 1) * 100;
      const width = Math.max(0.8, (r.max - r.min) / ((hi - lo) || 1) * 100);
      const mid = (r.med - lo) / ((hi - lo) || 1) * 100;
      return `<div class="range-row" title="${esc(r.key)}: ${fmt(r.min)} – ${fmt(r.max)} (median ${fmt(r.med)})">
        <span class="bl" style="color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(r.key)}</span>
        <span class="range-track"><span class="range-fill" style="left:${left}%;width:${width}%"></span>
          <span class="range-mid" style="left:${mid}%"></span></span>
        <span class="rv">${esc(fmt(r.min))}–${esc(fmt(r.max))}</span></div>`;
    }).join("") + "</div>";
  }

  function strip(container, opts) {
    const labels = (opts.labels || []).map(String);
    const counts = {};
    labels.forEach((l) => { counts[l] = (counts[l] || 0) + 1; });
    const total = labels.length || 1;
    const colors = opts.colors || {};
    const order = Object.keys(counts).sort((a, b) => counts[b] - counts[a]);
    container.innerHTML = `<div class="strip">` + order.map((k) =>
      `<span style="width:${(counts[k] / total * 100).toFixed(2)}%;background:${colors[k] || C.dim}"
        title="${esc(k)}: ${counts[k]}"></span>`).join("") + "</div>" +
      `<div class="strip-legend">` + order.map((k) =>
        `<span class="chip"><span class="swatch" style="--c:${colors[k] || C.dim}"></span> ${esc(k)} · ${counts[k]}</span>`).join("") + "</div>";
  }

  function ring(container, opts) {
    const value = Math.max(0, Math.min(1, +opts.value || 0));
    const color = opts.color || C.cyan;
    const r = 32, c = 2 * Math.PI * r, off = c * (1 - value);
    container.innerHTML = `<div class="ring">
      <svg viewBox="0 0 80 80" aria-label="${esc(opts.label)}">
        <circle cx="40" cy="40" r="${r}" fill="none" stroke="rgba(126,196,255,.10)" stroke-width="7"/>
        <circle cx="40" cy="40" r="${r}" fill="none" stroke="${color}" stroke-width="7"
          stroke-linecap="round" transform="rotate(-90 40 40)"
          stroke-dasharray="${c}" stroke-dashoffset="${off}"
          style="filter:drop-shadow(0 0 5px ${color}66)"/>
        <text x="40" y="45" text-anchor="middle" fill="#e8eef7" font-size="15"
          font-family="ui-sans-serif,system-ui" font-weight="650">${esc(pct(value, 0))}</text>
      </svg><div class="rt">${esc(opts.label)}</div></div>`;
  }

  function spark(container, values, color) {
    const vals = (values || []).map(Number).filter(Number.isFinite);
    if (vals.length < 2) { container.innerHTML = ""; return; }
    const w = 160, h = 44, min = Math.min(...vals), max = Math.max(...vals);
    const sx = (i) => i / (vals.length - 1) * w;
    const sy = (v) => h - 4 - (v - min) / ((max - min) || 1) * (h - 8);
    const d = vals.map((v, i) => `${i ? "L" : "M"}${sx(i).toFixed(1)},${sy(v).toFixed(1)}`).join(" ");
    container.innerHTML = `<svg viewBox="0 0 ${w} ${h}" width="100%" height="${h}">
      <path d="${d} L${w},${h} L0,${h} Z" fill="${color}18"/>
      <path d="${d}" fill="none" stroke="${color}" stroke-width="1.8" stroke-linecap="round"
        style="filter:drop-shadow(0 0 4px ${color}66)"/></svg>`;
  }

  global.TW = { C, esc, num, compact, pct, date, line, scatter, bars, rangeBars,
    strip, ring, spark };
})(window);
