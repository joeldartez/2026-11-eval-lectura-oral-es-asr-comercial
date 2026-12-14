import re
from unicodedata import normalize


def referencia(texto):
    texto = normalize("NFC", texto)
    palabras = list(re.finditer(r"[^\W_]+(?:[-’'][^\W_]+)*", texto))
    filas, oracion = [], 1
    for i, palabra in enumerate(palabras):
        siguiente = palabras[i + 1].start() if i + 1 < len(palabras) else len(texto)
        separador = texto[palabra.end() : siguiente]
        frontera = "interior"
        if re.search(r"[.!?…]", separador):
            frontera = "punto"
        elif "," in separador:
            frontera = "coma"
        filas.append(
            {"posicion": i + 1, "palabra": palabra.group(), "frontera": frontera, "oracion": oracion}
        )
        if frontera == "punto":
            oracion += 1
    if not filas:
        raise ValueError("El texto de lectura no contiene palabras.")
    return filas
