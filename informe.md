# Cuotas sindicales en el IRPF, 2013–2024: análisis de los datos

Elaborado por @poloi con Claude Opus 5.5 · 6 de diciembre de 2026 · Web: https://poloigithub.github.io/cuotas-sindicales/

Fuentes: AEAT (Estadística de los declarantes del IRPF; estadística por municipios; Mercado de trabajo y pensiones en las fuentes tributarias), INE (EPA, IPC), OCDE/AIAS ICTWSS y BOE. Todos los datos son del **régimen fiscal común** (sin País Vasco ni Navarra). La unidad es la **declaración**, no la persona. Las cifras son un **mínimo**: no cuentan a quien no declara ni a quien no anota la cuota.

## Hallazgos

1. **2.277.868 declaraciones dedujeron cuota sindical en 2024**, por 337,2 millones de euros. Son el 10,2 % de las declaraciones con rentas del trabajo y equivalen al 13,1 % de los asalariados de la EPA del mismo territorio.
2. **Caída hasta 2016 y subida después.** −3,2 % entre 2013 y 2016; +27,4 % entre 2016 y 2024, por encima del empleo asalariado (+21,7 %) pero en línea con las declaraciones con rentas del trabajo (+25,8 %). La tasa sobre declaraciones con rentas del trabajo oscila solo entre el 9,7 % (2020) y el 10,7 % (2013).
3. **La cifra fiscal está al nivel de la afiliación de la OCDE, pero sin su tendencia a la baja.** La OCDE pasa del 16,1 % (2013) al 12,5 % (2023); la ratio fiscal, del 14,1 % al 13,2 %. Desde 2021 hay más declaraciones con cuota que afiliados estimados por la OCDE (+6 % en 2023). No son medidas equivalentes (ver «Marco»).
4. **Hacienda no conoce la cuota sindical.** No está en el modelo 190 que presentan las empresas ni en ningún otro modelo informativo, así que el borrador no la trae y hay que anotarla a mano (casilla 0014).
5. **Renta: forma de U invertida.** La tasa es máxima entre 30.000 y 60.000 € (17,7 % en 2024) y mínima por debajo de 12.000 € (1–5 %). Por encima de 150.000 € vuelve a bajar (5,8 %).
6. **Las mujeres ya deducen cuota más que los hombres.** En las declaraciones individuales, 10,2 % frente a 12,0 % en 2013; se igualan en 2021 (10,4 %) y en 2024 las mujeres quedan por encima (10,7 % frente a 10,3 %). Su cuota media es menor (141 € frente a 154 €).
7. **La población extranjera casi no aparece.** El 2,5 % de las declaraciones de personas extranjeras deduce cuota, frente al 10,8 % de las de nacionalidad española. La brecha es estable en toda la serie.
8. **La cuota media baja en términos reales.** 148 € en 2024; en euros de 2024 era de 156 € en 2013 y llegó a 166 € en 2019. La inflación de 2022–2023 la recortó un 9 %.
9. **Colegios profesionales crecen más deprisa**: +40 % entre 2013 y 2024 (796.008 declaraciones), frente al +23 % de las cuotas sindicales.

<!-- TERRITORIO -->

## 1. Marco: empleo, declaraciones y afiliación

![Del empleo a la cuota deducida](outputs/figuras/f04_embudo.png)

*Fuente: AEAT; INE (EPA, medias anuales, sin País Vasco ni Navarra); OCDE. 2023.*

| 2023 (régimen común) | Personas o declaraciones |
|---|---:|
| Ocupados (EPA) | 19.887.700 |
| Asalariados (EPA) | 16.847.800 |
| Declaraciones con rentas del trabajo | 21.869.261 |
| Afiliados estimados (OCDE 12,5 % × asalariados EPA) | 2.105.975 |
| Declaraciones con cuota sindical | 2.227.176 |
| Personas con cuota sindical (declarante + cónyuge) | 2.233.991 |

- **Hay más declaraciones con rentas del trabajo que asalariados** porque las pensiones y las prestaciones por desempleo son rentas del trabajo en el IRPF. Así, la tasa de desgravación mezcla asalariados, pensionistas y parados.
- **Declaraciones y personas casi coinciden**: en 2024, 2.284.230 personas (2.271.976 declarantes principales y 12.254 cónyuges) frente a 2.277.868 declaraciones. Las conjuntas con cuota bajan cada año (de 226.412 en 2018 a 146.553 en 2024), al ritmo del abandono de la declaración conjunta.

