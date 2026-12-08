
import numpy as np

import detector_gestos_v5_base as base
import detector_gestos_v5_mejorado as mejorado

from collections import Counter

# ==========================================
# MEDGEST AI V5.2
# RECONOCIMIENTO GEOMETRICO COMBINADO
# ==========================================

BASE = base.BASE
ETIQUETAS = base.ETIQUETAS
NOMBRES = base.NOMBRES
CONEXIONES = base.CONEXIONES

# ==========================================
# CONSERVAR CLASES ORIGINALES
# ==========================================

ClaseOriginal = base.DetectorGestosV5

ClaseMejorada = mejorado.DetectorGestosV5

# ==========================================
# MOTOR DE REGLAS ORIGINALES
# ==========================================

class ReglasOriginales(ClaseOriginal):

    def __init__(self):

        # No cargar otro modelo de MediaPipe.

        pass

# ==========================================
# MOTOR DE REGLAS MEJORADAS
# ==========================================

class ReglasMejoradas(ClaseMejorada):

    def __init__(self):

        # No cargar otro modelo de MediaPipe.

        pass

# ==========================================
# DETECTOR COMBINADO
# ==========================================

class DetectorGestosV5(ClaseMejorada):

    def __init__(self):

        super().__init__()

        self.reglas_originales = (
            ReglasOriginales()
        )

        self.reglas_mejoradas = (
            ReglasMejoradas()
        )

        self.ultimo_metodo = ""

        self.resultado_original = ""

        self.resultado_mejorado = ""

        print("=" * 50)
        print("MEDGEST AI V5.2")
        print("Reconocimiento geometrico combinado")
        print("Reglas originales y mejoradas activas")
        print("=" * 50)

    # ======================================
    # CLASIFICACION COMBINADA
    # ======================================

    def clasificar(self, puntos, puntos_imagen):

        # Evaluar con las reglas originales.

        original, estados_originales, detalles_originales = (
            self.reglas_originales.clasificar(
                puntos,
                puntos_imagen
            )
        )

        # Evaluar con las reglas mejoradas.

        nuevo, estados_nuevos, detalles_nuevos = (
            self.reglas_mejoradas.clasificar(
                puntos,
                puntos_imagen
            )
        )

        self.resultado_original = original

        self.resultado_mejorado = nuevo

        gesto = "NO_RECONOCIDO"

        estados = estados_nuevos

        detalles = detalles_nuevos

        metodo = "Sin coincidencia"

        # ==================================
        # 1. AMBOS METODOS COINCIDEN
        # ==================================

        if (

            original == nuevo

            and original in ETIQUETAS
        ):

            gesto = original

            metodo = "Coincidencia de ambos metodos"

        # ==================================
        # 2. RESULTADOS CONTRADICTORIOS
        # ==================================

        elif (

            original in ETIQUETAS

            and nuevo in ETIQUETAS

            and original != nuevo
        ):

            gesto = "NO_RECONOCIDO"

            metodo = "Resultados contradictorios"

        # ==================================
        # 3. RECUPERAR REGLAS ORIGINALES
        # ==================================

        elif original in [

            "1_DEDO",

            "2_DEDOS",

            "PULGAR_ARRIBA"
        ]:

            gesto = original

            estados = estados_originales

            detalles = detalles_originales

            metodo = "Reglas originales V5"

        # ==================================
        # 4. PUNO Y MANO COMPLETA
        # ==================================

        elif nuevo in [

            "PUNO",

            "MANO_COMPLETA"
        ]:

            gesto = nuevo

            metodo = "Reglas mejoradas V5.1"

        # ==================================
        # 5. RESPALDO ORIGINAL
        # ==================================

        elif original in ETIQUETAS:

            gesto = original

            estados = estados_originales

            detalles = detalles_originales

            metodo = "Respaldo original V5"

        # ==================================
        # 6. RESPALDO MEJORADO
        # ==================================

        elif nuevo in ETIQUETAS:

            gesto = nuevo

            metodo = "Respaldo mejorado V5.1"

        # ==================================
        # INFORMACION DEL RECONOCIMIENTO
        # ==================================

        self.ultimo_metodo = metodo

        detalles["clasificacion"] = {

            "original": original,

            "mejorada": nuevo,

            "resultado": gesto,

            "metodo": metodo
        }

        return gesto, estados, detalles

    # ======================================
    # ANALIZAR IMAGEN
    # ======================================

    def analizar(self, imagen):

        self.resultado_original = "NO_RECONOCIDO"

        self.resultado_mejorado = "NO_RECONOCIDO"

        self.ultimo_metodo = ""

        resultado = super().analizar(imagen)

        gesto = resultado["gesto"]

        if gesto == "SIN_MANO":

            self.resultado_original = "SIN_MANO"

            self.resultado_mejorado = "SIN_MANO"

            self.ultimo_metodo = (
                "Deteccion de presencia"
            )

        resultado["gesto_original"] = (
            self.resultado_original
        )

        resultado["gesto_mejorado"] = (
            self.resultado_mejorado
        )

        resultado["metodo"] = (
            self.ultimo_metodo
        )

        if (

            gesto in ETIQUETAS

            and self.ultimo_metodo
        ):

            resultado["motivo"] = (
                self.ultimo_metodo
            )

        elif (

            gesto == "NO_RECONOCIDO"

            and self.ultimo_metodo
        ):

            resultado["motivo"] = (
                self.ultimo_metodo
            )

        return resultado

    # ======================================
    # ESTABILIDAD TEMPORAL
    # ======================================

    def estabilizar(self, gesto):

        self.historial.append(gesto)

        if len(self.historial) < 6:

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

            dominante == gesto

            and estabilidad >= 75
        ):

            if dominante == "NO_RECONOCIDO":

                return "NO_RECONOCIDO", 0.0

            return dominante, estabilidad

        return "ESPERANDO", estabilidad

    # ======================================
    # MOSTRAR INFORMACION DE AMBOS METODOS
    # ======================================

    def dibujar(self, imagen, resultado):

        salida = super().dibujar(
            imagen,
            resultado
        )

        cv2 = base.cv2

        alto, ancho = salida.shape[:2]

        cv2.rectangle(

            salida,

            (0, 0),

            (ancho, 65),

            (20, 20, 20),

            -1
        )

        original = resultado.get(

            "gesto_original",

            "NO_RECONOCIDO"
        )

        nuevo = resultado.get(

            "gesto_mejorado",

            "NO_RECONOCIDO"
        )

        cv2.putText(

            salida,

            "V5 Original: " + original,

            (10, 23),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.48,

            (255, 255, 255),

            1,

            cv2.LINE_AA
        )

        cv2.putText(

            salida,

            "V5.1 Mejorado: " + nuevo,

            (10, 48),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.48,

            (100, 230, 255),

            1,

            cv2.LINE_AA
        )

        return salida

# ==========================================
# INTERFAZ DE CAMARA
# ==========================================

def probar_camara():

    base.DetectorGestosV5 = DetectorGestosV5

    base.probar_camara()

# ==========================================
# EJECUCION PRINCIPAL
# ==========================================

if __name__ == "__main__":

    probar_camara()