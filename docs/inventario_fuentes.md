# Inventario de fuentes (Fase 0)

Revisado el 6 de diciembre de 2026. Prefijo común de las publicaciones AEAT:
`https://sede.agenciatributaria.gob.es/AEAT/Contenidos_Comunes/La_Agencia_Tributaria/Estadisticas/Publicaciones/sites/`

## Resumen

| # | Estadística | Ruta | Años | Desagregación territorial | Sindicatos y colegios | Formato | Cómo se descarga |
|---|---|---|---|---|---|---|---|
| 1 | Declarantes del IRPF | `irpf/{año}` | 2005–2024 (usaremos 2013–2024) | Total, 15 CCAA de régimen común; provincia solo en un cuadro general | **Separados** (casilla 014 y 015) | HTML «jrubik» | Scraping: unas 230–280 tablas por año y CCAA |
| 2 | Declarantes del IRPF por municipios: datos base | `irpfmunicipios_ccaa/{año}` | 2013–2024 | CCAA, provincia, **municipio**, tramo de base imponible | **Separados** (columnas «Declarantes 14» y «Declarantes 15», con importe) | **XLSX**, uno por CCAA (17 por año) | **Descarga en bloque** |
| 3 | Declarantes del IRPF por municipios (EDM) | `irpfmunicipios/{año}` | 2013–2024 | Total, CCAA, provincia, tamaño de población, municipio de más de 1.000 hab. | **Sumados** en una línea | HTML | Scraping (una página por municipio): solo hace falta para renta bruta y disponible, rentas exentas, despido, IMV y situación familiar |
| 4 | Declarantes del IRPF de los mayores municipios por código postal | `irpfCodPostal/{año}` | 2013–2024 | 65 municipios grandes, sus CP y «Resto», con 7 tramos de base imponible | **Sumados** en una línea | HTML | Scraping (municipio × CP × tramo) |
| 5 | Discapacidad en el IRPF | `discapacidad/{año}` | 2015–2024 | Nacional y CCAA | Por comprobar | HTML | Opcional |
| 6 | Contornos de CP | `github.com/inigoflores/ds-codigos-postales` | **2017** (última actualización) | CP por provincia | — | GeoJSON (55 ficheros, 182 MB) | Descarga directa |
| 7 | Límites de municipio, provincia y CCAA | `es-atlas` (deriva del IGN/CNIG, con códigos INE) | 2024 | Municipio, provincia, CCAA | — | TopoJSON | Descarga directa |
| 8 | Afiliación sindical de la OCDE (*trade union density*) | API SDMX de la OCDE, `DSD_TUD_CBC@DF_TUD` | 2000–2023 | España | — | CSV | API, comprobada |
| 9 | EPA (ocupados y asalariados) | API JSON del INE (`servicios.ine.es/wstempus`) | Trimestral | Nacional, CCAA, provincia | — | JSON | API, comprobada |
| 10 | Afiliación a la Seguridad Social; asalariados según el modelo 190 (estadística AEAT «Mercado de trabajo y pensiones») | Seguridad Social y AEAT | Por comprobar en la Fase 3 | — | — | — | Pendiente |
| 11 | IPC (deflactor) | API del INE | Anual | — | — | JSON | API |

### Búsqueda de descargas en bloque
- El catálogo de datos abiertos de la AEAT (`/Sede/datosabiertos/catalogo/hacienda/`) bloquea las peticiones automáticas (403), así que lo revisé con el navegador. Solo la estadística por municipios tiene un enlace a «Datos estadísticos base» con XLSX (fila 2). La estadística general y la de código postal solo se publican en HTML.
- En datos.gob.es, los conjuntos de la AEAT (publicador EA0028512) solo enlazan a las mismas páginas HTML (`application/xhtml+xml`), sin CSV ni XLSX.

## Comprobaciones hechas ya (datos de control)

