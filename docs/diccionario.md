# Diccionario de datos

Todos los ficheros están en `data/processed/`, en Parquet y CSV con el mismo contenido. Formato largo: una fila por observación.

## Esquema común

| Columna | Tipo | Descripción |
|---|---|---|
| `año` | entero | Ejercicio fiscal (año de devengo de la renta, no de presentación) |
| `nivel_territorial` | texto | `nacional` (régimen común), `ccaa`, `provincia`, `municipio`, `codigo_postal`, `total_mayores_municipios`, `agregado` (EDM por CCAA/provincia × tamaño), `ccaa_o_provincia` |
| `codigo` | texto | INE: comunidad, 2 dígitos (`10` = C. Valenciana); provincia, 2 dígitos; municipio, 5 dígitos (`12040`). Código postal, 5 dígitos; «Resto» del municipio = `<municipio>-resto`. Nacional = `00` |
| `nombre` | texto | Nombre tal como lo publica la AEAT |
| `desagregacion` | texto | Eje de la tabla. Ver la lista de abajo |
| `categoria` | texto | Valor del eje (tramo, sexo, nacionalidad…). `Total` = sin desagregar |
| `variable` | texto | Variable canónica (ver abajo) o nombre normalizado de la partida |
| `numero` | real | Número de declaraciones (liquidaciones) con importe en la partida |
| `importe` | real | Importe total, en euros corrientes |
| `media` | real | Importe medio por declaración, en euros. En tablas de pesos, porcentaje |
| `fuente_url` | texto | URL exacta de la página o fichero de la AEAT |
| `secreto` | booleano | `True` si la AEAT publica «S.E.» (secreto estadístico). El valor queda **vacío (NaN), nunca 0** |
| `partida_original` | texto | Texto literal de la fila. Para partidas que se repiten, «EPÍGRAFE > partida» |

### Valores de `desagregacion`
- `tramo_rendimiento|tipo_declaracion=<Total|Individual|Conjunta>`: tramos de «rendimientos e imputaciones» (miles de €) de la estadística general. `categoria` = tramo (`Negativo y Cero`, `(0 - 1,5]`, …, `Mayor de 601`, `Total`). Las variables `liquidaciones_tramo` dan el total de declaraciones del tramo.
- `sexo`: categorías `Total`, `Varón`, `Mujer`, `Conjuntas casados varón`, `Conjuntas casados mujer`. Se refiere al sexo del declarante principal, y las conjuntas van aparte.
- `nacionalidad`: `Total`, `Nacional`, `Extranjero` (y las categorías que use cada año).
- `nacionalidad_detalle_trabajo` (2013–2017): detalle de rendimientos del trabajo por nacionalidad.
- `declarante` (2018–2024): `categoria` = `<tipo de declaración>|<Declarante principal / Cónyuge y otros>`.
- `total`: detalle de las partidas de rendimientos del trabajo (2018–2024).
- `tramo_base_imponible` (código postal): `Total`, `(0 - 6.010,12]`, …, `Mayor de 60.101,21`.
- `tamaño_poblacion` (EDM, agregados): tamaño del municipio según el padrón.
- `conceptos_generales`, `tipo_declaracion`: cuadros generales.

### Variables canónicas
| Variable | Significado | Casilla del modelo 100 (según el año) |
|---|---|---|
| `cuota_sindical` | Cuotas satisfechas a sindicatos | 011 (2013), 012 (2014–16), 013 (2017), 014 (2018–24) |
| `cuota_colegios` | Cuotas a colegios profesionales (solo de colegiación obligatoria; límite de 500 €) | la siguiente a la de sindicatos |
| `cuota_sindical_y_colegios` | **Línea combinada** de la EDM y de código postal: declaraciones con al menos una de las dos cuotas. No equivale a afiliación sindical | — |
| `defensa_juridica` | Gastos de defensa jurídica en litigios con el empleador (límite de 300 €) | la siguiente a la de colegios |
| `cotizaciones_ss` | Cotizaciones a la Seguridad Social y similares | la anterior a la de sindicatos |
| `ingresos_computables_trabajo` | Total de ingresos computables del trabajo | 009 (2013) … 012 (2018–24) |
| `ingresos_integros_trabajo` | Ingresos íntegros del trabajo (EDM, código postal y resúmenes). **Denominador** de las tasas | — |
| `rendimiento_neto_reducido_trabajo` | Rendimiento neto reducido del trabajo | — |
| `liquidaciones_tramo` | Total de declaraciones del tramo | — |