![IRPF y OCDE](outputs/figuras/f03_irpf_vs_ocde.png)

*Fuente: AEAT; INE (EPA); OCDE/AIAS ICTWSS (DF_TUD). 2013–2024.*

Por qué no cuadran las dos series:
- **Hacia arriba (IRPF > afiliación):** pensionistas y parados afiliados que deducen la cuota (la OCDE solo cuenta asalariados); personas con más de una afiliación.
- **Hacia abajo (IRPF < afiliación):** afiliados que no declaran (por debajo de 22.000 € con un pagador), que declaran sin anotar la cuota, o a quienes no les compensa (base liquidable nula).
- La tendencia de la OCDE (−3,6 puntos) no aparece en la serie fiscal. Con estos datos no se puede decidir cuál de las dos refleja mejor la evolución real.

El detalle de la norma (art. 19.2.d y art. 96 de la Ley del IRPF, modelo 190) está en [marco_normativo.md](docs/marco_normativo.md).

## 2. Evolución, 2013–2024

![Declaraciones con cuota sindical](outputs/figuras/f01_evolucion_declaraciones.png)

*Fuente: AEAT, Estadística de los declarantes del IRPF, 2013–2024. Régimen común.*

| Año | Declaraciones con cuota | Var. % | Importe (M€) | Cuota media (€) | Cuota media (€ de 2024) | % s/ decl. con trabajo | % s/ asalariados EPA | OCDE % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2013 | 1.847.444 | — | 234,9 | 127,2 | 156,0 | 10,7 | 14,1 | 16,1 |
| 2014 | 1.816.077 | −1,7 | 233,0 | 128,3 | 157,6 | 10,4 | 13,6 | 15,1 |
| 2015 | 1.786.224 | −1,6 | 230,7 | 129,1 | 159,5 | 10,2 | 12,9 | 13,7 |
| 2016 | 1.788.378 | +0,1 | 233,8 | 130,8 | 161,8 | 10,1 | 12,6 | 13,2 |
| 2017 | 1.852.783 | +3,6 | 246,9 | 133,2 | 161,7 | 10,2 | 12,6 | 12,7 |
| 2018 | 1.902.879 | +2,7 | 257,9 | 135,6 | 161,8 | 10,1 | 12,5 | 12,6 |
| 2019 | 1.900.364 | −0,1 | 267,0 | 140,5 | 166,5 | 9,9 | 12,2 | 12,4 |
| 2020 | 1.967.498 | +3,5 | 271,3 | 137,9 | 163,9 | 9,7 | 13,0 | 13,4 |
| 2021 | 2.047.078 | +4,0 | 286,5 | 140,0 | 161,4 | 10,0 | 13,1 | 13,1 |
| 2022 | 2.141.541 | +4,6 | 303,4 | 141,7 | 150,8 | 10,2 | 13,1 | 12,8 |
| 2023 | 2.227.176 | +4,0 | 318,2 | 142,9 | 146,9 | 10,2 | 13,2 | 12,5 |
| 2024 | 2.277.868 | +2,3 | 337,2 | 148,0 | 148,0 | 10,2 | 13,1 | — |

*Fuente: AEAT; INE (EPA, IPC); OCDE. La OCDE aún no publica 2024.*

- **2020**: la ratio sobre asalariados sube porque cae el empleo de la EPA (pandemia) mientras que las declaraciones con cuota suben; no es un aumento de la afiliación.
- **2022–2023**: el importe real se estanca. Las cuotas se actualizan menos que los precios.

![Cuota media](outputs/figuras/f02_cuota_media.png)

*Fuente: AEAT; INE (IPC, media anual). 2013–2024.*

## 3. Quién deduce la cuota sindical (foto de 2024)

### Por renta

![Tasa por tramo](outputs/figuras/f05_tasa_por_tramo.png)

*Fuente: AEAT, 2024. Tramos de rendimientos e imputaciones, miles de € corrientes.*

