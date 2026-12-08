
import numpy as np

import detector_gestos_v5_base as base

from collections import Counter


# ==========================================
# MEDGEST AI V5.1
# RECONOCIMIENTO GEOMETRICO MEJORADO
# ==========================================

BASE = base.BASE
ETIQUETAS = base.ETIQUETAS
NOMBRES = base.NOMBRES
CONEXIONES = base.CONEXIONES


class DetectorGestosV5(base.DetectorGestosV5):

    def __init__(self):

        super().__init__()

        print("=" * 50)
        print("MEDGEST AI V5.1")
        print("Clasificacion geometrica mejorada")
        print("=" * 50)

    # ======================================
    # NORMALIZAR VECTOR
    # ======================================

    @staticmethod
    def normalizar(vector):

        magnitud = np.linalg.norm(vector)

        if magnitud < 1e-8:

            return np.zeros_like(vector)

        return vector / magnitud

    # ======================================
    # MEDIR RECTITUD DE UN DEDO
    # ======================================

    def rectitud(self, puntos, indices):

        a, b, c, d = indices

        longitud = (

            self.distancia(puntos[a], puntos[b])

            + self.distancia(puntos[b], puntos[c])

            + self.distancia(puntos[c], puntos[d])
        )

        distancia_directa = self.distancia(
            puntos[a],
            puntos[d]
        )

        return distancia_directa / max(
            longitud,
            1e-8
        )

    # ======================================
    # ANALIZAR DEDOS PRINCIPALES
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

        rectitud = self.rectitud(

            puntos,

            (mcp, pip, dip, tip)
        )

        distancia_punta = self.distancia(

            puntos[tip],
            puntos[0]
        )

        distancia_pip = self.distancia(

            puntos[pip],
            puntos[0]
        )

        diferencia = (

            distancia_punta - distancia_pip

        ) / escala

        centro_palma = np.mean(

            puntos[[0, 5, 9, 13, 17]],

            axis=0
        )

        distancia_palma = self.distancia(

            puntos[tip],

            centro_palma

        ) / escala

        # Un dedo puede estar ligeramente
        # inclinado y continuar extendido.

        extendido = (

            (
                angulo_pip >= 140

                and angulo_dip >= 125

                and diferencia >= 0.07
            )

            or

            (
                rectitud >= 0.88

                and diferencia >= 0.05
            )

            or

            (
                rectitud >= 0.92

                and distancia_palma >= 0.85
            )
        )

        flexionado = (

            (
                angulo_pip <= 115

                and rectitud <= 0.85
            )

            or

            (
                rectitud <= 0.70
            )

            or

            (
                diferencia <= 0.015

                and rectitud <= 0.86
            )
        )

        if extendido and not flexionado:

            estado = "EXTENDIDO"

        elif flexionado and not extendido:

            estado = "FLEXIONADO"

        else:

            estado = "INTERMEDIO"

        return {

            "estado": estado,

            "angulo_pip": angulo_pip,

            "angulo_dip": angulo_dip,

            "rectitud": rectitud,

            "diferencia": diferencia,

            "distancia_palma": distancia_palma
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

        rectitud = self.rectitud(

            puntos,

            (1, 2, 3, 4)
        )

        separacion = self.distancia(

            puntos[4],
            puntos[5]

        ) / escala

        centro_palma = np.mean(

            puntos[[0, 5, 9, 13, 17]],

            axis=0
        )

        distancia_palma = self.distancia(

            puntos[4],

            centro_palma

        ) / escala

        extendido = (

            rectitud >= 0.82

            and angulo_ip >= 130

            and separacion >= 0.32

            and distancia_palma >= 0.45
        )

        flexionado = (

            separacion <= 0.25

            or rectitud <= 0.68

            or angulo_ip <= 105
        )

        if extendido and not flexionado:

            estado = "EXTENDIDO"

        elif flexionado and not extendido:

            estado = "FLEXIONADO"

        else:

            estado = "INTERMEDIO"

        return {

            "estado": estado,

            "angulo_mcp": angulo_mcp,

            "angulo_ip": angulo_ip,

            "rectitud": rectitud,

            "separacion": separacion,

            "distancia_palma": distancia_palma
        }

    # ======================================
    # VERIFICAR PULGAR ARRIBA
    # ======================================

    def es_pulgar_arriba(

        self,

        puntos,

        puntos_imagen,

        detalles,

        escala
    ):

        pulgar = detalles["Pulgar"]

        if pulgar["estado"] == "FLEXIONADO":

            return False

        # Orientacion del pulgar en la imagen.

        direccion = (

            puntos_imagen[4][:2]

            - puntos_imagen[2][:2]
        )

        dx = float(direccion[0])
        dy = float(direccion[1])

        apunta_arriba = (

            dy < -abs(dx) * 0.60
        )

        escala_imagen = self.distancia(

            puntos_imagen[0][:2],

            puntos_imagen[9][:2]
        )

        escala_imagen = max(
            escala_imagen,
            1e-6
        )

        # El pulgar debe sobresalir por encima
        # de los nudillos del puno.

        altura_nudillos = min(

            puntos_imagen[5][1],

            puntos_imagen[9][1],

            puntos_imagen[13][1],

            puntos_imagen[17][1]
        )

        sobresale = (

            altura_nudillos

            - puntos_imagen[4][1]

        ) / escala_imagen

        distancia_nudillos = min(

            self.distancia(

                puntos[4],

                puntos[indice]
            )

            for indice in [5, 9, 13, 17]

        ) / escala

        return (

            apunta_arriba

            and sobresale >= 0.10

            and distancia_nudillos >= 0.28

            and pulgar["rectitud"] >= 0.78
        )

    # ======================================
    # CLASIFICAR LOS SEIS GESTOS
    # ======================================

    def clasificar(self, puntos, puntos_imagen):

        escala = max(

            self.distancia(

                puntos[0],

                puntos[9]
            ),

            1e-6
        )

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

        nombres_principales = [

            "Indice",

            "Medio",

            "Anular",

            "Menique"
        ]

        articulaciones = {

            "Indice": (5, 6, 7, 8),

            "Medio": (9, 10, 11, 12),

            "Anular": (13, 14, 15, 16),

            "Menique": (17, 18, 19, 20)
        }

        # ==================================
        # SEGUNDA VALIDACION EN 2D
        # ==================================

        escala_2d = max(

            self.distancia(

                puntos_imagen[0][:2],

                puntos_imagen[9][:2]
            ),

            1e-6
        )

        puntos_2d = puntos_imagen[:, :2]

        for nombre in nombres_principales:

            datos = detalles[nombre]

            indices = articulaciones[nombre]

            datos_2d = self.analizar_dedo(

                puntos_2d,

                *indices,

                escala_2d
            )

            datos["rectitud_2d"] = (
                datos_2d["rectitud"]
            )

            # Recuperar dedos que aparecen
            # intermedios en el modelo 3D,
            # pero claramente rectos en 2D.

            if datos["estado"] == "INTERMEDIO":

                if (

                    datos_2d["estado"] == "EXTENDIDO"

                    and datos["rectitud"] >= 0.78

                    and datos["angulo_pip"] >= 125
                ):

                    datos["estado"] = "EXTENDIDO"

                elif (

                    datos_2d["estado"] == "FLEXIONADO"

                    and datos["rectitud"] <= 0.82
                ):

                    datos["estado"] = "FLEXIONADO"

        estados = {

            nombre: datos["estado"]

            for nombre, datos in detalles.items()
        }

        E = "EXTENDIDO"
        F = "FLEXIONADO"
        I = "INTERMEDIO"

        p = estados["Pulgar"]
        i = estados["Indice"]
        m = estados["Medio"]
        a = estados["Anular"]
        n = estados["Menique"]

        principales = [i, m, a, n]

        extendidos = principales.count(E)

        flexionados = principales.count(F)

        intermedios = principales.count(I)

        gesto = "NO_RECONOCIDO"

        # ==================================
        # PULGAR ARRIBA Y PUNO
        # ==================================

        if (

            flexionados == 4

            or (

                flexionados == 3

                and intermedios == 1

                and all(

                    detalles[nombre]["rectitud"] <= 0.85

                    for nombre in nombres_principales
                )
            )
        ):

            if self.es_pulgar_arriba(

                puntos,

                puntos_imagen,

                detalles,

                escala
            ):

                gesto = "PULGAR_ARRIBA"

            else:

                # Un puno puede tener el pulgar
                # apoyado sobre los otros dedos.

                centro_palma = np.mean(

                    puntos[[0, 5, 9, 13, 17]],

                    axis=0
                )

                distancia_pulgar = self.distancia(

                    puntos[4],

                    centro_palma

                ) / escala

                cerca_dedos = min(

                    self.distancia(

                        puntos[4],

                        puntos[indice]
                    )

                    for indice in [

                        5, 6, 7, 8,

                        9, 10, 11, 12,

                        13, 14, 15, 16
                    ]

                ) / escala

                if (

                    p == F

                    or cerca_dedos <= 0.42

                    or distancia_pulgar <= 0.60
                ):

                    gesto = "PUNO"

        # ==================================
        # MANO COMPLETA
        # ==================================

        elif (

            extendidos >= 3

            and flexionados == 0

            and p != F
        ):

            dedos_validos = all(

                (

                    detalles[nombre]["estado"] == E

                    or (

                        detalles[nombre]["rectitud"] >= 0.80

                        and detalles[nombre]["angulo_pip"] >= 125

                        and detalles[nombre]["rectitud_2d"] >= 0.85
                    )
                )

                for nombre in nombres_principales
            )

            pulgar_valido = (

                p == E

                or (

                    detalles["Pulgar"]["separacion"] >= 0.30

                    and detalles["Pulgar"]["rectitud"] >= 0.72
                )
            )

            if dedos_validos and pulgar_valido:

                gesto = "MANO_COMPLETA"

        # ==================================
        # UN DEDO
        # ==================================

        elif (

            i == E

            and m == F

            and a == F

            and n == F

            and p != E
        ):

            gesto = "1_DEDO"

        # ==================================
        # DOS DEDOS
        # ==================================

        elif (

            i == E

            and m == E

            and a == F

            and n == F

            and p != E
        ):

            gesto = "2_DEDOS"

        return gesto, estados, detalles

    # ======================================
    # ESTABILIDAD TEMPORAL MEJORADA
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


# ==========================================
# CONSERVAR LA INTERFAZ ANTERIOR
# ==========================================

def probar_camara():

    base.DetectorGestosV5 = DetectorGestosV5

    base.probar_camara()


# ==========================================
# EJECUCION PRINCIPAL
# ==========================================

if __name__ == "__main__":

    probar_camara()
