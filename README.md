# Evaluación automática de la precisión, el ritmo y la velocidad de la lectura oral en español con reconocimiento comercial

A partir de una grabación y del texto que debía leerse, este código estima **qué palabras se intentaron, cuáles se leyeron correctamente y cuánto tiempo transcurrió entre ellas**. Entrega un Excel por audio para seguir cada resultado hasta las palabras, los eventos y las decisiones que lo explican.

Cada grabación se transcribe dos veces, una con ElevenLabs y otra con AssemblyAI. Un juez de OpenAI contrasta ambas transcripciones con el pasaje. El código incluye el [pasaje de Pedro y Mateo](pasajes/pedro-y-mateo.txt), de 164 palabras. Cada usuario aporta sus grabaciones.

[Instalar](#1--preparar-la-máquina) · [Evaluar](#3--evaluar-una-lectura) · [Leer el Excel](#4--leer-el-excel) · [Reproducibilidad](docs/replica.md)

## 1 · Preparar la máquina

Se requieren **Python 3.12.10**, [uv](https://docs.astral.sh/uv/getting-started/installation/) y conexión a Internet. El reconocimiento y el arbitraje se ejecutan en los servidores de los proveedores. No se necesitan GPU ni pesos de modelos locales.

Desde la raíz del repositorio:

```sh
uv python install 3.12.10
uv sync --locked
```

## 2 · Configurar los servicios

Se necesita una cuenta con acceso a la API, saldo o cuota disponible en cada servicio:

| Variable | Servicio | Configuración inicial |
|---|---|---|
| `ELEVENLABS_API_KEY` | [ElevenLabs](https://elevenlabs.io/docs/api-reference/speech-to-text/convert) | `scribe_v2`, español, hablantes y tiempos por palabra |
| `ASSEMBLYAI_API_KEY` | [AssemblyAI](https://www.assemblyai.com/dashboard) | `universal-2`, español y separación de hablantes |
| `OPENAI_API_KEY` | [OpenAI](https://platform.openai.com/api-keys) | `gpt-6.1-terra`, filtro y alineación |

1. Copiar [`.env.example`](.env.example) a `.env`: `cp .env.example .env` en Linux o macOS, o `Copy-Item .env.example .env` en PowerShell.
2. Asignar las claves en `.env`. Las variables del sistema tienen prioridad. Mantener `.env` en privado.
3. Verificar que el programa encuentra las tres claves y puede leer el pasaje:

```sh
uv run --locked python -m lectura comprobar
```

Esta comprobación es local y gratuita. El acceso a los modelos se verifica al evaluar. Si la cuenta requiere otro modelo de OpenAI, cambiar `juez.modelo` en [protocolo.json](lectura/protocolo.json) por uno compatible con Responses, salidas estructuradas y los niveles de razonamiento indicados. El libro registra la configuración utilizada.

**Datos y costos.** Al evaluar, ElevenLabs y AssemblyAI reciben el audio completo. OpenAI recibe el pasaje y evidencia textual con etiquetas de voz y tiempos. Usar grabaciones autorizadas para este tratamiento. Las consultas pueden generar cargos. Los libros y la caché contienen datos de lectura; mantener privada la carpeta de salida.

## 3 · Evaluar una lectura

Colocar en **`audios/`** una grabación por lectura, ya recortada al segmento del pasaje. WAV, FLAC y OGG son opciones adecuadas. Ambos proveedores deben poder decodificar el archivo. No se necesitan CSV ni transcripciones previas. Usar identificadores en lugar de nombres personales: el nombre del archivo aparece en la consola y en el Excel.

```sh
uv run --locked python -m lectura evaluar --audio audios/lectura-01.ogg
uv run --locked python -m lectura evaluar
uv run --locked python -m lectura evaluar --carpeta mis-audios --limite 2
```

Sin argumentos, `evaluar` procesa los archivos de `audios/` por nombre, sin entrar en subcarpetas. Si un archivo falla, muestra la etapa y continúa con el siguiente. Para reanudar, repetir el comando con la misma carpeta de salida.

- **Otro pasaje:** guardar el texto plano en UTF-8, con su puntuación y sin título, y añadir `--pasaje pasajes/otro.txt`.
- **Otra carpeta de salida:** añadir `--salida resultados/otro-estudio`. Una salida nueva implica una caché nueva y puede generar nuevos cargos.
- **Todas las opciones:** `uv run --locked python -m lectura evaluar --help`.

## 4 · Leer el Excel

Para `lectura-01.ogg`, el libro se guarda en **`resultados/commercial-asr/lectura-01/<id>/lectura-01-lectura-commercial-asr.xlsx`**. Repetir la misma ejecución reutiliza las etapas guardadas y vuelve a escribir el libro. Cerrarlo antes de repetir la evaluación.

| Hoja | Qué se encuentra |
|---|---|
| `lectura` | Estado, identificación del audio y del pasaje, precisión, cobertura, palabras correctas por minuto y ritmo. |
| `palabras` | Una fila por aparición en el pasaje, incluso si no se intentó. |
| `eventos` | Producciones, repeticiones y retornos, con las palabras y tiempos de cada servicio. |
| `fronteras` | Intervalos entre primeras visitas a posiciones consecutivas y puntuación de referencia. |
| `segmentos` | Avance en seis tramos de igual duración. |
| `ejecucion` | Etapas, segundos, uso de caché y número de solicitudes HTTP, incluidas consultas de estado. |
| `variables` | Definiciones y unidades de los campos del resumen. |

Revisar primero `estado`. **`omitido`** indica que una transcripción estaba vacía: el libro no asigna una nota. **`sin_intento`** indica que, con ambas fuentes disponibles, no se identificó una producción del pasaje. En una lectura evaluada, una celda temporal vacía indica que faltó evidencia para medirla.

## Cómo funciona

1. **Reconocer por separado.** Cada servicio recibe la misma grabación, sin el pasaje como pista. El programa convierte las marcas de tiempo a milisegundos y conserva los hablantes por fuente.
2. **Identificar al lector.** El juez examina los turnos y distingue al estudiante del evaluador. Una etiqueta puede reunir varias voces.
3. **Reconstruir la lectura.** El juez alinea las producciones con las posiciones del texto. Si ambos servicios reconocen el mismo «Pedro», cuenta una vez. Si el estudiante dice «Pedro… Pedro y Mateo», se conservan las dos visitas a «Pedro».
4. **Medir precisión, velocidad y ritmo.** Python valida la evidencia y calcula los indicadores. Un intervalo entre palabras puede contener una repetición o una intervención: no equivale necesariamente a silencio.

Los resultados describen la lectura en voz alta. Por sí solos no indican si se comprendió el pasaje o se alcanzó el nivel esperado para el grado escolar.

[Mapa del código y pruebas](docs/replica.md) · [Licencia MIT](LICENSE) · [Dependencias y servicios](TERCEROS.md)
