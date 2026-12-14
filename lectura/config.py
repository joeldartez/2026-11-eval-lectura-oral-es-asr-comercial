import json
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
REFERENCE_PATH = ROOT / "pasajes/pedro-y-mateo.txt"
OUTPUT_ROOT = ROOT / "resultados"
CFG = json.loads((ROOT / "lectura/protocolo.json").read_text(encoding="utf-8"))


def credenciales():
    load_dotenv(ROOT / ".env", override=False, interpolate=False)
    claves = {k: os.getenv(k + "_API_KEY", "").strip() for k in ("ELEVENLABS", "ASSEMBLYAI", "OPENAI")}
    faltan = [k + "_API_KEY" for k, v in claves.items() if not v]
    if faltan:
        raise ValueError("Faltan variables: " + ", ".join(faltan))
    return claves
