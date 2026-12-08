import tkinter as tk

from tkinter import ttk, messagebox, filedialog

from pathlib import Path
from datetime import datetime

import threading
import queue
import time
import json

import cv2
import numpy as np

from PIL import Image, ImageTk

from medgest_ai_manual import (
    MedgestAI,
    PREGUNTAS,
    FONDO,
    PANEL,
    PANEL_CLARO,
    VERDE,
    VERDE_CLARO,
    BLANCO,
    GRIS,
    ROJO,
    AZUL,
    FUENTE,
    conectar,
    RUTA_DB,
    fecha_actual
)

# ==================================================
# CONFIGURACION DE INTELIGENCIA ARTIFICIAL
# ==================================================

BASE = Path(__file__).resolve().parent

RUTA_MODELO = BASE / "modelo_gestos_v4.keras"

RUTA_ETIQUETAS = BASE / "etiquetas_v4.json"

CARPETA_DEMO = BASE / "demo_gestos"

CARPETA_VARIADAS = BASE / "fotografias_variadas"

CARPETA_ADICIONALES = BASE / "fotografias_adicionales"

CONFIANZA_ALTA = 80.0

CONFIANZA_MINIMA = 50.0

ETIQUETAS = [

    "1_DEDO",
    "2_DEDOS",
    "MANO_COMPLETA",
    "PULGAR_ARRIBA",
    "PUNO",
    "SIN_MANO"

]

NOMBRES_GESTOS = {

    "1_DEDO": "UN DEDO",
    "2_DEDOS": "DOS DEDOS",
    "MANO_COMPLETA": "MANO COMPLETA",
    "PULGAR_ARRIBA": "PULGAR ARRIBA",
    "PUNO": "PUNO",
    "SIN_MANO": "SIN MANO"

}

AMARILLO = "#EAB308"

# ==================================================
# APLICACION MEDGEST AI CON CNN V4
# ==================================================

