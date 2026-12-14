"""Interfaz de consola para el método de evaluación de lectura oral."""

import argparse
from itertools import islice
from pathlib import Path

from .config import ROOT, REFERENCE_PATH, OUTPUT_ROOT, credenciales
from .entradas import locales, EXTENSIONS
from .pipeline import evaluar_audio
from .procedencia import Registro
from .texto import referencia


def main(argv=None):
    parser = argparse.ArgumentParser(description="Evaluación de lectura oral en español")
    comandos = parser.add_subparsers(dest="comando", required=True)
    comprobar = comandos.add_parser("comprobar", help="Revisar claves y pasaje sin llamar a las API")
    run = comandos.add_parser("evaluar", help="Exportar un Excel por grabación")
    origen = run.add_mutually_exclusive_group()
    origen.add_argument("--audio", type=Path, help="Una grabación")
    origen.add_argument("--carpeta", type=Path, help="Carpeta local (por defecto: audios/)")
    for comando in (comprobar, run):
        comando.add_argument(
            "--pasaje", type=Path, default=REFERENCE_PATH, help="Texto UTF-8 sin título"
        )
    run.add_argument("--salida", type=Path, default=OUTPUT_ROOT, help="Destino de libros y caché")
    run.add_argument("--limite", type=int, help="Evaluar solo las primeras N grabaciones")
    args = parser.parse_args(argv)
    try:
        texto = args.pasaje.read_text(encoding="utf-8")
        n = len(referencia(texto))
        claves = credenciales()
        if args.comando == "comprobar":
            print(f"Pasaje: {n} palabras. Tres claves presentes; acceso remoto sin verificar.")
            return 0
        if args.limite is not None and args.limite < 1:
            parser.error("--limite debe ser positivo")
        if args.audio:
            if not args.audio.is_file() or args.audio.suffix.lower() not in EXTENSIONS:
                parser.error("Archivo inexistente o formato no admitido")
            audios = [args.audio]
        else:
            audios = list(islice(locales(args.carpeta or ROOT / "audios"), args.limite))
        if not audios:
            parser.error("No se encontraron grabaciones en la carpeta")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))

    fallos = 0
    for i, audio in enumerate(audios, 1):
        registro = Registro()
        print(f"[{i}/{len(audios)}] {audio.name}", flush=True)
        try:
            print(evaluar_audio(audio, texto, args.salida, claves, registro))
        except Exception as exc:
            # Las respuestas de los proveedores pueden incluir contenido privado.
            estado = getattr(getattr(exc, "response", None), "status_code", None)
            detalle = f"HTTP {estado}" if estado else type(exc).__name__
            print(f"Error en {registro.actual}: {detalle} ({registro.solicitudes} solicitudes)")
            fallos += 1
    print(f"Libros: {len(audios) - fallos}. Fallos: {fallos}.")
    return int(bool(fallos))


if __name__ == "__main__":
    raise SystemExit(main())
