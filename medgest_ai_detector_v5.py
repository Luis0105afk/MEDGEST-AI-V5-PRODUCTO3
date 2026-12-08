
import os

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import tkinter as tk

from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from PIL import Image, ImageTk
from collections import deque, Counter
from datetime import datetime

import cv2
import numpy as np
import json
import time
import threading
import queue
import tensorflow as tf

from detector_gestos_v5 import DetectorGestosV5
from entrenar_modelo_v5 import procesar_imagen

# ==========================================================
# CONFIGURACION
# ==========================================================

BASE = Path(__file__).resolve().parent

CARPETA_FOTOS = BASE / "fotografias_demo_v5"

RUTA_MODELO = BASE / "modelo_gestos_v5.keras"

RUTA_ETIQUETAS = BASE / "etiquetas_v5.json"

ETIQUETAS = [
    "1_DEDO",
    "2_DEDOS",
    "MANO_COMPLETA",
    "PULGAR_ARRIBA",
    "PUNO",
    "SIN_MANO"
]

NOMBRES = {
    "1_DEDO": "Un dedo",
    "2_DEDOS": "Dos dedos",
    "MANO_COMPLETA": "Mano completa",
    "PULGAR_ARRIBA": "Pulgar arriba",
    "PUNO": "Puño",
    "SIN_MANO": "Sin mano",
    "NO_RECONOCIDO": "No reconocido",
    "ESPERANDO": "Esperando"
}

UMBRAL = 70.0

FONDO = "#0B1220"
PANEL = "#152238"
PANEL_CLARO = "#203149"
VERDE = "#10B981"
VERDE_CLARO = "#6EE7B7"
BLANCO = "#F1F5F9"
GRIS = "#94A3B8"
AZUL = "#2563EB"
AMARILLO = "#FBBF24"
ROJO = "#EF4444"

FUENTE = "Segoe UI"

# ==========================================================
# APLICACION
# ==========================================================

