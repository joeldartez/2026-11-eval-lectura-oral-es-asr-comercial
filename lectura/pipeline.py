from pathlib import Path

import httpx
from openai import OpenAI

from .config import CFG
from .evaluacion import evaluar
from .evidencia import Token
from .excel import exportar
from .inferencia import assembly, eleven
from .metricas import medir
from .procedencia import codigo, huella, identificar
from .texto import referencia


def evaluar_audio(audio: Path, texto, salida, claves, registro, transport=None):
    ref = referencia(texto)
    sha = identificar(audio)
    cache = salida / ".cache-lectura" / sha
    carpeta_e = cache / huella(CFG["version"], "e", CFG["e"])
    carpeta_a = cache / huella(CFG["version"], "a", CFG["a"])
    pendiente = carpeta_a / "pendiente.txt"
    with httpx.Client(
        timeout=600, transport=transport, trust_env=False, event_hooks={"request": [registro.contar]}
    ) as http:
        e = registro.etapa(
            carpeta_e, "elevenlabs", lambda: eleven(http, audio, claves["ELEVENLABS"], CFG["e"])
        )
        a = registro.etapa(
            carpeta_a,
            "assemblyai",
            lambda: assembly(http, audio, claves["ASSEMBLYAI"], CFG["a"], pendiente),
        )
        pendiente.unlink(missing_ok=True)
        fuentes = {"e": [Token(*p) for p in e], "a": [Token(*p) for p in a]}
        version = codigo()
        clave = huella(sha, texto, CFG, fuentes, version)
        juez = OpenAI(
            api_key=claves["OPENAI"],
            base_url="https://api.openai.com/v1",
            http_client=http,
            timeout=180,
            max_retries=2,
        )
        if all(fuentes.values()):
            pre, eventos = evaluar(
                juez,
                CFG["juez"],
                texto,
                ref,
                fuentes,
                lambda nombre, funcion: registro.etapa(cache / clave, nombre, funcion),
            )
        else:
            vacias = ", ".join(f for f, lista in fuentes.items() if not lista)
            pre = {"relevante": None, "voces": [], "motivo": "Transcripción vacía: " + vacias}
            eventos = []

    registro.actual = "métricas"
    resumen, palabras, filas = medir(ref, eventos, fuentes)
    info = {
        "meta__audio": audio.name,
        "meta__audio_sha256": sha,
        "meta__reference_sha256": huella(texto),
        "meta__code_sha256": version,
        "meta__run_id": clave,
        "meta__config_json": CFG,
        "relevante": pre["relevante"],
        "motivo": pre["motivo"],
        "voces": pre["voces"],
        "estado": "evaluado" if eventos else "sin_intento",
    }
    if pre["relevante"] is None:
        info["estado"] = "omitido"
    registro.actual = "Excel"
    ruta = (
        salida / "commercial-asr" / audio.stem / clave[:16] / f"{audio.stem}-lectura-commercial-asr.xlsx"
    )
    exportar(ruta, info, resumen, palabras, filas, registro.filas)
    return ruta
