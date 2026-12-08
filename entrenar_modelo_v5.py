
import os

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import time
import json
import csv
from pathlib import Path
from collections import Counter

import cv2
import numpy as np
import tensorflow as tf

from tensorflow import keras
from tensorflow.keras import layers

from detector_gestos_v5 import DetectorGestosV5


# ==========================================
# CONFIGURACION GENERAL
# ==========================================

BASE = Path(__file__).resolve().parent

DATASET = BASE / (
    "dataset_v5_depurado_20261203_002419_504365"
)

RUTA_MODELO = BASE / "modelo_gestos_v5.keras"
RUTA_ETIQUETAS = BASE / "etiquetas_v5.json"
RUTA_HISTORIAL = BASE / "historial_entrenamiento_v5.csv"
RUTA_RESULTADOS = BASE / "resultados_modelo_v5.json"
RUTA_REPORTE = BASE / "reporte_entrenamiento_v5.txt"

ETIQUETAS = [
    "1_DEDO",
    "2_DEDOS",
    "MANO_COMPLETA",
    "PULGAR_ARRIBA",
    "PUNO",
    "SIN_MANO"
]

TAMANO = 128
LOTE = 32
EPOCAS = 30
SEMILLA = 42

EXTENSIONES = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp"
}


# ==========================================
# LECTURA DE FOTOGRAFIAS
# ==========================================

def leer_imagen(ruta):

    datos = np.fromfile(
        str(ruta),
        dtype=np.uint8
    )

    imagen = cv2.imdecode(
        datos,
        cv2.IMREAD_COLOR
    )

    return imagen


# ==========================================
# PREPROCESAMIENTO V5
# ==========================================

def procesar_imagen(
    imagen,
    detector,
    resultado=None
):

    if imagen is None or imagen.size == 0:

        raise ValueError("Imagen invalida.")

    if resultado is None:

        resultado = detector.analizar(imagen)

    alto, ancho = imagen.shape[:2]

    puntos = resultado.get("puntos")

    recorte = imagen.copy()
    mano_localizada = False

    if puntos is not None:

        puntos = np.asarray(
            puntos,
            dtype=np.float32
        )

        if (
            puntos.ndim == 2
            and puntos.shape[0] >= 21
            and puntos.shape[1] >= 2
            and np.isfinite(puntos[:, :2]).all()
        ):

            coordenadas = puntos[:, :2]

            x1 = float(
                np.min(coordenadas[:, 0])
            )

            y1 = float(
                np.min(coordenadas[:, 1])
            )

            x2 = float(
                np.max(coordenadas[:, 0])
            )

            y2 = float(
                np.max(coordenadas[:, 1])
            )

            ancho_mano = x2 - x1
            alto_mano = y2 - y1

            lado = max(
                ancho_mano,
                alto_mano
            )

            if lado >= 15:

                centro_x = (x1 + x2) / 2
                centro_y = (y1 + y2) / 2

                # Margen para conservar dedos y palma
                lado *= 1.45

                izquierda = max(
                    0,
                    int(centro_x - lado / 2)
                )

                derecha = min(
                    ancho,
                    int(centro_x + lado / 2)
                )

                arriba = max(
                    0,
                    int(centro_y - lado / 2)
                )

                abajo = min(
                    alto,
                    int(centro_y + lado / 2)
                )

                candidato = imagen[
                    arriba:abajo,
                    izquierda:derecha
                ]

                if candidato.size > 0:

                    recorte = candidato.copy()
                    mano_localizada = True

    # Si MediaPipe no localiza una mano,
    # conservamos la fotografia original.
    # No utilizamos la etiqueta para decidir el recorte.

    h, w = recorte.shape[:2]

    escala = min(
        TAMANO / w,
        TAMANO / h
    )

    nuevo_ancho = max(
        1,
        min(TAMANO, int(round(w * escala)))
    )

    nuevo_alto = max(
        1,
        min(TAMANO, int(round(h * escala)))
    )

    interpolacion = (
        cv2.INTER_AREA
        if escala < 1
        else cv2.INTER_LINEAR
    )

    redimensionada = cv2.resize(
        recorte,
        (nuevo_ancho, nuevo_alto),
        interpolation=interpolacion
    )

    # Mejora moderada del contraste
    # conservando la informacion de color.

    lab = cv2.cvtColor(
        redimensionada,
        cv2.COLOR_BGR2LAB
    )

    l, a, b = cv2.split(lab)

    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )

    l = clahe.apply(l)

    mejorada = cv2.cvtColor(
        cv2.merge((l, a, b)),
        cv2.COLOR_LAB2BGR
    )

    # Centrar sin deformar la mano.

    salida = np.full(
        (TAMANO, TAMANO, 3),
        114,
        dtype=np.uint8
    )

    x = (TAMANO - nuevo_ancho) // 2
    y = (TAMANO - nuevo_alto) // 2

    salida[
        y:y + nuevo_alto,
        x:x + nuevo_ancho
    ] = mejorada

    salida = cv2.cvtColor(
        salida,
        cv2.COLOR_BGR2RGB
    )

    return salida, mano_localizada


