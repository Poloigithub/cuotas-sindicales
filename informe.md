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

10. **Norte alto, Mediterráneo y Madrid bajos (2024).** Por comunidades, la tasa va del 7,7 % de Cataluña y el 8,9 % de Madrid al 15,8 % de La Rioja (Ceuta, 20,9 %). Por provincias, de Girona (5,5 %) a Burgos (17,1 %). Donde la tasa es baja, la cuota media es más alta (156 € en Cataluña).
11. **El mapa es estable desde 2013.** Solo Asturias (−1,7 puntos) y Aragón (−1,4) bajan más de un punto; Castilla y León es la única que sube claramente (+1,2).
12. **Municipios: ciudades industriales arriba, coronas ricas abajo.** Entre los municipios con más de 20.000 declaraciones, Avilés (20,3 %), Algeciras (19,8 %) y Burgos (19,1 %) encabezan; Olot (3,5 %), Vic (3,9 %) y Pozuelo de Alarcón (4,1 %) cierran. Madrid capital, 7,8 %; Barcelona, 6,5 %.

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

## 4. Territorio (foto de 2024)

Fuente: AEAT, Estadística de los declarantes del IRPF por municipios, datos base en Excel (2023 y 2024; la AEAT solo publica estos ficheros desde 2023). En ellos las casillas de sindicatos (0014) y colegios (0015) van separadas. Tasa = declarantes con casilla 0014 / declarantes con ingresos computables del trabajo (casilla 0012). La suma de comunidades reproduce el total nacional (2.277.763 frente a 2.277.868) y el control de la Comunitat Valenciana 2023 (242.531).

![Tasa por comunidad](outputs/figuras/f08_tasa_ccaa.png)

*Fuente: AEAT, IRPF por municipios, 2024. Régimen común.*

| Comunidad | Declaraciones con cuota | Tasa | Cuota media (€) |
|---|---:|---:|---:|
| Ceuta | 7.092 | 20,9 % | 161 |
| La Rioja | 27.891 | 15,8 % | 146 |
| Cantabria | 46.127 | 15,4 % | 143 |
| Melilla | 5.167 | 15,3 % | 145 |
| Asturias | 78.393 | 15,0 % | 142 |
| Castilla y León | 176.927 | 14,0 % | 145 |
| Canarias | 121.565 | 12,2 % | 136 |
| Castilla-La Mancha | 116.049 | 11,6 % | 144 |
| Galicia | 153.966 | 11,3 % | 142 |
| Aragón | 77.780 | 10,5 % | 145 |
| Andalucía | 410.824 | 10,4 % | 148 |
| Comunitat Valenciana | 248.299 | 9,8 % | 147 |
| Extremadura | 49.765 | 9,8 % | 138 |
| Illes Balears | 56.580 | 9,6 % | 153 |
| Región de Murcia | 66.718 | 9,4 % | 154 |
| Comunidad de Madrid | 329.354 | 8,9 % | 154 |
| Cataluña | 305.266 | 7,7 % | 156 |
| **Régimen común** | **2.277.763** | **10,2 %** | **148** |

El orden de 2023 es casi idéntico: es un patrón estable, no un efecto de un año.

![Mapa por provincias](outputs/figuras/f09_mapa_provincias.png)

*Fuente: AEAT, IRPF por municipios, 2024. En gris, régimen foral.*

- **Provincias más altas:** Ceuta (20,9 %), Burgos (17,1 %), Palencia (16,5 %), La Rioja (15,8 %), Cantabria (15,4 %), Melilla (15,3 %), Asturias (15,0 %), Valladolid (14,9 %).
- **Más bajas:** Girona (5,5 %), Lleida (7,0 %), Tarragona (7,9 %), Barcelona (8,0 %), Almería (8,1 %), Huesca (8,4 %), Alicante (8,4 %), Huelva (8,7 %), Madrid (8,9 %).
- Coinciden con territorios donde pesan la industria y el empleo público (arriba) o el turismo, la agricultura intensiva y los servicios privados (abajo), pero estos datos no permiten comprobar que esa sea la causa. Tampoco permiten separar afiliación de comportamiento declarativo (asesorías, uso del borrador).

### Municipios

