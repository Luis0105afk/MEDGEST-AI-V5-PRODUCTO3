
import os

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import cv2
import mediapipe as mp
import numpy as np
import time

from pathlib import Path
from collections import deque, Counter


# ==========================================
# CONFIGURACION GENERAL
# ==========================================

BASE = Path(__file__).resolve().parent

RUTA_MODELO = BASE / "hand_landmarker.task"

ETIQUETAS = [
    "1_DEDO",
    "2_DEDOS",
    "MANO_COMPLETA",
    "PULGAR_ARRIBA",
    "PUNO",
    "SIN_MANO"
]

NOMBRES = {
    "1_DEDO": "UN DEDO",
    "2_DEDOS": "DOS DEDOS",
    "MANO_COMPLETA": "MANO COMPLETA",
    "PULGAR_ARRIBA": "PULGAR ARRIBA",
    "PUNO": "PUNO",
    "SIN_MANO": "SIN MANO",
    "NO_RECONOCIDO": "GESTO NO RECONOCIDO",
    "ESPERANDO": "ESTABILIZANDO..."
}

CONEXIONES = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17)
]


# ==========================================
# MOTOR DE RECONOCIMIENTO
# ==========================================

class DetectorGestosV5:

    def __init__(self):

        if not RUTA_MODELO.exists():

            raise FileNotFoundError(
                "No se encontro hand_landmarker.task"
            )

        BaseOptions = mp.tasks.BaseOptions

        HandLandmarker = (
            mp.tasks.vision.HandLandmarker
        )

        HandLandmarkerOptions = (
            mp.tasks.vision.HandLandmarkerOptions
        )

        RunningMode = (
            mp.tasks.vision.RunningMode
        )

        opciones = HandLandmarkerOptions(

            base_options=BaseOptions(
                model_asset_path=str(RUTA_MODELO)
            ),

            running_mode=RunningMode.IMAGE,

            num_hands=2,

            min_hand_detection_confidence=0.50,

            min_hand_presence_confidence=0.50,

            min_tracking_confidence=0.50
        )

        self.detector = (
            HandLandmarker.create_from_options(
                opciones
            )
        )

        self.historial = deque(maxlen=10)

        print("=" * 50)
        print("MEDGEST AI V5")
        print("Motor geometrico inicializado")
        print("=" * 50)

    # ======================================
    # DISTANCIA ENTRE DOS ARTICULACIONES
    # ======================================

    @staticmethod
    def distancia(a, b):

        return float(
            np.linalg.norm(a - b)
        )

    # ======================================
    # CALCULAR ANGULO
    # ======================================

    @staticmethod
    def angulo(a, b, c):

        vector1 = a - b
        vector2 = c - b

        magnitud = (
            np.linalg.norm(vector1)
            * np.linalg.norm(vector2)
        )

        if magnitud < 1e-8:

            return 0.0

        coseno = np.dot(
            vector1,
            vector2
        ) / magnitud

        coseno = np.clip(
            coseno,
            -1.0,
            1.0
        )

        return float(
            np.degrees(
                np.arccos(coseno)
            )
        )

    # ======================================
    # ANALIZAR DEDOS
    # ======================================

    def analizar_dedo(
        self,
        puntos,
        mcp,
        pip,
        dip,
        tip,
        escala
    ):

        angulo_pip = self.angulo(
            puntos[mcp],
            puntos[pip],
            puntos[dip]
        )

        angulo_dip = self.angulo(
            puntos[pip],
            puntos[dip],
            puntos[tip]
        )

        distancia_punta = self.distancia(
            puntos[tip],
            puntos[0]
        )

        distancia_articulacion = self.distancia(
            puntos[pip],
            puntos[0]
        )

        diferencia = (
            distancia_punta
            - distancia_articulacion
        ) / escala

        extendido = (

            angulo_pip >= 150

            and angulo_dip >= 145

            and diferencia >= 0.12
        )

        flexionado = (

            angulo_pip <= 120

            or diferencia <= 0.02
        )

        if extendido:

            estado = "EXTENDIDO"

        elif flexionado:

            estado = "FLEXIONADO"

        else:

            estado = "INTERMEDIO"

        return {
            "estado": estado,
            "angulo_pip": angulo_pip,
            "angulo_dip": angulo_dip
        }

    # ======================================
    # ANALIZAR PULGAR
    # ======================================

    def analizar_pulgar(self, puntos, escala):

        angulo_mcp = self.angulo(
            puntos[1],
            puntos[2],
            puntos[3]
        )

        angulo_ip = self.angulo(
            puntos[2],
            puntos[3],
            puntos[4]
        )

        separacion = self.distancia(
            puntos[4],
            puntos[5]
        ) / escala

        extendido = (

            angulo_mcp >= 140

            and angulo_ip >= 150

            and separacion >= 0.40
        )

        flexionado = (

            separacion <= 0.28

            or angulo_ip <= 120

            or angulo_mcp <= 115
        )

        if extendido:

            estado = "EXTENDIDO"

        elif flexionado:

            estado = "FLEXIONADO"

        else:

            estado = "INTERMEDIO"

        return {
            "estado": estado,
            "angulo_mcp": angulo_mcp,
            "angulo_ip": angulo_ip,
            "separacion": separacion
        }

    # ======================================
    # CLASIFICACION GEOMETRICA
    # ======================================

    def clasificar(self, puntos, puntos_imagen):

        escala = self.distancia(
            puntos[0],
            puntos[9]
        )

        escala = max(escala, 1e-6)

        detalles = {

            "Pulgar": self.analizar_pulgar(
                puntos,
                escala
            ),

            "Indice": self.analizar_dedo(
                puntos, 5, 6, 7, 8, escala
            ),

            "Medio": self.analizar_dedo(
                puntos, 9, 10, 11, 12, escala
            ),

            "Anular": self.analizar_dedo(
                puntos, 13, 14, 15, 16, escala
            ),

            "Menique": self.analizar_dedo(
                puntos, 17, 18, 19, 20, escala
            )
        }

        estados = {

            nombre: datos["estado"]

            for nombre, datos in detalles.items()
        }

        p = estados["Pulgar"]
        i = estados["Indice"]
        m = estados["Medio"]
        a = estados["Anular"]
        n = estados["Menique"]

        E = "EXTENDIDO"
        F = "FLEXIONADO"

        gesto = "NO_RECONOCIDO"

        # UN DEDO

        if (

            i == E

            and m == F

            and a == F

            and n == F

            and p != E
        ):

            gesto = "1_DEDO"

        # DOS DEDOS

        elif (

            i == E

            and m == E

            and a == F

            and n == F

            and p != E
        ):

            gesto = "2_DEDOS"

        # MANO COMPLETA

        elif all(

            estado == E

            for estado in estados.values()
        ):

            gesto = "MANO_COMPLETA"

        # PULGAR ARRIBA

        elif (

            p == E

            and i == F

            and m == F

            and a == F

            and n == F
        ):

            direccion = (
                puntos_imagen[4]
                - puntos_imagen[2]
            )

            dx = direccion[0]
            dy = direccion[1]

            if dy < -abs(dx) * 0.65:

                gesto = "PULGAR_ARRIBA"

        # PUNO

        elif all(

            estado == F

            for estado in estados.values()
        ):

            gesto = "PUNO"

        return gesto, estados, detalles

    # ======================================
    # ANALIZAR UNA FOTOGRAFIA O FRAME
    # ======================================

    def analizar(self, imagen):

        inicio = time.perf_counter()

        if imagen is None or imagen.size == 0:

            raise ValueError("Imagen invalida")

        alto, ancho = imagen.shape[:2]

        rgb = cv2.cvtColor(
            imagen,
            cv2.COLOR_BGR2RGB
        )

        rgb = np.ascontiguousarray(rgb)

        imagen_mp = mp.Image(

            image_format=mp.ImageFormat.SRGB,

            data=rgb
        )

        resultado = self.detector.detect(
            imagen_mp
        )

        cantidad = len(
            resultado.hand_landmarks
        )

        salida = {

            "gesto": "NO_RECONOCIDO",

            "manos": cantidad,

            "dedos": {},

            "detalles": {},

            "lateralidad": "",

            "puntos": [],

            "motivo": "",

            "tiempo_ms": 0
        }

        if cantidad == 0:

            salida["gesto"] = "SIN_MANO"

            salida["motivo"] = (
                "No se detectaron manos"
            )

        elif cantidad > 1:

            salida["motivo"] = (
                "Utiliza solamente una mano"
            )

        else:

            mano = resultado.hand_landmarks[0]

            puntos_imagen = np.array([

                [
                    punto.x * ancho,
                    punto.y * alto,
                    punto.z * ancho
                ]

                for punto in mano

            ], dtype=np.float32)

            if resultado.hand_world_landmarks:

                puntos = np.array([

                    [p.x, p.y, p.z]

                    for p in (
                        resultado.hand_world_landmarks[0]
                    )

                ], dtype=np.float32)

            else:

                puntos = puntos_imagen.copy()

            salida["puntos"] = [
                (int(p[0]), int(p[1]))
                for p in puntos_imagen
            ]

            # Evitar manos cortadas por los bordes.

            mano_completa = all(

                0.01 <= p.x <= 0.99

                and 0.01 <= p.y <= 0.99

                for p in mano
            )

            if not mano_completa:

                salida["motivo"] = (
                    "Coloca toda la mano en la imagen"
                )

            else:

                gesto, dedos, detalles = (
                    self.clasificar(
                        puntos,
                        puntos_imagen
                    )
                )

                salida["gesto"] = gesto

                salida["dedos"] = dedos

                salida["detalles"] = detalles

                if gesto == "NO_RECONOCIDO":

                    salida["motivo"] = (
                        "Posicion ambigua o desconocida"
                    )

                else:

                    salida["motivo"] = (
                        "Patron geometrico reconocido"
                    )

            if resultado.handedness:

                salida["lateralidad"] = (

                    resultado.handedness[0][0]
                    .category_name
                )

        salida["tiempo_ms"] = (

            time.perf_counter() - inicio

        ) * 1000

        return salida

    # ======================================
    # ESTABILIDAD TEMPORAL
    # ======================================

    def estabilizar(self, gesto):

        self.historial.append(gesto)

        if len(self.historial) < 8:

            return "ESPERANDO", 0.0

        frecuencias = Counter(
            self.historial
        )

        dominante, cantidad = (
            frecuencias.most_common(1)[0]
        )

        estabilidad = (

            cantidad / len(self.historial)

        ) * 100

        if (

            estabilidad >= 80

            and dominante == gesto

            and dominante != "NO_RECONOCIDO"
        ):

            return dominante, estabilidad

        return "ESPERANDO", estabilidad

    # ======================================
    # DIBUJAR ARTICULACIONES
    # ======================================

    def dibujar(self, imagen, resultado):

        salida = imagen.copy()

        puntos = resultado["puntos"]

        if len(puntos) == 21:

            for inicio, fin in CONEXIONES:

                cv2.line(

                    salida,

                    puntos[inicio],

                    puntos[fin],

                    (0, 220, 100),

                    2,

                    cv2.LINE_AA
                )

            for indice, punto in enumerate(puntos):

                color = (

                    (0, 230, 255)

                    if indice in [4, 8, 12, 16, 20]

                    else (255, 255, 255)
                )

                cv2.circle(

                    salida,

                    punto,

                    5,

                    color,

                    -1,

                    cv2.LINE_AA
                )

        return salida

    def cerrar(self):

        self.detector.close()