# ==========================================
# LOCALIZAR ARCHIVOS
# ==========================================

def obtener_archivos(conjunto):

    archivos = []

    for indice, etiqueta in enumerate(ETIQUETAS):

        carpeta = DATASET / conjunto / etiqueta

        if not carpeta.exists():
            continue

        for ruta in sorted(carpeta.iterdir()):

            if (
                ruta.is_file()
                and ruta.suffix.lower() in EXTENSIONES
            ):

                archivos.append(
                    (ruta, indice)
                )

    return archivos


# ==========================================
# CARGAR Y PROCESAR DATASET
# ==========================================

def cargar_conjunto(conjunto, detector):

    archivos = obtener_archivos(conjunto)

    imagenes = []
    etiquetas = []

    estadisticas = {
        "archivos_encontrados": len(archivos),
        "procesadas": 0,
        "con_recorte": 0,
        "sin_recorte": 0,
        "errores": [],
        "por_categoria": {}
    }

    conteo = Counter()

    inicio = time.perf_counter()

    print("\n" + "=" * 60)
    print("PROCESANDO:", conjunto.upper())
    print("Fotografias:", len(archivos))
    print("=" * 60)

    for numero, (ruta, indice) in enumerate(
        archivos,
        start=1
    ):

        try:

            imagen = leer_imagen(ruta)

            if imagen is None:

                raise ValueError(
                    "No se pudo leer la imagen."
                )

            procesada, localizada = procesar_imagen(
                imagen,
                detector
            )

            imagenes.append(procesada)
            etiquetas.append(indice)

            conteo[ETIQUETAS[indice]] += 1

            estadisticas["procesadas"] += 1

            if localizada:

                estadisticas["con_recorte"] += 1

            else:

                estadisticas["sin_recorte"] += 1

        except Exception as error:

            estadisticas["errores"].append({
                "archivo": str(ruta),
                "error": str(error)
            })

        if numero % 25 == 0 or numero == len(archivos):

            transcurrido = (
                time.perf_counter() - inicio
            )

            promedio = transcurrido / numero

            restante = (
                len(archivos) - numero
            ) * promedio

            porcentaje = (
                numero / len(archivos)
            ) * 100

            print(
                f"\r{numero}/{len(archivos)} "
                f"| {porcentaje:6.2f}% "
                f"| Tiempo: {transcurrido:.1f}s "
                f"| Restante: {restante:.1f}s",
                end="",
                flush=True
            )

    print()

    estadisticas["por_categoria"] = {
        etiqueta: int(conteo[etiqueta])
        for etiqueta in ETIQUETAS
    }

    estadisticas["tiempo_segundos"] = round(
        time.perf_counter() - inicio,
        2
    )

    print("\nDistribucion procesada:")

    for etiqueta in ETIQUETAS:

        print(
            f"  {etiqueta}: {conteo[etiqueta]}"
        )

    print(
        "Con recorte:",
        estadisticas["con_recorte"]
    )

    print(
        "Sin recorte:",
        estadisticas["sin_recorte"]
    )

    print(
        "Errores:",
        len(estadisticas["errores"])
    )

    if not imagenes:

        raise ValueError(
            f"No hay imagenes validas en {conjunto}."
        )

    x = np.asarray(
        imagenes,
        dtype=np.uint8
    )

    y = np.asarray(
        etiquetas,
        dtype=np.int32
    )

    return x, y, estadisticas


