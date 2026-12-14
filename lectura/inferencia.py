"""Dos transcripciones independientes del mismo archivo, sin sugerir el pasaje."""

import time

from .evidencia import tokens

ELEVEN = "https://api.elevenlabs.io/v1/speech-to-text"
ASSEMBLY = "https://api.assemblyai.com/v2"


def eleven(http, audio, clave, opciones):
    with audio.open("rb") as archivo:
        respuesta = http.post(
            ELEVEN,
            headers={"xi-api-key": clave},
            data=opciones,
            files={"file": ("audio" + audio.suffix, archivo)},
        )
    return normalizar(respuesta.raise_for_status().json(), "e")


def assembly(http, audio, clave, opciones, pendiente):
    headers = {"authorization": clave}
    if pendiente.exists():
        tarea = pendiente.read_text(encoding="utf-8")
    else:
        with audio.open("rb") as archivo:
            subida = http.post(
                ASSEMBLY + "/upload",
                content=archivo,
                headers={**headers, "content-type": "application/octet-stream"},
            )
        url = subida.raise_for_status().json()["upload_url"]
        solicitud = http.post(
            ASSEMBLY + "/transcript", headers=headers, json={**opciones, "audio_url": url}
        )
        tarea = solicitud.raise_for_status().json()["id"]
        pendiente.write_text(tarea, encoding="utf-8")
    fin = time.monotonic() + 1800
    while time.monotonic() < fin:
        respuesta = http.get(f"{ASSEMBLY}/transcript/{tarea}", headers=headers)
        if respuesta.status_code == 404:
            pendiente.unlink(missing_ok=True)
        dato = respuesta.raise_for_status().json()
        if dato["status"] == "completed":
            return normalizar(dato, "a")
        if dato["status"] == "error":
            pendiente.unlink(missing_ok=True)
            raise RuntimeError("AssemblyAI no pudo transcribir el audio")
        time.sleep(3)
    raise TimeoutError("La tarea de AssemblyAI sigue pendiente")


def normalizar(dato, fuente):
    if not {"words", "text", "utterances"}.intersection(dato):
        raise ValueError("Respuesta sin campos de transcripción")
    palabras = dato.get("words") or []
    if fuente == "a" and not any(p.get("speaker") for p in palabras):
        turnos = dato.get("utterances") or []
        con_voz = []
        for turno in turnos:
            partes = turno.get("words") or [{"text": t} for t in (turno.get("text") or "").split()]
            con_voz.extend({**p, "speaker": p.get("speaker") or turno.get("speaker")} for p in partes)
        if con_voz and (not palabras or any(p.get("start") is not None for p in con_voz)):
            palabras = con_voz
    return tokens(palabras, dato.get("text"), fuente)