Mapas interactivos con zoom en la web (municipios de España, códigos postales por municipio y provincia de Castellón) y en [outputs/mapas/municipios_2024.html](outputs/mapas/municipios_2024.html). Hay dato para 5.296 de los 7.603 municipios del régimen común; el resto está bajo secreto estadístico.

| Municipios con más de 20.000 declaraciones con rentas del trabajo | Tasa |
|---|---:|
| Avilés | 20,3 % |
| Algeciras | 19,8 % |
| Burgos | 19,1 % |
| Albacete | 19,0 % |
| Palencia | 18,8 % |
| Ávila | 18,7 % |
| Logroño | 18,1 % |
| … | |
| Majadahonda | 5,1 % |
| El Ejido | 5,1 % |
| Sant Cugat del Vallès | 4,6 % |
| Pozuelo de Alarcón | 4,1 % |
| Vic | 3,9 % |
| Olot | 3,5 % |

Grandes ciudades: Valladolid 14,5 %; Málaga 12,9 %; Sevilla 12,2 %; Zaragoza 11,7 %; Castelló de la Plana 11,6 %; Madrid 7,8 %; Barcelona 6,5 %. La mediana municipal es el 7,5 % (los municipios pequeños pesan igual que los grandes).

### Evolución por comunidad, 2013–2024

Fuente distinta: tablas web de la Estadística de los declarantes del IRPF por comunidad (tramo «Total»). Denominador: declaraciones con ingresos computables del trabajo. Ceuta y Melilla no tienen tablas propias; las 15 comunidades suman el 99,5 % del total del régimen común en todos los años. La Comunitat Valenciana 2023 reproduce el dato de control (242.531).

![Comunidades 2013 y 2024](outputs/figuras/f10_ccaa_2013_2024.png)

*Fuente: AEAT, Estadística de los declarantes del IRPF, 2013–2024. Régimen común.*

| Comunidad | 2013 | 2016 | 2020 | 2024 | Cambio (puntos) | Declaraciones con cuota, 2024/2013 |
|---|---:|---:|---:|---:|---:|---:|
| Asturias | 16,7 % | 15,9 % | 14,7 % | 15,0 % | −1,7 | +2 % |
| Aragón | 11,9 % | 10,9 % | 10,5 % | 10,5 % | −1,4 | +6 % |
| Madrid | 9,8 % | 9,0 % | 8,8 % | 8,9 % | −0,9 | +19 % |
| Cataluña | 8,3 % | 7,9 % | 7,3 % | 7,7 % | −0,6 | +18 % |
| Comunitat Valenciana | 10,4 % | 9,8 % | 9,4 % | 9,8 % | −0,6 | +25 % |
| Murcia | 9,9 % | 9,0 % | 8,8 % | 9,4 % | −0,6 | +31 % |
| Andalucía | 10,9 % | 10,2 % | 9,8 % | 10,4 % | −0,5 | +31 % |
| Galicia | 11,8 % | 11,0 % | 10,6 % | 11,3 % | −0,5 | +16 % |
| Cantabria | 15,6 % | 14,9 % | 14,7 % | 15,4 % | −0,2 | +22 % |
| Canarias | 12,4 % | 11,6 % | 10,8 % | 12,2 % | −0,1 | +44 % |
| Extremadura | 9,8 % | 9,4 % | 9,3 % | 9,8 % | 0,0 | +21 % |
| La Rioja | 15,8 % | 14,3 % | 13,9 % | 15,8 % | 0,0 | +24 % |
| Illes Balears | 9,4 % | 8,8 % | 8,8 % | 9,6 % | +0,1 | +43 % |
| Castilla-La Mancha | 11,4 % | 10,8 % | 10,7 % | 11,6 % | +0,2 | +30 % |
| Castilla y León | 12,8 % | 12,8 % | 13,1 % | 14,0 % | +1,2 | +27 % |
| **Régimen común** | **10,7 %** | **10,1 %** | **9,7 %** | **10,2 %** | **−0,5** | **+23 %** |