class MedgestAIGestual(MedgestAI):

    def __init__(self, root):

        self.modelo = None
        self.procesador = None

        self.etiquetas = ETIQUETAS.copy()

        self.cola_ia = queue.Queue()

        self.analizando = False

        self.generacion = 0

        self.imagen_actual = None
        self.ruta_imagen = None

        self.resultado_actual = None

        self.registros_gestuales = []

        self.respuestas_gestuales = set()

        self.origen_respuesta = "MANUAL"

        self.referencias_imagenes = {}

        super().__init__(root)

        self.root.title(
            "MEDGEST AI V4 - Registro medico gestual"
        )

        self.root.geometry("1320x780")

        self.root.minsize(1100, 680)

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.cerrar_aplicacion
        )

        self.root.after(
            100,
            self.revisar_cola_ia
        )

    # ==============================================
    # INICIAR CONSULTA
    # ==============================================

    def iniciar_consulta(self):

        if self.medico is None:
            return

        if self.paciente is None:

            messagebox.showinfo(
                "Paciente requerido",
                "Selecciona primero un paciente."
            )

            self.mostrar_pacientes()

            return

        self.generacion += 1

        self.consulta_activa = True

        self.respuestas = {}

        self.pregunta_actual = 0

        self.opcion_pendiente = None

        self.registros_gestuales = []

        self.respuestas_gestuales = set()

        self.origen_respuesta = "MANUAL"

        self.resultado_actual = None

        self.imagen_actual = None

        self.ruta_imagen = None

        self.mostrar_pregunta()

    # ==============================================
    # PANTALLA DE CONSULTA GESTUAL
    # ==============================================

    def mostrar_pregunta(self):

        self.generacion += 1

        self.resultado_actual = None

        self.imagen_actual = None

        self.ruta_imagen = None

        self.referencias_imagenes = {}

        self.limpiar_contenido()

        self.texto(
            self.contenido,
            "Consulta medica gestual",
            24,
            fondo=FONDO,
            negrita=True
        ).pack(anchor="w")

        self.texto(
            self.contenido,
            self.paciente["nombre"]
            + " | "
            + self.paciente["id_paciente"],
            11,
            GRIS,
            FONDO
        ).pack(anchor="w", pady=5)

        progreso = ttk.Progressbar(
            self.contenido,
            maximum=len(PREGUNTAS),
            value=len(self.respuestas)
        )

        progreso.pack(
            fill="x",
            pady=7
        )

        self.texto(
            self.contenido,
            f"Pregunta {self.pregunta_actual + 1}"
            f" de {len(PREGUNTAS)}",
            11,
            VERDE_CLARO,
            FONDO
        ).pack(anchor="w")

        # ==========================================
        # DISTRIBUCION PRINCIPAL
        # ==========================================

        cuerpo = tk.Frame(
            self.contenido,
            bg=FONDO
        )

        cuerpo.pack(
            fill="both",
            expand=True,
            pady=10
        )

        cuerpo.columnconfigure(0, weight=1)
        cuerpo.columnconfigure(1, weight=1)

        cuerpo.rowconfigure(0, weight=1)

        izquierda = tk.Frame(
            cuerpo,
            bg=PANEL,
            padx=15,
            pady=12
        )

        izquierda.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 5)
        )

        derecha = tk.Frame(
            cuerpo,
            bg=PANEL,
            padx=12,
            pady=10
        )

        derecha.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(5, 0)
        )

        # ==========================================
        # PREGUNTA MEDICA
        # ==========================================

        campo, pregunta, opciones = PREGUNTAS[
            self.pregunta_actual
        ]

        tk.Label(
            izquierda,
            text=pregunta,
            bg=PANEL,
            fg=BLANCO,
            font=(FUENTE, 20, "bold"),
            wraplength=350,
            justify="left"
        ).pack(anchor="w", pady=8)

        self.botones_opciones = []

        gestos = [

            "UN DEDO",
            "DOS DEDOS",
            "MANO COMPLETA"

        ]

        for i, opcion in enumerate(opciones):

            boton = self.boton(
                izquierda,
                f"{i + 1}. {opcion}\n{gestos[i]}",
                lambda indice=i:
                    self.seleccionar_respuesta(
                        indice,
                        "MANUAL"
                    ),
                PANEL_CLARO
            )

            boton.pack(
                fill="x",
                pady=5
            )

            self.botones_opciones.append(boton)

        self.estado_respuesta = tk.Label(
            izquierda,
            text="Selecciona una respuesta.",
            bg=PANEL,
            fg=VERDE_CLARO,
            font=(FUENTE, 11, "bold"),
            wraplength=350,
            justify="left"
        )

        self.estado_respuesta.pack(
            anchor="w",
            pady=10
        )

        self.boton(
            izquierda,
            "CONFIRMAR RESPUESTA",
            lambda: self.confirmar_respuesta(
                "MANUAL"
            )
        ).pack(fill="x", pady=4)

        self.boton(
            izquierda,
            "CANCELAR RESPUESTA",
            lambda: self.cancelar_respuesta(
                "MANUAL"
            ),
            ROJO
        ).pack(fill="x", pady=4)

        self.texto(
            izquierda,
            "RESPUESTAS REGISTRADAS",
            10,
            GRIS,
            negrita=True
        ).pack(anchor="w", pady=(15, 5))

        self.lista_respuestas = tk.Listbox(
            izquierda,
            bg=FONDO,
            fg=BLANCO,
            font=(FUENTE, 9),
            relief="flat",
            height=5
        )

        self.lista_respuestas.pack(
            fill="both",
            expand=True
        )

        for clave, titulo, opciones in PREGUNTAS:

            if clave in self.respuestas:

                self.lista_respuestas.insert(
                    tk.END,
                    f"{titulo}: "
                    f"{self.respuestas[clave]}"
                )

        # ==========================================
        # PANEL DE INTELIGENCIA ARTIFICIAL
        # ==========================================

        self.texto(
            derecha,
            "RECONOCIMIENTO CNN V4",
            15,
            VERDE_CLARO,
            negrita=True
        ).pack(anchor="w")

        self.estado_modelo = self.texto(
            derecha,
            "Modelo preparado"
            if self.modelo is not None
            else "El modelo se cargara al analizar",
            9,
            GRIS
        )

        self.estado_modelo.pack(anchor="w")

        self.preview = tk.Label(
            derecha,
            text="SIN FOTOGRAFIA",
            bg=FONDO,
            fg=GRIS,
            font=(FUENTE, 12)
        )

        self.preview.pack(
            fill="x",
            pady=5
        )

        imagen_vacia = Image.new(
            "RGB",
            (300, 140),
            FONDO
        )

        self.poner_imagen(
            self.preview,
            imagen_vacia,
            "principal",
            (300, 140)
        )

        # ==========================================
        # FOTOGRAFIAS DE DEMOSTRACION
        # ==========================================

        selector = tk.Frame(
            derecha,
            bg=PANEL
        )

        selector.pack(fill="x", pady=3)

        self.gesto_demo = ttk.Combobox(
            selector,
            values=ETIQUETAS,
            state="readonly",
            width=18
        )

        self.gesto_demo.set("1_DEDO")

        self.gesto_demo.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 5)
        )

        self.boton(
            selector,
            "DEMO",
            self.cargar_demo,
            AZUL
        ).pack(side="right")

        controles = tk.Frame(
            derecha,
            bg=PANEL
        )

        controles.pack(fill="x", pady=3)

        self.boton(
            controles,
            "CARGAR FOTO",
            self.cargar_fotografia,
            AZUL
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 3)
        )

        self.boton_analizar = self.boton(
            controles,
            "ANALIZAR",
            self.analizar_fotografia
        )

        self.boton_analizar.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(3, 0)
        )

        # ==========================================
        # RESULTADO DEL MODELO
        # ==========================================

        self.resultado_gesto = self.texto(
            derecha,
            "Esperando analisis",
            15,
            VERDE_CLARO,
            negrita=True
        )

        self.resultado_gesto.pack(
            anchor="w",
            pady=(5, 0)
        )

        self.resultado_confianza = self.texto(
            derecha,
            "Confianza: --",
            11,
            GRIS
        )

        self.resultado_confianza.pack(anchor="w")

        self.barras_probabilidades = {}

        self.textos_probabilidades = {}

        for etiqueta in ETIQUETAS:

            fila = tk.Frame(
                derecha,
                bg=PANEL
            )

            fila.pack(fill="x", pady=1)

            tk.Label(
                fila,
                text=NOMBRES_GESTOS[etiqueta],
                width=16,
                anchor="w",
                bg=PANEL,
                fg=BLANCO,
                font=(FUENTE, 8)
            ).pack(side="left")

            barra = ttk.Progressbar(
                fila,
                maximum=100,
                value=0
            )

            barra.pack(
                side="left",
                fill="x",
                expand=True,
                padx=3
            )

            porcentaje = tk.Label(
                fila,
                text="0.00%",
                width=8,
                bg=PANEL,
                fg=GRIS,
                font=(FUENTE, 8)
            )

            porcentaje.pack(side="right")

            self.barras_probabilidades[
                etiqueta
            ] = barra

            self.textos_probabilidades[
                etiqueta
            ] = porcentaje

        # ==========================================
        # SILUETA Y ESCALA DE GRISES
        # ==========================================

        procesadas = tk.Frame(
            derecha,
            bg=PANEL
        )

        procesadas.pack(fill="x", pady=5)

        for clave, titulo in [

            ("silueta", "Silueta"),
            ("gris", "Escala de grises")

        ]:

            bloque = tk.Frame(
                procesadas,
                bg=PANEL
            )

            bloque.pack(
                side="left",
                expand=True
            )

            self.texto(
                bloque,
                titulo,
                9,
                GRIS
            ).pack()

            etiqueta = tk.Label(
                bloque,
                bg=FONDO
            )

            etiqueta.pack()

            self.poner_imagen(
                etiqueta,
                Image.new("L", (65, 65), 0),
                clave,
                (65, 65)
            )

            if clave == "silueta":

                self.preview_silueta = etiqueta

            else:

                self.preview_gris = etiqueta

        self.estado_ia = tk.Label(
            derecha,
            text="Carga una fotografia para comenzar.",
            bg=PANEL,
            fg=GRIS,
            font=(FUENTE, 9),
            wraplength=340,
            justify="left"
        )

        self.estado_ia.pack(
            anchor="w",
            pady=3
        )

        self.boton_aplicar = self.boton(
            derecha,
            "ACEPTAR GESTO DETECTADO",
            self.aceptar_gesto,
            AZUL
        )

        self.boton_aplicar.pack(
            fill="x",
            pady=3
        )

        self.boton_aplicar.configure(
            state="disabled"
        )

        if self.analizando:

            self.boton_analizar.configure(
                state="disabled"
            )

    # ==============================================
    # MOSTRAR IMAGENES
    # ==============================================

    def poner_imagen(
        self,
        widget,
        imagen,
        clave,
        dimensiones
    ):

        imagen = imagen.copy()

        imagen.thumbnail(
            dimensiones,
            Image.Resampling.LANCZOS
        )

        foto = ImageTk.PhotoImage(imagen)

        widget.configure(
            image=foto,
            text=""
        )

        self.referencias_imagenes[
            clave
        ] = foto

    # ==============================================
    # CARGAR FOTOGRAFIA DE DEMOSTRACION
    # ==============================================

    def cargar_demo(self):

        gesto = self.gesto_demo.get()

        ruta = CARPETA_DEMO / f"{gesto}.jpg"

        if not ruta.exists():

            messagebox.showwarning(
                "Fotografia no encontrada",
                str(ruta)
            )

            return

        self.abrir_imagen(ruta)

    # ==============================================
    # CARGAR FOTOGRAFIA EXTERNA
    # ==============================================

    def cargar_fotografia(self):

        carpeta = (

            CARPETA_VARIADAS

            if CARPETA_VARIADAS.exists()

            else BASE

        )

        ruta = filedialog.askopenfilename(

            title="Seleccionar fotografia",

            initialdir=str(carpeta),

            filetypes=[

                (
                    "Imagenes",
                    "*.jpg *.jpeg *.png *.bmp *.webp"
                ),

                ("Todos los archivos", "*.*")

            ]

        )

        if ruta:

            self.abrir_imagen(Path(ruta))

    def abrir_imagen(self, ruta):

        try:

            datos = np.fromfile(
                str(ruta),
                dtype=np.uint8
            )

            imagen = cv2.imdecode(
                datos,
                cv2.IMREAD_COLOR
            )

            if imagen is None:

                raise ValueError(
                    "No se pudo leer la imagen."
                )

            self.generacion += 1

            self.imagen_actual = imagen

            self.ruta_imagen = ruta

            self.resultado_actual = None

            rgb = cv2.cvtColor(
                imagen,
                cv2.COLOR_BGR2RGB
            )

            self.poner_imagen(
                self.preview,
                Image.fromarray(rgb),
                "principal",
                (300, 140)
            )

            self.resultado_gesto.configure(
                text="Fotografia cargada"
            )

            self.resultado_confianza.configure(
                text="Confianza: --"
            )

            self.estado_ia.configure(
                text=ruta.name,
                fg=GRIS
            )

            self.boton_aplicar.configure(
                state="disabled"
            )

            for etiqueta in ETIQUETAS:

                self.barras_probabilidades[
                    etiqueta
                ]["value"] = 0

                self.textos_probabilidades[
                    etiqueta
                ].configure(text="0.00%")

            self.poner_imagen(
                self.preview_silueta,
                Image.new("L", (65, 65), 0),
                "silueta",
                (65, 65)
            )

            self.poner_imagen(
                self.preview_gris,
                Image.new("L", (65, 65), 0),
                "gris",
                (65, 65)
            )

        except Exception as error:

            messagebox.showerror(
                "Error al cargar imagen",
                str(error)
            )

    # ==============================================
    # CARGAR MODELO CNN V4
    # ==============================================

    def cargar_modelo(self):

        if self.modelo is not None:
            return

        if not RUTA_MODELO.exists():

            raise FileNotFoundError(
                f"No se encontro {RUTA_MODELO}"
            )

        from tensorflow.keras.models import load_model

        from entrenar_modelo_v4 import procesar_imagen

        etiquetas = ETIQUETAS.copy()

        if RUTA_ETIQUETAS.exists():

            with open(
                RUTA_ETIQUETAS,
                "r",
                encoding="utf-8"
            ) as archivo:

                contenido = json.load(archivo)

            if isinstance(contenido, list):

                etiquetas = contenido

            elif isinstance(contenido, dict):

                if "etiquetas" in contenido:

                    etiquetas = contenido["etiquetas"]

                elif all(
                    str(k).isdigit()
                    for k in contenido
                ):

                    etiquetas = [

                        contenido[k]

                        for k in sorted(
                            contenido,
                            key=lambda x: int(x)
                        )

                    ]

                elif all(
                    isinstance(v, int)
                    for v in contenido.values()
                ):

                    etiquetas = [

                        k for k, v in sorted(
                            contenido.items(),
                            key=lambda x: x[1]
                        )

                    ]

                else:

                    raise ValueError(
                        "Formato de etiquetas desconocido."
                    )

        if (
            len(etiquetas) != 6
            or set(etiquetas) != set(ETIQUETAS)
        ):

            raise ValueError(
                "Las etiquetas no coinciden "
                "con las seis clases esperadas."
            )

        modelo = load_model(
            str(RUTA_MODELO),
            compile=False
        )

        if tuple(modelo.input_shape[1:]) != (
            128, 128, 2
        ):

            raise ValueError(
                f"Entrada inesperada: "
                f"{modelo.input_shape}"
            )

        if modelo.output_shape[-1] != 6:

            raise ValueError(
                "El modelo no tiene seis salidas."
            )

        self.etiquetas = etiquetas

        self.procesador = procesar_imagen

        self.modelo = modelo

    # ==============================================
    # ANALIZAR FOTOGRAFIA
    # ==============================================

    def analizar_fotografia(self):

        if not self.consulta_activa:
            return

        if self.analizando:

            return

        if self.imagen_actual is None:

            messagebox.showwarning(
                "Fotografia requerida",
                "Carga primero una fotografia."
            )

            return

        self.analizando = True

        self.resultado_actual = None

        self.boton_analizar.configure(
            state="disabled"
        )

        self.boton_aplicar.configure(
            state="disabled"
        )

        self.estado_ia.configure(
            text="Procesando fotografia...",
            fg=AMARILLO
        )

        imagen = self.imagen_actual.copy()

        ruta = str(self.ruta_imagen)

        generacion = self.generacion

        hilo = threading.Thread(

            target=self.trabajador_ia,

            args=(
                imagen,
                ruta,
                generacion
            ),

            daemon=True

        )

        hilo.start()

    def trabajador_ia(
        self,
        imagen,
        ruta,
        generacion
    ):

        try:

            inicio = time.perf_counter()

            self.cargar_modelo()

            procesada = self.procesador(imagen)

            procesada = np.asarray(procesada)

            if procesada.shape != (128, 128, 2):

                raise ValueError(
                    "Dimensiones incorrectas: "
                    + str(procesada.shape)
                )

            # IMPORTANTE:
            # CNN V4 ya contiene Rescaling(1/255).
            # No normalizar nuevamente.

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
                    "Prediccion invalida."
                )

            indice = int(
                np.argmax(prediccion)
            )

            probabilidades = {

                etiqueta: float(valor * 100)

                for etiqueta, valor in zip(
                    self.etiquetas,
                    prediccion
                )

            }

            resultado = {

                "gesto": self.etiquetas[indice],

                "confianza": float(
                    prediccion[indice] * 100
                ),

                "probabilidades": probabilidades,

                "procesada": procesada,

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

    # ==============================================
    # RECIBIR RESULTADO SIN CONGELAR INTERFAZ
    # ==============================================

    def revisar_cola_ia(self):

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
                        text="Error de reconocimiento",
                        fg=ROJO
                    )

                    messagebox.showerror(
                        "Error de CNN V4",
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

    # ==============================================
    # MOSTRAR PREDICCION
    # ==============================================

    def mostrar_resultado_ia(self, resultado):

        self.resultado_actual = resultado

        gesto = resultado["gesto"]

        confianza = resultado["confianza"]

        self.estado_modelo.configure(
            text="CNN V4 conectada",
            fg=VERDE_CLARO
        )

        if confianza >= CONFIANZA_ALTA:

            color = VERDE_CLARO

        elif confianza >= CONFIANZA_MINIMA:

            color = AMARILLO

        else:

            color = ROJO

        self.resultado_gesto.configure(

            text=NOMBRES_GESTOS[gesto],

            fg=color

        )

        self.resultado_confianza.configure(

            text=f"Confianza: {confianza:.2f}%",

            fg=color

        )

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

        procesada = resultado["procesada"]

        silueta = np.clip(
            procesada[:, :, 0],
            0,
            255
        ).astype(np.uint8)

        gris = np.clip(
            procesada[:, :, 1],
            0,
            255
        ).astype(np.uint8)

        self.poner_imagen(
            self.preview_silueta,
            Image.fromarray(silueta),
            "silueta",
            (65, 65)
        )

        self.poner_imagen(
            self.preview_gris,
            Image.fromarray(gris),
            "gris",
            (65, 65)
        )

        if gesto == "SIN_MANO":

            self.registrar_gesto(
                resultado,
                "SIN_ACCION"
            )

            self.resultado_actual = None

            self.estado_ia.configure(
                text="Sin mano. Sistema en espera.",
                fg=GRIS
            )

        elif confianza < CONFIANZA_MINIMA:

            self.registrar_gesto(
                resultado,
                "RECHAZADO_BAJA_CONFIANZA"
            )

            self.resultado_actual = None

            self.estado_ia.configure(
                text="Confianza baja. Gesto rechazado.",
                fg=ROJO
            )

        elif confianza < CONFIANZA_ALTA:

            self.estado_ia.configure(
                text=(
                    "Confianza moderada. "
                    "Revisa y acepta el gesto."
                ),
                fg=AMARILLO
            )

            self.boton_aplicar.configure(
                state="normal"
            )

        else:

            self.estado_ia.configure(
                text=(
                    f"Confianza alta | "
                    f"{resultado['tiempo']:.0f} ms"
                ),
                fg=VERDE_CLARO
            )

            self.aplicar_gesto(resultado)

    # ==============================================
    # ACEPTAR PREDICCION MODERADA
    # ==============================================

    def aceptar_gesto(self):

        if self.resultado_actual is None:
            return

        resultado = self.resultado_actual

        gesto = resultado["gesto"]

        confianza = resultado["confianza"]

        aceptar = messagebox.askyesno(

            "Verificar gesto",

            f"Gesto detectado: "
            f"{NOMBRES_GESTOS[gesto]}\n"

            f"Confianza: {confianza:.2f}%\n\n"

            "Confirmas que el gesto es correcto?"

        )

        if aceptar:

            self.aplicar_gesto(resultado)

        else:

            self.registrar_gesto(
                resultado,
                "RECHAZADO_POR_MEDICO"
            )

            self.resultado_actual = None

            self.boton_aplicar.configure(
                state="disabled"
            )

            self.estado_ia.configure(
                text="Prediccion descartada.",
                fg=ROJO
            )

    # ==============================================
    # INTERPRETACION DE LOS GESTOS
    # ==============================================

    def aplicar_gesto(self, resultado):

        if not self.consulta_activa:
            return

        self.resultado_actual = None

        self.boton_aplicar.configure(
            state="disabled"
        )

        gesto = resultado["gesto"]

        opciones_gestuales = {

            "1_DEDO": 0,

            "2_DEDOS": 1,

            "MANO_COMPLETA": 2

        }

        if gesto in opciones_gestuales:

            indice = opciones_gestuales[gesto]

            self.seleccionar_respuesta(
                indice,
                "GESTUAL"
            )

            respuesta = PREGUNTAS[
                self.pregunta_actual
            ][2][indice]

            self.registrar_gesto(
                resultado,
                "SELECCIONAR_RESPUESTA",
                respuesta
            )

            self.estado_ia.configure(
                text=(
                    "Respuesta seleccionada: "
                    + respuesta
                ),
                fg=VERDE_CLARO
            )

        elif gesto == "PULGAR_ARRIBA":

            if self.opcion_pendiente is None:

                self.registrar_gesto(
                    resultado,
                    "SIN_RESPUESTA_PENDIENTE"
                )

                self.estado_ia.configure(
                    text=(
                        "Selecciona una respuesta "
                        "antes de confirmar."
                    ),
                    fg=AMARILLO
                )

                return

            respuesta = PREGUNTAS[
                self.pregunta_actual
            ][2][self.opcion_pendiente]

            self.registrar_gesto(
                resultado,
                "CONFIRMAR_RESPUESTA",
                respuesta
            )

            self.confirmar_respuesta(
                "GESTUAL"
            )

        elif gesto == "PUNO":

            respuesta = None

            if self.opcion_pendiente is not None:

                respuesta = PREGUNTAS[
                    self.pregunta_actual
                ][2][self.opcion_pendiente]

            self.registrar_gesto(
                resultado,
                "CANCELAR_RESPUESTA",
                respuesta
            )

            self.cancelar_respuesta(
                "GESTUAL"
            )

            self.estado_ia.configure(
                text="Respuesta cancelada mediante gesto.",
                fg=AMARILLO
            )

    # ==============================================
    # REGISTRO DE ACTIVIDAD GESTUAL
    # ==============================================

    def registrar_gesto(
        self,
        resultado,
        accion,
        respuesta=None
    ):

        if self.pregunta_actual >= len(PREGUNTAS):
            return

        campo = PREGUNTAS[
            self.pregunta_actual
        ][0]

        registro = {

            "fecha": resultado["fecha"],

            "gesto": resultado["gesto"],

            "confianza": resultado["confianza"],

            "campo": campo,

            "respuesta": respuesta,

            "accion": accion,

            "origen": resultado["ruta"]

        }

        self.registros_gestuales.append(
            registro
        )

        print(

            "[GESTO]",

            registro["gesto"],

            f"{registro['confianza']:.2f}%",

            registro["accion"],

            registro["campo"],

            registro["respuesta"]

        )

    # ==============================================
    # SELECCION MANUAL O GESTUAL
    # ==============================================

    def seleccionar_respuesta(
        self,
        indice,
        origen="MANUAL"
    ):

        if not self.consulta_activa:
            return

        self.origen_respuesta = origen

        super().seleccionar_respuesta(indice)

        respuesta = PREGUNTAS[
            self.pregunta_actual
        ][2][indice]

        self.estado_respuesta.configure(
            text=(
                f"Respuesta pendiente: {respuesta}\n"
                f"Origen: {origen}"
            )
        )

    def cancelar_respuesta(
        self,
        origen="MANUAL"
    ):

        self.origen_respuesta = "MANUAL"

        super().cancelar_respuesta()

    def confirmar_respuesta(
        self,
        origen="MANUAL"
    ):

        if not self.consulta_activa:
            return

        if self.opcion_pendiente is None:

            messagebox.showwarning(
                "Respuesta requerida",
                "Selecciona una respuesta."
            )

            return

        campo = PREGUNTAS[
            self.pregunta_actual
        ][0]

        if (
            origen == "GESTUAL"
            or self.origen_respuesta == "GESTUAL"
        ):

            self.respuestas_gestuales.add(campo)

        self.origen_respuesta = "MANUAL"

        self.generacion += 1

        super().confirmar_respuesta()

    # ==============================================
    # RESUMEN FINAL
    # ==============================================

    def mostrar_resumen_consulta(self):

        self.generacion += 1

        super().mostrar_resumen_consulta()

        total = len(self.respuestas_gestuales)

        mensaje = (

            f"Campos con intervencion gestual: "
            f"{total}/{len(PREGUNTAS)} | "

            f"Predicciones registradas: "
            f"{len(self.registros_gestuales)}"

        )

        self.texto(
            self.contenido,
            mensaje,
            10,
            VERDE_CLARO,
            FONDO
        ).pack(anchor="w")

    # ==============================================
    # GUARDAR CONSULTA Y GESTOS
    # ==============================================

    def guardar_consulta(self):

        if (
            not self.consulta_activa
            or self.medico is None
            or self.paciente is None
        ):

            return

        if len(self.respuestas) != len(PREGUNTAS):

            messagebox.showwarning(
                "Consulta incompleta",
                "Completa toda la valoracion."
            )

            return

        if not messagebox.askyesno(

            "Confirmar consulta",

            "Verifica que todas las respuestas "
            "sean correctas.\n\n"

            "Deseas guardar el expediente?"

        ):

            return

        diagnostico = self.diagnostico.get().strip()

        observaciones = self.observaciones.get(
            "1.0",
            tk.END
        ).strip()

        total_gestual = len(
            self.respuestas_gestuales
        )

        if total_gestual == len(PREGUNTAS):

            modalidad = "GESTUAL"

        elif total_gestual > 0:

            modalidad = "HIBRIDA"

        else:

            modalidad = "MANUAL"

        conexion = conectar()

        try:

            cursor = conexion.execute(

                """
                INSERT INTO consultas (
                    id_paciente,
                    id_medico,
                    fecha,
                    intensidad_dolor,
                    estado_conciencia,
                    movilidad,
                    presencia_sintomas,
                    evolucion,
                    estado_general,
                    seguimiento,
                    diagnostico,
                    observaciones,
                    modalidad,
                    estado
                )
                VALUES (
                    ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?
                )
                """,

                (

                    self.paciente["id_paciente"],

                    self.medico["id_medico"],

                    fecha_actual(),

                    self.respuestas[
                        "intensidad_dolor"
                    ],

                    self.respuestas[
                        "estado_conciencia"
                    ],

                    self.respuestas["movilidad"],

                    self.respuestas[
                        "presencia_sintomas"
                    ],

                    self.respuestas["evolucion"],

                    self.respuestas[
                        "estado_general"
                    ],

                    self.respuestas["seguimiento"],

                    diagnostico,

                    observaciones,

                    modalidad,

                    "FINALIZADA"

                )

            )

            consulta_id = cursor.lastrowid

            for registro in self.registros_gestuales:

                conexion.execute(

                    """
                    INSERT INTO registros_gestuales (
                        id_consulta,
                        id_medico,
                        fecha,
                        gesto,
                        confianza,
                        campo,
                        respuesta,
                        accion,
                        origen
                    )
                    VALUES (
                        ?, ?, ?, ?, ?, ?, ?, ?, ?
                    )
                    """,

                    (

                        consulta_id,

                        self.medico["id_medico"],

                        registro["fecha"],

                        registro["gesto"],

                        registro["confianza"],

                        registro["campo"],

                        registro["respuesta"],

                        registro["accion"],

                        registro["origen"]

                    )

                )

            conexion.execute(

                """
                INSERT INTO historial_actividad (
                    id_medico,
                    id_paciente,
                    fecha,
                    accion,
                    descripcion
                )
                VALUES (?, ?, ?, ?, ?)
                """,

                (

                    self.medico["id_medico"],

                    self.paciente["id_paciente"],

                    fecha_actual(),

                    "GUARDAR_CONSULTA",

                    f"Consulta {consulta_id} | "
                    f"Modalidad {modalidad} | "
                    f"Gestos "
                    f"{len(self.registros_gestuales)}"

                )

            )

            conexion.commit()

        except Exception as error:

            conexion.rollback()

            messagebox.showerror(
                "Error al guardar consulta",
                str(error)
            )

            return

        finally:

            conexion.close()

        total_registros = len(
            self.registros_gestuales
        )

        self.consulta_activa = False

        self.generacion += 1

        self.respuestas = {}

        self.registros_gestuales = []

        self.respuestas_gestuales = set()

        messagebox.showinfo(

            "Consulta guardada",

            f"Consulta numero: {consulta_id}\n\n"

            f"Modalidad: {modalidad}\n"

            f"Campos gestuales: {total_gestual}\n"

            f"Registros de IA: {total_registros}\n\n"

            "Expediente almacenado correctamente."

        )

        self.mostrar_historial()

    # ==============================================
    # HISTORIAL DETALLADO
    # ==============================================

    def ver_detalle_consulta(self, consulta_id):

        conexion = conectar()

        try:

            consulta = conexion.execute(

                """
                SELECT *
                FROM consultas
                WHERE id_consulta = ?
                """,

                (consulta_id,)

            ).fetchone()

            gestos = conexion.execute(

                """
                SELECT *
                FROM registros_gestuales
                WHERE id_consulta = ?
                ORDER BY id_registro
                """,

                (consulta_id,)

            ).fetchall()

        finally:

            conexion.close()

        if consulta is None:
            return

        self.registrar_actividad(

            "VER_CONSULTA",

            f"Consulta numero {consulta_id}",

            consulta["id_paciente"]

        )

        ventana = tk.Toplevel(self.root)

        ventana.title(
            f"Expediente - Consulta {consulta_id}"
        )

        ventana.geometry("1000x620")

        ventana.configure(bg=PANEL)

        ventana.transient(self.root)

        ventana.grab_set()

        self.texto(
            ventana,
            f"Consulta medica #{consulta_id}",
            22,
            VERDE_CLARO,
            negrita=True
        ).pack(pady=12)

        pestanas = ttk.Notebook(ventana)

        pestanas.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=10
        )

        expediente = tk.Frame(
            pestanas,
            bg=PANEL
        )

        auditoria = tk.Frame(
            pestanas,
            bg=PANEL
        )

        pestanas.add(
            expediente,
            text="Expediente medico"
        )

        pestanas.add(
            auditoria,
            text="Reconocimiento gestual"
        )

        texto = tk.Text(
            expediente,
            bg=FONDO,
            fg=BLANCO,
            font=(FUENTE, 11),
            wrap="word",
            relief="flat",
            padx=15,
            pady=15
        )

        scroll = ttk.Scrollbar(
            expediente,
            command=texto.yview
        )

        texto.configure(
            yscrollcommand=scroll.set
        )

        scroll.pack(
            side="right",
            fill="y"
        )

        texto.pack(
            side="left",
            fill="both",
            expand=True
        )

        contenido = (

            f'Paciente: {consulta["id_paciente"]}\n'

            f'Medico: {consulta["id_medico"]}\n'

            f'Fecha: {consulta["fecha"]}\n'

            f'Modalidad: {consulta["modalidad"]}\n\n'

        )

        for campo, pregunta, opciones in PREGUNTAS:

            contenido += (

                f"{pregunta}:\n"

                f"{consulta[campo]}\n\n"

            )

        contenido += (

            f'Diagnostico:\n'

            f'{consulta["diagnostico"] or "Sin registro"}\n\n'

            f'Observaciones:\n'

            f'{consulta["observaciones"] or "Sin registro"}'

        )

        texto.insert(
            "1.0",
            contenido
        )

        texto.configure(
            state="disabled"
        )

        columnas = (

            "gesto",

            "confianza",

            "campo",

            "respuesta",

            "accion"

        )

        tabla = ttk.Treeview(
            auditoria,
            columns=columnas,
            show="headings"
        )

        titulos = [

            "Gesto",

            "Confianza",

            "Campo medico",

            "Respuesta",

            "Accion"

        ]

        anchos = [

            130,

            80,

            160,

            150,

            220

        ]

        for columna, titulo, ancho in zip(

            columnas,

            titulos,

            anchos

        ):

            tabla.heading(
                columna,
                text=titulo
            )

            tabla.column(
                columna,
                width=ancho
            )

        barra = ttk.Scrollbar(
            auditoria,
            command=tabla.yview
        )

        tabla.configure(
            yscrollcommand=barra.set
        )

        barra.pack(
            side="right",
            fill="y"
        )

        tabla.pack(
            fill="both",
            expand=True,
            padx=5,
            pady=5
        )

        for registro in gestos:

            tabla.insert(

                "",

                "end",

                values=(

                    registro["gesto"],

                    f'{registro["confianza"]:.2f}%',

                    registro["campo"],

                    registro["respuesta"] or "--",

                    registro["accion"]

                )

            )

        self.texto(

            ventana,

            f"Total de registros gestuales: "
            f"{len(gestos)}",

            11,

            VERDE_CLARO

        ).pack(pady=5)

        self.boton(
            ventana,
            "CERRAR",
            ventana.destroy
        ).pack(pady=10)

    # ==============================================
    # INFORMACION DE IA
    # ==============================================

    def mostrar_ia(self):

        self.limpiar_contenido()

        self.texto(
            self.contenido,
            "Inteligencia artificial CNN V4",
            25,
            fondo=FONDO,
            negrita=True
        ).pack(anchor="w")

        panel = tk.Frame(
            self.contenido,
            bg=PANEL,
            padx=25,
            pady=15
        )

        panel.pack(fill="x", pady=10)

        datos = [

            ("Modelo", "CNN V4"),

            ("Dataset", "1,800 fotografias"),

            ("Entrenamiento", "1,200"),

            ("Validacion", "300"),

            ("Prueba", "300"),

            ("Exactitud de prueba", "77.67%"),

            ("Predicciones correctas", "233 de 300"),

            ("Entrada", "128 x 128 x 2"),

            ("Canales", "Silueta y escala de grises"),

            ("Categorias", "6"),

            ("Confianza alta", "80% o superior"),

            ("Confianza moderada", "50% a menos de 80%"),

            ("Confianza baja", "Menor de 50%"),

            ("Integracion", "Reconocimiento fotografico")

        ]

        for titulo, valor in datos:

            fila = tk.Frame(
                panel,
                bg=PANEL
            )

            fila.pack(fill="x", pady=4)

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
            "La CNN reconoce gestos, no enfermedades.\n"
            "Las fotografias demo fueron seleccionadas "
            "por su clasificacion correcta.\n"
            "Prototipo academico, no validado "
            "para uso clinico.",
            10,
            GRIS,
            FONDO
        ).pack(anchor="w", pady=10)

    # ==============================================
    # NAVEGACION SEGURA
    # ==============================================

    def navegar(self, comando):

        if self.consulta_activa:

            salir = messagebox.askyesno(

                "Consulta sin guardar",

                "Hay una consulta en proceso.\n"

                "Deseas descartar los cambios?"

            )

            if not salir:
                return

            self.consulta_activa = False

            self.generacion += 1

            self.respuestas = {}

            self.registros_gestuales = []

            self.respuestas_gestuales = set()

            self.resultado_actual = None

        comando()

    def cerrar_sesion(self):

        mensaje = "Deseas cerrar la sesion?"

        if self.consulta_activa:

            mensaje += (
                "\nLa consulta sin guardar se perdera."
            )

        if not messagebox.askyesno(
            "Cerrar sesion",
            mensaje
        ):

            return

        self.generacion += 1

        self.registrar_actividad(
            "CIERRE_SESION",
            "Sesion finalizada"
        )

        self.medico = None

        self.paciente = None

        self.respuestas = {}

        self.registros_gestuales = []

        self.respuestas_gestuales = set()

        self.resultado_actual = None

        self.consulta_activa = False

        self.mostrar_login()

    def cerrar_aplicacion(self):

        if self.consulta_activa:

            if not messagebox.askyesno(

                "Salir",

                "Hay una consulta sin guardar.\n"

                "Deseas cerrar la aplicacion?"

            ):

                return

        if self.medico is not None:

            self.registrar_actividad(
                "CIERRE_APLICACION",
                "Aplicacion finalizada"
            )

        self.generacion += 1

        self.root.destroy()


# ==================================================
# PROGRAMA PRINCIPAL
# ==================================================

if __name__ == "__main__":

    root = tk.Tk()

    if not RUTA_DB.exists():

        root.withdraw()

        messagebox.showerror(
            "Base de datos no encontrada",
            "Ejecuta primero crear_base_datos.py"
        )

        root.destroy()

    else:

        app = MedgestAIGestual(root)

        root.mainloop()