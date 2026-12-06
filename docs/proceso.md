# Bitácora del proceso

Registro cronológico de lo que se hace, por qué y qué se encuentra. Se actualiza al final de cada paso.

## 2026-12-06 · Fase 0: exploración de fuentes

**Entorno**
- Repositorio `Poloigithub/cuotas-sindicales` clonado (estaba vacío).
- Entorno virtual `.venv` con Python 3.12 (creado con `uv`). Paquetes: requests, beautifulsoup4, lxml, pandas, pyarrow, openpyxl.
- `src/fetch.py`: descarga educada.
  - Una petición cada 1–2 s.
  - Caché en `data/raw/aeat/…` con la misma ruta que la URL, así que nada se pide dos veces.
  - Reintentos con espera creciente (2, 4, 8, 16 s).
  - Si `sede.` falla, prueba el espejo `www3.`.

**Pasos y hallazgos**
1. El catálogo de datos abiertos de la AEAT devuelve 403 a `curl`/`requests`, aunque se use un User-Agent de navegador. Lo revisé con un navegador: solo la estadística por municipios enlaza a «Datos estadísticos base» (`irpfmunicipios_ccaa`), con **XLSX por CCAA**.
2. En datos.gob.es (API `apidata`), los conjuntos de la AEAT solo apuntan a las páginas HTML. No hay CSV.
3. Las páginas `home.html` existen para:
   - `irpf`: 2005–2024.
   - `irpfmunicipios` e `irpfCodPostal`: 2013–2024.
   - `irpfmunicipios_ccaa`: 2013–2024.
4. Estructura de las páginas HTML:
   - Cada año tiene un mapa web (`mapa<hash>.html`) que enlaza todas las tablas (`jrubik<hash>.html`).
   - Las variantes (tipo de declaración, género, municipio, CP, tramo) son menús `<ul aria-label="…">` con un enlace por opción. Para descargar, se recorren esos menús.
5. La casilla de sindicatos cambia de número: 011 (2013), 012 (2014–16), 013 (2017), 014 (2018–24). Se identificará por texto.
6. La estadística general no tiene desagregación por edad en ningún año. Sí tiene género y nacionalidad (2013–2024) y declarante/cónyuge (2018–2024).
7. **El XLSX municipal separa sindicatos (casilla 14) y colegios (15)**, mientras que la EDM HTML los publica sumados. El XLSX permite medir la tasa sindical «pura» por municipio y estimar el solapamiento.
8. Controles de 2023 comprobados: nacional (sindicatos y colegios), Comunitat Valenciana, Castelló (municipio y CP). Todos coinciden.
9. Fuentes de contexto (petición añadida durante la Fase 0):
   - API de afiliación sindical de la OCDE: funciona, datos de 2000 a 2023.
   - API de la EPA del INE: funciona.
   - Contornos de CP (inigoflores): actualizados por última vez en 2017.
   - Límites oficiales: `es-atlas` (IGN, con códigos INE).

**Decisiones pendientes (para el usuario)**: ver el resumen de la Fase 0 en `docs/inventario_fuentes.md`, «Propuesta».

## 2026-12-06 · Fase 1: descarga y datos limpios

**Decisiones del usuario**
- Código postal: solo el último año (2024), con todos los tramos. Se añade Castelló 2023 (sin tramos) solo para los tests de control.
- Municipios (EDM, HTML): solo 2024. Los Excel municipales («datos base», 204 ficheros) sí se descargan para 2013–2024, porque son ligeros y permiten la evolución provincial.
- Prioridad: primero el marco (EPA, OCDE, normativa) y después la evolución y la «foto fija» de quién se desgrava la cuota.

**Código**
- `src/crawl.py`: recorre los menús de variantes de cada tabla («cierre» de todas las combinaciones) y anota cada página en `data/raw/manifest_<fuente>.jsonl`.
  - *Incidencia*: las páginas de 2013–2017 usan otro tipo de menú (`div#horizontal-menu` y `ul.lm-submenu`). En la primera pasada solo se bajó la variante «Total». Se corrigió y se relanzó; lo ya descargado sale de la caché.
