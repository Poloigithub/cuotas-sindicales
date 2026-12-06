/* Gráficos SVG sin dependencias, con tooltip al pasar el ratón o tocar.
 * G.lineas(id, series, opts)    series: [{nombre, puntos: [[x, y], ...]}]
 * G.barras(id, items, opts)     items:  [{etq, v, tip, resalta}]  horizontales
 * G.columnas(id, items, opts)   items:  [{etq, v, tip}]           verticales
 * G.mapa(id, geo, valores, opts) coropleta: valores {codigo: v}, rampa secuencial
 */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const color = (i) => css(`--serie-${i + 1}`);
  const num = (v, d = 1) => (v == null || isNaN(v) ? "—" :
    v.toLocaleString("es-ES", { minimumFractionDigits: d, maximumFractionDigits: d }));

  const tip = document.createElement("div");
  tip.className = "tooltip";
  tip.setAttribute("role", "status");
  document.body.appendChild(tip);
  function mostrar(ev, html) {
    tip.innerHTML = html;
    tip.style.opacity = 1;
    const p = ev.touches ? ev.touches[0] : ev;
    tip.style.left = Math.min(p.clientX + 14, window.innerWidth - tip.offsetWidth - 8) + "px";
    tip.style.top = Math.max(p.clientY - tip.offsetHeight - 12, 8) + "px";
  }
  const ocultar = () => (tip.style.opacity = 0);

  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function texto(parent, x, y, t, attrs = {}) {
    const e = el("text", { x, y, ...attrs }, parent);
    e.textContent = t;
    return e;
  }
  const ancho = (id) => Math.max(document.getElementById(id).clientWidth || 720, 320);
  function lienzo(id, w, h) {
    const c = document.getElementById(id);
    c.innerHTML = "";
    return el("svg", { viewBox: `0 0 ${w} ${h}`, role: "img" }, c);
  }
  function ticks(min, max, n = 5) {
    const paso = Math.pow(10, Math.floor(Math.log10((max - min) / n)));
    const m = [1, 2, 2.5, 5, 10].map((k) => k * paso).find((s) => (max - min) / s <= n) || paso * 10;
    const out = [];
    for (let v = Math.ceil(min / m) * m; v <= max + 1e-9; v += m) out.push(+v.toFixed(10));
    return out;
  }
  function leyenda(id, nombres, colores) {
    const c = document.getElementById(id);
    const l = document.createElement("div");
    l.className = "leyenda";
    l.innerHTML = nombres.map((n, i) => `<span><i style="background:${color(colores ? colores[i] : i)}"></i>${n}</span>`).join("");
    c.prepend(l);
  }

  /* ------------------------------------------------------------------ líneas */
  function lineas(id, series, o = {}) {
    const W = ancho(id), H = o.alto || Math.round(Math.min(300, W * 0.55)), m = { t: 14, r: 56, b: 28, l: 48 };
    const svg = lienzo(id, W, H);
    const xs = [...new Set(series.flatMap((s) => s.puntos.map((p) => p[0])))].sort((a, b) => a - b);
    const ys = series.flatMap((s) => s.puntos.map((p) => p[1])).filter((v) => v != null);
    const y0 = o.ymin ?? 0, y1 = o.ymax ?? Math.max(...ys) * 1.15;
    const X = (x) => m.l + ((x - xs[0]) / (xs[xs.length - 1] - xs[0] || 1)) * (W - m.l - m.r);
    const Y = (y) => H - m.b - ((y - y0) / (y1 - y0)) * (H - m.t - m.b);
    const fy = o.fmt || ((v) => num(v, 0));
    for (const t of ticks(y0, y1)) {
      el("line", { x1: m.l, x2: W - m.r, y1: Y(t), y2: Y(t), class: "rejilla" }, svg);
      texto(svg, m.l - 6, Y(t) + 4, fy(t), { "text-anchor": "end" });
    }
    const paso = xs.length > 8 ? 2 : 1;
    xs.forEach((x, i) => { if ((xs.length - 1 - i) % paso === 0) texto(svg, X(x), H - 8, x, { "text-anchor": "middle" }); });
    const finales = series.map((s) => { const p = s.puntos.filter((q) => q[1] != null); return p.length ? p[p.length - 1][1] : null; });
    const auto = series.map((s, i) => {
      if (s.dy != null || series.length !== 2 || finales[0] == null || finales[1] == null) return s.dy || 0;
      const sep = Math.abs(Y(finales[0]) - Y(finales[1]));
      if (sep >= 14) return 0;
      const arriba = finales[i] >= finales[1 - i];
      return arriba ? -(14 - sep) / 2 - 1 : (14 - sep) / 2 + 1;
    });
    series.forEach((s, i) => {
      const pts = s.puntos.filter((p) => p[1] != null);
      el("path", { d: "M" + pts.map((p) => `${X(p[0])},${Y(p[1])}`).join("L"), fill: "none",
        stroke: color(s.color ?? i), "stroke-width": 2, "stroke-linejoin": "round" }, svg);
      const u = pts[pts.length - 1];
      if (u && o.etiquetaFinal !== false) {
        texto(svg, X(u[0]) + 6, Y(u[1]) + 4 + auto[i], (o.fmtFinal || fy)(u[1]), { class: "etq-valor" });
      }
    });
    if (series.length > 1) leyenda(id, series.map((s) => s.nombre), series.map((s, i) => s.color ?? i));
    // capa de hover: línea vertical + puntos + tooltip
    const g = el("g", { opacity: 0 }, svg);
    const vl = el("line", { y1: m.t, y2: H - m.b, class: "eje" }, g);
    const dots = series.map((s, i) => el("circle", { r: 4, fill: color(s.color ?? i), stroke: css("--fondo"), "stroke-width": 2 }, g));
    const zona = el("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent" }, svg);
    const mover = (ev) => {
      const r = svg.getBoundingClientRect();
      const p = ev.touches ? ev.touches[0] : ev;
      const px = ((p.clientX - r.left) / r.width) * W;
      const x = xs.reduce((a, b) => (Math.abs(X(b) - px) < Math.abs(X(a) - px) ? b : a));
      g.setAttribute("opacity", 1);
      vl.setAttribute("x1", X(x)); vl.setAttribute("x2", X(x));
      let html = `<b>${x}</b>`;
      series.forEach((s, i) => {
        const pt = s.puntos.find((q) => q[0] === x);
        if (pt && pt[1] != null) {
          dots[i].setAttribute("cx", X(x)); dots[i].setAttribute("cy", Y(pt[1])); dots[i].setAttribute("opacity", 1);
          html += `<br><span style="color:${color(s.color ?? i)}">●</span> ${s.nombre}: <b>${(o.fmtTip || fy)(pt[1])}</b>`;
        } else dots[i].setAttribute("opacity", 0);
      });
      mostrar(ev, html);
    };
    zona.addEventListener("mousemove", mover);
    zona.addEventListener("touchstart", mover, { passive: true });
    zona.addEventListener("mouseleave", () => { g.setAttribute("opacity", 0); ocultar(); });
  }

  /* --------------------------------------------------------- barras horizontales */
  function barras(id, items, o = {}) {
    const W = ancho(id), fila = 24, m = { t: 6, r: 62, b: 6, l: Math.min(o.margen || 190, W * 0.46) };
    const H = m.t + m.b + items.length * fila;
    const svg = lienzo(id, W, H);
    const max = o.max ?? Math.max(...items.map((d) => d.v)) * 1.05;
    const X = (v) => m.l + (v / max) * (W - m.l - m.r);
    const f = o.fmt || ((v) => num(v, 1));
    if (o.ref != null) {
      el("line", { x1: X(o.ref), x2: X(o.ref), y1: 0, y2: H, class: "eje", "stroke-dasharray": "4 3" }, svg);
    }
    items.forEach((d, i) => {
      const y = m.t + i * fila;
      texto(svg, m.l - 8, y + fila / 2 + 4, d.etq, { "text-anchor": "end" });
      const w = Math.max(X(d.v) - m.l, 1);
      el("rect", { x: m.l, y: y + 4, width: w, height: fila - 8, rx: 3,
        fill: d.resalta ? color(1) : color(0) }, svg);
      texto(svg, m.l + w + 5, y + fila / 2 + 4, f(d.v), { class: "etq-valor" });
      const hit = el("rect", { x: 0, y, width: W, height: fila, fill: "transparent" }, svg);
      const h = (ev) => mostrar(ev, d.tip || `<b>${d.etq}</b><br>${f(d.v)}`);
      hit.addEventListener("mousemove", h);
      hit.addEventListener("touchstart", h, { passive: true });
      hit.addEventListener("mouseleave", ocultar);
    });
  }

  /* ---------------------------------------------------------- columnas verticales */
  function columnas(id, items, o = {}) {
    const W = ancho(id), H = o.alto || Math.round(Math.min(280, W * 0.6)), m = { t: 20, r: 10, b: 40, l: 40 };
    const svg = lienzo(id, W, H);
    const max = o.max ?? Math.max(...items.map((d) => d.v)) * 1.15;
    const bw = (W - m.l - m.r) / items.length;
    const Y = (v) => H - m.b - (v / max) * (H - m.t - m.b);
    const f = o.fmt || ((v) => num(v, 1));
    for (const t of ticks(0, max)) {
      el("line", { x1: m.l, x2: W - m.r, y1: Y(t), y2: Y(t), class: "rejilla" }, svg);
      texto(svg, m.l - 6, Y(t) + 4, num(t, 0), { "text-anchor": "end" });
    }
    items.forEach((d, i) => {
      const x = m.l + i * bw;
      el("rect", { x: x + bw * 0.18, y: Y(d.v), width: bw * 0.64, height: Math.max(Y(0) - Y(d.v), 1), rx: 3, fill: color(0) }, svg);
      texto(svg, x + bw / 2, Y(d.v) - 5, f(d.v), { "text-anchor": "middle", class: "etq-valor" });
      texto(svg, x + bw / 2, H - m.b + 16, d.etq, { "text-anchor": "middle", style: `font-size:${bw < 56 ? 9 : 11}px` });
      const hit = el("rect", { x, y: m.t, width: bw, height: H - m.t - m.b, fill: "transparent" }, svg);
      const h = (ev) => mostrar(ev, d.tip || `<b>${d.etq}</b><br>${f(d.v)}`);
      hit.addEventListener("mousemove", h);
      hit.addEventListener("touchstart", h, { passive: true });
      hit.addEventListener("mouseleave", ocultar);
    });
    if (o.ejeX) texto(svg, (W + m.l) / 2, H - 4, o.ejeX, { "text-anchor": "middle" });
  }

  /* ---------------------------------------------------------------- coropleta */
  function mapa(id, geo, valores, o = {}) {
    const M = window.DATOS.mapa;
    const svg = lienzo(id, M.ancho, M.alto);
    const vs = Object.values(valores).map((d) => d.v).filter((v) => v != null).sort((a, b) => a - b);
    // cortes por cuantiles (7 clases) para la rampa secuencial
    const cortes = [1, 2, 3, 4, 5, 6].map((k) => vs[Math.floor((k / 7) * (vs.length - 1))]);
    const clase = (v) => cortes.filter((c) => v > c).length + 1;
    const f = o.fmt || ((v) => num(v, 1) + " %");
    for (const cod in geo) {
      const d = valores[cod];
      const fuera = M.fuera.includes(cod.slice(0, 2));
      const fill = fuera || !d || d.v == null ? css("--sin-dato") : css(`--seq-${clase(d.v)}`);
      const p = el("path", { d: geo[cod], fill, stroke: css("--fondo"), "stroke-width": o.borde ?? 0.6 }, svg);
      const h = (ev) => mostrar(ev, fuera ? `<b>${d?.nombre || cod}</b><br>Régimen foral: sin datos` :
        d ? `<b>${d.nombre}</b><br>${f(d.v)}${d.extra ? "<br>" + d.extra : ""}` : `Sin dato (secreto estadístico)`);
      p.addEventListener("mousemove", h);
      p.addEventListener("touchstart", h, { passive: true });
      p.addEventListener("mouseleave", ocultar);
    }
    const c = M.caja_canarias;
    el("rect", { x: c[0], y: c[1], width: c[2] - c[0], height: c[3] - c[1], fill: "none", class: "eje" }, svg);
    // leyenda de clases
    const lg = document.createElement("div");
    lg.className = "leyenda";
    const lims = [vs[0], ...cortes, vs[vs.length - 1]];
    lg.innerHTML = lims.slice(0, 7).map((a, i) =>
      `<span><i style="background:${css(`--seq-${i + 1}`)}"></i>${num(a, 1)}–${num(lims[i + 1], 1)}</span>`).join("") +
      `<span><i style="background:${css("--sin-dato")}"></i>sin dato / foral</span>`;
    document.getElementById(id).append(lg);
  }

  // redibuja todo si cambia el ancho de la ventana
  const pintores = [];
  const registrar = (f) => { pintores.push(f); f(); };
  let ultimoAncho = window.innerWidth, t;
  window.addEventListener("resize", () => {
    if (window.innerWidth === ultimoAncho) return;
    ultimoAncho = window.innerWidth;
    clearTimeout(t);
    t = setTimeout(() => pintores.forEach((f) => f()), 150);
  });

  window.G = { lineas, barras, columnas, mapa, num, registrar };
})();