| Tramo (miles €) | Declaraciones con trabajo | Con cuota sindical | Tasa | Cuota media (€) |
|---|---:|---:|---:|---:|
| ≤ 0 | 1.109.395 | 12.328 | 1,1 % | 132 |
| 0–1,5 | 1.367.706 | 27.691 | 2,0 % | 163 |
| 1,5–6 | 2.894.716 | 82.903 | 2,9 % | 123 |
| 6–12 | 1.932.364 | 100.539 | 5,2 % | 132 |
| 12–21 | 3.705.208 | 325.950 | 8,8 % | 140 |
| 21–30 | 4.390.210 | 545.852 | 12,4 % | 147 |
| 30–60 | 5.558.310 | 982.004 | 17,7 % | 148 |
| 60–150 | 1.249.720 | 190.929 | 15,3 % | 173 |
| 150–601 | 165.574 | 9.542 | 5,8 % | 332 |
| > 601 | 15.206 | 130 | 0,9 % | 420 |

- El 43 % de las declaraciones con cuota está en el tramo de 30.000 a 60.000 €, y el 76 % entre 21.000 y 150.000 €.
- La tasa baja en las rentas bajas es coherente con dos causas que no se pueden separar: menos afiliación en el empleo precario y ningún ahorro fiscal para quien no paga IRPF (art. 96: con un pagador no hay obligación de declarar por debajo de 22.000 €).
- Los tramos están en euros corrientes: entre años, compárese la forma de la curva, no un tramo concreto.

### Por sexo

![Tasa por sexo](outputs/figuras/f06_tasa_sexo.png)

*Fuente: AEAT, 2013–2024. Declaraciones individuales.*

| | 2013 | 2024 |
|---|---:|---:|
| Mujeres: tasa | 10,2 % | 10,7 % |
| Hombres: tasa | 12,0 % | 10,3 % |
| Mujeres: cuota media | 122 € | 141 € |
| Hombres: cuota media | 130 € | 154 € |

La tasa de los hombres baja casi dos puntos; la de las mujeres sube medio punto. En 2024 hay 1,09 millones de declaraciones individuales de mujeres con cuota y 1,03 millones de hombres.

### Por nacionalidad

![Tasa por nacionalidad](outputs/figuras/f07_tasa_nacionalidad.png)

*Fuente: AEAT, 2013–2024. Nacionalidad del declarante principal.*

| | 2013 | 2016 | 2020 | 2024 |
|---|---:|---:|---:|---:|
| Nacionalidad española | 11,1 % | 10,5 % | 10,3 % | 10,8 % |
| Extranjera | 2,7 % | 2,2 % | 2,0 % | 2,5 % |

43.285 declaraciones de personas extranjeras dedujeron cuota en 2024, de 1,75 millones con rentas del trabajo.

<!-- TERRITORIO-DETALLE -->

## Métodos

- **Descarga**: tablas web de la AEAT recorriendo todas las variantes (tipo de declaración, sexo, nacionalidad, tramo) y Excel de datos base municipales. Una petición cada 1–2 s, caché en disco, reintentos. Detalle en [proceso.md](docs/proceso.md).
- **Variables**: se identifican por el texto, no por el número de casilla, porque la casilla de cuotas sindicales se renumera (011 en 2013; 012 en 2014–2016; 013 en 2017; 014 desde 2018). Ver [diccionario.md](docs/diccionario.md).
- **Tasa** = declaraciones con cuota sindical / declaraciones con rentas del trabajo de la misma tabla y año. En sexo y nacionalidad, el denominador son las declaraciones con ingresos íntegros del trabajo.
- **EPA en régimen común** = total nacional menos País Vasco y Navarra (tabla 66039, medias anuales).
- **Euros constantes**: IPC general, media anual, base 2024.
- **Controles**: se reproducen los datos de control de la AEAT (nacional 2014, 2016, 2021–2023; colegios 2022–2023; Comunitat Valenciana 2023; Castelló y sus códigos postales). Tests en `tests/test_control.py`.

## Limitaciones

- **No es afiliación.** Cuenta declaraciones que anotan la cuota: depende de la obligación de declarar, del borrador y del ahorro fiscal.
- **Régimen común.** No incluye País Vasco ni Navarra.
- **Declaraciones, no personas.** Una conjunta puede llevar dos cuotas (en 2024 son unas 12.000 cónyuges).
- **Secreto estadístico.** Los valores «S.E.» se tratan como ausentes, nunca como cero. Afecta sobre todo a municipios pequeños.
- **Municipios y códigos postales.** En las tablas web por municipio y código postal, sindicatos y colegios van sumados; aquí se usan los Excel de datos base, que los separan.
- **Asociaciones, no causas.** Las diferencias por renta, sexo, nacionalidad o territorio describen quién deduce la cuota; no explican por qué.