class MedgestDetectorV5:

    def __init__(self, root):

        self.root = root

        self.root.title(
            "MEDGEST AI | Detector de señas V5"
        )

        self.root.geometry("1250x850")

        self.root.minsize(1050, 700)

        self.root.configure(bg=FONDO)

        try:
            self.root.state("zoomed")
        except Exception:
            pass

        self.camara = None

        self.camara_activa = False

        self.procesando = False

        self.cerrado = False

        self.modelo = None

        self.detector = None

        self.imagen_actual = None

        self.frame_actual = None

        self.frame_geometrico = None

        self.resultado_actual = None

        self.modo = "FOTOGRAFIA"

        self.gesto_seleccionado = "1_DEDO"

        self.foto_seleccionada = 0

        self.fotos_disponibles = []

        self.cola_resultados = queue.Queue()

        self.bloqueo_detector = threading.Lock()

        self.evento_camara = threading.Event()

        self.hilo_camara = None

        self.hilo_foto = None

        self.hilo_inicio = None

        self.generacion = 0

        self.preparado = False

        self.historial_geometrico = deque(
            maxlen=6
        )

        self.barras = {}

        self.porcentajes = {}

        self.botones_gestos = {}

        self.botones_fotos = []

        self.crear_estilos()

        self.crear_interfaz()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.cerrar
        )

        self.root.after(
            50,
            self.revisar_resultados
        )

        self.root.after(
            30,
            self.actualizar_camara
        )

        self.hilo_inicio = threading.Thread(
            target=self.cargar_recursos,
            daemon=True
        )

        self.hilo_inicio.start()

    # ======================================================
    # ESTILOS
    # ======================================================

    def crear_estilos(self):

        estilo = ttk.Style()

        estilo.theme_use("clam")

        estilo.configure(
            "Medgest.Horizontal.TProgressbar",
            troughcolor=PANEL_CLARO,
            background=VERDE,
            bordercolor=PANEL_CLARO,
            lightcolor=VERDE,
            darkcolor=VERDE,
            thickness=12
        )

        estilo.configure(
            "Treeview",
            background=PANEL_CLARO,
            foreground=BLANCO,
            fieldbackground=PANEL_CLARO,
            rowheight=28,
            borderwidth=0,
            font=(FUENTE, 10)
        )

        estilo.configure(
            "Treeview.Heading",
            background=PANEL,
            foreground=VERDE_CLARO,
            font=(FUENTE, 10, "bold")
        )

        estilo.map(
            "Treeview",
            background=[
                ("selected", AZUL)
            ]
        )

    def texto(
        self,
        padre,
        contenido,
        tamano=11,
        color=BLANCO,
        fondo=PANEL,
        negrita=False
    ):

        return tk.Label(
            padre,
            text=contenido,
            bg=fondo,
            fg=color,
            font=(
                FUENTE,
                tamano,
                "bold" if negrita else "normal"
            )
        )

    def boton(
        self,
        padre,
        contenido,
        comando,
        color=AZUL
    ):

        return tk.Button(
            padre,
            text=contenido,
            command=comando,
            bg=color,
            fg=BLANCO,
            activebackground=VERDE,
            activeforeground=BLANCO,
            relief="flat",
            bd=0,
            padx=12,
            pady=9,
            cursor="hand2",
            font=(FUENTE, 10, "bold")
        )

    # ======================================================
    # INTERFAZ PRINCIPAL
    # ======================================================

    def crear_interfaz(self):

        encabezado = tk.Frame(
            self.root,
            bg=PANEL
        )

        encabezado.pack(
            fill="x"
        )

        self.texto(
            encabezado,
            "MEDGEST AI | DETECTOR V5",
            23,
            VERDE_CLARO,
            negrita=True
        ).pack(
            anchor="w",
            padx=20,
            pady=(12, 0)
        )

        self.texto(
            encabezado,
            "Reconocimiento geométrico y red neuronal convolucional",
            11,
            GRIS
        ).pack(
            anchor="w",
            padx=22,
            pady=(0, 12)
        )

        # Barra inferior permanente

        self.estado = self.texto(
            self.root,
            "Cargando recursos...",
            11,
            AMARILLO,
            FONDO
        )

        self.estado.pack(
            side="bottom",
            fill="x",
            pady=8
        )

        # Area desplazable

        area = tk.Frame(
            self.root,
            bg=FONDO
        )

        area.pack(
            fill="both",
            expand=True
        )

        lateral = tk.Frame(
            area,
            bg=PANEL,
            width=38
        )

        lateral.pack(
            side="right",
            fill="y"
        )

        self.canvas = tk.Canvas(
            area,
            bg=FONDO,
            highlightthickness=0
        )

        self.canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.boton(
            lateral,
            "▲",
            lambda: self.canvas.yview_scroll(
                -3, "units"
            ),
            PANEL_CLARO
        ).pack(fill="x")

        self.boton(
            lateral,
            "▼",
            lambda: self.canvas.yview_scroll(
                3, "units"
            ),
            PANEL_CLARO
        ).pack(
            side="bottom",
            fill="x"
        )

        scroll = ttk.Scrollbar(
            lateral,
            orient="vertical",
            command=self.canvas.yview
        )

        scroll.pack(
            fill="y",
            expand=True
        )

        self.canvas.configure(
            yscrollcommand=scroll.set
        )

        self.contenido = tk.Frame(
            self.canvas,
            bg=FONDO
        )

        self.ventana_canvas = (
            self.canvas.create_window(
                (0, 0),
                window=self.contenido,
                anchor="nw"
            )
        )

        self.contenido.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox(
                    "all"
                )
            )
        )

        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(
                self.ventana_canvas,
                width=e.width
            )
        )

        self.root.bind(
            "<MouseWheel>",
            self.desplazar,
            add="+"
        )

        # Modos de funcionamiento

        modos = tk.Frame(
            self.contenido,
            bg=PANEL
        )

        modos.pack(
            fill="x",
            padx=12,
            pady=12
        )

        self.boton(
            modos,
            "MODO FOTOGRAFÍAS",
            self.modo_fotografias
        ).pack(
            side="left",
            padx=8,
            pady=8
        )

        self.boton(
            modos,
            "INICIAR CÁMARA",
            self.iniciar_camara,
            VERDE
        ).pack(
            side="left",
            padx=8
        )

        self.boton(
            modos,
            "DETENER CÁMARA",
            self.detener_camara,
            ROJO
        ).pack(
            side="left",
            padx=8
        )

        self.boton(
            modos,
            "CAPTURAR Y ANALIZAR",
            self.capturar_fotografia,
            AZUL
        ).pack(
            side="left",
            padx=8
        )

        self.indicador_modo = self.texto(
            modos,
            "MODO: FOTOGRAFÍAS",
            11,
            VERDE_CLARO,
            negrita=True
        )

        self.indicador_modo.pack(
            side="right",
            padx=12
        )

        principal = tk.Frame(
            self.contenido,
            bg=FONDO
        )

        principal.pack(
            fill="both",
            padx=12
        )

        principal.columnconfigure(
            0, weight=1
        )

        principal.columnconfigure(
            1, weight=1
        )

        izquierda = tk.Frame(
            principal,
            bg=PANEL
        )

        izquierda.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 6)
        )

        derecha = tk.Frame(
            principal,
            bg=PANEL
        )

        derecha.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(6, 0)
        )

        # PANEL IZQUIERDO

        self.texto(
            izquierda,
            "IMAGEN DE ENTRADA",
            15,
            VERDE_CLARO,
            negrita=True
        ).pack(
            anchor="w",
            padx=14,
            pady=12
        )

        self.preview = tk.Label(
            izquierda,
            bg="#080F1B"
        )

        self.preview.pack(
            padx=12,
            pady=5
        )

        self.poner_imagen(
            self.preview,
            np.zeros(
                (350, 480, 3),
                dtype=np.uint8
            ),
            480,
            350
        )

        self.info_foto = self.texto(
            izquierda,
            "Selecciona una fotografía",
            10,
            GRIS
        )

        self.info_foto.pack(
            pady=8
        )

        self.texto(
            izquierda,
            "SEÑAS DISPONIBLES",
            12,
            VERDE_CLARO,
            negrita=True
        ).pack(
            anchor="w",
            padx=14
        )

        gestos = tk.Frame(
            izquierda,
            bg=PANEL
        )

        gestos.pack(
            fill="x",
            padx=10,
            pady=8
        )

        for i, etiqueta in enumerate(
            ETIQUETAS
        ):

            boton = self.boton(
                gestos,
                NOMBRES[etiqueta],
                lambda g=etiqueta:
                    self.seleccionar_gesto(g),
                PANEL_CLARO
            )

            boton.grid(
                row=i // 3,
                column=i % 3,
                sticky="ew",
                padx=4,
                pady=4
            )

            self.botones_gestos[
                etiqueta
            ] = boton

        for i in range(3):

            gestos.columnconfigure(
                i,
                weight=1
            )

        self.texto(
            izquierda,
            "FOTOGRAFÍAS DE DEMOSTRACIÓN",
            11,
            VERDE_CLARO,
            negrita=True
        ).pack(
            anchor="w",
            padx=14,
            pady=(10, 0)
        )

        fotos = tk.Frame(
            izquierda,
            bg=PANEL
        )

        fotos.pack(
            fill="x",
            padx=10,
            pady=8
        )

        for i in range(5):

            boton = self.boton(
                fotos,
                f"Foto {i + 1}",
                lambda n=i:
                    self.seleccionar_foto(n),
                PANEL_CLARO
            )

            boton.pack(
                side="left",
                fill="x",
                expand=True,
                padx=3
            )

            self.botones_fotos.append(
                boton
            )

        acciones = tk.Frame(
            izquierda,
            bg=PANEL
        )

        acciones.pack(
            fill="x",
            padx=10,
            pady=12
        )

        self.boton(
            acciones,
            "CARGAR FOTOGRAFÍA",
            self.cargar_fotografia
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=4
        )

        self.boton_analizar = self.boton(
            acciones,
            "ANALIZAR CNN V5",
            self.analizar_fotografia,
            VERDE
        )

        self.boton_analizar.pack(
            side="left",
            fill="x",
            expand=True,
            padx=4
        )

        self.boton_analizar.configure(
            state="disabled"
        )

        # PANEL DERECHO

        self.texto(
            derecha,
            "RESULTADOS DE RECONOCIMIENTO",
            15,
            VERDE_CLARO,
            negrita=True
        ).pack(
            anchor="w",
            padx=14,
            pady=12
        )

        self.texto(
            derecha,
            "MEDIAPIPE V5.3",
            10,
            GRIS
        ).pack(
            anchor="w",
            padx=14
        )

        self.resultado_geometrico = self.texto(
            derecha,
            "Esperando imagen",
            22,
            VERDE_CLARO,
            negrita=True
        )

        self.resultado_geometrico.pack(
            anchor="w",
            padx=14,
            pady=(0, 4)
        )

        self.estabilidad = self.texto(
            derecha,
            "Estabilidad: --",
            10,
            GRIS
        )

        self.estabilidad.pack(
            anchor="w",
            padx=14
        )

        self.texto(
            derecha,
            "RED NEURONAL CNN V5",
            10,
            GRIS
        ).pack(
            anchor="w",
            padx=14,
            pady=(14, 0)
        )

        self.resultado_cnn = self.texto(
            derecha,
            "Sin análisis",
            22,
            BLANCO,
            negrita=True
        )

        self.resultado_cnn.pack(
            anchor="w",
            padx=14
        )

        self.confianza = self.texto(
            derecha,
            "Confianza CNN: --",
            14,
            AMARILLO
        )

        self.confianza.pack(
            anchor="w",
            padx=14,
            pady=4
        )

        for etiqueta in ETIQUETAS:

            fila = tk.Frame(
                derecha,
                bg=PANEL
            )

            fila.pack(
                fill="x",
                padx=14,
                pady=4
            )

            superior = tk.Frame(
                fila,
                bg=PANEL
            )

            superior.pack(
                fill="x"
            )

            self.texto(
                superior,
                NOMBRES[etiqueta],
                10
            ).pack(
                side="left"
            )

            porcentaje = self.texto(
                superior,
                "0.00%",
                10,
                GRIS
            )

            porcentaje.pack(
                side="right"
            )

            barra = ttk.Progressbar(
                fila,
                maximum=100,
                style=(
                    "Medgest.Horizontal."
                    "TProgressbar"
                )
            )

            barra.pack(
                fill="x",
                pady=(3, 0)
            )

            self.barras[
                etiqueta
            ] = barra

            self.porcentajes[
                etiqueta
            ] = porcentaje

        self.validacion = self.texto(
            derecha,
            "Esperando análisis CNN",
            12,
            AMARILLO,
            negrita=True
        )

        self.validacion.pack(
            pady=12
        )

        self.texto(
            derecha,
            "IMAGEN PROCESADA POR LA CNN",
            11,
            VERDE_CLARO,
            negrita=True
        ).pack()

        self.preview_procesada = tk.Label(
            derecha,
            bg="#080F1B"
        )

        self.preview_procesada.pack(
            pady=8
        )

        self.poner_imagen(
            self.preview_procesada,
            np.zeros(
                (128, 128, 3),
                dtype=np.uint8
            ),
            128,
            128
        )

        self.tiempo = self.texto(
            derecha,
            "Tiempo de análisis: --",
            10,
            GRIS
        )

        self.tiempo.pack(
            pady=(0, 12)
        )

        # HISTORIAL

        panel_historial = tk.Frame(
            self.contenido,
            bg=PANEL
        )

        panel_historial.pack(
            fill="x",
            padx=12,
            pady=12
        )

        cabecera = tk.Frame(
            panel_historial,
            bg=PANEL
        )

        cabecera.pack(
            fill="x",
            padx=12,
            pady=10
        )

        self.texto(
            cabecera,
            "HISTORIAL DE PREDICCIONES",
            14,
            VERDE_CLARO,
            negrita=True
        ).pack(
            side="left"
        )

        self.boton(
            cabecera,
            "LIMPIAR HISTORIAL",
            self.limpiar_historial,
            PANEL_CLARO
        ).pack(
            side="right"
        )

        columnas = (
            "hora",
            "origen",
            "geometria",
            "cnn",
            "confianza",
            "estado"
        )

        self.historial = ttk.Treeview(
            panel_historial,
            columns=columnas,
            show="headings",
            height=7
        )

        titulos = [
            "Hora",
            "Origen",
            "MediaPipe",
            "CNN V5",
            "Confianza",
            "Estado"
        ]

        for columna, titulo in zip(
            columnas,
            titulos
        ):

            self.historial.heading(
                columna,
                text=titulo
            )

            self.historial.column(
                columna,
                width=145,
                anchor="center"
            )

        self.historial.pack(
            fill="x",
            padx=12,
            pady=(0, 12)
        )

        self.texto(
            self.contenido,
            "MEDGEST AI V5 | Prototipo académico",
            10,
            GRIS,
            FONDO
        ).pack(
            pady=12
        )

    # ======================================================
    # CARGA DE RECURSOS
    # ======================================================

    def cargar_recursos(self):

        try:

            with open(
                RUTA_ETIQUETAS,
                "r",
                encoding="utf-8"
            ) as archivo:

                etiquetas = json.load(
                    archivo
                )

            if (
                len(etiquetas) != 6
                or set(etiquetas) != set(ETIQUETAS)
            ):

                raise ValueError(
                    "Etiquetas CNN incorrectas"
                )

            self.etiquetas_modelo = etiquetas

            self.modelo = (
                tf.keras.models.load_model(
                    str(RUTA_MODELO),
                    compile=False
                )
            )

            if tuple(
                self.modelo.input_shape[1:]
            ) != (128, 128, 3):

                raise ValueError(
                    "Modelo CNN V5 incompatible"
                )

            self.detector = DetectorGestosV5()

            self.modelo(
                np.zeros(
                    (1, 128, 128, 3),
                    dtype=np.float32
                ),
                training=False
            )

            self.cola_resultados.put(
                ("LISTO", None)
            )

        except Exception as error:

            self.cola_resultados.put(
                ("ERROR", str(error))
            )

    # ======================================================
    # IMAGENES
    # ======================================================

    def poner_imagen(
        self,
        etiqueta,
        imagen,
        ancho,
        alto,
        rgb=False
    ):

        if imagen is None:
            return

        imagen = np.clip(
            imagen,
            0,
            255
        ).astype(np.uint8)

        if not rgb:

            imagen = cv2.cvtColor(
                imagen,
                cv2.COLOR_BGR2RGB
            )

        pil = Image.fromarray(imagen)

        pil.thumbnail(
            (ancho, alto),
            Image.Resampling.LANCZOS
        )

        fondo = Image.new(
            "RGB",
            (ancho, alto),
            "#080F1B"
        )

        fondo.paste(
            pil,
            (
                (ancho - pil.width) // 2,
                (alto - pil.height) // 2
            )
        )

        foto = ImageTk.PhotoImage(
            fondo
        )

        etiqueta.configure(
            image=foto
        )

        etiqueta.image = foto

    def leer_imagen(self, ruta):

        datos = np.fromfile(
            str(ruta),
            dtype=np.uint8
        )

        return cv2.imdecode(
            datos,
            cv2.IMREAD_COLOR
        )

    def seleccionar_gesto(self, gesto):

        if self.procesando:
            return

        self.modo_fotografias()

        self.gesto_seleccionado = gesto

        carpeta = CARPETA_FOTOS / gesto

        self.fotos_disponibles = [

            ruta

            for ruta in sorted(
                carpeta.glob("*")
            )

            if ruta.suffix.lower() in (
                ".jpg",
                ".jpeg",
                ".png",
                ".webp"
            )

        ]

        for etiqueta, boton in (
            self.botones_gestos.items()
        ):

            boton.configure(
                bg=VERDE
                if etiqueta == gesto
                else PANEL_CLARO
            )

        for i, boton in enumerate(
            self.botones_fotos
        ):

            boton.configure(
                state="normal"
                if i < len(
                    self.fotos_disponibles
                )
                else "disabled"
            )

        if self.fotos_disponibles:

            self.seleccionar_foto(0)

        else:

            self.estado.configure(
                text="No se encontraron fotografías",
                fg=ROJO
            )

    def seleccionar_foto(self, indice):

        if self.procesando:
            return

        if indice >= len(
            self.fotos_disponibles
        ):

            return

        self.modo_fotografias()

        ruta = self.fotos_disponibles[
            indice
        ]

        imagen = self.leer_imagen(
            ruta
        )

        if imagen is None:

            messagebox.showerror(
                "Error",
                "No se pudo abrir la fotografía."
            )

            return

        self.imagen_actual = imagen

        self.foto_seleccionada = indice

        self.origen_actual = ruta.name

        for i, boton in enumerate(
            self.botones_fotos
        ):

            boton.configure(
                bg=VERDE
                if i == indice
                else PANEL_CLARO
            )

        self.poner_imagen(
            self.preview,
            imagen,
            480,
            350
        )

        self.info_foto.configure(
            text=ruta.name
        )

        self.limpiar_resultados()

        self.estado.configure(
            text="Fotografía lista para analizar",
            fg=VERDE_CLARO
        )

    def cargar_fotografia(self):

        if self.procesando:
            return

        ruta = filedialog.askopenfilename(
            title="Seleccionar fotografía",
            filetypes=[
                (
                    "Imágenes",
                    "*.jpg *.jpeg *.png *.webp"
                )
            ]
        )

        if not ruta:
            return

        imagen = self.leer_imagen(
            ruta
        )

        if imagen is None:

            messagebox.showerror(
                "Error",
                "Fotografía inválida."
            )

            return

        self.modo_fotografias()

        self.imagen_actual = imagen

        self.origen_actual = Path(
            ruta
        ).name

        self.poner_imagen(
            self.preview,
            imagen,
            480,
            350
        )

        self.info_foto.configure(
            text=self.origen_actual
        )

        self.limpiar_resultados()

    # ======================================================
    # ANALISIS CNN
    # ======================================================

    def analizar_fotografia(self):

        if not self.preparado:

            messagebox.showwarning(
                "Espera",
                "El modelo todavía está cargando."
            )

            return

        if self.procesando:
            return

        if self.imagen_actual is None:

            messagebox.showwarning(
                "Aviso",
                "Selecciona una fotografía."
            )

            return

        self.procesando = True

        self.boton_analizar.configure(
            state="disabled"
        )

        self.estado.configure(
            text="Analizando fotografía con CNN V5...",
            fg=AMARILLO
        )

        imagen = self.imagen_actual.copy()

        origen = getattr(
            self,
            "origen_actual",
            "Fotografía"
        )

        self.hilo_foto = threading.Thread(
            target=self.procesar_fotografia,
            args=(imagen, origen),
            daemon=True
        )

        self.hilo_foto.start()

    def procesar_fotografia(
        self,
        imagen,
        origen
    ):

        inicio = time.perf_counter()

        try:

            with self.bloqueo_detector:

                geometria = self.detector.analizar(
                    imagen
                )

                procesada, localizada = (
                    procesar_imagen(
                        imagen,
                        self.detector,
                        resultado=geometria
                    )
                )

                dibujada = imagen.copy()

                salida = self.detector.dibujar(
                    dibujada,
                    geometria
                )

                if isinstance(
                    salida,
                    np.ndarray
                ):

                    dibujada = salida

            entrada = np.expand_dims(
                procesada.astype(np.float32),
                axis=0
            )

            # El modelo contiene Rescaling.
            # No dividir nuevamente entre 255.

            probabilidades = self.modelo(
                entrada,
                training=False
            ).numpy()[0]

            if not np.isfinite(
                probabilidades
            ).all():

                raise ValueError(
                    "Probabilidades inválidas"
                )

            indice = int(
                np.argmax(probabilidades)
            )

            gesto = self.etiquetas_modelo[
                indice
            ]

            confianza = float(
                probabilidades[indice] * 100
            )

            resultado = {

                "gesto": gesto,

                "geometria": geometria.get(
                    "gesto",
                    "NO_RECONOCIDO"
                ),

                "confianza": confianza,

                "probabilidades": {

                    etiqueta: float(
                        probabilidades[i] * 100
                    )

                    for i, etiqueta in enumerate(
                        self.etiquetas_modelo
                    )

                },

                "procesada": procesada,

                "dibujada": dibujada,

                "origen": origen,

                "tiempo": (
                    time.perf_counter() - inicio
                ) * 1000

            }

            self.cola_resultados.put(
                ("FOTO", resultado)
            )

        except Exception as error:

            self.cola_resultados.put(
                ("ERROR_FOTO", str(error))
            )

    def mostrar_resultado(self, resultado):

        self.resultado_actual = resultado

        gesto = resultado["gesto"]

        geometria = resultado["geometria"]

        confianza = resultado["confianza"]

        self.resultado_geometrico.configure(
            text=NOMBRES.get(
                geometria,
                geometria
            )
        )

        self.resultado_cnn.configure(
            text=NOMBRES.get(
                gesto,
                gesto
            )
        )

        self.confianza.configure(
            text=f"Confianza CNN: {confianza:.2f}%"
        )

        for etiqueta in ETIQUETAS:

            valor = resultado[
                "probabilidades"
            ][etiqueta]

            self.barras[
                etiqueta
            ]["value"] = valor

            self.porcentajes[
                etiqueta
            ].configure(
                text=f"{valor:.2f}%"
            )

        if confianza < UMBRAL:

            estado = "CONFIANZA BAJA"

            color = AMARILLO

        elif geometria != gesto:

            estado = "CNN ≥ 70% | DISCREPANCIA"

            color = AMARILLO

        else:

            estado = "CNN ≥ 70% | COINCIDENCIA"

            color = VERDE_CLARO

        self.validacion.configure(
            text=estado,
            fg=color
        )

        self.poner_imagen(
            self.preview,
            resultado["dibujada"],
            480,
            350
        )

        self.poner_imagen(
            self.preview_procesada,
            resultado["procesada"],
            128,
            128,
            rgb=True
        )

        self.tiempo.configure(
            text=(
                "Tiempo de análisis: "
                f"{resultado['tiempo']:.1f} ms"
            )
        )

        self.historial.insert(
            "",
            0,
            values=(
                datetime.now().strftime(
                    "%H:%M:%S"
                ),
                resultado["origen"],
                NOMBRES.get(
                    geometria,
                    geometria
                ),
                NOMBRES.get(
                    gesto,
                    gesto
                ),
                f"{confianza:.2f}%",
                estado
            )
        )

        self.procesando = False

        self.boton_analizar.configure(
            state="normal"
        )

        self.estado.configure(
            text="Análisis finalizado",
            fg=VERDE_CLARO
        )

    # ======================================================
    # CAMARA
    # ======================================================

    def iniciar_camara(self):

        if not self.preparado:

            messagebox.showwarning(
                "Espera",
                "Los recursos siguen cargando."
            )

            return

        if self.procesando:
            return

        if self.camara_activa:
            return

        if (
            self.hilo_camara is not None
            and self.hilo_camara.is_alive()
        ):

            self.estado.configure(
                text="Esperando cierre del análisis anterior",
                fg=AMARILLO
            )

            return

        camara = cv2.VideoCapture(
            0,
            cv2.CAP_DSHOW
        )

        if not camara.isOpened():

            camara.release()

            camara = cv2.VideoCapture(0)

        if not camara.isOpened():

            camara.release()

            messagebox.showerror(
                "Error",
                "No se pudo abrir la cámara."
            )

            return

        camara.set(
            cv2.CAP_PROP_FRAME_WIDTH,
            640
        )

        camara.set(
            cv2.CAP_PROP_FRAME_HEIGHT,
            480
        )

        self.camara = camara

        self.camara_activa = True

        self.modo = "CAMARA"

        self.generacion += 1

        self.frame_actual = None

        self.frame_geometrico = None

        self.historial_geometrico.clear()

        self.evento_camara.clear()

        self.limpiar_resultados()

        self.indicador_modo.configure(
            text="MODO: CÁMARA"
        )

        self.info_foto.configure(
            text="Reconocimiento geométrico en vivo"
        )

        self.resultado_cnn.configure(
            text="CNN bajo demanda"
        )

        self.estado.configure(
            text="Cámara activa | MediaPipe V5.3",
            fg=VERDE_CLARO
        )

        self.hilo_camara = threading.Thread(
            target=self.procesar_camara,
            args=(self.generacion,),
            daemon=True
        )

        self.hilo_camara.start()

    def actualizar_camara(self):

        if self.cerrado:
            return

        if (
            self.camara_activa
            and self.camara is not None
        ):

            correcto, frame = (
                self.camara.read()
            )

            if correcto:

                frame = cv2.flip(
                    frame,
                    1
                )

                self.frame_actual = (
                    frame.copy()
                )

                vista = frame.copy()

                resultado = (
                    self.frame_geometrico
                )

                if resultado is not None:

                    try:

                        # Dibujar los últimos puntos
                        # disponibles sobre el video.

                        puntos = resultado.get(
                            "puntos"
                        )

                        if puntos is not None:

                            from detector_gestos_v5 import (
                                CONEXIONES
                            )

                            puntos = np.asarray(
                                puntos
                            )

                            if len(puntos) >= 21:

                                for a, b in CONEXIONES:

                                    p1 = tuple(
                                        puntos[a][:2].astype(int)
                                    )

                                    p2 = tuple(
                                        puntos[b][:2].astype(int)
                                    )

                                    cv2.line(
                                        vista,
                                        p1,
                                        p2,
                                        (60, 220, 100),
                                        2
                                    )

                                for punto in puntos:

                                    cv2.circle(
                                        vista,
                                        tuple(
                                            punto[:2].astype(int)
                                        ),
                                        4,
                                        (0, 230, 255),
                                        -1
                                    )

                    except Exception:
                        pass

                self.poner_imagen(
                    self.preview,
                    vista,
                    480,
                    350
                )

        self.root.after(
            30,
            self.actualizar_camara
        )

    def procesar_camara(self, generacion):

        while not self.evento_camara.is_set():

            frame = self.frame_actual

            if frame is None:

                time.sleep(0.05)

                continue

            try:

                with self.bloqueo_detector:

                    resultado = (
                        self.detector.analizar(
                            frame.copy()
                        )
                    )

                self.cola_resultados.put(
                    (
                        "CAMARA",
                        (
                            generacion,
                            resultado
                        )
                    )
                )

            except Exception as error:

                self.cola_resultados.put(
                    (
                        "ERROR_CAMARA",
                        (
                            generacion,
                            str(error)
                        )
                    )
                )

                break

            self.evento_camara.wait(
                0.10
            )

    def mostrar_geometria(
        self,
        resultado
    ):

        self.frame_geometrico = resultado

        gesto = resultado.get(
            "gesto",
            "NO_RECONOCIDO"
        )

        if gesto in (
            "SIN_MANO",
            "NO_RECONOCIDO"
        ):

            self.historial_geometrico.clear()

            estable = gesto

            porcentaje = 0

        else:

            self.historial_geometrico.append(
                gesto
            )

            dominante, cantidad = Counter(
                self.historial_geometrico
            ).most_common(1)[0]

            porcentaje = (
                cantidad / 6 * 100
            )

            if (
                len(
                    self.historial_geometrico
                ) == 6
                and cantidad >= 5
                and dominante == gesto
            ):

                estable = dominante

            else:

                estable = "ESPERANDO"

        self.resultado_geometrico.configure(
            text=NOMBRES.get(
                estable,
                estable
            )
        )

        self.estabilidad.configure(
            text=(
                "Estabilidad geométrica: "
                f"{porcentaje:.0f}%"
            )
        )

        self.tiempo.configure(
            text=(
                "Análisis geométrico: "
                f"{resultado.get('tiempo_ms', 0):.1f} ms"
            )
        )

    def detener_camara(self):

        self.camara_activa = False

        self.generacion += 1

        self.evento_camara.set()

        if self.camara is not None:

            self.camara.release()

            self.camara = None

        self.frame_geometrico = None

        self.historial_geometrico.clear()

        self.modo = "FOTOGRAFIA"

        self.indicador_modo.configure(
            text="MODO: FOTOGRAFÍAS"
        )

        self.estado.configure(
            text="Cámara detenida",
            fg=GRIS
        )

    def modo_fotografias(self):

        if self.procesando:
            return

        if self.camara_activa:

            self.detener_camara()

        self.modo = "FOTOGRAFIA"

        self.indicador_modo.configure(
            text="MODO: FOTOGRAFÍAS"
        )

    def capturar_fotografia(self):

        if self.procesando:
            return

        if (
            not self.camara_activa
            or self.frame_actual is None
        ):

            messagebox.showwarning(
                "Aviso",
                "Primero inicia la cámara."
            )

            return

        imagen = self.frame_actual.copy()

        self.detener_camara()

        self.imagen_actual = imagen

        self.origen_actual = (
            "Captura de cámara"
        )

        self.poner_imagen(
            self.preview,
            imagen,
            480,
            350
        )

        self.info_foto.configure(
            text="Captura de cámara"
        )

        self.limpiar_resultados()

        self.analizar_fotografia()

    # ======================================================
    # RESULTADOS DE HILOS
    # ======================================================

    def revisar_resultados(self):

        if self.cerrado:
            return

        for _ in range(20):

            try:

                tipo, datos = (
                    self.cola_resultados.get_nowait()
                )

            except queue.Empty:

                break

            if tipo == "LISTO":

                self.preparado = True

                self.boton_analizar.configure(
                    state="normal"
                )

                self.estado.configure(
                    text="CNN V5 y MediaPipe preparados",
                    fg=VERDE_CLARO
                )

                self.seleccionar_gesto(
                    "1_DEDO"
                )

            elif tipo == "FOTO":

                self.mostrar_resultado(
                    datos
                )

            elif tipo == "CAMARA":

                generacion, resultado = datos

                if (
                    self.camara_activa
                    and generacion == self.generacion
                ):

                    self.mostrar_geometria(
                        resultado
                    )

            elif tipo == "ERROR_CAMARA":

                generacion, error = datos

                if generacion == self.generacion:

                    self.detener_camara()

                    self.estado.configure(
                        text=error,
                        fg=ROJO
                    )

            elif tipo == "ERROR_FOTO":

                self.procesando = False

                self.boton_analizar.configure(
                    state="normal"
                )

                self.estado.configure(
                    text="Error durante el análisis",
                    fg=ROJO
                )

                messagebox.showerror(
                    "Error",
                    datos
                )

            elif tipo == "ERROR":

                self.estado.configure(
                    text="Error al cargar recursos",
                    fg=ROJO
                )

                messagebox.showerror(
                    "Error",
                    datos
                )

        self.root.after(
            50,
            self.revisar_resultados
        )

    # ======================================================
    # FUNCIONES AUXILIARES
    # ======================================================

    def limpiar_resultados(self):

        self.resultado_actual = None

        self.resultado_geometrico.configure(
            text="Esperando"
        )

        self.resultado_cnn.configure(
            text="Sin análisis"
        )

        self.confianza.configure(
            text="Confianza CNN: --"
        )

        self.estabilidad.configure(
            text="Estabilidad: --"
        )

        self.validacion.configure(
            text="Esperando análisis CNN",
            fg=AMARILLO
        )

        self.tiempo.configure(
            text="Tiempo de análisis: --"
        )

        for etiqueta in ETIQUETAS:

            self.barras[
                etiqueta
            ]["value"] = 0

            self.porcentajes[
                etiqueta
            ].configure(
                text="0.00%"
            )

        self.poner_imagen(
            self.preview_procesada,
            np.zeros(
                (128, 128, 3),
                dtype=np.uint8
            ),
            128,
            128
        )

    def limpiar_historial(self):

        for elemento in (
            self.historial.get_children()
        ):

            self.historial.delete(
                elemento
            )

    def desplazar(self, evento):

        if isinstance(
            evento.widget,
            (ttk.Treeview, tk.Text)
        ):

            return

        self.canvas.yview_scroll(
            int(-evento.delta / 120),
            "units"
        )

    def cerrar(self):

        if (
            self.hilo_inicio is not None
            and self.hilo_inicio.is_alive()
        ):

            messagebox.showwarning(
                "Espera",
                "Los recursos todavía están cargando."
            )

            return

        if self.procesando:

            messagebox.showwarning(
                "Espera",
                "Espera a que termine el análisis."
            )

            return

        self.detener_camara()

        self.esperar_cierre()

    def esperar_cierre(self):

        if (
            self.hilo_camara is not None
            and self.hilo_camara.is_alive()
        ):

            self.root.after(
                100,
                self.esperar_cierre
            )

            return

        self.cerrado = True

        if self.detector is not None:

            self.detector.cerrar()

        self.root.destroy()

# ==========================================================
# EJECUCION
# ==========================================================

if __name__ == "__main__":

    root = tk.Tk()

    app = MedgestDetectorV5(root)

    root.mainloop()