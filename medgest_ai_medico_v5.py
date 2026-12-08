
import tkinter as tk

from tkinter import filedialog, messagebox
from pathlib import Path

import json
import time
import cv2
import numpy as np

from PIL import Image

from medgest_ai_final import MedgestAIValidado

from medgest_ai_gestual import (
    PREGUNTAS,
    ETIQUETAS,
    NOMBRES_GESTOS,
    FONDO,
    PANEL,
    VERDE_CLARO,
    BLANCO,
    GRIS,
    ROJO,
    AMARILLO,
    RUTA_DB,
    fecha_actual
)

# ==========================================================
# CONFIGURACION MEDGEST AI V5
# ==========================================================

BASE = Path(__file__).resolve().parent

RUTA_MODELO = BASE / "modelo_gestos_v5.keras"

RUTA_ETIQUETAS = BASE / "etiquetas_v5.json"

CARPETA_FOTOS = BASE / "fotografias_demo_v5"

CONFIANZA_ALTA = 80.0

CONFIANZA_MINIMA = 80.0

# ==========================================================
# SISTEMA MEDICO V5
# ==========================================================

class MedgestAIMedicoV5(MedgestAIValidado):

    def __init__(self, root):

        super().__init__(root)

        self.root.title(
            "MEDGEST AI V5 | Sistema medico gestual"
        )

        self.root.geometry("1320x780")

        self.root.minsize(1100, 680)

        self.detector_v5 = None

    # ======================================================
    # ACTUALIZAR TEXTOS DE LA INTERFAZ
    # ======================================================

    def actualizar_textos_v5(self, widget):

        for hijo in widget.winfo_children():

            try:

                texto = str(hijo.cget("text"))

                nuevo = texto.replace(
                    "CNN V4",
                    "CNN V5"
                ).replace(
                    "MEDGEST AI V4",
                    "MEDGEST AI V5"
                )

                if "50%" in nuevo or "70%" in nuevo:

                    if (
                        "confianza" in nuevo.lower()
                        or "gesto" in nuevo.lower()
                    ):

                        nuevo = (
                            "Confianza minima requerida: 80%"
                        )

                if nuevo != texto:

                    hijo.configure(text=nuevo)

            except tk.TclError:

                pass

            self.actualizar_textos_v5(hijo)

    # ======================================================
    # PANTALLA DE PREGUNTAS
    # ======================================================

    def mostrar_pregunta(self):

        super().mostrar_pregunta()

        self.actualizar_textos_v5(
            self.contenido
        )

        # Eliminar selector de fotografias DEMO.

        selector = getattr(
            self,
            "gesto_demo",
            None
        )

        if selector is not None:

            selector.master.pack_forget()

        # Cambiar nombres de las vistas procesadas.

        for widget, titulo in [

            (
                self.preview_silueta,
                "MediaPipe"
            ),

            (
                self.preview_gris,
                "Entrada CNN"
            )

        ]:

            for hijo in widget.master.winfo_children():

                if (
                    isinstance(hijo, tk.Label)
                    and hijo is not widget
                ):

                    hijo.configure(text=titulo)

        self.estado_modelo.configure(

            text="CNN V5 + MediaPipe V5.3",

            fg=VERDE_CLARO

        )

        self.resultado_geometrico = self.texto(

            self.estado_ia.master,

            "MediaPipe: Esperando analisis",

            10,

            VERDE_CLARO

        )

        self.resultado_geometrico.pack(

            anchor="w",

            before=self.estado_ia,

            pady=3

        )

        self.estado_ia.configure(

            text=(
                "Carga una fotografia. "
                "Se requiere confianza minima del 80% "
                "y coincidencia entre ambos metodos."
            ),

            fg=GRIS

        )

        self.boton_aplicar.configure(

            text="CONFIRMAR GESTO",

            state="disabled"

        )

    # ======================================================
    # GUIA DE SENAS
    # ======================================================

    def actualizar_guia_final(self, widget):

        super().actualizar_guia_final(widget)

        self.corregir_guia_v5(widget)

    def corregir_guia_v5(self, widget):

        for hijo in widget.winfo_children():

            try:

                texto = str(hijo.cget("text"))

                lineas = texto.splitlines()

                nuevas = []

                for linea in lineas:

                    normal = linea.upper()

                    if (
                        "SIN MANO" in normal
                        or "SIN_MANO" in normal
                    ) and (
                        "AVANZ" in normal
                        or "SIGUIENTE" in normal
                    ):

                        nuevas.append(
                            "SIN MANO: Sistema en espera"
                        )

                    else:

                        nuevas.append(linea)

                nuevo = "\n".join(nuevas)

                if nuevo != texto:

                    hijo.configure(text=nuevo)

            except tk.TclError:

                pass

            self.corregir_guia_v5(hijo)

    # ======================================================
    # CARGAR FOTOGRAFIAS V5
    # ======================================================

    def cargar_fotografia(self):

        if self.analizando:

            messagebox.showinfo(

                "Analisis en proceso",

                "Espera a que termine el analisis."

            )

            return

        carpeta = (

            CARPETA_FOTOS

            if CARPETA_FOTOS.exists()

            else BASE

        )

        ruta = filedialog.askopenfilename(

            title="Seleccionar fotografia MEDGEST AI V5",

            initialdir=str(carpeta),

            filetypes=[

                (
                    "Fotografias",
                    "*.jpg *.jpeg *.png *.webp *.bmp"
                ),

                ("Todos los archivos", "*.*")

            ]

        )

        if ruta:

            self.abrir_imagen(Path(ruta))

    def cargar_demo(self):

        self.cargar_fotografia()

    def abrir_imagen(self, ruta):

        if self.analizando:

            return

        super().abrir_imagen(ruta)

        if hasattr(self, "resultado_geometrico"):

            self.resultado_geometrico.configure(

                text="MediaPipe: Esperando analisis",

                fg=GRIS

            )

    # ======================================================
    # CARGAR MODELO CNN V5
    # ======================================================

    def cargar_modelo(self):

        if (
            self.modelo is not None
            and self.detector_v5 is not None
        ):

            return

        if not RUTA_MODELO.exists():

            raise FileNotFoundError(

                f"No se encontro:\n{RUTA_MODELO}"

            )

        if not RUTA_ETIQUETAS.exists():

            raise FileNotFoundError(

                f"No se encontro:\n{RUTA_ETIQUETAS}"

            )

        from tensorflow.keras.models import load_model

        from detector_gestos_v5 import DetectorGestosV5

        from entrenar_modelo_v5 import procesar_imagen

        with open(

            RUTA_ETIQUETAS,

            "r",

            encoding="utf-8"

        ) as archivo:

            etiquetas = json.load(archivo)

        if isinstance(etiquetas, dict):

            if "etiquetas" in etiquetas:

                etiquetas = etiquetas["etiquetas"]

            elif all(
                str(k).isdigit()
                for k in etiquetas
            ):

                etiquetas = [

                    etiquetas[k]

                    for k in sorted(
                        etiquetas,
                        key=lambda x: int(x)
                    )

                ]

            elif all(
                isinstance(v, int)
                for v in etiquetas.values()
            ):

                etiquetas = [

                    k for k, v in sorted(
                        etiquetas.items(),
                        key=lambda x: x[1]
                    )

                ]

        if (

            len(etiquetas) != 6

            or set(etiquetas) != set(ETIQUETAS)

        ):

            raise ValueError(

                "Las etiquetas V5 no son correctas."

            )

        modelo = load_model(

            str(RUTA_MODELO),

            compile=False

        )

        if tuple(modelo.input_shape[1:]) != (

            128, 128, 3

        ):

            raise ValueError(

                "La CNN V5 debe recibir imagenes "
                "de 128 x 128 x 3."

            )

        if modelo.output_shape[-1] != 6:

            raise ValueError(

                "La CNN debe tener seis salidas."

            )

        detector = DetectorGestosV5()

        self.modelo = modelo

        self.detector_v5 = detector

        self.etiquetas = etiquetas

        self.procesador = procesar_imagen

    # ======================================================
    # ANALISIS EN SEGUNDO PLANO
    # ======================================================

    def trabajador_ia(

        self,

        imagen,

        ruta,

        generacion

    ):

        try:

            inicio = time.perf_counter()

            self.cargar_modelo()

            # Reconocimiento geometrico real.

            geometria = self.detector_v5.analizar(

                imagen

            )

            gesto_geometrico = geometria.get(

                "gesto",

                "NO_RECONOCIDO"

            )

            # Preprocesamiento original del
            # entrenamiento CNN V5.

            procesada, mano_localizada = (

                self.procesador(

                    imagen,

                    self.detector_v5,

                    geometria

                )

            )

            procesada = np.asarray(

                procesada,

                dtype=np.uint8

            )

            if procesada.shape != (128, 128, 3):

                raise ValueError(

                    "Imagen procesada incorrecta: "

                    + str(procesada.shape)

                )

            # La CNN V5 contiene Rescaling(1/255).
            # No dividir nuevamente entre 255.

            entrada = np.expand_dims(

                procesada.astype(np.float32),

                axis=0

            )

            prediccion = self.modelo(

                entrada,

                training=False

            ).numpy()[0]

            if (

                len(prediccion) != 6

                or not np.all(
                    np.isfinite(prediccion)
                )

            ):

                raise ValueError(

                    "Prediccion CNN invalida."

                )

            indice = int(

                np.argmax(prediccion)

            )

            gesto_cnn = self.etiquetas[indice]

            confianza = float(

                prediccion[indice] * 100

            )

            probabilidades = {

                etiqueta: float(valor * 100)

                for etiqueta, valor in zip(

                    self.etiquetas,

                    prediccion

                )

            }

            # Dibujar articulaciones sin modificar
            # la fotografia utilizada por la CNN.

            imagen_articulaciones = imagen.copy()

            dibujada = self.detector_v5.dibujar(

                imagen_articulaciones,

                geometria

            )

            if isinstance(dibujada, np.ndarray):

                imagen_articulaciones = dibujada

            resultado = {

                "gesto": gesto_cnn,

                "geometria": gesto_geometrico,

                "confianza": confianza,

                "probabilidades": probabilidades,

                "procesada": procesada,

                "articulaciones": imagen_articulaciones,

                "mano_localizada": mano_localizada,

                "ruta": ruta,

                "fecha": fecha_actual(),

                "tiempo": (

                    time.perf_counter() - inicio

                ) * 1000

            }

            self.cola_ia.put(

                (

                    "RESULTADO",

                    generacion,

                    resultado

                )

            )

        except Exception as error:

            self.cola_ia.put(

                (

                    "ERROR",

                    generacion,

                    str(error)

                )

            )

    # ======================================================
    # RECIBIR RESULTADOS
    # ======================================================

    def revisar_cola_ia(self):

        import queue

        try:

            while True:

                tipo, generacion, datos = (

                    self.cola_ia.get_nowait()

                )

                self.analizando = False

                boton = getattr(

                    self,

                    "boton_analizar",

                    None

                )

                if (

                    boton is not None

                    and boton.winfo_exists()

                ):

                    boton.configure(

                        state="normal"

                    )

                if (

                    generacion != self.generacion

                    or not self.consulta_activa

                    or self.medico is None

                ):

                    continue

                if tipo == "ERROR":

                    self.estado_ia.configure(

                        text="Error de reconocimiento V5",

                        fg=ROJO

                    )

                    messagebox.showerror(

                        "Error CNN V5",

                        datos

                    )

                else:

                    self.mostrar_resultado_ia(

                        datos

                    )

        except queue.Empty:

            pass

        self.root.after(

            100,

            self.revisar_cola_ia

        )

    # ======================================================
    # MOSTRAR RESULTADOS REALES
    # ======================================================

    def mostrar_resultado_ia(self, resultado):

        self.resultado_actual = resultado

        gesto = resultado["gesto"]

        geometria = resultado["geometria"]

        confianza = resultado["confianza"]

        coincidencia = gesto == geometria

        aceptado = (

            confianza >= CONFIANZA_ALTA

            and coincidencia

        )

        color = (

            VERDE_CLARO

            if aceptado

            else AMARILLO

        )

        self.estado_modelo.configure(

            text="CNN V5 + MediaPipe conectados",

            fg=VERDE_CLARO

        )

        self.resultado_gesto.configure(

            text="CNN: " + NOMBRES_GESTOS.get(

                gesto,

                gesto

            ),

            fg=color

        )

        self.resultado_confianza.configure(

            text=f"Confianza CNN: {confianza:.2f}%",

            fg=color

        )

        self.resultado_geometrico.configure(

            text="MediaPipe: " + NOMBRES_GESTOS.get(

                geometria,

                geometria.replace("_", " ")

            ),

            fg=VERDE_CLARO if coincidencia else AMARILLO

        )

        # Mostrar las seis probabilidades reales.

        for etiqueta, valor in resultado[

            "probabilidades"

        ].items():

            self.barras_probabilidades[

                etiqueta

            ]["value"] = valor

            self.textos_probabilidades[

                etiqueta

            ].configure(

                text=f"{valor:.2f}%"

            )

        # Mostrar articulaciones MediaPipe.

        rgb = cv2.cvtColor(

            resultado["articulaciones"],

            cv2.COLOR_BGR2RGB

        )

        self.poner_imagen(

            self.preview_silueta,

            Image.fromarray(rgb),

            "silueta",

            (105, 105)

        )

        # Mostrar entrada RGB real de la CNN.

        self.poner_imagen(

            self.preview_gris,

            Image.fromarray(

                resultado["procesada"]

            ),

            "gris",

            (105, 105)

        )

        self.boton_aplicar.configure(

            state="disabled"

        )

        # ==============================================
        # RECHAZAR CONFIANZA INFERIOR AL 80%
        # ==============================================

        if confianza < CONFIANZA_ALTA:

            self.registrar_gesto(

                resultado,

                "RECHAZADO_CONFIANZA_MENOR_80"

            )

            self.resultado_actual = None

            self.estado_ia.configure(

                text=(

                    f"Gesto rechazado: {confianza:.2f}%.\n"

                    "Se requiere un minimo del 80%."

                ),

                fg=ROJO

            )

            return

        # ==============================================
        # RECHAZAR DISCREPANCIAS
        # ==============================================

        if not coincidencia:

            self.registrar_gesto(

                resultado,

                "RECHAZADO_DISCREPANCIA"

            )

            self.resultado_actual = None

            self.estado_ia.configure(

                text=(

                    "CNN y MediaPipe no coinciden.\n"

                    "Carga otra fotografia o responde "
                    "manualmente."

                ),

                fg=AMARILLO

            )

            return

        # ==============================================
        # SIN MANO: SISTEMA EN ESPERA
        # ==============================================

        if gesto == "SIN_MANO":

            self.registrar_gesto(

                resultado,

                "SIN_ACCION"

            )

            self.resultado_actual = None

            self.estado_ia.configure(

                text=(

                    "Sin mano detectada.\n"

                    "Sistema en espera."

                ),

                fg=GRIS

            )

            return

        # ==============================================
        # GESTO VALIDADO
        # ==============================================

        self.estado_ia.configure(

            text=(

                f"Gesto validado: {confianza:.2f}%.\n"

                "CNN y MediaPipe coinciden."

            ),

            fg=VERDE_CLARO

        )

        # La fotografia se analiza una sola vez.
        # Las acciones se ejecutan en el prototipo
        # cuando ambos metodos coinciden.

        self.aplicar_gesto(resultado)

    # ======================================================
    # VALIDACION ANTES DE EJECUTAR ACCIONES
    # ======================================================

    def aplicar_gesto(self, resultado):

        if not self.consulta_activa:

            return

        if resultado["confianza"] < CONFIANZA_ALTA:

            return

        if resultado["gesto"] != resultado.get(

            "geometria"

        ):

            return

        if resultado["gesto"] == "SIN_MANO":

            return

        # Conservar las acciones, revision de
        # preguntas y registro de senas anteriores.

        super().aplicar_gesto(resultado)

    def aceptar_gesto(self):

        if self.resultado_actual is None:

            return

        resultado = self.resultado_actual

        if resultado["confianza"] < CONFIANZA_ALTA:

            return

        if resultado["gesto"] != resultado.get(

            "geometria"

        ):

            return

        super().aceptar_gesto()

    # ======================================================
    # INFORMACION ACTUALIZADA DEL MODELO
    # ======================================================

    def mostrar_ia(self):

        self.limpiar_contenido()

        self.texto(

            self.contenido,

            "Inteligencia artificial MEDGEST AI V5",

            24,

            fondo=FONDO,

            negrita=True

        ).pack(anchor="w")

        panel = tk.Frame(

            self.contenido,

            bg=PANEL,

            padx=20,

            pady=15

        )

        panel.pack(

            fill="x",

            pady=10

        )

        datos = [

            ("Modelo neuronal", "CNN V5"),

            ("Reconocimiento geometrico", "MediaPipe V5.3"),

            ("Articulaciones por mano", "21"),

            ("Dataset original", "1500 fotografias"),

            ("Fotografias excluidas", "37"),

            ("Dataset depurado", "1463 fotografias"),

            ("Entrenamiento", "1166"),

            ("Validacion", "297"),

            ("Aciertos CNN en seleccion", "195 de 297"),

            ("Exactitud observada", "65.66%"),

            ("Fotografias de demostracion", "30"),

            ("Entrada CNN", "128 x 128 x 3"),

            ("Categorias", "6"),

            ("Confianza minima", "80%"),

            ("Validacion", "Coincidencia CNN y MediaPipe"),

            ("Modalidad", "Manual y gestual")

        ]

        for titulo, valor in datos:

            fila = tk.Frame(

                panel,

                bg=PANEL

            )

            fila.pack(

                fill="x",

                pady=4

            )

            self.texto(

                fila,

                titulo,

                11

            ).pack(side="left")

            self.texto(

                fila,

                valor,

                11,

                VERDE_CLARO,

                negrita=True

            ).pack(side="right")

        self.texto(

            self.contenido,

            "GUIA DE RECONOCIMIENTO GESTUAL",

            15,

            VERDE_CLARO,

            FONDO,

            negrita=True

        ).pack(anchor="w", pady=8)

        acciones = [

            "UN DEDO: Seleccionar primera respuesta.",

            "DOS DEDOS: Seleccionar segunda respuesta.",

            "MANO COMPLETA: Seleccionar tercera respuesta.",

            "PULGAR ARRIBA: Confirmar respuesta.",

            "PUNO: Regresar a la pregunta anterior.",

            "SIN MANO: Sistema en espera."

        ]

        for accion in acciones:

            self.texto(

                self.contenido,

                accion,

                11,

                BLANCO,

                FONDO

            ).pack(anchor="w", pady=3)

        self.texto(

            self.contenido,

            "Prototipo academico de reconocimiento gestual.\n"

            "La CNN reconoce senas, no enfermedades.\n"

            "La exactitud indicada corresponde a validacion, "

            "no a una prueba independiente.\n"

            "No validado para uso clinico.",

            10,

            GRIS,

            FONDO

        ).pack(anchor="w", pady=10)

    # ======================================================
    # CERRAR APLICACION
    # ======================================================

    def cerrar_aplicacion(self):

        if self.analizando:

            messagebox.showinfo(

                "Analisis en proceso",

                "Espera a que termine el reconocimiento."

            )

            return

        super().cerrar_aplicacion()

        try:

            cerrada = not self.root.winfo_exists()

        except tk.TclError:

            cerrada = True

        if cerrada:

            if self.detector_v5 is not None:

                self.detector_v5.cerrar()

                self.detector_v5 = None

# ==========================================================
# PROGRAMA PRINCIPAL
# ==========================================================

if __name__ == "__main__":

    root = tk.Tk()

    if not RUTA_DB.exists():

        root.withdraw()

        messagebox.showerror(

            "Base de datos no encontrada",

            "No se encontro la base de datos MEDGEST."

        )

        root.destroy()

    else:

        app = MedgestAIMedicoV5(root)

        root.mainloop()