| Control | Esperado | Encontrado | Fuente |
|---|---|---|---|
| Nacional, sindicatos, 2023 | 2.227.176 | 2.227.176 ✓ | `irpf/2023`, casilla 014 |
| Nacional, colegios, 2023 | 772.473 | 772.473 ✓ | `irpf/2023`, Rendimientos del trabajo |
| Comunitat Valenciana, sindicatos, 2023 | 242.531 | 242.531 ✓ | XLSX `irpfmunicipios_ccaa/2023`, «Declarantes 14» |
| Castelló de la Plana, línea combinada, 2023 | 12.666 / 94.097 | 12.666 / 94.097 ✓ | `irpfCodPostal/2023` (municipio) |
| CP 12001 / 12006 / 12100 | 416/4.018; 3.535/24.665; 1.190/9.517 | iguales ✓ | `irpfCodPostal/2023` |

Los controles de 2014, 2016, 2021 y 2022 se comprobarán en la Fase 1 con tests.

## Detalle por estadística

### 1. Estadística general (`irpf`)
- **Número de la casilla de sindicatos según el año** (cambio de modelo que hay que documentar):
  - 2013: 011
  - 2014–2016: 012
  - 2017: 013
  - 2018–2024: 014

  La de colegios es la siguiente (015 en 2018–2024). Hay que emparejar por texto, no por número.
- Tablas útiles:
  - **Por tramos de rendimiento**: casillas de sindicatos, colegios, defensa jurídica y Seguridad Social. Columnas: liquidaciones totales del tramo; número, importe y media de la partida. Hay un desplegable de tipo de declaración (Total, Conjunta, Individual).
  - **Detalle de partidas, Rendimientos del trabajo**: número, importe y media de todas las casillas del trabajo, incluida la 012 (ingresos computables), que sirve de denominador.
  - **Resumen por género** (Total, Varón, Mujer, Conjuntas de casados varón, Conjuntas de casados mujer) y **por nacionalidad**: en todos los años de 2013 a 2024 incluyen sindicatos, colegios y defensa jurídica.
  - **Por declarante**, de 2018 en adelante: declarante principal frente a cónyuge y otros, con el tipo de declaración (individual, conjunta monoparental, conjunta de casados).
  - **Edad: la estadística no la publica en ningún año** (busqué en los mapas web de 2013 a 2024).
- Cada tabla se repite para el total y para cada una de las 15 CCAA de régimen común (sitios `home…`/`mapa…` distintos). No hay provincias, salvo en el cuadro de distribución general.
- Los nombres de página son hashes (`jrubik<hash>.html`) distintos cada año: hay que recorrer el mapa web de cada año y CCAA.

### 2. Municipios, datos base (XLSX)
- Un fichero por CCAA y año: `irpfmunicipios_ccaa/{año}/docs/irpf_municipios_ccaa/{año}/irpf_municipios_ccaa-{año}_{CCAA}.xlsx` (unos 2 MB).
- Hojas: 1.1 «Declaraciones» (número de declarantes por casilla), 1.2 «Importes de las partidas» y 1.3 «Clasificación por municipios y tramos de base imponible».
- Columnas con el número de casilla («Declarantes 14», «Importe Partida 14»). Filas: CCAA, provincia y municipio (`Nombre-códigoINE`).
- Hay valores «S.E.» (secreto estadístico).
- Ejemplo, Castelló de la Plana 2023: sindicatos 10.726, colegios 3.633 (suma 14.359). La línea combinada de la EDM da 12.666, así que unas **1.693 declaraciones tienen las dos cuotas**. Esto permite estimar el solapamiento municipio a municipio, no solo a escala nacional.
- **Por comprobar en la Fase 1:** qué municipios cubre (¿todos o solo los de más de 1.000 habitantes?) y si el número de casilla cambia por años, igual que en la estadística general.

