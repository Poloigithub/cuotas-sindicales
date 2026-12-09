/* Monta los gráficos de la web a partir de window.DATOS (generado por src/analisis.py y src/web.py). */
(function () {
  const D = window.DATOS, n = G.num;
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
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
  const pct = (v, d = 1) => (v == null ? "—" : n(v * 100, d) + "\u00a0%");
  const mill = (v) => n(v / 1e6, 2) + " M";
  const ent = (v) => (v == null ? "—" : Math.round(v).toLocaleString("es-ES", { useGrouping: "always" }));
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
      añoTerr = a;
      pintaMapaCCAA();
    }
    let añoTerr = añosC[añosC.length - 1], medida = "tasa";
    function pintaMapaCCAA() {
      if (!window.GEO_CCAA) return;
      const vals = { 15: { v: null, nombre: "Navarra" }, 16: { v: null, nombre: "País Vasco" } };
      D.ccaa.filter((r) => r["año"] === añoTerr).forEach((r) => {
        vals[r.codigo] = { v: medida === "tasa" ? (r.tasa == null ? null : r.tasa * 100) : r.declaraciones_cuota, nombre: r.nombre,
          extra: medida === "tasa" ? `${ent(r.declaraciones_cuota)} declaraciones con cuota` : `${pct(r.tasa)} de las declaraciones con rentas del trabajo` };
      });
      const fmt = medida === "tasa" ? (v) => n(v, 1) + " %" : (v) => ent(v) + " declaraciones";
      const fmtLeg = medida === "tasa" ? (v) => n(v, 1) : (v) => n(v / 1000, 0) + " mil";
      G.mapa("g-mapa-ccaa", window.GEO_CCAA, vals, { fmt, fmtLeg, fuera: ["15", "16"], cortes: medida === "num" ? [10000, 30000, 50000, 75000, 150000, 300000] : null });
      document.getElementById("nota-ccaa-escala").textContent = medida === "tasa" ? "Rampa por cuantiles: más oscuro = valor más alto." : "Tramos fijos de número de declaraciones con cuota.";
      document.getElementById("tit-mapa-ccaa").textContent = (medida === "tasa" ?
        "% de declaraciones con rentas del trabajo que deducen cuota sindical, por comunidad, " :
        "Declaraciones con cuota sindical, por comunidad, ") + añoTerr;
    }
    document.getElementById("b-ccaa-medida").addEventListener("click", (e) => {
      if (!e.target.dataset.m) return;
      medida = e.target.dataset.m;
      document.querySelectorAll("#b-ccaa-medida button").forEach((b) => b.setAttribute("aria-pressed", b === e.target));
      pintaMapaCCAA();
    });
    cargar("geo_ccaa.js").then(() => G.registrar(pintaMapaCCAA));
    botones("b-terr", añosC, pintaTerr);
  }

  // mapa municipal con botón % / número de declaraciones con cuota
  function mapaMunicipal(idMapa, idBotones, idTitulo, filas, opc, sufijo, cortesNum) {
    let medida = "tasa";
    const pinta = () => {
      const vals = {}, esc = [];
      filas.forEach((r) => {
        const v = r.tasa == null ? null : (medida === "tasa" ? r.tasa * 100 : r.declaraciones_cuota);
        vals[r.codigo] = { v, nombre: r.nombre,
          extra: r.declaraciones_cuota == null ? "secreto estadístico" : (medida === "tasa"
            ? `${ent(r.declaraciones_cuota)} de ${ent(r.declaraciones_trabajo)} declaraciones`
            : `${pct(r.tasa)} de ${ent(r.declaraciones_trabajo)} declaraciones con rentas del trabajo`) };
        if (v != null) esc.push(v);
      });
      const fmt = medida === "tasa" ? (v) => n(v, 1) + "\u00a0%" : (v) => ent(v) + " declaraciones con cuota";
      const fmtLeg = medida === "tasa" ? (v) => n(v, 1) : ent;
      G.mapa(idMapa, window.GEO_MUN, vals, { ...opc, escala: esc, fmt, fmtLeg, cortes: medida === "num" ? cortesNum : null });
      document.getElementById(idTitulo).textContent = (medida === "tasa" ? "% que deduce cuota sindical" :
        "Declaraciones con cuota sindical") + sufijo;
    };
    document.getElementById(idBotones).addEventListener("click", (e) => {
      if (!e.target.dataset.m) return;
      medida = e.target.dataset.m;
      document.querySelectorAll(`#${idBotones} button`).forEach((b) => b.setAttribute("aria-pressed", b === e.target));
      pinta();
    });
    G.registrar(pinta);
  }

  // 9. municipios (geometría con carga diferida)
  if (D.municipios_ultimo) {
    const mun = D.municipios_ultimo;
    alVer("municipios", () => cargar("geo_municipios.js").then(() =>
      mapaMunicipal("g-mapa-mun", "b-mun-medida", "tit-mapa-mun", mun, { borde: 0.15 }, `, por municipio, ${mun[0]["año"]}`,
        [10, 50, 200, 1000, 5000, 20000])));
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
      const opciones = Object.keys(window.GEO_CP).map((k) => {
        const r = cps.find((x) => x.codigo_municipio === k);
        return [k, r ? r.municipio.replace(/^.*\//, "") : k];
      }).sort((a, b) => a[1].localeCompare(b[1], "es"));
      sel.innerHTML = opciones.map(([k, nom]) => `<option value="${k}"${k === "12040" ? " selected" : ""}>${nom}</option>`).join("");
      const pinta = () => { const gm = window.GEO_CP[sel.value];
        G.mapa("g-mapa-cp", gm.cp, valsCP, { vb: gm.vb, escala: escalaCP, borde: 0.8, etqSinDato: "sin dato" }); };
      sel.addEventListener("change", pinta);
      G.registrar(pinta);
    }));
    alVer("castellon", () => cargar("geo_municipios.js").then(() => {
      const cs = (D.municipios_ultimo || []).filter((r) => r.codigo.startsWith("12"));
      mapaMunicipal("g-cs-mun", "b-cs-medida", "tit-cs-mun", cs,
        { filtro: (k) => k.startsWith("12"), ajustar: true, borde: 0.6, etqSinDato: "secreto estadístico" },
        `, por municipio, ${cs[0]["año"]}`, [10, 25, 50, 100, 250, 1000]);
    }));
    // tabla de municipios de la provincia: buscador y orden por columna
    {
      const filas = (D.municipios_ultimo || []).filter((r) => r.codigo.startsWith("12") && r.tasa != null);
      const t = document.getElementById("t-cs-mun"), tb = t.querySelector("tbody"), q = document.getElementById("buscar-cs-mun");
      let clave = "tasa", asc = false;
      const pintaT = () => {
        const k = q.value.trim().toLowerCase();
        const f = filas.filter((r) => !k || r.nombre.toLowerCase().includes(k)).sort((a, b) => {
          const d = clave === "nombre" ? a.nombre.localeCompare(b.nombre, "es") : a[clave] - b[clave];
          return asc ? d : -d; });
        tb.innerHTML = f.map((r) => `<tr><td>${r.nombre}</td><td>${pct(r.tasa)}</td><td>${ent(r.declaraciones_cuota)}</td><td>${ent(r.declaraciones_trabajo)}</td><td>${r.media_cuota == null ? "—" : n(r.media_cuota, 0) + "\u00a0€"}</td></tr>`).join("");
        t.querySelectorAll("th").forEach((th) => th.setAttribute("aria-sort", th.dataset.k === clave ? (asc ? "ascending" : "descending") : "none"));
      };
      t.querySelectorAll("th").forEach((th) => th.addEventListener("click", () => {
        if (clave === th.dataset.k) asc = !asc; else { clave = th.dataset.k; asc = clave === "nombre"; }
        pintaT(); }));
      q.addEventListener("input", pintaT);
      pintaT();
    }
    const b = document.getElementById("buscar-cp");
    b.value = "Castelló";
    pinta(b.value);
    b.addEventListener("input", (e) => pinta(e.target.value));
  }


  // 5b. evolución del perfil por renta
  {
    const sel = ["(12 - 21]", "(21 - 30]", "(30 - 60]", "(60 - 150]"];
    G.registrar(() => G.lineas("g-tramos-serie", sel.map((k, i) => ({
      nombre: k.replace(/[()\]]/g, "").replace(" - ", "-") + " mil €",
      puntos: D.tramos.filter((r) => r.categoria === k).map((r) => [r["año"], r.tasa * 100]) })),
      { ymin: 0, ymax: 22, fmt: (v) => n(v, 0) + " %", fmtTip: (v) => n(v, 1) + " %", fmtFinal: (v) => n(v, 1) + " %" }));
    if (D.renta_percentiles) {
      const bandas = [...new Set(D.renta_percentiles.map((r) => r.banda))];
      G.registrar(() => G.lineas("g-percentiles", bandas.map((b) => ({
        nombre: b.replace("P", "") + " %",
        puntos: D.renta_percentiles.filter((r) => r.banda === b).map((r) => [r["año"], r.tasa * 100]) })),
        { ymin: 0, ymax: 22, fmt: (v) => n(v, 0) + " %", fmtTip: (v) => n(v, 1) + " %", fmtFinal: (v) => n(v, 1) + " %" }));
    }
  }

  // 12-14. profundización: denominadores, composición, delegados, municipios, 2020, convergencia
  // 15. concentración: capitales, ciudades y resto
  const CO = D.concentracion;
  if (CO) {
    const gr = CO.grupos;
    G.registrar(() => G.pares("g-conc-grupos", gr.map((r) => ({ etq: r.grupo, a: r.pct_trabajo * 100, b: r.pct_cuota * 100,
      tip: `<b>${r.grupo}</b> (${ent(r.municipios)} municipios)<br>Declaraciones con rentas del trabajo: <b>${pct(r.pct_trabajo)}</b><br>Declaraciones con cuota: <b>${pct(r.pct_cuota)}</b> (${ent(r.cuota)})<br>Tasa: ${pct(r.tasa)}` })),
      { margen: 200, min: 0, fmt: (v) => n(v, 1) + " %", ejeX: "% del total del régimen común",
        nombres: ["Declaraciones con rentas del trabajo", "Declaraciones con cuota sindical"] }));
    G.registrar(() => G.columnas("g-conc-dist", CO.distancia.map((r) => ({ etq: r.banda_km, v: r.tasa * 100,
      tip: `<b>${r.banda_km}</b><br>${pct(r.tasa)}<br>${ent(r.municipios)} municipios, ${ent(r.cuota)} declaraciones con cuota` })),
      { fmt: (v) => n(v, 1) + " %" }));
    const cap = CO.capitales;
    G.registrar(() => G.pares("g-conc-cap", cap.map((r) => ({ etq: r.provincia.replace(/\/.*$/, "").replace(/^(.*), (La|El|Las|Los|A|Illes)$/, "$2 $1"), a: r.tasa_resto * 100, b: r.tasa_capital * 100,
      resalta: r.codigo === "12",
      tip: `<b>${r.capital}</b><br>Capital: <b>${pct(r.tasa_capital)}</b><br>Resto de la provincia: <b>${pct(r.tasa_resto)}</b><br>La capital tiene el ${pct(r.pct_trabajo_en_capital, 0)} de las declaraciones con rentas del trabajo de la provincia y el ${pct(r.pct_cuota_en_capital, 0)} de las que deducen cuota` })),
      { min: 0, fmt: (v) => n(v, 1) + " %", ejeX: "%", nombres: ["Resto de la provincia", "Capital"] }));
    const NOMC = { d_grandes6: "Seis mayores ciudades", d_capital: "Otras capitales de provincia", d_ciudad: "Otras ciudades grandes",
      d_0_10: "A menos de 10 km de una ciudad", d_10_25: "Entre 10 y 25 km", d_25_50: "Entre 25 y 50 km" };
    const n0 = (v) => n(Math.abs(v) < 0.05 ? 0 : v, 1);
    const cm = CO.modelo.coef, cel = (r) => `${n0(r.coef_pp)} <span class="nota">[${n0(r.ic95_inf)}; ${n0(r.ic95_sup)}]</span>`;
    document.querySelector("#t-conc-modelo tbody").innerHTML = Object.keys(NOMC).map((v) =>
      `<tr><td>${NOMC[v]}</td><td>${cel(cm.find((r) => r.variable === v && r.modelo === "solo_provincia"))}</td><td>${cel(cm.find((r) => r.variable === v && r.modelo === "con_controles"))}</td></tr>`).join("") +
      `<tr><td>Municipios</td><td>${ent(CO.modelo.info.solo_provincia.n)}</td><td>${ent(CO.modelo.info.con_controles.n)}</td></tr>`;
    const COLG = [...["--seq-7", "--seq-6", "--seq-4", "--seq-2"].map(css), "#f5f4f0"];
    const cats = Object.fromEntries(gr.map((r, i) => [i, { color: COLG[i], etq: r.grupo }]));
    alVer("concentracion", () => cargar("geo_municipios.js").then(() => {
      const tasa = Object.fromEntries((D.municipios_ultimo || []).map((r) => [r.codigo, r]));
      const vals = {};
      for (const [k, [g, km, ci]] of Object.entries(CO.mun)) {
        const t = tasa[k];
        vals[k] = { v: g, nombre: t?.nombre || k,
          extra: `${g >= 3 && ci != null ? `${km} km de ${CO.ciudades[ci]}<br>` : ""}Tasa: ${t ? pct(t.tasa) : "secreto estadístico"}` };
      }
      G.registrar(() => G.mapa("g-conc-mapa", window.GEO_MUN, vals, { categorias: cats, borde: 0.15, fmt: (v) => gr[v].grupo, etqSinDato: "foral" }));
    }));
  }

  // 16. radiografía
  if (D.perfil) {
    const y1 = D.perfil["años"][1];
    const tr = D.perfil.tramos.filter((r) => r["año"] === y1);
    G.registrar(() => G.pares("g-perfil-tramos", tr.map((r) => ({ etq: r.tramo, a: r.pct_trabajo * 100, b: r.pct_cuota * 100 })),
      { margen: 150, min: 0, fmt: (v) => n(v, 1) + "\u00a0%", ejeX: "% del total",
        nombres: ["Declaraciones con rentas del trabajo", "Declaraciones con cuota sindical"] }));
  }

  // 17. evolución por comunidad
  const EV = D.evolucion_ccaa;
  if (EV) {
    const cam = EV.cambio.slice();
    const fp = (v) => (v > 0.05 ? "+" : v < -0.05 ? "−" : "") + n(Math.abs(v), 1);
    G.registrar(() => G.pares("g-ev-tasa", cam.slice().sort((a, b) => b.dif_tasa_pp - a.dif_tasa_pp).map((r) => ({
      etq: r.nombre, a: r.tasa_ini * 100, b: r.tasa_fin * 100,
      tip: `<b>${r.nombre}</b><br>${EV.desde}: <b>${pct(r.tasa_ini)}</b><br>${EV.hasta}: <b>${pct(r.tasa_fin)}</b><br>Cambio: ${fp(r.dif_tasa_pp)} puntos (desde 2016: ${fp(r.dif_tasa_desde_2016_pp)})` })),
      { min: 0, fmt: (v) => n(v, 1) + "\u00a0%", ejeX: "%", nombres: [String(EV.desde), String(EV.hasta)] }));
    document.querySelector("#t-ev tbody").innerHTML = cam.slice().sort((a, b) => a.dif_tasa_pp - b.dif_tasa_pp).map((r) =>
      `<tr><td>${r.nombre}</td><td>${pct(r.tasa_ini)}</td><td>${pct(r.tasa_fin)}</td><td>${fp(r.dif_tasa_pp)}</td><td>${fp(r.dif_tasa_desde_2016_pp)}</td>` +
      `<td>${fp(r.var_cuota_pct)}\u00a0%</td><td>${fp(r.var_trabajo_pct)}\u00a0%</td><td>${fp(r.var_ingreso_real_pct)}\u00a0%</td></tr>`).join("");
    G.registrar(() => G.dispersion("g-ev-ingreso", cam.map((r) => ({ x: r.var_ingreso_real_pct, y: r.dif_tasa_pp, etq: r.nombre, grupo: 0,
      tip: `<b>${r.nombre}</b><br>Ingreso medio real del trabajo: ${fp(r.var_ingreso_real_pct)} %<br>Tasa: ${fp(r.dif_tasa_pp)} puntos` })),
      { ejeX: `Cambio del ingreso medio real del trabajo, ${EV.desde}–${EV.hasta} (%)`, ejeY: "Cambio de la tasa (puntos)" }));
    const CATS = { 0: { color: "#eb6834", etq: "Baja más de 1 punto" }, 1: { color: "#f6b896", etq: "Baja entre 0,25 y 1" },
      2: { color: "#efe9dc", etq: "Casi igual (±0,25)" }, 3: { color: css("--seq-2"), etq: "Sube entre 0,25 y 1" },
      4: { color: css("--seq-5"), etq: "Sube más de 1 punto" } };
    const clase = (v) => (v < -1 ? 0 : v < -0.25 ? 1 : v <= 0.25 ? 2 : v <= 1 ? 3 : 4);
    let per = "todo";
    const pintaEv = () => {
      const vals = { 15: { v: null, nombre: "Navarra" }, 16: { v: null, nombre: "País Vasco" } };
      cam.forEach((r) => { const d = per === "todo" ? r.dif_tasa_pp : r.dif_tasa_desde_2016_pp;
        vals[r.codigo] = { v: clase(d), nombre: r.nombre, extra: `${fp(d)} puntos (${per === "todo" ? EV.desde : 2016}–${EV.hasta})` }; });
      G.mapa("g-ev-mapa", window.GEO_CCAA, vals, { categorias: CATS, fuera: ["15", "16"], fmt: (v) => CATS[v].etq, etqSinDato: "foral" });
    };
    document.getElementById("b-ev-periodo").addEventListener("click", (e) => {
      const b = e.target.closest("button"); if (!b) return;
      per = b.dataset.p;
      document.querySelectorAll("#b-ev-periodo button").forEach((x) => x.setAttribute("aria-pressed", x === b));
      pintaEv();
    });
    cargar("geo_ccaa.js").then(() => G.registrar(pintaEv));
    if (EV.sexo && document.getElementById("g-ev-sexo")) {
      const sx = EV.sexo.serie, a0 = Math.min(...sx.map((r) => r["año"])), a1 = Math.max(...sx.map((r) => r["año"]));
      const ini = Object.fromEntries(sx.filter((r) => r["año"] === a0).map((r) => [r.codigo, r]));
      const fin = sx.filter((r) => r["año"] === a1).map((r) => ({ ...r, i: ini[r.codigo] }));
      fin.forEach((r) => { r.dm = (r.Mujer - r.i.Mujer) * 100; r.dv = (r["Varón"] - r.i["Varón"]) * 100; });
      G.registrar(() => G.pares("g-ev-sexo", fin.slice().sort((a, b) => b.dm - a.dm).map((r) => ({ etq: r.nombre, a: r.dv, b: r.dm,
        tip: `<b>${r.nombre}</b><br>Mujeres: ${pct(r.i.Mujer)} → <b>${pct(r.Mujer)}</b> (${fp(r.dm)} puntos)<br>Hombres: ${pct(r.i["Varón"])} → <b>${pct(r["Varón"])}</b> (${fp(r.dv)} puntos)` })),
        { min: Math.min(...fin.map((r) => Math.min(r.dm, r.dv))) - 0.3, max: Math.max(...fin.map((r) => Math.max(r.dm, r.dv))) + 0.3, ref: 0,
          fmt: fp, ejeX: `Cambio de la tasa, ${a0}–${a1} (puntos)`, nombres: ["Hombres", "Mujeres"] }));
      G.registrar(() => G.pares("g-ev-sexo-nivel", fin.slice().sort((a, b) => b.Mujer - a.Mujer).map((r) => ({ etq: r.nombre, a: r["Varón"] * 100, b: r.Mujer * 100 })),
        { min: 0, fmt: (v) => n(v, 1) + "\u00a0%", ejeX: `% de declaraciones individuales con cuota, ${a1}`, nombres: ["Hombres", "Mujeres"] }));
    }
  }

  const PR = D.profundizar;
  if (PR) {
    const den = PR.denominador.filas, rc = den.find((r) => r.codigo === "00");
    const dd = den.filter((r) => r.codigo !== "00").sort((a, b) => b.tasa_sobre_asalariados - a.tasa_sobre_asalariados);
    G.registrar(() => G.pares("g-dos-den", dd.map((r) => ({ etq: r.nombre, a: r.tasa * 100, b: r.tasa_sobre_asalariados * 100,
      resalta: ["09", "13"].includes(r.codigo),
      tip: `<b>${r.nombre}</b><br>Sobre declaraciones con rentas del trabajo: <b>${pct(r.tasa)}</b><br>Sobre personas asalariadas (modelo 190): <b>${pct(r.tasa_sobre_asalariados)}</b><br>Declaraciones con trabajo por cada perceptor: ${pct(r.declaraciones_trabajo_sobre_perceptores, 0)}<br>Asalariados que cobran menos de 1 SMI al año: ${pct(r.pct_asalariados_menos_1smi, 0)}` })),
      { ref: rc.tasa_sobre_asalariados * 100, fmt: (v) => n(v, 1) + " %", ejeX: "%",
        nombres: ["Sobre declaraciones con rentas del trabajo", "Sobre personas asalariadas (modelo 190)"] }));

    const desc = PR.descomposicion, tr = desc.filter((r) => r.desagregacion === "tramo");
    const nac = Object.fromEntries(desc.filter((r) => r.desagregacion === "nacionalidad").map((r) => [r.codigo, r]));
    const tt = tr.slice().sort((a, b) => (b.tasa_real - b.tasa_esperada) - (a.tasa_real - a.tasa_esperada));
    G.registrar(() => G.pares("g-desc", tt.map((r) => ({ etq: r.nombre, a: r.tasa_real * 100, b: r.tasa_esperada * 100,
      resalta: ["09", "13"].includes(r.codigo) })),
      { ref: tr[0].nacional * 100, fmt: (v) => n(v, 1) + " %", ejeX: "%",
        nombres: ["Tasa real", "Tasa esperada por su distribución de rentas"] }));
    document.querySelector("#t-desc tbody").innerHTML = tt.map((r) => { const q = nac[r.codigo] || {};
      return `<tr><td>${r.nombre}</td><td>${pct(r.tasa_real)}</td><td>${pct(r.tasa_esperada)}</td><td>${pct(q.tasa_esperada)}</td><td>${pct(q.pct_extranjeros, 0)}</td><td>${pct(q.tasa_nacional)}</td></tr>`; }).join("");

    const dl = PR.delegados.filas.filter((r) => r.delegados_por_mil_asalariados != null);
    G.registrar(() => G.dispersion("g-delegados", dl.map((r) => ({ x: r.delegados_por_mil_asalariados, y: r.tasa_2024 * 100,
      etq: r.nombre, grupo: r.tipo === "publicado" ? 0 : 1,
      tip: `<b>${r.nombre}</b><br>${n(r.delegados_por_mil_asalariados, 1)} delegados por 1.000 asalariados${r.tipo === "publicado" ? "" : " (estimado)"}<br>${pct(r.tasa_2024)} de declaraciones con cuota` })),
      { ejeX: "Delegados sindicales por 1.000 personas asalariadas", ejeY: "% con cuota", ymin: 7, ymax: 16.5,
        grupos: ["Recuento publicado", "Estimado con el índice publicado"] }));

    const co = PR.modelo.coef, NOMV = { log_ingreso: "Ingreso medio del trabajo (log)", pct_extranjeros: "% de ocupados extranjeros",
      pct_industria: "% de ocupados en la industria", pct_agricultura: "% de ocupados en la agricultura", log_tamaño: "Tamaño (log de declaraciones)" };
    document.querySelector("#t-modelo tbody").innerHTML = Object.keys(NOMV).map((v) => {
      const a = co.find((r) => r.variable === v && r.modelo === "sin_efectos_ccaa"), b = co.find((r) => r.variable === v && r.modelo === "con_efectos_ccaa");
      const c = (r) => `${n(r.coef_pp_por_1de, 1)} <span class="nota">[${n(r.ic95_inf, 1)}; ${n(r.ic95_sup, 1)}]</span>`;
      return `<tr><td>${NOMV[v]}</td><td>${c(a)}</td><td>${c(b)}</td></tr>`; }).join("") +
      `<tr><td>R²</td><td>${n(PR.modelo.info.sin_efectos_ccaa.r2, 2)}</td><td>${n(PR.modelo.info.con_efectos_ccaa.r2, 2)}</td></tr>`;
    const nomMun = Object.fromEntries((D.municipios_ultimo || []).map((r) => [r.codigo, r]));
    const CAT = { AA: { color: css("--seq-6"), etq: "Alto rodeado de alto" }, AB: { color: css("--seq-2"), etq: "Alto rodeado de bajo" },
      BB: { color: "#eb6834", etq: "Bajo rodeado de bajo" }, BA: { color: "#f6b896", etq: "Bajo rodeado de alto" },
      ns: { color: "#f5f4f0", etq: "Sin agrupación significativa" } };
    alVer("municipal", () => cargar("geo_municipios.js").then(() => {
      const vals = {};
      for (const [k, v] of Object.entries(PR.lisa)) vals[k] = { v, nombre: nomMun[k]?.nombre || k,
        extra: `${CAT[v].etq}<br>Tasa: ${pct(nomMun[k]?.tasa)}` };
      G.registrar(() => G.mapa("g-lisa", window.GEO_MUN, vals, { borde: 0.15, categorias: CAT, etqSinDato: "sin dato / foral" }));
    }));

    const e = PR.efecto_2020;
    G.registrar(() => G.columnas("g-2020", [
      { etq: "2019", v: e.tasa_2019 * 100 },
      { etq: "2020 (denom. 2019)", v: e.tasa_2020_con_denominador_2019 * 100 },
      { etq: "2020 publicado", v: e.tasa_2020 * 100 }], { fmt: (v) => n(v, 1) + " %", alto: 230, max: 12 }));
    G.registrar(() => G.lineas("g-conv", [{ nombre: "Desviación típica entre comunidades (puntos)",
      puntos: PR.convergencia.serie.map((r) => [r["año"], r.sd * 100]) }],
      { ymin: 0, ymax: 4, fmt: (v) => n(v, 1), fmtTip: (v) => n(v, 2) + " puntos" }));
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

  // 13. cruce con la EPA
  const EP = D.epa_cruce;
  if (EP && document.getElementById("g-epa-edad")) {
    const fp2 = (v) => (v < 0 ? "\u2212" : "+") + n(Math.abs(v), 1);
    G.registrar(() => G.dispersion("g-epa-edad", EP.corte.map((r) => ({ x: r.pct_menos_35 * 100, y: r.tasa * 100, etq: r.nombre,
      grupo: ["13", "09"].includes(r.codigo) ? 1 : 0,
      tip: `<b>${r.nombre}</b><br>Asalariados de menos de 35 años: ${pct(r.pct_menos_35)}<br>Con cuota: ${pct(r.tasa)}` })),
      { ejeX: "% de asalariados de menos de 35 años (EPA)", ejeY: "% con cuota sindical", grupos: ["Resto de comunidades", "Madrid y Cataluña"] }));
    const ref = EP.p3_reforma;
    G.registrar(() => G.dispersion("g-epa-reforma", ref.comunidades.map((r) => ({ x: r.pct_temporal, y: r.tasa, etq: r.nombre, grupo: 0,
      tip: `<b>${r.nombre}</b><br>Temporalidad ${ref.antes}–${ref.despues}: ${fp2(r.pct_temporal)} puntos<br>Tasa ${ref.antes}–${EP.hasta}: ${fp2(r.tasa)} puntos` })),
      { ejeX: `Cambio de la temporalidad, ${ref.antes}–${ref.despues} (puntos)`, ejeY: `Cambio de la tasa, ${ref.antes}–${EP.hasta} (puntos)` }));
  }

  // 13 bis. contraste con la Encuesta Social Europea
  const ES = D.ess;
  if (ES && document.getElementById("g-ess-ccaa")) {
    G.registrar(() => G.dispersion("g-ess-ccaa", ES.ccaa.map((r) => ({ x: r.ess * 100, y: r.irpf * 100, etq: r.n < 100 ? "" : r.nombre,
      grupo: r.n < 100 ? 2 : ["13", "09"].includes(r.codigo) ? 1 : 0,
      tip: `<b>${r.nombre}</b><br>Afiliación (ESS): ${pct(r.ess)} (${pct(r.ess_inf, 0)}–${pct(r.ess_sup, 0)}; ${ent(r.n)} entrevistas)<br>Con cuota en el IRPF: ${pct(r.irpf)}` })),
      { ejeX: `Afiliación según la ESS, ${ES["años"][0]}–${ES["años"][1]} (%)`, ejeY: "% con cuota en el IRPF",
        grupos: ["Resto de comunidades", "Madrid y Cataluña", "Menos de 100 entrevistas"] }));
    const cohs = [...new Set(ES.cohortes.map((r) => r.cohorte))].filter((c) => ES.cohortes.filter((r) => r.cohorte === c).length > 1);
    G.registrar(() => G.lineas("g-ess-cohortes", cohs.map((c) => ({ nombre: "Nacidos " + c,
      puntos: ES.cohortes.filter((r) => r.cohorte === c).map((r) => [Math.round(r.edad_media), r.tasa]) })),
      { ymin: 0, fmt: (v) => n(v, 0) + "\u00a0%", fmtTip: (v) => n(v, 1) + "\u00a0%", xticks: [25, 30, 35, 40, 45, 50, 55, 60], fmtX: (x) => x + " años" }));
  }

  // 11 bis. inmigración por lugar de nacimiento
  const IM = D.inmigracion;
  if (IM && document.getElementById("g-inm-ccaa")) {
    G.registrar(() => G.dispersion("g-inm-ccaa", IM.comunidades.corte.map((r) => ({ x: r.pct_nacidos_fuera * 100, y: r.tasa * 100,
      etq: r.nombre, grupo: ["13", "09"].includes(r.codigo) ? 1 : 0,
      tip: `<b>${r.nombre}</b><br>Población de 16 a 64 años nacida fuera: ${pct(r.pct_nacidos_fuera)}<br>De ellas, con nacionalidad española: ${pct(r.pct_fuera_con_nac_espanola, 0)}<br>Con cuota: ${pct(r.tasa)}` })),
      { ejeX: "% de población de 16 a 64 años nacida en el extranjero", ejeY: "% con cuota sindical",
        grupos: ["Resto de comunidades", "Madrid y Cataluña"] }));
    const M = IM.municipios, sp = (v) => (v < 0 ? "\u2212" : "") + n(Math.abs(v), 1);
    const filas = [["Sin tener nada en cuenta", "sin_controles"], ["Renta, industria y agricultura", "renta_sector"],
      ["… y nacidos fuera", "mas_nacidos_fuera"], ["… y edad", "mas_edad"], ["… y nacidos fuera y edad", "mas_fuera_y_edad"]];
    G.registrar(() => G.pares("g-inm-mun", filas.map(([e, k]) => ({ etq: e, a: M[k].d_madrid[0], b: M[k].d_cataluna[0],
      tip: `<b>${e}</b><br>Madrid: ${sp(M[k].d_madrid[0])} puntos<br>Cataluña: ${sp(M[k].d_cataluna[0])} puntos` })),
      { min: -6, max: 0.5, ref: 0, fmt: sp, ejeX: "Distancia con el resto de municipios (puntos de tasa)", nombres: ["Madrid", "Cataluña"], margen: 210 }));
  }
})();
