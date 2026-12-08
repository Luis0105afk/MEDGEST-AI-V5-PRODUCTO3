# MEDGEST AI V5

Prototipo académico de reconocimiento gestual aplicado a la gestión médica, desarrollado en Python para Fundamentos de Inteligencia Artificial, Universidad Tecnológica de Puebla.

## Módulos

- Capturador de dataset: adquisición y validación geométrica de imágenes.
- Detector: reconocimiento mediante MediaPipe y clasificación CNN de fotografías.
- Sistema médico: consultas simuladas mediante gestos, expedientes e historial en SQLite.

## Instalación en Windows

Se utilizó Python 3.13.5. Descarga o clona el repositorio y abre PowerShell en su carpeta.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe crear_base_datos.py
.\.venv\Scripts\python.exe registrar_medico.py
.\.venv\Scripts\python.exe medgest_ai_unificado_v5.py
```

Crea un usuario local de demostración siguiendo las indicaciones de los scripts. No publiques contraseñas ni la base de datos generada. Se requiere una cámara para las funciones en vivo. Tkinter y SQLite forman parte de la instalación estándar de Python para Windows.

Conserva `modelo_gestos_v5.keras`, `etiquetas_v5.json` y `hand_landmarker.task` en la raíz. Las fotografías de demostración, si se incluyen, deben conservar su estructura en `fotografias_demo_v5/`. No es necesario volver a entrenar el modelo para ejecutar la aplicación. Las dependencias y la instalación desde una copia limpia están pendientes de verificación.

## Gestos

Un dedo, dos dedos, mano completa, pulgar arriba, puño y ausencia de mano. En la consulta simulada los tres primeros seleccionan opciones, el pulgar confirma, el puño permite retroceder y la ausencia de mano no ejecuta acciones.

## Resultados

| Versión | Exactitud | Conjunto |
|---|---:|---|
| V1 | 16.67 % | Prueba |
| V2 | 23.33 % | Prueba |
| V3 | 70.67 % | Prueba |
| V4 | 77.67 % | Prueba |
| V5 | 65.66 % (195/297) | Validación |

V5: 1,500 imágenes recopiladas, 37 excluidas y 1,463 conservadas (1,166 de entrenamiento y 297 de validación). Los resultados V5 no son directamente comparables con los de prueba de versiones anteriores. Las fotografías de demostración son una selección, no una prueba independiente.

## Documentación

El informe académico describe el problema, la metodología, los resultados, su interpretación y las conclusiones.

## Limitaciones

Proyecto exclusivamente educativo. No es un dispositivo médico validado ni debe utilizarse para diagnóstico o atención clínica real. La exactitud depende de las condiciones de captura. Utilizar únicamente datos ficticios y fotografías autorizadas.