### 3. EDM municipal (HTML)
- «Datos municipales por orden alfabético»: una página por municipio (unos 3.300 por año, 24 iniciales). La tabla 1 tiene habitantes, renta bruta y disponible, rentas exentas (despido, etc.) y situación familiar. La tabla 2 tiene los datos económicos, con la línea combinada «Cuotas satisfechas a sindicatos y colegios profesionales».
- Agregados por CCAA, provincia y tamaño de población en «Datos económicos y tributarios…».
- Volumen: unos 40.000 HTML en 12 años, que a 1–2 s por petición son **unas 17 horas**. Propuesta: descargar el XLSX (fila 2) para todos los años y usar la EDM HTML solo para las variables que no estén en el XLSX (renta disponible, rentas exentas, IMV). Primero hay que comprobar qué variables trae el XLSX.

### 4. Código postal (HTML)
- 65 municipios grandes; Castelló tiene 7 CP (12001–12006 y 12100) más «Resto».
- Cada combinación de municipio, CP y tramo es una página. Estimación: unos 1.000 CP × 7 tramos × 12 años ≈ 84.000 páginas (unas 35 h). Propuesta: **tramo «Total» para todos los años (unas 12.000 páginas, 5–6 h) y los 7 tramos solo para el último año**.

## Fuentes de contexto (petición añadida)
- **Población ocupada y asalariada**: EPA del INE (media anual; asalariados por CCAA y provincia). Alternativa administrativa: afiliación a la Seguridad Social.
- **Cuántas personas declaran**: número de declaraciones y de titulares (estadística general, EDM). Se comparará con los asalariados de la EPA y con los perceptores de rendimientos del trabajo del modelo 190.
- **Por qué no se declara**: es una cuestión normativa. Límites de la obligación de declarar del art. 96 de la LIRPF (22.000 € con un pagador; límite más bajo con dos o más pagadores, que ha ido cambiando por años) y cuántos asalariados quedan por debajo. Se documentará con el texto legal (BOE) y se estimará con los datos.
- **Por qué no se desgrava la cuota sindical**:
  - Quien no declara no la anota.
  - Los sindicatos no envían declaración informativa a la AEAT, así que el borrador o los datos fiscales no la incluyen y hay que añadirla a mano.
  - El ahorro fiscal es pequeño (gasto deducible del trabajo).

  Son hipótesis que hay que contrastar con fuentes (manual práctico de la Renta de la AEAT, normativa de los modelos 190 y 100). Se dirán como hipótesis mientras no estén verificadas.
- **Afiliación OCDE, España** (porcentaje de asalariados afiliados): 2013 16,1 · 2014 15,1 · 2015 13,7 · 2016 13,2 · 2017 12,7 · 2018 12,6 · 2019 12,4 · 2020 13,4 · 2021 13,1 · 2022 12,8 · 2023 12,5.

## Propuesta para la Fase 1
1. Estadística general (`irpf`), 2013–2024, total y 15 CCAA, con estas tablas:
   - tramos de rendimiento de sindicatos, colegios, defensa jurídica y Seguridad Social, con los 3 tipos de declaración;
   - rendimientos del trabajo;
   - resumen por género y por nacionalidad;
   - por declarante.

   Unas 3.000 páginas, aproximadamente 1,5 h.
2. XLSX municipal (`irpfmunicipios_ccaa`), 2013–2024: 17 × 12 = 204 ficheros. Es la fuente principal para provincias y municipios.
3. EDM HTML (`irpfmunicipios`): agregados por provincia y tamaño, más las páginas por municipio solo si el XLSX no trae renta disponible, rentas exentas o IMV.
4. Código postal: tramo «Total» para todos los años y los 7 tramos solo para 2024 (y 2023, para Castelló).
5. Contexto: OCDE, EPA, afiliación a la Seguridad Social, IPC y normativa sobre la obligación de declarar.

Las descargas largas se ejecutarán en segundo plano, con la caché y en modo reanudable.
