import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import httpx
from openpyxl import load_workbook

from lectura.__main__ import main
from lectura.arbitraje import comprobar_principal
from lectura.evidencia import Token
from lectura.metricas import medir
from lectura.pipeline import evaluar_audio
from lectura.procedencia import Registro
from lectura.texto import referencia


class Reglas(unittest.TestCase):
    def test_autocorreccion_y_frontera(self):
        fuentes = {
            "e": [
                Token("Pablo", "A", 0, 200),
                Token("Pedro", "A", 220, 450),
                Token("lee", "A", 600, 800),
            ],
            "a": [],
        }
        eventos = [
            {"posicion": p, "clase": c, "e": [i], "a": []}
            for i, (p, c) in enumerate([(1, "sustitucion"), (1, "correcta"), (2, "correcta")], 1)
        ]
        resumen, _, _ = medir(referencia("Pedro, lee."), eventos, fuentes)
        self.assertEqual(resumen["correctas"], 2)
        self.assertEqual(resumen["repeticiones"], 1)
        self.assertEqual(resumen["I05"], 100)
        self.assertEqual(resumen["pcpm"], 150)

    def test_evidencia_ajena(self):
        voces = [{"fuente": "e", "etiqueta": "A", "rol": "evaluador"}]
        dato = {"eventos": [{"posicion": 1, "clase": "correcta", "e": [1], "a": []}]}
        with self.assertRaisesRegex(ValueError, "voz ajena"):
            comprobar_principal(dato, {"e": [Token("lee", "A", 0, 100)]}, voces, 1)

    def test_marca_compartida(self):
        eventos = [{"posicion": i, "clase": "correcta", "e": [1], "a": []} for i in (1, 2)]
        resumen, _, _ = medir(referencia("La casa"), eventos, {"e": [Token("Lacasa", "A", 0, 500)]})
        self.assertIsNone(resumen["I03"])
        self.assertEqual(resumen["n_interior"], 0)


class Circuito(unittest.TestCase):
    def setUp(self):
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name)
        self.audio = self.raiz / "lectura.wav"
        self.audio.write_bytes(b"audio simulado")
        self.llamadas = []
        self.claves = dict.fromkeys(("OPENAI", "ASSEMBLYAI", "ELEVENLABS"), "simulacion")

    def api(self, request):
        ruta = request.url.path
        self.llamadas.append(ruta)
        if ruta == "/v1/speech-to-text":
            self.assertIn(self.audio.read_bytes(), request.content)
            dato = {"words": [{"text": "=1+2", "speaker_id": "X", "start": 0.1, "end": 0.6}]}
        elif ruta == "/v2/upload":
            self.assertEqual(request.content, self.audio.read_bytes())
            dato = {"upload_url": "https://example.invalid/audio"}
        elif ruta == "/v2/transcript":
            dato = {"id": "trabajo"}
        elif ruta == "/v2/transcript/trabajo":
            dato = {
                "status": "completed",
                "utterances": [{"speaker": "Y", "words": [{"text": "Pedro", "start": 100, "end": 600}]}],
            }
        else:
            self.assertEqual(ruta, "/v1/responses")
            peticion = json.loads(request.content)
            self.assertFalse(peticion["store"])
            if peticion["text"]["format"]["name"] == "Filtro":
                resultado = {
                    "relevante": True,
                    "motivo": "Lee",
                    "voces": [
                        {"fuente": f, "etiqueta": voz, "rol": "estudiante"} for f, voz in zip("ea", "XY")
                    ],
                }
            else:
                resultado = {"eventos": [{"posicion": 1, "clase": "correcta", "e": [1], "a": [1]}]}
            dato = {
                "id": "simulado",
                "object": "response",
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "id": "mensaje",
                        "status": "completed",
                        "content": [
                            {"type": "output_text", "annotations": [], "text": json.dumps(resultado)}
                        ],
                    }
                ],
            }
        return httpx.Response(200, json=dato)

    def ejecutar(self, texto="Pedro.", api=None):
        return evaluar_audio(
            self.audio, texto, self.raiz, self.claves, Registro(), httpx.MockTransport(api or self.api)
        )

    def test_excel_y_cache(self):
        ruta = self.ejecutar()
        libro = load_workbook(ruta)
        self.assertEqual(len(libro.sheetnames), 7)
        fila = dict(zip(*libro["lectura"].values))
        self.assertEqual(fila["final__pcpm"], 120)
        self.assertEqual(set(fila), {c.value for c in libro["variables"]["A"][1:]})
        evento = dict(zip(*libro["eventos"].values))
        self.assertEqual(evento["e_inicio_ms"], evento["a_inicio_ms"])
        self.assertEqual(libro["eventos"]["I2"].data_type, "s")
        libro.close()
        self.llamadas.clear()
        self.assertEqual(ruta, self.ejecutar())
        self.assertEqual(self.llamadas, [])
        self.assertNotEqual(ruta, self.ejecutar("Pedro lee."))
        self.assertEqual(self.llamadas, ["/v1/responses"] * 2)

    def test_reanudar_tarea(self):
        def interrumpir(request):
            if request.url.path.endswith("/trabajo"):
                raise httpx.ReadTimeout("interrupción")
            return self.api(request)

        with self.assertRaises(httpx.ReadTimeout):
            self.ejecutar(api=interrumpir)
        self.llamadas.clear()
        self.ejecutar()
        self.assertEqual(self.llamadas, ["/v2/transcript/trabajo", "/v1/responses", "/v1/responses"])

    def test_lote(self):
        for nombre in ("z.wav", "a.ogg", "b.txt"):
            (self.raiz / nombre).touch()
        with (
            patch("builtins.print"),
            patch("lectura.__main__.credenciales", return_value=self.claves),
            patch("lectura.__main__.evaluar_audio", side_effect=[TimeoutError(), "ok"]) as evaluar,
        ):
            self.assertEqual(main(["evaluar", "--carpeta", str(self.raiz), "--limite", "2"]), 1)
            self.assertEqual([c.args[0].name for c in evaluar.call_args_list], ["a.ogg", "lectura.wav"])

    def test_transcripcion_vacia_no_es_cero(self):
        def silencio(request):
            if request.url.path.endswith("/speech-to-text"):
                return httpx.Response(200, json={"words": [], "text": ""})
            return self.api(request)

        libro = load_workbook(self.ejecutar(api=silencio))
        fila = dict(zip(*libro["lectura"].values))
        self.assertEqual(fila["estado"], "omitido")
        self.assertIsNone(fila["nota_pct"])
        self.assertNotIn("/v1/responses", self.llamadas)
        libro.close()
