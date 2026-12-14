"""Medidas de lectura a partir de eventos y marcas de los dos reconocedores."""

from collections import defaultdict
from statistics import mean, median, pstdev, stdev
from .alineacion import anclar


def porcentaje(n, total):
    return 100 * n / total if total else None


def intervalo(izq, der, relojes):
    """Separación entre primeras visitas, que puede incluir producción intermedia."""
    if not izq or not der or izq["evento"] >= der["evento"]:
        return None
    for f in relojes:
        if izq[f + "_propio"] and der[f + "_propio"]:
            delta = der[f + "_inicio_ms"] - izq[f + "_fin_ms"]
            if delta >= 0:
                return delta
    if izq["reloj"] != der["reloj"] and der["inicio_ms"] >= izq["fin_ms"]:
        return der["inicio_ms"] - izq["fin_ms"]
    return None


def medir(ref, eventos, fuentes):
    eventos, relojes = anclar(eventos, fuentes)
    visitas = defaultdict(list)
    for ev in eventos:
        if ev["posicion"] is not None:
            visitas[ev["posicion"]].append(ev)

    posiciones, por_letra, primeras = [], [], {}
    sustituciones = repeticiones = correctas = 0
    for r in ref:
        pos = r["posicion"]
        intentos = visitas.get(pos, [])
        # Un fragmento posterior no borra un intento completo anterior.
        completo = next((e for e in reversed(intentos) if e["clase"] != "parcial"), None)
        clase = completo["clase"] if completo else ("parcial" if intentos else "sin_intento")
        correctas += clase == "correcta"
        sustituciones += clase == "sustitucion"
        repeticiones += max(0, len(intentos) - 1)
        primero = intentos[0] if intentos else None
        if primero and primero["propio"]:
            primeras[pos] = primero
            letras = sum(c.isalpha() for c in r["palabra"])
            if letras:
                por_letra.append((primero["fin_ms"] - primero["inicio_ms"]) / (1000 * letras))
        posiciones.append(
            {
                **r,
                "visitas": len(intentos),
                "resultado": clase,
                "primer_evento": primero["evento"] if primero else None,
                "ultimo_completo": completo["evento"] if completo else None,
            }
        )

    intentadas = len(visitas)
    adiciones = sum(ev["clase"] == "adicion" for ev in eventos)
    objetivos = [ev for ev in eventos if ev["posicion"] is not None]
    inicio = objetivos[0]["inicio_ms"] if objetivos else None
    fin = objetivos[-1]["fin_ms"] if objetivos else None
    duracion = (fin - inicio) / 1000 if inicio is not None and fin is not None and fin > inicio else None

    gaps = {"interior": [], "coma": [], "punto": []}
    for r in posiciones:
        pos, tipo = r["posicion"], r["frontera"]
        gap = None
        if tipo in gaps:
            gap = intervalo(primeras.get(pos), primeras.get(pos + 1), relojes)
            if gap is not None:
                gaps[tipo].append(gap)
        r["intervalo_siguiente_ms"] = gap

    seis = [0] * 6
    if duracion:
        for ev in primeras.values():
            mitad = (ev["inicio_ms"] + ev["fin_ms"]) / 2
            if inicio <= mitad <= fin:
                seis[min(5, int(6 * (mitad - inicio) / (fin - inicio)))] += 1
    tercios = [a + b for a, b in zip(seis[::2], seis[1::2])]

    oraciones = defaultdict(list)
    for r in ref:
        if r["oracion"] is not None:
            oraciones[r["oracion"]].append(r["posicion"])
    velocidades = []
    for indices in oraciones.values():
        tramo = [primeras[i] for i in indices if i in primeras]
        if len(tramo) >= 0.8 * len(indices):
            ms = max(ev["fin_ms"] for ev in tramo) - min(ev["inicio_ms"] for ev in tramo)
            if ms > 0:
                velocidades.append(60000 * len(tramo) / ms)

    pcpm = 60 * correctas / duracion if duracion else None
    resumen = {
        "esperadas": len(ref),
        "intentadas": intentadas,
        "correctas": correctas,
        "nota_pct": porcentaje(correctas, len(ref)),
        "inicio_ms": inicio,
        "fin_ms": fin,
        "duracion_s": duracion,
        "pcpm": pcpm if intentadas else 0,
        "sustituciones": sustituciones,
        "repeticiones": repeticiones,
        "adiciones": adiciones,
        "I09": porcentaje(sustituciones, intentadas),
        "I10": porcentaje(repeticiones, intentadas),
        "I11": porcentaje(adiciones, intentadas),
        "I03": median(por_letra) if por_letra else None,
        "n_tiempos_por_letra": len(por_letra),
        "avance_sextos": seis,
        "I07": porcentaje(tercios[-1] - tercios[0], mean(tercios)) if sum(seis) else None,
        "I08": porcentaje(pstdev(seis), mean(seis)) if sum(seis) else None,
        "I12": porcentaje(stdev(velocidades), mean(velocidades)) if len(velocidades) >= 3 else None,
        "n_oraciones_validas": len(velocidades),
    }
    for indicador, tipo in (("I04", "interior"), ("I05", "coma"), ("I06", "punto")):
        muestra = gaps[tipo]
        largas = sum(ms >= 400 for ms in muestra)
        resumen.update(
            {
                indicador: porcentaje(largas, len(muestra)),
                f"n_{tipo}": len(muestra),
                f"largos_{tipo}": largas,
            }
        )
    return resumen, posiciones, eventos
