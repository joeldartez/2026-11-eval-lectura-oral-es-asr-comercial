# Código, resultados y pruebas

## Mapa del código

| Etapa del método | Archivos de referencia |
|---|---|
| Parámetros y modelos | [config.py](../lectura/config.py), [protocolo.json](../lectura/protocolo.json) |
| Comandos y selección de archivos | [__main__.py](../lectura/__main__.py), [entradas.py](../lectura/entradas.py) |
| Secuencia de etapas e identidad de ejecución | [pipeline.py](../lectura/pipeline.py), [procedencia.py](../lectura/procedencia.py) |
| Transcripción, tiempos y hablantes | [inferencia.py](../lectura/inferencia.py), [evidencia.py](../lectura/evidencia.py) |
| Tratamiento del texto y asignación de tiempos | [texto.py](../lectura/texto.py), [alineacion.py](../lectura/alineacion.py) |
| Instrucciones, decisiones y validaciones | [arbitraje.py](../lectura/arbitraje.py), [evaluacion.py](../lectura/evaluacion.py) |
| Cálculo y exportación | [metricas.py](../lectura/metricas.py), [excel.py](../lectura/excel.py) |

## Interpretar una evaluación

En la hoja `lectura`, revisar primero `estado`. Las huellas `meta__audio_sha256` y `meta__reference_sha256` identifican el contenido de la grabación y del pasaje, incluso si se cambia el nombre de los archivos. `meta__run_id` identifica la ejecución.

Para revisar cómo se calificó una palabra, ubicar su posición en `palabras` y seguir `primer_evento` y `ultimo_completo` hasta `eventos`. La hoja `variables` contiene las unidades.

| Campo en `lectura` | Interpretación |
|---|---|
| `final__expected_words` | Posiciones del pasaje, incluidas las palabras repetidas. |
| `final__attempted_positions` | Posiciones distintas con al menos un intento. |
| `final__correct_estimated` | Posiciones con último intento completo correcto. Un fragmento posterior no elimina ese crédito. |
| `final__accuracy_fraction` | Correctas / esperadas. `nota_pct` expresa la misma razón en porcentaje. |
| `final__coverage_fraction` | Posiciones con al menos una visita cronometrada / esperadas. |
| `final__reading_duration_s` | Desde el primer intento del pasaje hasta el final del último. Si falta un extremo, no se estima la duración. |
| `final__pcpm` | 60 × correctas / duración en segundos. Sin intentos vale cero; con intentos sin duración medible queda vacío. |
| `final__substitutions`, `final__repetitions`, `final__additions` | Sustituciones finales, visitas adicionales y producciones ajenas a las posiciones, respectivamente. |

**Tiempos.** `e` identifica ElevenLabs y `a`, AssemblyAI. Los identificadores de palabras comienzan en 1 por fuente. Un evento con varios identificadores consecutivos y no compartidos puede tener tiempo propio. Si una marca cubre varias posiciones, no se divide artificialmente. Se prefiere la fuente con más eventos de tiempo propio; ElevenLabs desempata. Para cada intervalo se buscan primero dos marcas propias del mismo proveedor.

**Ritmo.** I03 mide segundos por letra. I04–I06 indican el porcentaje de intervalos de al menos 400 ms entre primeras visitas consecutivas, por tipo de frontera. Estos intervalos pueden contener habla. I07 e I08 describen cambios y variación del avance; I09–I11 son tasas por 100 posiciones intentadas. I12 requiere al menos tres oraciones con tiempo propio en el 80 % de sus posiciones y duración positiva.

## Caché y reproducción

Las versiones de Python y dependencias se fijan en [`.python-version`](../.python-version) y [`uv.lock`](../uv.lock). El proveedor puede actualizar un modelo remoto sin cambiar su nombre. Dos solicitudes nuevas pueden producir resultados distintos.

- `resultados/.cache-lectura/` guarda palabras, voces, tiempos y decisiones. Las transcripciones se identifican por los bytes del audio, la versión del protocolo y las opciones del proveedor. Cambiar solo el pasaje reutiliza ambos reconocimientos.
- La clave del juez incorpora también el texto, el código, la configuración y las dos fuentes normalizadas. Si se modifica la normalización, incrementar `version` en el protocolo para renovar las transcripciones.
- Si se interrumpe la espera de AssemblyAI después de guardar su identificador, repetir el comando retoma esa tarea. Ante un fallo HTTP, la consola muestra la etapa y el estado sin imprimir el cuerpo de la respuesta. Un lote con fallos termina con código 1.
- Una carpeta nueva con `--salida` permite una ejecución independiente. Evitar dos procesos simultáneos sobre la misma salida. La caché local no controla la retención de datos de los proveedores.

## Pruebas sin credenciales

Desde la raíz del proyecto:

```sh
uv sync --locked
uv run --locked python -m unittest discover -s tests -v
```

Las pruebas simulan el transporte HTTP de los tres servicios, incluida una interrupción. Comprueban la reutilización de resultados, los libros, los lotes, el tratamiento de transcripciones vacías, las autocorrecciones, los tiempos compartidos y el rechazo de evidencia de otra voz. Para verificar el acceso real, evaluar primero una grabación autorizada con `--limite 1`.
