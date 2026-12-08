
import time
import cv2
import numpy as np

from collections import Counter

import detector_gestos_v5_base as base

import detector_gestos_v5_combinado as combinado

# ==========================================
# MEDGEST AI V5.3
# RECONOCIMIENTO OPTIMIZADO
# ==========================================

BASE = base.BASE
ETIQUETAS = base.ETIQUETAS
NOMBRES = base.NOMBRES
CONEXIONES = base.CONEXIONES

# Resolucion interna de reconocimiento.
# La imagen mostrada conserva su resolucion.

ANCHO_ANALISIS = 480

class DetectorGestosV5(
    combinado.DetectorGestosV5
):

    def __init__(self):

        super().__init__()

        self.inicio_dos_dedos = None

        self.frames_dos_dedos = 0

        print("=" * 50)
        print("MEDGEST AI V5.3")
        print("Reconocimiento de dos dedos optimizado")
        print("Reglas restantes conservadas")
        print("=" * 50)

    # ======================================
    # VALIDACION ESPECIFICA DE DOS DEDOS
    # ======================================

    def validar_dos_dedos(
        self,
        puntos,
        puntos_imagen
    ):

        escala = max(

            self.distancia(
                puntos[0],
                puntos[9]
            ),

            1e-6
        )

        escala_2d = max(

            self.distancia(
                puntos_imagen[0][:2],
                puntos_imagen[9][:2]
            ),

            1e-6
        )

        articulaciones = {

            "Indice": (5, 6, 7, 8),

            "Medio": (9, 10, 11, 12),

            "Anular": (13, 14, 15, 16),

            "Menique": (17, 18, 19, 20)
        }

        detalles = {}

        for nombre, indices in articulaciones.items():

            mcp, pip, dip, tip = indices

            angulo_pip = self.angulo(

                puntos[mcp],

                puntos[pip],

                puntos[dip]
            )

            rectitud = self.rectitud(

                puntos,

                indices
            )

            rectitud_2d = self.rectitud(

                puntos_imagen[:, :2],

                indices
            )

            diferencia = (

                self.distancia(
                    puntos[tip],
                    puntos[0]
                )

                - self.distancia(
                    puntos[pip],
                    puntos[0]
                )

            ) / escala

            diferencia_2d = (

                self.distancia(
                    puntos_imagen[tip][:2],
                    puntos_imagen[0][:2]
                )

                - self.distancia(
                    puntos_imagen[pip][:2],
                    puntos_imagen[0][:2]
                )

            ) / escala_2d

            extendido = (

                (

                    rectitud >= 0.83

                    and angulo_pip >= 130

                    and diferencia >= 0.05
                )

                or

                (

                    rectitud_2d >= 0.91

                    and diferencia_2d >= 0.10

                    and angulo_pip >= 115
                )
            )

            flexionado = (

                rectitud <= 0.72

                or

                (

                    angulo_pip <= 120

                    and rectitud <= 0.86
                )

                or

                (

                    diferencia <= 0.02

                    and rectitud <= 0.83
                )
            )

            detalles[nombre] = {

                "extendido": (
                    extendido and not flexionado
                ),

                "flexionado": (
                    flexionado and not extendido
                ),

                "rectitud": rectitud,

                "rectitud_2d": rectitud_2d,

                "angulo_pip": angulo_pip,

                "diferencia": diferencia
            }

        indice = detalles["Indice"]

        medio = detalles["Medio"]

        anular = detalles["Anular"]

        menique = detalles["Menique"]

        # Comprobar que el pulgar se encuentra
        # recogido o cerca de los dedos cerrados.

        pulgar = self.analizar_pulgar(
            puntos,
            escala
        )

        distancia_pulgar = min(

            self.distancia(

                puntos[4],

                puntos[indice]
            )

            for indice in [

                6, 7, 8,

                10, 11, 12,

                13, 14, 15, 16,

                17, 18, 19, 20
            ]

        ) / escala

        pulgar_valido = (

            pulgar["estado"] != "EXTENDIDO"

            or distancia_pulgar <= 0.32
        )

        valido = (

            indice["extendido"]

            and medio["extendido"]

            and anular["flexionado"]

            and menique["flexionado"]

            and pulgar_valido
        )

        return valido, detalles

    # ======================================
    # CLASIFICACION PRINCIPAL
    # ======================================

    def clasificar(
        self,
        puntos,
        puntos_imagen
    ):

        # Mantener toda la clasificacion
        # de la version V5.2.

        gesto, estados, detalles = (

            super().clasificar(

                puntos,

                puntos_imagen
            )
        )

        # No modificar los gestos que ya
        # fueron reconocidos correctamente.

        if gesto in ETIQUETAS:

            return gesto, estados, detalles

        # Si existe una contradiccion entre
        # dos gestos conocidos, no forzar
        # una respuesta.

        original = self.resultado_original

        mejorado = self.resultado_mejorado

        if (

            original in ETIQUETAS

            and mejorado in ETIQUETAS

            and original != mejorado
        ):

            return gesto, estados, detalles

        # Aplicar la validacion adicional
        # exclusivamente a DOS DEDOS.

        valido, datos_dos = (

            self.validar_dos_dedos(

                puntos,

                puntos_imagen
            )
        )

        if valido:

            gesto = "2_DEDOS"

            estados["Indice"] = "EXTENDIDO"

            estados["Medio"] = "EXTENDIDO"

            estados["Anular"] = "FLEXIONADO"

            estados["Menique"] = "FLEXIONADO"

            self.ultimo_metodo = (

                "Validacion especializada V5.3"
            )

            detalles["validacion_dos_dedos"] = (
                datos_dos
            )

            detalles["clasificacion"] = {

                "original": original,

                "mejorada": mejorado,

                "resultado": gesto,

                "metodo": self.ultimo_metodo
            }

        return gesto, estados, detalles

    # ======================================
    # OPTIMIZACION DEL PROCESAMIENTO
    # ======================================

    def analizar(self, imagen):

        inicio = time.perf_counter()

        if imagen is None or imagen.size == 0:

            raise ValueError("Imagen invalida")

        alto, ancho = imagen.shape[:2]

        if ancho > ANCHO_ANALISIS:

            factor = ANCHO_ANALISIS / ancho

            nuevo_ancho = ANCHO_ANALISIS

            nuevo_alto = max(

                1,

                int(alto * factor)
            )

            reducida = cv2.resize(

                imagen,

                (nuevo_ancho, nuevo_alto),

                interpolation=cv2.INTER_AREA
            )

            resultado = super().analizar(
                reducida
            )

            # Recuperar las coordenadas de
            # la imagen original.

            escala_x = ancho / nuevo_ancho

            escala_y = alto / nuevo_alto

            resultado["puntos"] = [

                (

                    int(x * escala_x),

                    int(y * escala_y)
                )

                for x, y in resultado["puntos"]
            ]

        else:

            resultado = super().analizar(
                imagen
            )

        resultado["tiempo_ms"] = (

            time.perf_counter() - inicio

        ) * 1000

        return resultado

    # ======================================
    # ESTABILIDAD TEMPORAL
    # ======================================

    def estabilizar(self, gesto):

        # Estabilidad original para todos
        # los gestos.

        estable, porcentaje = (

            super().estabilizar(gesto)
        )

        # Reiniciar la validacion especial
        # cuando cambia el gesto.

        if gesto != "2_DEDOS":

            self.inicio_dos_dedos = None

            self.frames_dos_dedos = 0

            return estable, porcentaje

        ahora = time.monotonic()

        if self.inicio_dos_dedos is None:

            self.inicio_dos_dedos = ahora

            self.frames_dos_dedos = 1

        else:

            self.frames_dos_dedos += 1

        duracion = (

            ahora - self.inicio_dos_dedos
        )

        # Si DOS DEDOS se mantiene durante
        # varios fotogramas consecutivos,
        # permitir una respuesta mas rapida.

        if (

            self.frames_dos_dedos >= 3

            and duracion >= 0.30
        ):

            ultimos = list(self.historial)[-5:]

            coincidencias = ultimos.count(
                "2_DEDOS"
            )

            estabilidad = (

                coincidencias / len(ultimos)

            ) * 100

            if estabilidad >= 60:

                return "2_DEDOS", estabilidad

        return estable, porcentaje

    # ======================================
    # INFORMACION VISUAL
    # ======================================

    def dibujar(self, imagen, resultado):

        salida = super().dibujar(

            imagen,

            resultado
        )

        alto, ancho = salida.shape[:2]

        cv2.rectangle(

            salida,

            (0, alto - 28),

            (ancho, alto),

            (20, 20, 20),

            -1
        )

        cv2.putText(

            salida,

            "V5.3 | " + resultado.get(

                "gesto",

                "NO_RECONOCIDO"
            ),

            (10, alto - 9),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.48,

            (100, 230, 255),

            1,

            cv2.LINE_AA
        )

        return salida

# ==========================================
# CONSERVAR INTERFAZ DE CAMARA
# ==========================================

def probar_camara():

    base.DetectorGestosV5 = DetectorGestosV5

    base.probar_camara()

# ==========================================
# EJECUCION PRINCIPAL
# ==========================================

if __name__ == "__main__":

    probar_camara()