# ==========================================
# AUMENTO DE DATOS
# ==========================================

def crear_aumento():

    return keras.Sequential([

        layers.RandomRotation(
            0.06,
            fill_mode="nearest"
        ),

        layers.RandomTranslation(
            height_factor=0.08,
            width_factor=0.08,
            fill_mode="nearest"
        ),

        layers.RandomZoom(
            height_factor=0.12,
            width_factor=0.12,
            fill_mode="nearest"
        ),

        layers.RandomContrast(
            0.20
        ),

        layers.RandomBrightness(
            0.15,
            value_range=(0, 255)
        )

    ], name="aumento_datos_v5")


# ==========================================
# ARQUITECTURA CNN V5
# ==========================================

def crear_modelo():

    entrada = keras.Input(
        shape=(TAMANO, TAMANO, 3),
        name="imagen_rgb"
    )

    x = crear_aumento()(entrada)

    x = layers.Rescaling(
        1.0 / 255
    )(x)

    for filtros in [32, 64, 96, 128]:

        x = layers.Conv2D(
            filtros,
            3,
            padding="same",
            use_bias=False
        )(x)

        x = layers.BatchNormalization()(x)

        x = layers.Activation("relu")(x)

        x = layers.Conv2D(
            filtros,
            3,
            padding="same",
            use_bias=False
        )(x)

        x = layers.BatchNormalization()(x)

        x = layers.Activation("relu")(x)

        x = layers.MaxPooling2D(
            pool_size=2
        )(x)

        x = layers.Dropout(0.15)(x)

    x = layers.GlobalAveragePooling2D()(x)

    x = layers.Dense(
        128,
        activation="relu",
        kernel_regularizer=keras.regularizers.l2(
            0.0001
        )
    )(x)

    x = layers.Dropout(0.35)(x)

    salida = layers.Dense(
        len(ETIQUETAS),
        activation="softmax",
        name="probabilidades"
    )(x)

    modelo = keras.Model(
        entrada,
        salida,
        name="MEDGEST_CNN_V5"
    )

    modelo.compile(

        optimizer=keras.optimizers.Adam(
            learning_rate=0.001
        ),

        loss="sparse_categorical_crossentropy",

        metrics=["accuracy"]

    )

    return modelo


# ==========================================
# CREAR LOTES
# ==========================================

def crear_lotes(x, y, entrenamiento=False):

    datos = tf.data.Dataset.from_tensor_slices(
        (x, y)
    )

    if entrenamiento:

        datos = datos.shuffle(
            len(x),
            seed=SEMILLA,
            reshuffle_each_iteration=True
        )

    datos = datos.batch(LOTE)

    datos = datos.prefetch(
        tf.data.AUTOTUNE
    )

    return datos


# ==========================================
# PROGRESO POR EPOCA
# ==========================================

