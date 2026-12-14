"""El juez ve el texto y sus marcas, nunca el archivo de audio."""

from .arbitraje import BASE, PRE, LEER, Filtro, Lectura, comprobar_filtro, comprobar_principal
from .evidencia import compacto, turnos


def consultar(cliente, modelo, esfuerzo, esquema, instrucciones, datos, validar):
    mensajes = [{"role": "user", "content": compacto(datos)}]
    for intento in range(3):
        respuesta = cliente.responses.parse(
            model=modelo,
            instructions=instrucciones,
            input=mensajes,
            reasoning={"effort": esfuerzo},
            store=False,
            text_format=esquema,
        )
        if respuesta.output_parsed is None:
            raise RuntimeError("El juez no devolvió una decisión")
        dato = respuesta.output_parsed.model_dump()
        try:
            validar(dato)
            return dato
        except ValueError as exc:
            if intento == 2:
                raise
            mensajes.extend(
                [
                    {"role": "assistant", "content": compacto(dato)},
                    {"role": "user", "content": f"Corrige y devuelve el objeto completo: {exc}"},
                ]
            )


def evaluar(cliente, opciones, texto, ref, fuentes, etapa):
    tarea = {
        "tipo": "pasaje",
        "texto": texto,
        "posiciones": [[r["posicion"], r["palabra"]] for r in ref],
    }
    comun = "\nTarea declarada:\n" + compacto(tarea)

    def pedir(nombre, esquema, reglas, datos, validar):
        return etapa(
            nombre,
            lambda: consultar(
                cliente,
                opciones["modelo"],
                opciones[nombre],
                esquema,
                BASE + "\n" + reglas + comun,
                datos,
                validar,
            ),
        )

    pre = pedir("filtro", Filtro, PRE, turnos(fuentes), lambda d: comprobar_filtro(d, fuentes))
    if not pre["relevante"]:
        return pre, []
    datos = {
        "voces": pre["voces"],
        "fuentes": {f: [[i, *p] for i, p in enumerate(palabras, 1)] for f, palabras in fuentes.items()},
    }
    decision = pedir(
        "lectura",
        Lectura,
        LEER,
        datos,
        lambda d: comprobar_principal(d, fuentes, pre["voces"], len(ref)),
    )
    return pre, decision["eventos"]
