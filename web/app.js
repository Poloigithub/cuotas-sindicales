/* Monta los gráficos de la web a partir de window.DATOS (generado por src/analisis.py y src/web.py). */
(function () {
  const D = window.DATOS, n = G.num;
  const V = (document.querySelector('script[src^="app.js"]').src.split("?")[1] || "");
  const scripts = {};
  const cargar = (src) => (scripts[src] ||= new Promise((ok, mal) => {
    const s = document.createElement("script");
    s.src = src + (V ? "?" + V : "");
    s.onload = ok; s.onerror = mal;
    document.body.appendChild(s);
  }));
  const alVer = (id, f) => new IntersectionObserver((e, obs) => {
    if (e[0].isIntersecting) { obs.disconnect(); f(); } }, { rootMargin: "500px" }).observe(document.getElementById(id));
  const pct = (v, d = 1) => (v == null ? "—" : n(v * 100, d) + " %");
  const mill = (v) => n(v / 1e6, 2) + " M";
  const ent = (v) => (v == null ? "—" : Math.round(v).toLocaleString("es-ES"));
  const serie = (rows, campo, f = (v) => v) => rows.map((r) => [r["año"], r[campo] == null ? null : f(r[campo])]);

  // 1. cuántos
  const ev = D.evolucion;
  G.registrar(() => G.lineas("g-evolucion", [{ nombre: "Declaraciones con cuota sindical", puntos: serie(ev, "declaraciones_cuota_sindical", (v) => v / 1e6) }],
    { fmt: (v) => n(v, 1) + " M", fmtTip: (v) => n(v, 2) + " M", ymin: 0 }));

  // 2. marco
  const mc = D.marco.filter((r) => r.afiliacion_ocde_pct != null);
  G.registrar(() => G.lineas("g-ocde", [
    { nombre: "IRPF: declaraciones con cuota / asalariados (EPA)", puntos: serie(D.marco, "declaraciones_cuota_sobre_asalariados", (v) => v * 100), dy: -8 },
    { nombre: "OCDE: tasa de afiliación sindical", puntos: serie(mc, "afiliacion_ocde_pct"), dy: 8 },
  ], { ymin: 0, ymax: 20, fmt: (v) => n(v, 0) + " %", fmtTip: (v) => n(v, 1) + " %" }));
  const u = D.marco.filter((r) => r.declaraciones_cuota_sindical != null && r.afiliacion_ocde_pct != null).slice(-1)[0];
  const emb = [
    { etq: "Ocupados (EPA)", v: u.ocupados_epa_rc },
    { etq: "Asalariados (EPA)", v: u.asalariados_epa_rc },
    u.perceptores_salario_190 ? { etq: "Cobran salario (modelo 190)", v: u.perceptores_salario_190 } : null,
    { etq: "Declaraciones con rentas del trabajo", v: u.declaraciones_con_trabajo },
    { etq: "Afiliados estimados (OCDE)", v: u.afiliados_estimados_ocde_rc },
    { etq: "Declaraciones con cuota sindical", v: u.declaraciones_cuota_sindical, resalta: true },
  ].filter(Boolean);
  G.registrar(() => G.barras("g-embudo", emb, { fmt: mill, margen: 250 }));
  document.getElementById("año-embudo").textContent = u["año"];

  // 4. cuota media
  G.registrar(() => G.lineas("g-media", [
    { nombre: "Euros corrientes", puntos: serie(ev, "media_cuota"), dy: 8 },
    { nombre: `Euros de ${ev[ev.length - 1]["año"]} (descontada la inflación)`, puntos: serie(ev, "media_cuota_real"), dy: -8 },
  ], { ymin: 0, fmt: (v) => n(v, 0) + " €" }));
  G.registrar(() => G.lineas("g-colegios", [
    { nombre: "Sindicatos", puntos: serie(ev, "declaraciones_cuota_sindical", (v) => v / 1e6) },
    { nombre: "Colegios profesionales", puntos: serie(ev, "declaraciones_cuota_colegios", (v) => v / 1e6) },
  ], { ymin: 0, fmt: (v) => n(v, 1) + " M", fmtTip: (v) => n(v, 2) + " M" }));

  // 5. renta (botones por año)
  const tramos = D.tramos.filter((r) => r.categoria !== "Mayor de 601");
  const añosT = [...new Set(tramos.map((r) => r["año"]))];
  function pintaTramos(a) {
    G.columnas("g-tramos", tramos.filter((r) => r["año"] === a).map((r) => ({
      etq: r.categoria.replace("Negativo y Cero", "≤ 0").replace(/[()\]]/g, "").replace(" - ", "–"),
      v: r.tasa * 100,
      tip: `<b>${r.categoria} miles €</b><br>${pct(r.tasa)} deduce cuota<br>${ent(r.declaraciones_cuota)} declaraciones<br>cuota media ${n(r.media_cuota, 0)} €`,
    })), { ejeX: "Rendimientos e imputaciones de la declaración (miles de €)", fmt: (v) => n(v, 1) });
  }
  botones("b-tramos", añosT, pintaTramos);

  // 6. sexo, 7. nacionalidad
  const porCat = (rows, cats) => cats.map((c, i) => ({ nombre: c, color: i,
    puntos: rows.filter((r) => r.categoria === c).map((r) => [r["año"], r.tasa * 100]) }));
  G.registrar(() => G.lineas("g-sexo", porCat(D.sexo, ["Mujer", "Varón"]).map((s, i) => ({ ...s, dy: i ? 8 : -8 })),
    { ymin: 0, fmt: (v) => n(v, 0) + " %", fmtTip: (v) => n(v, 1) + " %" }));
  G.registrar(() => G.lineas("g-nac", porCat(D.nacionalidad, ["Nacional", "Extranjero"]),
    { ymin: 0, fmt: (v) => n(v, 0) + " %", fmtTip: (v) => n(v, 1) + " %" }));

  // 8. territorio
  if (D.ccaa) {
    const añosC = [...new Set(D.ccaa.map((r) => r["año"]))].sort();
    const codProv = (r) => r.codigo || "";
    function pintaTerr(a) {
      const c = D.ccaa.filter((r) => r["año"] === a && r.tasa != null).sort((x, y) => y.tasa - x.tasa);
      const tot = c.reduce((s, r) => s + r.declaraciones_cuota, 0) / c.reduce((s, r) => s + r.declaraciones_trabajo, 0);
      G.barras("g-ccaa", c.map((r) => ({ etq: r.nombre, v: r.tasa * 100,
        tip: `<b>${r.nombre}</b> (${a})<br>${pct(r.tasa)} deduce cuota<br>${ent(r.declaraciones_cuota)} declaraciones<br>cuota media ${n(r.media_cuota, 0)} €` })),
        { ref: tot * 100, fmt: (v) => n(v, 1) + " %", margen: 200 });
      const vals = {};
      D.provincias.filter((r) => r["año"] === a).forEach((r) => {
        vals[codProv(r)] = { v: r.tasa == null ? null : r.tasa * 100, nombre: r.nombre,
          extra: `${ent(r.declaraciones_cuota)} declaraciones · ${n(r.media_cuota, 0)} € de media` };
      });
      G.mapa("g-mapa-prov", window.GEO_PROV, vals);
    }
    botones("b-terr", añosC, pintaTerr);
  }

  // 9. municipios (geometría con carga diferida)
  if (D.municipios_ultimo) {
    const mun = D.municipios_ultimo;
    alVer("municipios", () => cargar("geo_municipios.js").then(() => {
      const vals = {};
      mun.forEach((r) => { vals[r.codigo] = { v: r.tasa == null ? null : r.tasa * 100, nombre: r.nombre,
        extra: r.declaraciones_cuota == null ? "secreto estadístico" : `${ent(r.declaraciones_cuota)} de ${ent(r.declaraciones_trabajo)} declaraciones` }; });
      G.registrar(() => G.mapa("g-mapa-mun", window.GEO_MUN, vals, { borde: 0.15 }));
    }));
    // tabla con buscador: municipios de más de 5.000 declaraciones
    const grandes = mun.filter((r) => r.tasa != null && r.declaraciones_trabajo >= 5000).sort((a, b) => b.tasa - a.tasa);
    const tb = document.querySelector("#t-mun tbody");
    const pinta = (q = "") => {
      const k = q.trim().toLowerCase();
      const f = grandes.filter((r) => !k || r.nombre.toLowerCase().includes(k)).slice(0, k ? 50 : 20);
      tb.innerHTML = f.map((r) => `<tr><td>${r.nombre}</td><td>${pct(r.tasa)}</td><td>${ent(r.declaraciones_cuota)}</td><td>${n(r.media_cuota, 0)} €</td></tr>`).join("");
    };
    pinta();
    document.getElementById("buscar-mun").addEventListener("input", (e) => pinta(e.target.value));
  }

  // 8b. serie por comunidad: una comunidad frente al régimen común
  if (D.serie_ccaa) {
    const sc = D.serie_ccaa;
    const nombres = [...new Set(sc.filter((r) => r.codigo !== "00").map((r) => r.nombre))].sort((a, b) => a.localeCompare(b, "es"));
    const pinta = (nom) => {
      const s1 = sc.filter((r) => r.nombre === nom).map((r) => [r["año"], r.tasa * 100]);
      const s0 = sc.filter((r) => r.codigo === "00").map((r) => [r["año"], r.tasa * 100]);
      const max = Math.max(...sc.map((r) => r.tasa * 100)) * 1.05;
      G.lineas("g-serie-ccaa", [{ nombre: nom, puntos: s1 }, { nombre: "Régimen común", puntos: s0, color: 2 }],
        { ymin: 0, ymax: Math.min(max, 25), fmt: (v) => n(v, 0) + " %", fmtTip: (v) => n(v, 1) + " %", fmtFinal: (v) => n(v, 1) + " %" });
    };
    const sel = document.getElementById("s-ccaa");
    sel.innerHTML = nombres.map((x) => `<option${x.startsWith("Comunitat") ? " selected" : ""}>${x}</option>`).join("");
    sel.addEventListener("change", () => pinta(sel.value));
    G.registrar(() => pinta(sel.value));
  }

  // 10. códigos postales (línea combinada)
  if (D.cp_ultimo) {
    const cps = D.cp_ultimo.filter((r) => r.tasa_combinada != null).sort((a, b) => a.codigo.localeCompare(b.codigo));
    const tb = document.querySelector("#t-cp tbody");
    const pinta = (q = "") => {
      const k = q.trim().toLowerCase();
      const f = cps.filter((r) => r.codigo.startsWith(k) || (r.municipio || "").toLowerCase().includes(k)).slice(0, 60);
      tb.innerHTML = f.map((r) => `<tr><td>${r.codigo.replace("-resto", " (resto)")}</td><td>${(r.municipio || "").replace(/-\d{5}$/, "").replace(/^.*\//, "")}</td><td>${pct(r.tasa_combinada)}</td><td>${ent(r.declaraciones_cuotas)}</td><td>${ent(r.declaraciones_trabajo)}</td></tr>`).join("");
    };
    const cas = cps.filter((r) => r.codigo.startsWith("12") && /Castell/.test(r.municipio || ""));
    G.registrar(() => G.columnas("g-castello", cas.map((r) => ({
      etq: r.codigo.endsWith("-resto") ? "Resto" : r.codigo, v: r.tasa_combinada * 100,
      tip: `<b>${r.codigo.replace("-resto", " (resto)")}</b><br>${pct(r.tasa_combinada)}<br>${ent(r.declaraciones_cuotas)} de ${ent(r.declaraciones_trabajo)} declaraciones` })),
      { fmt: (v) => n(v, 1), alto: 240 }));
    const valsCP = {};
    cps.forEach((r) => { valsCP[r.codigo] = { v: r.tasa_combinada * 100, nombre: `${r.codigo} · ${(r.municipio || "").replace(/^.*\//, "")}`,
      extra: `${ent(r.declaraciones_cuotas)} de ${ent(r.declaraciones_trabajo)} declaraciones` }; });
    const escalaCP = cps.map((r) => r.tasa_combinada * 100);
    alVer("cp", () => cargar("geo_cp.js").then(() => {
      const sel = document.getElementById("s-cp-mun");
      const opciones = Object.keys(window.GEO_CP).filter((k) => k !== "prov12").map((k) => {
        const r = cps.find((x) => x.codigo_municipio === k);
        return [k, r ? r.municipio.replace(/^.*\//, "") : k];
      }).sort((a, b) => a[1].localeCompare(b[1], "es"));
      sel.innerHTML = opciones.map(([k, nom]) => `<option value="${k}"${k === "12040" ? " selected" : ""}>${nom}</option>`).join("");
      const pinta = () => { const gm = window.GEO_CP[sel.value];
        G.mapa("g-mapa-cp", gm.cp, valsCP, { vb: gm.vb, escala: escalaCP, borde: 0.8, etqSinDato: "sin dato" }); };
      sel.addEventListener("change", pinta);
      G.registrar(pinta);
    }));
    alVer("castellon", () => Promise.all([cargar("geo_municipios.js"), cargar("geo_cp.js")]).then(() => {
      const valsM = {}, escM = [];
      (D.municipios_ultimo || []).filter((r) => r.codigo.startsWith("12")).forEach((r) => {
        valsM[r.codigo] = { v: r.tasa == null ? null : r.tasa * 100, nombre: r.nombre,
          extra: r.declaraciones_cuota == null ? "secreto estadístico" : `${ent(r.declaraciones_cuota)} de ${ent(r.declaraciones_trabajo)} declaraciones` };
        if (r.tasa != null) escM.push(r.tasa * 100);
      });
      G.registrar(() => G.mapa("g-cs-mun", window.GEO_MUN, valsM, { filtro: (k) => k.startsWith("12"), ajustar: true,
        escala: escM, borde: 0.6, etqSinDato: "secreto estadístico" }));
      const gp = window.GEO_CP.prov12;
      G.registrar(() => G.mapa("g-cs-cp", gp.cp, valsCP, { vb: gp.vb, escala: escalaCP, borde: 0.5,
        etqSinDato: "sin datos por código postal",
        sinDato: (k) => `<b>${k}</b><br>Sin datos: la AEAT solo publica códigos postales de municipios grandes` }));
    }));
    const b = document.getElementById("buscar-cp");
    b.value = "Castelló";
    pinta(b.value);
    b.addEventListener("input", (e) => pinta(e.target.value));
  }

  function botones(id, valores, f) {
    const c = document.getElementById(id);
    if (!c) return;
    c.innerHTML = valores.map((v) => `<button type="button" data-v="${v}">${v}</button>`).join("");
    let actual = valores[valores.length - 1];
    const set = (v) => {
      actual = v;
      c.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.v == v));
      f(+v);
    };
    c.addEventListener("click", (e) => e.target.dataset.v && set(e.target.dataset.v));
    G.registrar(() => set(actual));
  }
})();
