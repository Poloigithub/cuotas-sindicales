# Marco normativo: qué mide (y qué no) la casilla de cuotas sindicales

Este documento explica la norma que hay detrás de los datos. Su objetivo es que se entienda por qué el número de declaraciones con cuota sindical **no es** el número de personas afiliadas a un sindicato.

Fuentes primarias, consultadas el 6 de diciembre de 2026:
- Ley 35/2006 del IRPF (LIRPF), texto consolidado en el BOE (`BOE-A-2006-20764`), obtenido con la API de legislación consolidada, con todas las versiones de cada artículo.
- Orden EHA/3127/2009 (modelo 190), texto consolidado (`BOE-A-2009-18567`).
- Manual práctico de la Renta 2024 de la AEAT y página de ayuda de Renta WEB «Supuestos habituales de modificación».

## 1. La cuota sindical es un gasto deducible del trabajo

**Art. 19.2 LIRPF** (redacción vigente desde el 1 de enero de 2015, Ley 26/2014). «Tendrán la consideración de gastos deducibles exclusivamente los siguientes»:

| Letra | Gasto | Límite |
|---|---|---|
| a) | Cotizaciones a la Seguridad Social o a mutualidades obligatorias de funcionarios | — |
| b) | Detracciones por derechos pasivos | — |
| c) | Cotizaciones a colegios de huérfanos o similares | — |
| **d)** | **«Las cuotas satisfechas a sindicatos** y colegios profesionales, cuando la colegiación tenga carácter obligatorio…» | Sindicatos: **sin límite**. Colegios: 500 € al año (art. 10 del Reglamento del IRPF) |
| e) | Defensa jurídica en litigios con el empleador | 300 € al año |
| f) | Otros gastos | 2.000 € (con incrementos por movilidad y discapacidad) |

Consecuencias para el análisis:
- Solo puede desgravar la cuota sindical quien tiene **rendimientos del trabajo**. El denominador natural es, por tanto, el número de declaraciones con ingresos del trabajo.
- Los **colegios profesionales** solo se desgravan si la colegiación es **obligatoria** para trabajar.
- La deducción reduce la base imponible, no la cuota del impuesto. El ahorro es la cuota pagada multiplicada por el tipo marginal: con una cuota media de unos 143 € (2023) y un tipo marginal del 19 % al 30 %, el ahorro ronda los **27–43 € al año**. Para quien no paga IRPF (rentas bajas), el ahorro es cero.

Casilla en el modelo 100: 0014 desde 2018. En la estadística de la AEAT tuvo otros números (011 en 2013; 012 en 2014–2016; 013 en 2017), porque se renumeran las casillas del modelo.

## 2. Hacienda no sabe quién paga cuota sindical: hay que anotarla a mano

- **Modelo 190** (resumen anual de retenciones que presentan las empresas). El campo «GASTOS DEDUCIBLES» recoge solo «los conceptos de gastos a que se refieren las letras **a), b) y c)** del artículo 19.2» (Seguridad Social, derechos pasivos, colegios de huérfanos). **La letra d) no está incluida**: aunque la empresa descuente la cuota en la nómina, no se la comunica a la AEAT. Fuente: Orden EHA/3127/2009, anexo II, diseño del registro de perceptor.
- Ningún modelo informativo obliga a los sindicatos a comunicar las cuotas de sus afiliados. Los donativos sí tienen modelo (el 182), pero las cuotas sindicales no son donativos.
- Por eso, **los datos fiscales y el borrador no incluyen la cuota sindical**. Renta WEB lo dice así: «Los datos fiscales se incorporan automáticamente, no obstante, en algunos casos como en las cuotas sindicales o de colegios profesionales, será necesario facilitar información adicional». La persona tiene que anotarla en la casilla 0014.

**Consecuencia:** la estadística solo cuenta a quien (1) declara, (2) se acuerda de anotar la cuota o tiene asesoría que lo hace, y (3) la paga como asalariado. Es un **mínimo**, y depende del comportamiento declarativo, no solo de la afiliación.

## 3. Quién no está obligado a declarar (art. 96 LIRPF)