- `src/parse_jrubik.py`: parser genérico. Cada `<td>` tiene un atributo `headers` que apunta a sus cabeceras de fila y columna, así que se reconstruye cada celda sin depender de la maquetación. «S.E.» queda como NaN y con la marca `secreto=True`.
- `src/procesar_irpf.py`: la estadística general en formato largo. Las variables se identifican por el **texto** de la partida, no por el número de casilla (que cambia por años).
- `src/xlsx_municipios.py`: lector de los Excel municipales (hojas 1.1 y 1.2). Incluye **todos los municipios**, también los de menos de 1.000 habitantes (con mucho S.E.). La hoja 1.3 (tramos de base) no trae las casillas de sindicatos.
- `src/contexto.py`: EPA (INE, tablas 65965, 66039, 65966 y 65354), IPC (tabla 24077) y OCDE (afiliación sindical de 2000 a 2023 en España y en países de comparación; cobertura de la negociación).
  - *Incidencia*: la tabla 66091 de la EPA (asalariados por CCAA) solo llega a 2008. Se sustituyó por la 66039.
- `src/territorio.py`: códigos INE de comunidades y provincias.

**Marco normativo** → `docs/marco_normativo.md`, escrito con fuentes primarias:
- Texto consolidado de la LIRPF con todas sus versiones, sacado de la API del BOE.
- Orden del modelo 190.
- Manual y ayuda de Renta WEB de la AEAT.

Hallazgo clave: el campo «gastos deducibles» del modelo 190 solo recoge las letras a), b) y c) del art. 19.2. La cuota sindical (letra d) **no la comunica nadie a la AEAT**, así que el borrador nunca la incluye.

**Comprobaciones**
- Control nacional de 2014 (1.816.077): coincide.
- Control de la CV en 2023 en el XLSX (242.531): coincide.
- Castelló de la Plana en 2023 en el XLSX: 10.726 declaraciones con cuota sindical y 3.633 con cuota de colegio.

### Ajustes durante la descarga (6 de diciembre, tarde)
- **Velocidad real**: unos 2 s por página (1–2 s de pausa más la respuesta). La estadística general completa, con 16 ámbitos × 12 años × unas 35 páginas, son unas 4 horas.
  - Se reordenó la cola para tener antes el marco: primero el total nacional de todos los años (`crawl.py irpf_total`), luego la estadística del mercado de trabajo y después el resto.
- **Denominador del marco**: hay más declaraciones con rendimientos del trabajo (17,3 millones en 2013) que asalariados en la EPA (13,1 millones). Las pensiones y las prestaciones por desempleo también son rendimientos del trabajo en el IRPF. Se añadió la estadística **«Mercado de trabajo y pensiones en las fuentes tributarias»** (`sites/mercado`, modelo 190), que cuenta a todas las personas asalariadas, pensionistas y desempleadas, declaren o no la renta. Ejemplo, 2023: 20,1 millones de personas cobraron algún salario y 29,9 millones algún rendimiento del trabajo (régimen común).
  - Tablas: «Grupos de población por la naturaleza de sus retribuciones» (por CCAA y por tramos de renta anual) y «Asalariados por CCAA y tramos de salario» (en múltiplos del SMI).
- **EPA en régimen común**: España menos el País Vasco y Navarra (tabla 66039), para que sea comparable con el IRPF.
- **Código postal 2024**: «Datos económicos» tiene municipio × CP × 7 tramos (unas 6.600 páginas). La renta inframunicipal y la composición de la renta vienen en una sola tabla con todos los CP, una por tramo.
- **EDM 2024**: se quitaron las tablas agregadas de renta y situación familiar, porque esos datos ya vienen en la ficha de cada municipio.

## Análisis, web y publicación (6 de diciembre de 2026)

