"""Vincula cada producción con sus marcas de tiempo sin interpolar."""

from collections import Counter


def anclar(eventos, fuentes):
    # Una marca ASR puede contener varias palabras del pasaje. Conserva su
    # evidencia, pero no repartas su duración entre posiciones por interpolación.
    usos = {f: Counter(i for ev in eventos for i in ev[f]) for f in ("e", "a")}
    filas = []
    for n, ev in enumerate(eventos, 1):
        fila = {"evento": n, "posicion": ev["posicion"], "clase": ev["clase"]}
        for f in usos:
            ids = ev[f]
            palabras = [fuentes[f][i - 1] for i in ids]
            tiene_tiempo = bool(palabras) and all(p.inicio is not None for p in palabras)
            fila[f + "_ids"] = ids
            fila[f + "_texto"] = " ".join(p.texto for p in palabras)
            fila[f + "_inicio_ms"] = min(p.inicio for p in palabras) if tiene_tiempo else None
            fila[f + "_fin_ms"] = max(p.fin for p in palabras) if tiene_tiempo else None
            fila[f + "_propio"] = (
                tiene_tiempo and ids[-1] - ids[0] + 1 == len(ids) and all(usos[f][i] == 1 for i in ids)
            )
        filas.append(fila)
    # Un solo reloj para tantos eventos como sea posible; ElevenLabs desempata.
    orden = sorted(usos, key=lambda f: -sum(ev[f + "_propio"] for ev in filas))
    for ev in filas:
        medibles = [f for f in orden if ev[f + "_propio"]]
        candidatos = medibles or [f for f in orden if ev[f + "_inicio_ms"] is not None]
        f = candidatos[0] if candidatos else None
        ev.update(
            reloj=f,
            propio=bool(medibles),
            inicio_ms=ev[f + "_inicio_ms"] if f else None,
            fin_ms=ev[f + "_fin_ms"] if f else None,
        )
    return filas, orden
