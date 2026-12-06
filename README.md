# Cuotas sindicales en el IRPF (AEAT)

Análisis de las cuotas sindicales desgravadas en el IRPF, 2013–2024: evolución, perfil (renta, sexo, nacionalidad), diferencias territoriales (comunidad, provincia, municipio y código postal) y explicaciones posibles (modelo 190, delegados, composición, modelo municipal con autocorrelación espacial).

- Web: https://poloigithub.github.io/cuotas-sindicales/
- Informe: [`informe.md`](informe.md)
- Fuentes: [`docs/inventario_fuentes.md`](docs/inventario_fuentes.md) · Diccionario: [`docs/diccionario.md`](docs/diccionario.md)
- Bitácora del proceso: [`docs/proceso.md`](docs/proceso.md)

Régimen fiscal común: no incluye Euskadi ni Navarra. La unidad es la declaración y las cifras son un mínimo (no es afiliación).

```bash
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python run.py                 # descarga (con caché), procesa, analiza y prueba
.venv/bin/python run.py procesar        # solo procesado y tests, con lo ya descargado
.venv/bin/python run.py --hasta 2025    # cuando la AEAT publique un ejercicio nuevo
```

Las cifras del texto de la web salen de `src/cifras.py`; `tests/test_cifras.py` comprueba que web e informe están al día.