- **Marco nacional** (`src/marco.py`): IRPF + EPA en régimen común + OCDE + modelo 190 → `outputs/tablas/marco_nacional.csv`.
- **Análisis** (`src/analisis.py`): evolución (euros constantes con el IPC), tasa por tramo de renta, sexo y nacionalidad, tasas territoriales y mapas. Figuras `f01`–`f09` en `outputs/figuras` (PNG+SVG) y mapa municipal interactivo en `outputs/mapas/municipios_2024.html`.
- **Excel municipales**: la AEAT solo publica los anexos en Excel desde el ejercicio **2023**; para 2013–2022 solo hay tablas web. Se descargan 2023 y 2024 (34 ficheros). El formato de 2024 cambia: el código INE va en una columna aparte (en 2023 iba pegado al nombre, «Agost-03002») y las cabeceras pasan de «Declarantes 14» a «Declarantes partida 14». El parser acepta los dos. El bloque resumen repite comunidades y provincias: se eliminan duplicados.
- **Control territorial**: la suma de comunidades 2024 da 2.277.763 declaraciones con cuota frente a 2.277.868 del total nacional; la Comunitat Valenciana 2023 reproduce el dato de control (242.531).
- **Web** (`web/`, `src/web.py`): HTML + SVG sin dependencias, con tooltips. Geometrías es-atlas proyectadas en Python; Canarias trasladada. Se publica con GitHub Actions (`.github/workflows/pages.yml`) en https://poloigithub.github.io/cuotas-sindicales/.
- **Obsidian** (`src/obsidian.py`): copia el informe y los documentos a `V2027/20 - CGT/29 - PROYECTOS/CUOTAS SINDICALES/` con propiedades del vault (`proyecto` y `referencia`); no sobrescribe notas ajenas.
- **Descargas ligeras.** La descarga completa por código postal (todos los tramos × 4 tablas) y por comunidad (todas las variantes) habría tardado días a una petición cada 1–2 s. Como solo se necesita el último año por código postal y la serie por comunidad, se añaden dos modos: `crawl.py irpf_ccaa` (solo las tablas de cuota sindical y de ingresos del trabajo, variante «Total», 15 comunidades × 12 años) y `crawl.py codpostal_total` (tabla «Datos económicos y tributarios», sin tramos). Castelló 2023 se descarga aparte para los controles.
- **Serie por comunidad**: el nombre publicado de cada comunidad cambia entre años («Comunidad Valenciana» / «Comunitat Valenciana», «Balears,Illes»…); se normaliza por código INE. Ceuta y Melilla no tienen tablas propias: las 15 comunidades suman el 99,5 % del total.
- **Controles**: los 18 tests pasan (nacional, colegios, Comunitat Valenciana 2023 en las dos fuentes, Castelló combinado y sus 7 códigos postales, secreto estadístico).
- **No se usa** la EDM municipal en HTML (2024): los Excel cubren ya todos los municipios con sindicatos separados de colegios.

## Ajustes de la web (6 de diciembre de 2026)

- Solo **modo claro**. La rampa de color es siempre clara → oscura: **más oscuro = tasa más alta** (en el modo oscuro anterior se invertía).
- **Zoom** en todos los mapas (rueda, pellizco, arrastre, botones +/−/⟲), con bordes de grosor constante.
- **Mapa por código postal**: contornos de inigoflores/ds-codigos-postales (2017), descargados solo para las 34 provincias con datos (`src/geo_cp.py`, pausa de 1–2 s, caché en `data/raw/geo/cp/`). Los 811 códigos postales con dato de 2024 tienen contorno. Se proyecta cada municipio en su propio marco; la escala de colores es común para todos los municipios.
- **Provincia de Castellón**: mapa municipal (solo sindicatos) y mapa de todos los códigos postales de la provincia. La AEAT solo publica códigos postales de municipios grandes, así que en la provincia solo Castelló de la Plana tiene datos. Figuras `f12` y `f13`.
