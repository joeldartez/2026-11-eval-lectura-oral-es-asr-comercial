"""Libro por audio. Los textos recibidos de terceros siempre se escriben como texto."""

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font, PatternFill

from .evidencia import compacto


DEFINICIONES = {
    "meta__audio": "Nombre del archivo de entrada.",
    "meta__audio_sha256": "SHA-256 de los bytes originales.",
    "meta__reference_sha256": "Huella del texto utilizado.",
    "meta__code_sha256": "Huella de los módulos de lectura.",
    "meta__run_id": "Huella del audio, texto, protocolo, código y evidencia normalizada.",
    "meta__config_json": "Configuración de los tres servicios.",
    "relevante": "El filtro encontró un intento de lectura.",
    "motivo": "Explicación del filtro o de la omisión.",
    "voces": "Papeles por fuente y etiqueta; e = ElevenLabs, a = AssemblyAI.",
    "estado": "evaluado, sin_intento u omitido (evidencia insuficiente).",
    "esperadas": "Número de posiciones del pasaje.",
    "intentadas": "Posiciones distintas con al menos una visita.",
    "correctas": "Posiciones cuyo último intento completo fue correcto.",
    "nota_pct": "100 × correctas / esperadas.",
    "inicio_ms": "Inicio del primer intento del pasaje, en ms desde el inicio del archivo.",
    "fin_ms": "Fin del último intento del pasaje, en ms.",
    "duracion_s": "Tiempo entre esos extremos, en segundos.",
    "pcpm": "Palabras correctas por minuto de lectura.",
    "sustituciones": "Posiciones con sustitución como último intento completo.",
    "repeticiones": "Visitas adicionales a posiciones ya intentadas.",
    "adiciones": "Palabras producidas fuera de las posiciones del pasaje.",
    "I03": "Mediana de segundos por letra en primeras visitas con tiempo propio.",
    "I04": "Intervalos interiores de al menos 400 ms (%) entre los medibles.",
    "I05": "Intervalos tras coma de al menos 400 ms (%) entre los medibles.",
    "I06": "Intervalos tras punto de al menos 400 ms (%) entre los medibles.",
    "I07": "100 × (avance del último tercio − primero) / promedio de los tres.",
    "I08": "Coeficiente de variación poblacional del avance en seis tramos (%).",
    "I09": "Sustituciones por 100 posiciones intentadas.",
    "I10": "Repeticiones por 100 posiciones intentadas.",
    "I11": "Adiciones por 100 posiciones intentadas.",
    "I12": "Coeficiente de variación muestral de velocidad entre oraciones (%); mínimo tres.",
    "n_tiempos_por_letra": "Observaciones de I03.",
    "avance_sextos": "Primeras visitas con tiempo propio por sexto de la duración.",
    "n_oraciones_validas": "Oraciones con al menos 80 % de posiciones medibles y duración positiva.",
    "final__accuracy_fraction": "Correctas / esperadas, escala 0–1.",
    "final__coverage_fraction": "Posiciones con alguna marca temporal / esperadas, escala 0–1.",
}
for tipo in ("interior", "coma", "punto"):
    DEFINICIONES["n_" + tipo] = f"Intervalos medibles de tipo {tipo}."
    DEFINICIONES["largos_" + tipo] = f"Intervalos de tipo {tipo} de al menos 400 ms."

COMUNES = {
    "expected_words": "esperadas",
    "attempted_positions": "intentadas",
    "correct_estimated": "correctas",
    "pcpm": "pcpm",
    "reading_duration_s": "duracion_s",
    "substitutions": "sustituciones",
    "repetitions": "repeticiones",
    "additions": "adiciones",
}
for clave, campo in COMUNES.items():
    DEFINICIONES["final__" + clave] = DEFINICIONES[campo]


def tabla(libro, nombre, filas, columnas=None):
    hoja = libro.create_sheet(nombre)
    hoja.append(columnas or list(filas[0]))
    for celda in hoja[1]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor="15566B")
        hoja.column_dimensions[celda.column_letter].width = max(16, len(celda.value) + 4)
    for i, fila in enumerate(filas, 2):
        for j, titulo in enumerate(hoja[1], 1):
            valor = fila[titulo.value]
            if isinstance(valor, (list, dict)):
                valor = compacto(valor)
            celda = hoja.cell(i, j)
            if isinstance(valor, str):
                celda.value = ILLEGAL_CHARACTERS_RE.sub("", valor)
                celda.data_type = "s"
            else:
                celda.value = valor
    hoja.freeze_panes = "B2"
    hoja.auto_filter.ref = hoja.dimensions
    return hoja


def exportar(ruta, info, resumen, palabras, eventos, etapas):
    libro = Workbook()
    libro.remove(libro.active)
    medibles = {e["posicion"] for e in eventos if e["posicion"] and e["inicio_ms"] is not None}
    comunes = {"final__" + k: resumen[v] for k, v in COMUNES.items()}
    comunes["final__accuracy_fraction"] = resumen["correctas"] / len(palabras)
    comunes["final__coverage_fraction"] = len(medibles) / len(palabras)
    segmentos = [{"sexto": i, "avance": n} for i, n in enumerate(resumen["avance_sextos"], 1)]
    if info["estado"] == "omitido":
        resumen = dict.fromkeys(resumen)
        comunes = dict.fromkeys(comunes)
        segmentos = []
        for palabra in palabras:
            palabra.update(visitas=None, resultado=None)
    tabla(libro, "lectura", [{**info, **comunes, **resumen}])
    tabla(libro, "palabras", palabras)
    columnas = ["evento", "posicion", "clase", "reloj", "propio", "inicio_ms", "fin_ms"]
    columnas += [
        f"{f}_{k}" for f in ("e", "a") for k in ("ids", "texto", "inicio_ms", "fin_ms", "propio")
    ]
    tabla(libro, "eventos", eventos, columnas)
    tabla(
        libro, "fronteras", palabras[:-1], ["posicion", "palabra", "frontera", "intervalo_siguiente_ms"]
    )
    tabla(libro, "segmentos", segmentos, ["sexto", "avance"])
    tabla(libro, "ejecucion", etapas)
    diccionario = tabla(
        libro, "variables", [{"variable": k, "definición": v} for k, v in DEFINICIONES.items()]
    )
    diccionario.column_dimensions["A"].width = 35
    diccionario.column_dimensions["B"].width = 100
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix(".tmp")
    libro.save(temporal)
    temporal.replace(ruta)
