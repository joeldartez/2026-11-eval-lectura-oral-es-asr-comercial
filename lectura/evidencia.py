import json
import math
from itertools import groupby
from typing import NamedTuple


def compacto(valor):
    return json.dumps(valor, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


class Token(NamedTuple):
    texto: str
    voz: str
    inicio: int | None  # Ambas fuentes, en milisegundos desde el inicio del archivo.
    fin: int | None


def milisegundos(valor, factor):
    if valor is None:
        return None
    try:
        t = float(valor) * factor
    except (TypeError, ValueError):
        return None
    return round(t) if math.isfinite(t) and t >= 0 else None


def tokens(palabras, texto, fuente):
    salida = []
    factor = 1000 if fuente == "e" else 1
    for p in palabras or []:
        tipo = p.get("type", "word")
        palabra = str(p.get("text") or "").strip()
        if not palabra or tipo == "spacing":
            continue
        if tipo == "audio_event" and not palabra.startswith("["):
            palabra = f"[{palabra}]"
        a, b = (milisegundos(p.get(k), factor) for k in ("start", "end"))
        if a is None or b is None or b <= a:
            a = b = None
        voz = p.get("speaker_id") if fuente == "e" else p.get("speaker")
        salida.append(Token(palabra, str(voz) if voz is not None else "?", a, b))
    return salida or [Token(p, "?", None, None) for p in (texto or "").split()]


def turnos(fuentes):
    """Para el filtro basta el diálogo completo por turnos; no repetir tiempos por palabra."""
    return {
        f: [
            [voz, " ".join(p.texto for p in grupo)]
            for voz, grupo in groupby(palabras, key=lambda p: p.voz)
        ]
        for f, palabras in fuentes.items()
    }