class ProgresoEntrenamiento(
    keras.callbacks.Callback
):

    def on_train_begin(self, logs=None):

        self.inicio = time.perf_counter()

    def on_epoch_begin(self, epoch, logs=None):

        self.inicio_epoca = time.perf_counter()

    def on_epoch_end(self, epoch, logs=None):

        logs = logs or {}

        duracion = (
            time.perf_counter()
            - self.inicio_epoca
        )

        total = (
            time.perf_counter()
            - self.inicio
        )

        print("\n" + "-" * 60)

        print(
            f"EPOCA {epoch + 1}/{EPOCAS}"
        )

        print(
            "Exactitud entrenamiento: "
            f"{logs.get('accuracy', 0) * 100:.2f}%"
        )

        print(
            "Exactitud validacion: "
            f"{logs.get('val_accuracy', 0) * 100:.2f}%"
        )

        print(
            "Perdida entrenamiento: "
            f"{logs.get('loss', 0):.4f}"
        )

        print(
            "Perdida validacion: "
            f"{logs.get('val_loss', 0):.4f}"
        )

        print(
            f"Tiempo de epoca: {duracion:.1f}s"
        )

        print(
            f"Tiempo acumulado: {total:.1f}s"
        )

        print("-" * 60)


# ==========================================
# EVALUACION POR CATEGORIA
# ==========================================

def evaluar_categorias(modelo, x, y):

    probabilidades = modelo.predict(
        x,
        batch_size=LOTE,
        verbose=0
    )

    predicciones = np.argmax(
        probabilidades,
        axis=1
    )

    confianza = np.max(
        probabilidades,
        axis=1
    )

    matriz = tf.math.confusion_matrix(
        y,
        predicciones,
        num_classes=len(ETIQUETAS)
    ).numpy()

    resultados = {}

    for indice, etiqueta in enumerate(ETIQUETAS):

        total = int(
            np.sum(y == indice)
        )

        correctas = int(
            np.sum(
                (y == indice)
                & (predicciones == indice)
            )
        )

        exactitud = (
            correctas / total * 100
            if total > 0
            else 0
        )

        resultados[etiqueta] = {
            "total": total,
            "correctas": correctas,
            "incorrectas": total - correctas,
            "exactitud_porcentaje": round(
                exactitud,
                2
            )
        }

    aceptadas = confianza >= 0.70

    total_aceptadas = int(
        np.sum(aceptadas)
    )

    correctas_aceptadas = int(
        np.sum(
            aceptadas
            & (predicciones == y)
        )
    )

    umbral = {
        "umbral_porcentaje": 70,
        "aceptadas": total_aceptadas,
        "rechazadas": int(
            len(y) - total_aceptadas
        ),
        "cobertura_porcentaje": round(
            total_aceptadas / len(y) * 100,
            2
        ),
        "correctas_aceptadas": correctas_aceptadas,
        "incorrectas_aceptadas": (
            total_aceptadas
            - correctas_aceptadas
        ),
        "exactitud_aceptadas_porcentaje": (
            round(
                correctas_aceptadas
                / total_aceptadas * 100,
                2
            )
            if total_aceptadas > 0
            else None
        )
    }

    return resultados, matriz.tolist(), umbral


# ==========================================
# ENTRENAMIENTO PRINCIPAL
# ==========================================

