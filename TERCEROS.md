# Dependencias y servicios

La [licencia MIT](LICENSE) cubre el código propio. Las bibliotecas y los servicios conservan sus respectivas licencias y condiciones. El proyecto no redistribuye pesos de modelos ni grabaciones.

| Dependencia directa | Uso | Licencia |
|---|---|---|
| [HTTPX](https://github.com/encode/httpx) | Solicitudes HTTP | BSD-3-Clause |
| [OpenAI Python](https://github.com/openai/openai-python) | Responses API | Apache-2.0 |
| [openpyxl](https://openpyxl.readthedocs.io/) | Libros de Excel | MIT |
| [Pydantic](https://github.com/pydantic/pydantic) | Esquemas de salida | MIT |
| [python-dotenv](https://github.com/theskumar/python-dotenv) | Configuración local | BSD-3-Clause |

Las versiones resueltas, incluidas las dependencias indirectas, están en [uv.lock](uv.lock).

## Servicios externos

- [ElevenLabs](https://elevenlabs.io/terms-of-use): recibe la grabación para transcribirla y distinguir hablantes.
- [AssemblyAI](https://www.assemblyai.com/legal/terms-of-service): recibe la grabación y procesa una tarea de transcripción.
- [OpenAI](https://openai.com/policies/services-agreement/): recibe el pasaje y evidencia textual para evaluar la lectura. Las solicitudes usan `store=false`; consultar las [condiciones de tratamiento de datos](https://platform.openai.com/docs/guides/your-data) aplicables a la cuenta.

Cada proveedor determina las tarifas, la disponibilidad de los modelos, la retención y las opciones de eliminación. Consultar las condiciones de la cuenta antes de procesar grabaciones privadas.
