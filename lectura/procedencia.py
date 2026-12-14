"""Identificadores independientes para el audio, el protocolo y cada decisión."""

import hashlib
import json
from pathlib import Path
from time import perf_counter


def huella(*datos):
    valor = datos[0] if len(datos) == 1 else datos
    contenido = json.dumps(valor, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(contenido.encode()).hexdigest()


def identificar(audio):
    with audio.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def codigo():
    return huella(
        [(p.name, p.read_text(encoding="utf-8")) for p in sorted(Path(__file__).parent.glob("*.py"))]
    )


class Registro:
    def __init__(self):
        self.filas = []
        self.solicitudes = 0
        self.actual = "entrada"

    def contar(self, request):
        self.solicitudes += 1

    def etapa(self, carpeta, nombre, ejecutar):
        self.actual = nombre
        inicio = perf_counter()
        antes = self.solicitudes
        carpeta.mkdir(parents=True, exist_ok=True)
        ruta = carpeta / (nombre + ".json")
        cache = ruta.is_file()
        if cache:
            dato = json.loads(ruta.read_text(encoding="utf-8"))
        else:
            dato = ejecutar()
            temporal = ruta.with_suffix(".tmp")
            temporal.write_text(json.dumps(dato, ensure_ascii=False, allow_nan=False), encoding="utf-8")
            temporal.replace(ruta)
        self.filas.append(
            {
                "etapa": nombre,
                "cache": cache,
                "segundos": perf_counter() - inicio,
                "solicitudes_http": self.solicitudes - antes,
            }
        )
        return dato