## Ficheros

| Fichero | Fuente | Años | Contenido |
|---|---|---|---|
| `irpf_largo` | Estadística de los declarantes del IRPF (`sites/irpf`) | 2013–2024 | Nacional y 15 CCAA; tramos, sexo, nacionalidad, declarante y cuadros generales |
| `xlsx_municipios_largo` | Datos base de la estadística municipal (`irpfmunicipios_ccaa`, XLSX) | 2013–2024 | CCAA, provincia y **todos** los municipios. `casilla` = número de casilla del año; `medida` = `declarantes` o `importe`. **Sindicatos y colegios por separado** |
| `municipios_edm_largo` | EDM (`irpfmunicipios`, HTML) | 2024 | Municipios de más de 1.000 habitantes: renta bruta y disponible, rentas exentas (despido…), situación familiar, línea combinada |
| `codpostal_largo` | Estadística por código postal (`irpfCodPostal`) | 2024 (todos los tramos); Castelló 2023 (control) | Municipios grandes y sus CP: datos económicos, renta bruta y disponible, composición de la renta, situación familiar |
| `contexto_epa` | INE, EPA (tablas 65965, 66039, 65966, 65354) | 2006–2025 | Ocupados y asalariados (miles), medias anuales |
| `contexto_ipc` | INE, IPC (tabla 24077) | anual | Índice medio anual (deflactor) |
| `contexto_ocde` | OCDE, afiliación sindical (`DF_TUD`) y cobertura de la negociación (`DF_CBC`) | 2000–2023 | España y países de comparación |
| `mercado_largo` | Mercado de trabajo y pensiones en las fuentes tributarias (modelo 190, `sites/mercado`) | 2013–2024 (por comunidad desde 2019) | **Personas** (no declaraciones) que cobraron salarios, pensiones o desempleo, declaren o no. `tabla` = `grupos_poblacion` (por grupo de perceptores; desde 2020 separa el desempleo por ERTE) o `asalariados_ccaa_tramos_salario` (asalariados por comunidad y tramo de salario en múltiplos del SMI; falta 2020–2021) |
| `contexto_poblacion_ccaa` | INE, Estadística Continua de Población (tabla 56940) | 2023–2026 | Población residente a 1 de enero por comunidad |
| `contexto_censo_municipios` | INE, Censo anual de población (tabla 69999) | último año (2024) | Ocupados por municipio (≥500 habitantes), actividad (agricultura, industria, construcción, servicios) y nacionalidad |
| `data/manual/delegados_ccaa.csv` | Ministerio de Trabajo vía Portal de Transparencia, publicado por The Objective (20/04/2025) | mandatos 2021–2024 | Delegados sindicales por comunidad: recuento (7 comunidades) o índice delegados/población (4 más). Incompleto: faltan Asturias, Baleares, Castilla y León y Galicia |

Tablas de resultados nuevas en `outputs/tablas/`: `denominador_190_ccaa`, `delegados_ccaa`, `descomposicion_ccaa` (tasa real y esperada por tramo y por nacionalidad), `municipios_explicativo`, `modelo_municipal`, `lisa_municipios`, `convergencia_ccaa`, `profundizar_resumen.json`, `concentracion_grupos`, `concentracion_distancia`, `concentracion_capital_provincia`, `concentracion_modelo`, `concentracion_resumen.json` (capitales, ciudades, entorno y resto; `src/concentracion.py`) y `cifras_clave.json` (las cifras que se insertan en la web).

## Avisos
- **Régimen fiscal común**: no incluye el País Vasco ni Navarra.
- La unidad es la **declaración**, no la persona. Una declaración conjunta puede incluir a dos personas.
- Es un **mínimo**: no cuenta a quien no declara ni a quien no anota la cuota (el borrador no la incluye; ver `marco_normativo.md`).
- «S.E.» = secreto estadístico: ausente, nunca 0.
- En `xlsx_municipios_largo`, `nivel_territorial = entidad_menor`: entidades que el anexo de 2024 publica con el código INE de su municipio (p. ej. ALEAS con el 19092 de Cogolludo). No son municipios y se excluyen de los análisis municipales.