- **El mapa es estable:** el orden de 2013 y el de 2024 casi coinciden. La geografía de la cuota deducida es estructural.
- **Casi todas siguen la curva del total**: bajada hasta 2020 y recuperación desde 2021.
- **Asturias y Aragón** pierden más de un punto; **Castilla y León** es la única que sube claramente. Con estos datos no se puede saber si es por la afiliación o por el comportamiento declarativo.
- En número, **Canarias y Baleares** crecen más del 40 %, en línea con su empleo.

### Códigos postales (2024)

Fuente: AEAT, Estadística de los declarantes del IRPF por código postal, 2024: 879 códigos postales de los 68 municipios más grandes. **Atención:** en esta estadística la AEAT suma en una sola línea las cuotas a sindicatos **y a colegios profesionales**, así que la tasa es más alta que la solo sindical y **no equivale a afiliación**. Tabla completa: `outputs/tablas/codigos_postales.csv`.

- **Municipios grandes:** de Mataró (8,9 %), Sabadell y Pozuelo de Alarcón (9,2 %) a Albacete (22,0 %), Burgos (21,5 %) y Algeciras (21,3 %). Madrid, 11,4 %; Barcelona, 10,1 %.
- **Dentro de las ciudades:** el centro de Barcelona (08002, 5,1 %; 08001, 5,5 %) frente a códigos de Zaragoza (50021, 27,8 %), Albacete (02008, 27,6 %) o Valladolid (47015, 27,5 %).

### Castelló de la Plana

![Castelló por código postal](outputs/figuras/f11_castello_cp.png)

*Fuente: AEAT, IRPF por código postal, 2024. Sindicatos y colegios sumados.*

| Código postal | 2023 | 2024 | Declaraciones con cuota (2024) | Con rentas del trabajo (2024) |
|---|---:|---:|---:|---:|
| 12001 | 10,4 % | 10,2 % | 401 | 3.937 |
| 12002 | 10,9 % | 11,4 % | 639 | 5.586 |
| 12003 | 14,2 % | 14,4 % | 1.693 | 11.742 |
| 12004 | 13,7 % | 13,5 % | 2.481 | 18.419 |
| 12005 | 14,3 % | 14,6 % | 2.493 | 17.070 |
| 12006 | 14,3 % | 14,5 % | 3.601 | 24.794 |
| 12100 (Grau) | 12,5 % | 12,4 % | 1.200 | 9.664 |
| Resto | 9,5 % | 11,3 % | 179 | 1.588 |
| **Municipio** | **13,5 %** | **13,7 %** | **12.687** | **92.800** |

- Los datos de control de 2023 (Castelló 12.666 / 94.097 y los siete códigos postales) se reproducen exactamente (`tests/test_control.py`).
- Solo sindicatos (Excel municipal), Castelló está en el 11,6 % en 2024: **los colegios profesionales añaden unos dos puntos**.
- El centro (12001) es el código más bajo; 12003, 12005 y 12006 los más altos, en torno al 14,5 %.

### Provincia de Castellón

![Castellón por municipio](outputs/figuras/f12_castellon_municipios.png)

*Fuente: AEAT, IRPF por municipios, 2024 (solo sindicatos). Gris: secreto estadístico.*

- **Provincia:** 9,4 % en 2024 (29.312 declaraciones con cuota sindical), por debajo del 10,2 % del régimen común; 9,3 % en 2023. Hay dato para 93 de los 135 municipios.
- **Municipios con más de 3.000 declaraciones con rentas del trabajo:** Castelló de la Plana (11,6 %), la Vall d'Uixó (10,7 %), Borriol (10,6 %) y Betxí (10,0 %) son los más altos. Las ciudades del azulejo quedan por debajo de la media provincial: Vila-real (8,3 %), Onda (8,9 %), l'Alcora (9,9 %). Los más bajos son los del litoral turístico del norte: Peníscola (5,0 %), Alcalà de Xivert (5,1 %), Orpesa (5,3 %) y Benicarló (6,5 %).

![Castellón por código postal](outputs/figuras/f13_castellon_cp.png)

*Fuente: AEAT, IRPF por código postal, 2024 (sindicatos y colegios sumados); contornos de CP de inigoflores (2017).*

La AEAT solo publica datos por código postal de los municipios grandes: en la provincia, solo Castelló de la Plana. Los demás códigos postales quedan en gris.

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