No tienen que declarar quienes solo tienen rendimientos del trabajo por debajo de estos límites:

| Ejercicio | Un pagador (o segundo pagador ≤ 1.500 €) | Más de un pagador, pensión compensatoria, pagador no obligado a retener o tipo fijo | Norma |
|---|---|---|---|
| 2013–2014 | 22.000 € | 11.200 € | Redacción de 13/01/2009 |
| 2015–2017 | 22.000 € | 12.000 € | Ley 26/2014 |
| 2018 | 22.000 € | 12.643 € | DT 35.ª LIRPF (Ley 6/2018) |
| 2019–2022 | 22.000 € | 14.000 € | Ley 6/2018 |
| 2023 | 22.000 € | 15.000 € | Ley 31/2022 |
| 2024 | 22.000 € | 15.876 € | RDL 4/2024 (vigente desde el 28/06/2024) |

Hay otros límites: capital mobiliario y ganancias con retención, 1.600 €; rentas imputadas, Letras del Tesoro y ayudas públicas, 1.000 €; ninguna cuantía se duplica en la declaración conjunta.

Están obligados a declarar, aunque no lleguen a los límites:
- quien estuvo de alta como autónomo;
- quien quiere aplicar ciertas deducciones o reducciones (planes de pensiones, vivienda en régimen transitorio, doble imposición);
- quien recibe el Ingreso Mínimo Vital, y todos los miembros de su unidad de convivencia.

Quien no está obligado **puede declarar** para pedir la devolución (por ejemplo, de retenciones). En la práctica, muchas personas asalariadas por debajo del límite declaran porque les sale a devolver.

En el BOE, el umbral del segundo pagador aparece como 2.500 € en una versión vigente desde el 25/12/2024 (RDL 9/2024), que volvió a 1.500 € en la versión vigente desde el 23/01/2025. El Manual de la Renta 2025 habla de 2.500 €. Solo afecta a 2025, fuera del periodo analizado; se revisará si se añade 2025.

**Consecuencia:** una parte de las personas asalariadas afiliadas no declaran, o declaran sin anotar la cuota porque no les cambia el resultado (tipo marginal 0). Es de esperar que la «tasa de desgravación» se quede corta sobre todo en los salarios bajos.

## 4. Por qué no se desgrava la cuota sindical: resumen de causas

| Causa | Tipo | Cómo se puede medir con los datos |
|---|---|---|
| No declara (bajo el límite del art. 96) | Normativa | Asalariados de la EPA o perceptores del modelo 190 frente a declaraciones con rendimientos del trabajo |
| Declara, pero no anota la cuota (no viene en el borrador) | Administrativa | No se puede medir directamente. Se acota comparando con la afiliación de la OCDE |
| La cuota no reduce nada (base liquidable cero) | Económica | Tasa por tramos de rendimiento: si es baja en los tramos inferiores, es coherente con esta causa |
| La cuota la paga otra persona o la persona no es asalariada (pensionista, persona en paro) | Normativa | Las personas en paro y las pensionistas afiliadas también pueden desgravar si tienen rendimientos del trabajo (prestación de desempleo, pensión). Habrá que tenerlo en cuenta al comparar con la EPA |
| Declaración conjunta: una declaración puede incluir dos cuotas | Estadística | La unidad es la declaración. Tabla por declarante y cónyuge (2018–2024) |

Todas estas son **explicaciones posibles**. Los datos de la AEAT no recogen el motivo de cada caso concreto.

## 5. Comparación con la afiliación de la OCDE

La OCDE (base OCDE/AIAS ICTWSS, indicador *trade union density*) da para España el porcentaje de asalariados afiliados a un sindicato: 16,1 % en 2013 y 12,5 % en 2023. Se elabora con encuestas y datos de los sindicatos, no con datos fiscales.

Comparaciones previstas:
- Declaraciones con cuota sindical / asalariados de la EPA, frente a la tasa de afiliación de la OCDE. Indica qué parte de la afiliación aflora en el IRPF.
- Declaraciones con cuota / declaraciones con rendimientos del trabajo. Es la «tasa de desgravación» de la Fase 2.