def main():

    inicio_total = time.perf_counter()

    keras.utils.set_random_seed(
        SEMILLA
    )

    print("=" * 60)
    print("MEDGEST AI | ENTRENAMIENTO CNN V5")
    print("=" * 60)

    print("TensorFlow:", tf.__version__)
    print("OpenCV:", cv2.__version__)
    print("Dataset:", DATASET)
    print("Modelo de salida:", RUTA_MODELO)

    if not DATASET.exists():

        raise FileNotFoundError(
            f"No existe el dataset:\n{DATASET}"
        )

    if RUTA_MODELO.exists():

        raise FileExistsError(
            "Ya existe modelo_gestos_v5.keras. "
            "Renombralo como respaldo antes "
            "de realizar otro entrenamiento."
        )

    # Comprobar que existan las seis categorias.

    for conjunto in [
        "entrenamiento",
        "validacion"
    ]:

        for etiqueta in ETIQUETAS:

            carpeta = DATASET / conjunto / etiqueta

            if not carpeta.exists():

                raise FileNotFoundError(
                    str(carpeta)
                )

    # --------------------------------------
    # PROCESAMIENTO
    # --------------------------------------

    print("\nCargando MediaPipe...")

    detector = DetectorGestosV5()

    try:

        x_train, y_train, info_train = (
            cargar_conjunto(
                "entrenamiento",
                detector
            )
        )

        x_val, y_val, info_val = (
            cargar_conjunto(
                "validacion",
                detector
            )
        )

    finally:

        detector.cerrar()

    if len(np.unique(y_train)) != len(ETIQUETAS):

        raise ValueError(
            "Faltan categorias en entrenamiento."
        )

    if len(np.unique(y_val)) != len(ETIQUETAS):

        raise ValueError(
            "Faltan categorias en validacion."
        )

    if (
        info_train["errores"]
        or info_val["errores"]
    ):

        errores = (
            info_train["errores"]
            + info_val["errores"]
        )

        ruta_errores = (
            BASE / "errores_procesamiento_v5.json"
        )

        ruta_errores.write_text(
            json.dumps(
                errores,
                indent=4,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        raise RuntimeError(
            "Se encontraron errores de procesamiento. "
            f"Consulta {ruta_errores.name}."
        )

    print("\n" + "=" * 60)
    print("DATASET PREPARADO")
    print("=" * 60)

    print("Entrenamiento:", len(x_train))
    print("Validacion:", len(x_val))
    print("Forma entrenamiento:", x_train.shape)
    print("Forma validacion:", x_val.shape)

    train = crear_lotes(
        x_train,
        y_train,
        entrenamiento=True
    )

    val = crear_lotes(
        x_val,
        y_val
    )

    # --------------------------------------
    # CREAR RED NEURONAL
    # --------------------------------------

    modelo = crear_modelo()

    modelo.summary()

    parametros = modelo.count_params()

    print("\nParametros:", parametros)

    # --------------------------------------
    # CALLBACKS
    # --------------------------------------

    callbacks = [

        keras.callbacks.ModelCheckpoint(

            filepath=str(RUTA_MODELO),

            monitor="val_accuracy",

            mode="max",

            save_best_only=True,

            verbose=1
        ),

        keras.callbacks.EarlyStopping(

            monitor="val_accuracy",

            mode="max",

            patience=8,

            restore_best_weights=True,

            verbose=1
        ),

        keras.callbacks.ReduceLROnPlateau(

            monitor="val_loss",

            factor=0.5,

            patience=3,

            min_lr=0.00001,

            verbose=1
        ),

        keras.callbacks.CSVLogger(

            str(RUTA_HISTORIAL),

            append=False
        ),

        keras.callbacks.TerminateOnNaN(),

        ProgresoEntrenamiento()

    ]

    RUTA_ETIQUETAS.write_text(

        json.dumps(
            ETIQUETAS,
            indent=4
        ),

        encoding="utf-8"
    )

    # --------------------------------------
    # ENTRENAR
    # --------------------------------------

    print("\n" + "=" * 60)
    print("INICIANDO ENTRENAMIENTO CNN V5")
    print("=" * 60)

    inicio_entrenamiento = time.perf_counter()

    historial = modelo.fit(

        train,

        validation_data=val,

        epochs=EPOCAS,

        callbacks=callbacks,

        verbose=1

    )

    tiempo_entrenamiento = (
        time.perf_counter()
        - inicio_entrenamiento
    )

    # --------------------------------------
    # RECUPERAR EL MEJOR MODELO
    # --------------------------------------

    print("\nCargando el mejor modelo guardado...")

    mejor_modelo = keras.models.load_model(
        RUTA_MODELO
    )

    perdida, exactitud = mejor_modelo.evaluate(
        val,
        verbose=0
    )

    resultados_clases, matriz, umbral = (
        evaluar_categorias(
            mejor_modelo,
            x_val,
            y_val
        )
    )

    valores_validacion = historial.history[
        "val_accuracy"
    ]

    mejor_epoca = int(
        np.argmax(valores_validacion)
    ) + 1

    tiempo_total = (
        time.perf_counter()
        - inicio_total
    )

    # --------------------------------------
    # GUARDAR RESULTADOS
    # --------------------------------------

    resultados = {

        "modelo": "MEDGEST CNN V5",

        "dataset": str(DATASET),

        "imagenes_entrenamiento": len(x_train),

        "imagenes_validacion": len(x_val),

        "imagenes_prueba_evaluadas": 0,

        "parametros": int(parametros),

        "epocas_realizadas": len(
            valores_validacion
        ),

        "mejor_epoca": mejor_epoca,

        "exactitud_validacion_porcentaje": round(
            float(exactitud) * 100,
            2
        ),

        "perdida_validacion": round(
            float(perdida),
            4
        ),

        "tiempo_entrenamiento_segundos": round(
            tiempo_entrenamiento,
            2
        ),

        "tiempo_total_segundos": round(
            tiempo_total,
            2
        ),

        "procesamiento_entrenamiento": info_train,

        "procesamiento_validacion": info_val,

        "resultados_por_categoria": resultados_clases,

        "matriz_confusion_validacion": matriz,

        "evaluacion_umbral_70": umbral,

        "etiquetas": ETIQUETAS

    }

    RUTA_RESULTADOS.write_text(

        json.dumps(
            resultados,
            indent=4,
            ensure_ascii=False
        ),

        encoding="utf-8"
    )

    # --------------------------------------
    # REPORTE FINAL
    # --------------------------------------

    lineas = [

        "MEDGEST AI - RESULTADOS CNN V5",

        "=" * 60,

        f"Entrenamiento: {len(x_train)}",

        f"Validacion: {len(x_val)}",

        "Prueba independiente: PENDIENTE",

        f"Parametros: {parametros}",

        f"Epocas: {len(valores_validacion)}",

        f"Mejor epoca: {mejor_epoca}",

        (
            "Exactitud de validacion: "
            f"{exactitud * 100:.2f}%"
        ),

        f"Perdida de validacion: {perdida:.4f}",

        (
            "Tiempo de entrenamiento: "
            f"{tiempo_entrenamiento:.2f} segundos"
        ),

        (
            "Tiempo total: "
            f"{tiempo_total:.2f} segundos"
        ),

        "",

        "RESULTADOS POR CATEGORIA",

        "-" * 60

    ]

    for etiqueta, datos in resultados_clases.items():

        lineas.append(

            f"{etiqueta}: "

            f"{datos['correctas']}/"

            f"{datos['total']} - "

            f"{datos['exactitud_porcentaje']:.2f}%"

        )

    lineas.extend([

        "",

        "EVALUACION DEL UMBRAL DEL 70%",

        f"Aceptadas: {umbral['aceptadas']}",

        f"Rechazadas: {umbral['rechazadas']}",

        (
            "Correctas aceptadas: "
            f"{umbral['correctas_aceptadas']}"
        ),

        (
            "Incorrectas aceptadas: "
            f"{umbral['incorrectas_aceptadas']}"
        ),

        (
            "Cobertura: "
            f"{umbral['cobertura_porcentaje']}%"
        ),

        "",

        "MATRIZ DE CONFUSION",

        "Filas: etiquetas reales",

        "Columnas: predicciones",

        str(ETIQUETAS)

    ])

    for fila in matriz:

        lineas.append(str(fila))

    lineas.extend([

        "",

        f"Modelo guardado: {RUTA_MODELO.name}",

        f"Etiquetas: {RUTA_ETIQUETAS.name}",

        f"Historial: {RUTA_HISTORIAL.name}",

        f"Resultados: {RUTA_RESULTADOS.name}",

        "",

        "ENTRENAMIENTO FINALIZADO"

    ])

    reporte = "\n".join(lineas)

    RUTA_REPORTE.write_text(
        reporte,
        encoding="utf-8"
    )

    print("\n")
    print(reporte)


if __name__ == "__main__":

    main()