# ==========================================
# FUNCIONES DE INTERFAZ
# ==========================================

def texto(
    imagen,
    contenido,
    x,
    y,
    escala=0.6,
    color=(255, 255, 255),
    grosor=1
):

    cv2.putText(

        imagen,

        contenido,

        (x, y),

        cv2.FONT_HERSHEY_SIMPLEX,

        escala,

        color,

        grosor,

        cv2.LINE_AA
    )


# ==========================================
# PRUEBA DE CAMARA WEB
# ==========================================

def probar_camara():

    detector = DetectorGestosV5()

    camara = cv2.VideoCapture(
        0,
        cv2.CAP_DSHOW
    )

    if not camara.isOpened():

        camara.release()

        camara = cv2.VideoCapture(0)

    if not camara.isOpened():

        detector.cerrar()

        print("ERROR: No se pudo abrir la camara")

        return

    camara.set(
        cv2.CAP_PROP_FRAME_WIDTH,
        640
    )

    camara.set(
        cv2.CAP_PROP_FRAME_HEIGHT,
        480
    )

    ventana = "MEDGEST AI V5 - Detector geometrico"

    cv2.namedWindow(
        ventana,
        cv2.WINDOW_NORMAL
    )

    cv2.resizeWindow(
        ventana,
        1050,
        650
    )

    carpeta_pruebas = BASE / "pruebas_v5"

    carpeta_pruebas.mkdir(
        exist_ok=True
    )

    ultimo_gesto = ""

    print("Camara iniciada correctamente")
    print("Q o ESC: salir")
    print("S: guardar fotografia de prueba")

    try:

        while True:

            inicio_frame = time.perf_counter()

            correcto, frame = camara.read()

            if not correcto:

                print("No se pudo leer la camara")

                break

            frame = cv2.flip(frame, 1)

            frame = cv2.resize(
                frame,
                (640, 480)
            )

            resultado = detector.analizar(
                frame
            )

            gesto, estabilidad = (
                detector.estabilizar(
                    resultado["gesto"]
                )
            )

            imagen = detector.dibujar(
                frame,
                resultado
            )

            pantalla = np.zeros(

                (650, 1050, 3),

                dtype=np.uint8
            )

            pantalla[:] = (42, 23, 15)

            # ENCABEZADO

            cv2.rectangle(

                pantalla,

                (0, 0),

                (1050, 65),

                (74, 78, 19),

                -1
            )

            texto(

                pantalla,

                "MEDGEST AI V5",

                20, 30,

                0.85,

                (255, 255, 255),

                2
            )

            texto(

                pantalla,

                "RECONOCIMIENTO GEOMETRICO EN TIEMPO REAL",

                20, 52,

                0.48
            )

            # IMAGEN DE CAMARA

            pantalla[
                85:565,
                15:655
            ] = imagen

            # PANEL DERECHO

            cv2.rectangle(

                pantalla,

                (675, 85),

                (1035, 565),

                (59, 41, 30),

                -1
            )

            texto(

                pantalla,

                "RESULTADO ESTABLE",

                690, 115,

                0.65
            )

            color = (

                (100, 240, 90)

                if gesto in ETIQUETAS

                else (0, 210, 255)
            )

            texto(

                pantalla,

                NOMBRES.get(gesto, gesto),

                690, 150,

                0.65,

                color,

                2
            )

            texto(

                pantalla,

                f"Estabilidad: {estabilidad:.0f}%",

                690, 185,

                0.58
            )

            cv2.rectangle(

                pantalla,

                (690, 200),

                (1015, 215),

                (85, 65, 50),

                -1
            )

            cv2.rectangle(

                pantalla,

                (690, 200),

                (
                    690 + int(325 * estabilidad / 100),
                    215
                ),

                (100, 200, 20),

                -1
            )

            texto(

                pantalla,

                "ESTADO DE LOS DEDOS",

                690, 250,

                0.60,

                (212, 234, 94),

                2
            )

            y = 285

            for nombre in [

                "Pulgar",

                "Indice",

                "Medio",

                "Anular",

                "Menique"
            ]:

                estado = resultado["dedos"].get(
                    nombre,
                    "---"
                )

                color_dedo = (

                    (100, 230, 80)

                    if estado == "EXTENDIDO"

                    else (180, 180, 180)
                )

                texto(

                    pantalla,

                    nombre + ":",

                    690, y,

                    0.55
                )

                texto(

                    pantalla,

                    estado,

                    815, y,

                    0.52,

                    color_dedo
                )

                y += 32

            texto(

                pantalla,

                f"Manos detectadas: {resultado['manos']}",

                690, 465,

                0.52
            )

            texto(

                pantalla,

                f"Analisis: {resultado['tiempo_ms']:.1f} ms",

                690, 490,

                0.52
            )

            texto(

                pantalla,

                "Articulaciones: " + str(
                    len(resultado["puntos"])
                ),

                690, 515,

                0.52
            )

            fps = 1 / max(

                time.perf_counter() - inicio_frame,

                1e-6
            )

            texto(

                pantalla,

                f"FPS: {fps:.1f}",

                690, 540,

                0.52
            )

            # ESTADO INFERIOR

            texto(

                pantalla,

                "Actual: " + NOMBRES.get(
                    resultado["gesto"],
                    resultado["gesto"]
                ),

                20, 590,

                0.55
            )

            texto(

                pantalla,

                resultado["motivo"],

                20, 615,

                0.48,

                (0, 210, 255)
            )

            texto(

                pantalla,

                "Q / ESC: SALIR     S: GUARDAR FOTO",

                650, 615,

                0.48
            )

            if (

                gesto != ultimo_gesto

                and gesto in ETIQUETAS
            ):

                print(

                    "Gesto estable:",

                    gesto,

                    "| Estabilidad:",

                    f"{estabilidad:.0f}%"
                )

                ultimo_gesto = gesto

            cv2.imshow(
                ventana,
                pantalla
            )

            tecla = cv2.waitKey(1) & 0xFF

            if tecla in [ord("q"), 27]:

                break

            if tecla == ord("s"):

                nombre = (

                    f"{gesto}_"

                    f"{time.time_ns()}.jpg"
                )

                ruta = carpeta_pruebas / nombre

                guardado = cv2.imwrite(
                    str(ruta),
                    frame
                )

                if guardado:

                    print("Foto guardada:", ruta)

                else:

                    print("No se pudo guardar la foto")

            if cv2.getWindowProperty(

                ventana,

                cv2.WND_PROP_VISIBLE

            ) < 1:

                break

    finally:

        camara.release()

        detector.cerrar()

        cv2.destroyAllWindows()


# ==========================================
# EJECUCION PRINCIPAL
# ==========================================

if __name__ == "__main__":

    probar_camara()
