
import os

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import cv2
import numpy as np
import tkinter as tk
import threading
import queue
import time
import json
import uuid

from pathlib import Path
from datetime import datetime
from tkinter import ttk, messagebox
from PIL import Image, ImageTk

from detector_gestos_v5 import DetectorGestosV5


# ==========================================
# CONFIGURACION GENERAL
# ==========================================

BASE = Path(__file__).resolve().parent

DATASET = BASE / "dataset_v5"

GESTOS = {
    "1_DEDO": "UN DEDO",
    "2_DEDOS": "DOS DEDOS",
    "MANO_COMPLETA": "MANO COMPLETA",
    "PULGAR_ARRIBA": "PULGAR ARRIBA",
    "PUNO": "PUÑO",
    "SIN_MANO": "SIN MANO"
}

INSTRUCCIONES = {
    "1_DEDO":
        "Extiende el dedo indice y cierra los demas.",

    "2_DEDOS":
        "Extiende el indice y el dedo medio.",

    "MANO_COMPLETA":
        "Abre completamente los cinco dedos.",

    "PULGAR_ARRIBA":
        "Cierra los dedos y levanta el pulgar.",

    "PUNO":
        "Cierra completamente la mano.",

    "SIN_MANO":
        "Retira las manos del campo de la camara."
}

ETIQUETAS = list(GESTOS)

CONJUNTOS = [
    "entrenamiento",
    "validacion",
    "prueba"
]

METAS = {
    "entrenamiento": 200,
    "validacion": 50,
    "prueba": 50
}

FONDO = "#0F172A"
PANEL = "#1E293B"
PANEL_CLARO = "#334155"
TURQUESA = "#5EEAD4"
VERDE = "#4ADE80"
BLANCO = "#F8FAFC"
GRIS = "#94A3B8"
AMARILLO = "#FBBF24"
ROJO = "#F87171"

INTERVALO_CAPTURA = 0.6
INTERVALO_ANALISIS = 0.25
TIEMPO_PREPARACION = 5

DIFERENCIA_MINIMA = 2.0

CONEXIONES = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17)
]


def crear_carpetas():

    for conjunto in CONJUNTOS:

        for gesto in ETIQUETAS:

            carpeta = DATASET / conjunto / gesto

            carpeta.mkdir(
                parents=True,
                exist_ok=True
            )


crear_carpetas()


# ==========================================
# APLICACION
# ==========================================

class CapturadorDatasetV5:

    def __init__(self, root):

        self.root = root

        root.title(
            "MEDGEST AI | Capturador Dataset V5"
        )

        root.geometry("1280x820")
        root.minsize(900, 600)
        root.configure(bg=FONDO)

        try:
            root.state("zoomed")
        except tk.TclError:
            pass

        self.detector = DetectorGestosV5()

        self.camara_activa = False
        self.capturando = False
        self.cerrando = False
        self.analizando = False

        self.hilo_camara = None
        self.hilo_analisis = None

        self.evento_camara = threading.Event()

        self.bloqueo_frame = threading.Lock()

        self.ultimo_frame = None
        self.numero_frame = 0
        self.tiempo_frame = 0

        self.ultimo_analisis = 0
        self.ultimo_guardado = 0

        self.resultados = queue.Queue()

        self.generacion = 0
        self.resultado_actual = None
        self.puntos_actuales = None
        self.tiempo_puntos = 0

        self.indice_gesto = 0
        self.meta_por_gesto = 10

        self.inicio_preparacion = 0

        self.sesion = None
        self.config_sesion = None

        self.fotos_sesion = {
            gesto: 0 for gesto in ETIQUETAS
        }

        self.ultima_muestra = {}

        self.rechazadas = 0
        self.similares = 0
        self.coincidencias = 0

        self.foto_tk = None

        self.escenario = tk.StringVar(
            value="Habitacion"
        )

        self.iluminacion = tk.StringVar(
            value="Artificial"
        )

        self.conjunto = tk.StringVar(
            value="entrenamiento"
        )

        self.cantidad = tk.StringVar(
            value="60"
        )

        self.indice_camara = tk.StringVar(
            value="0"
        )

        self.mostrar_puntos = tk.BooleanVar(
            value=True
        )

        self.filtrar_similares = tk.BooleanVar(
            value=True
        )

        self.barras = {}
        self.contadores = {}
        self.controles = []

        self.crear_interfaz()

        self.actualizar_totales()

        root.protocol(
            "WM_DELETE_WINDOW",
            self.cerrar
        )

        root.after(33, self.actualizar)


    # ======================================
    # COMPONENTES VISUALES
    # ======================================

    def texto(
        self,
        padre,
        texto,
        tamano=11,
        color=BLANCO,
        negrita=False
    ):

        return tk.Label(
            padre,
            text=texto,
            bg=PANEL,
            fg=color,
            font=(
                "Segoe UI",
                tamano,
                "bold" if negrita else "normal"
            )
        )


    def boton(
        self,
        padre,
        texto,
        comando,
        color="#0D9488"
    ):

        boton = tk.Button(
            padre,
            text=texto,
            command=comando,
            bg=color,
            fg=BLANCO,
            activebackground=PANEL_CLARO,
            activeforeground=BLANCO,
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            padx=12,
            pady=9,
            cursor="hand2"
        )

        return boton


    def selector(
        self,
        padre,
        titulo,
        variable,
        valores
    ):

        self.texto(
            padre,
            titulo,
            10,
            GRIS
        ).pack(
            anchor="w",
            padx=12,
            pady=(8, 2)
        )

        combo = ttk.Combobox(
            padre,
            textvariable=variable,
            values=valores,
            state="readonly",
            font=("Segoe UI", 11)
        )

        combo.pack(
            fill="x",
            padx=12,
            pady=(0, 5)
        )

        self.controles.append(combo)

        return combo


    # ======================================
    # INTERFAZ PRINCIPAL
    # ======================================

    def crear_interfaz(self):

        encabezado = tk.Frame(
            self.root,
            bg=PANEL
        )

        encabezado.pack(fill="x")

        self.texto(
            encabezado,
            "MEDGEST AI | DATASET V5",
            24,
            TURQUESA,
            True
        ).pack(
            anchor="w",
            padx=15,
            pady=(8, 0)
        )

        self.texto(
            encabezado,
            "Captura inteligente para aprendizaje automatico",
            11,
            GRIS
        ).pack(
            anchor="w",
            padx=15,
            pady=(0, 8)
        )

        acciones = tk.Frame(
            encabezado,
            bg=PANEL
        )

        acciones.pack(fill="x", padx=10)

        self.boton(
            acciones,
            "INICIAR CAMARA",
            self.iniciar_camara
        ).pack(side="left", padx=4, pady=5)

        self.boton(
            acciones,
            "DETENER CAMARA",
            self.detener_camara,
            "#475569"
        ).pack(side="left", padx=4, pady=5)

        self.boton(
            acciones,
            "REINICIAR DATASET V5",
            self.reiniciar_dataset,
            "#B91C1C"
        ).pack(side="right", padx=4, pady=5)

        # Barra de desplazamiento

        area = tk.Frame(
            self.root,
            bg=FONDO
        )

        area.pack(fill="both", expand=True)

        lateral = tk.Frame(
            area,
            bg=PANEL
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
        ).pack(side="bottom", fill="x")

        barra = ttk.Scrollbar(
            lateral,
            orient="vertical",
            command=self.canvas.yview
        )

        barra.pack(fill="y", expand=True)

        self.canvas.configure(
            yscrollcommand=barra.set
        )

        contenido = tk.Frame(
            self.canvas,
            bg=FONDO
        )

        ventana = self.canvas.create_window(
            (0, 0),
            window=contenido,
            anchor="nw"
        )

        contenido.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )

        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(
                ventana,
                width=e.width
            )
        )

        self.root.bind(
            "<MouseWheel>",
            self.mover_rueda,
            add="+"
        )

        # Contador principal

        reloj = tk.Frame(
            contenido,
            bg=PANEL
        )

        reloj.pack(
            fill="x",
            padx=12,
            pady=8
        )

        self.texto(
            reloj,
            "ESTADO DE CAPTURA",
            11,
            TURQUESA,
            True
        ).pack(pady=(8, 2))

        self.contador_tiempo = self.texto(
            reloj,
            "ESPERANDO INICIO",
            23,
            AMARILLO,
            True
        )

        self.contador_tiempo.pack(pady=4)

        self.barra_tiempo = ttk.Progressbar(
            reloj,
            maximum=100
        )

        self.barra_tiempo.pack(
            fill="x",
            padx=15,
            pady=6
        )

        # Panel principal

        cuerpo = tk.Frame(
            contenido,
            bg=FONDO
        )

        cuerpo.pack(
            fill="both",
            padx=10
        )

        cuerpo.columnconfigure(0, weight=3)
        cuerpo.columnconfigure(1, weight=2)

        izquierda = tk.Frame(
            cuerpo,
            bg=PANEL
        )

        derecha = tk.Frame(
            cuerpo,
            bg=PANEL
        )

        izquierda.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=5
        )

        derecha.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=5
        )

        self.texto(
            izquierda,
            "CAMARA Y ARTICULACIONES",
            14,
            TURQUESA,
            True
        ).pack(pady=10)

        self.preview = tk.Label(
            izquierda,
            text="CAMARA APAGADA",
            bg="#020617",
            fg=GRIS,
            font=("Segoe UI", 15)
        )

        self.preview.pack(
            fill="both",
            padx=12,
            pady=8
        )

        self.gesto_objetivo = self.texto(
            izquierda,
            "SEÑA SOLICITADA: ---",
            19,
            TURQUESA,
            True
        )

        self.gesto_objetivo.pack(pady=8)

        self.instruccion = self.texto(
            izquierda,
            "Inicia una sesion de captura.",
            12,
            GRIS
        )

        self.instruccion.configure(
            wraplength=500
        )

        self.instruccion.pack(pady=5)

        self.gesto_detectado = self.texto(
            izquierda,
            "GESTO DETECTADO: ---",
            18,
            AMARILLO,
            True
        )

        self.gesto_detectado.pack(pady=8)

        self.estado = self.texto(
            izquierda,
            "Esperando camara",
            11,
            GRIS
        )

        self.estado.configure(wraplength=500)
        self.estado.pack(pady=8)

        # Configuracion

        self.texto(
            derecha,
            "CONFIGURACION DE SESION",
            14,
            TURQUESA,
            True
        ).pack(pady=10)

        self.selector(
            derecha,
            "Escenario",
            self.escenario,
            [
                "Habitacion",
                "Pared sencilla",
                "Sala",
                "Cocina",
                "Exterior",
                "Salon de clases",
                "Otro"
            ]
        )

        self.selector(
            derecha,
            "Iluminacion",
            self.iluminacion,
            [
                "Artificial",
                "Natural",
                "Mixta",
                "Baja iluminacion",
                "Luz lateral"
            ]
        )

        self.selector(
            derecha,
            "Conjunto del dataset",
            self.conjunto,
            CONJUNTOS
        )

        self.selector(
            derecha,
            "Cantidad total de fotografias",
            self.cantidad,
            ["60", "120", "300", "1800"]
        )

        self.selector(
            derecha,
            "Indice de camara",
            self.indice_camara,
            ["0", "1", "2"]
        )

        for texto, variable in [
            (
                "Mostrar articulaciones",
                self.mostrar_puntos
            ),
            (
                "Filtrar fotografias similares",
                self.filtrar_similares
            )
        ]:

            tk.Checkbutton(
                derecha,
                text=texto,
                variable=variable,
                bg=PANEL,
                fg=BLANCO,
                selectcolor=PANEL_CLARO,
                activebackground=PANEL,
                activeforeground=TURQUESA,
                font=("Segoe UI", 10)
            ).pack(
                anchor="w",
                padx=12,
                pady=5
            )

        self.boton(
            derecha,
            "INICIAR CAPTURA AUTOMATICA",
            self.iniciar_captura
        ).pack(
            fill="x",
            padx=12,
            pady=8
        )

        self.boton(
            derecha,
            "DETENER CAPTURA",
            self.detener_captura,
            "#B45309"
        ).pack(
            fill="x",
            padx=12,
            pady=5
        )

        # Progreso por seña

        progreso = tk.Frame(
            contenido,
            bg=PANEL
        )

        progreso.pack(
            fill="x",
            padx=15,
            pady=10
        )

        self.texto(
            progreso,
            "PROGRESO DE LA SESION",
            15,
            TURQUESA,
            True
        ).pack(pady=10)

        for gesto, nombre in GESTOS.items():

            fila = tk.Frame(
                progreso,
                bg=PANEL
            )

            fila.pack(fill="x", padx=15)

            self.texto(
                fila,
                nombre,
                11
            ).pack(side="left")

            contador = self.texto(
                fila,
                "0 / 10",
                11,
                TURQUESA
            )

            contador.pack(side="right")

            barra = ttk.Progressbar(
                progreso,
                maximum=10
            )

            barra.pack(
                fill="x",
                padx=15,
                pady=(3, 8)
            )

            self.barras[gesto] = barra
            self.contadores[gesto] = contador

        self.total_sesion = self.texto(
            progreso,
            "0 / 60 FOTOGRAFIAS",
            22,
            VERDE,
            True
        )

        self.total_sesion.pack(pady=8)

        self.barra_total = ttk.Progressbar(
            progreso,
            maximum=60
        )

        self.barra_total.pack(
            fill="x",
            padx=15,
            pady=8
        )

        self.estadisticas = self.texto(
            progreso,
            "Rechazadas: 0 | Similares: 0",
            11,
            GRIS
        )

        self.estadisticas.pack(pady=8)

        # Totales del dataset

        resumen = tk.Frame(
            contenido,
            bg=PANEL
        )

        resumen.pack(
            fill="x",
            padx=15,
            pady=10
        )

        self.texto(
            resumen,
            "DATASET V5 ACUMULADO",
            15,
            TURQUESA,
            True
        ).pack(pady=10)

        self.total_dataset = self.texto(
            resumen,
            "Total: 0",
            20,
            VERDE,
            True
        )

        self.total_dataset.pack(pady=5)

        self.detalle_dataset = self.texto(
            resumen,
            "",
            12,
            GRIS
        )

        self.detalle_dataset.pack(pady=10)


    def mover_rueda(self, evento):

        if isinstance(
            evento.widget,
            ttk.Combobox
        ):
            return

        self.canvas.yview_scroll(
            -int(evento.delta / 120),
            "units"
        )


    # ======================================
    # CAMARA EN HILO INDEPENDIENTE
    # ======================================

    def iniciar_camara(self):

        if self.camara_activa:
            return

        if (
            self.hilo_camara is not None
            and self.hilo_camara.is_alive()
        ):
            return

        self.generacion += 1

        self.camara_activa = True

        self.evento_camara.clear()

        self.resultado_actual = None
        self.puntos_actuales = None

        with self.bloqueo_frame:

            self.ultimo_frame = None
            self.tiempo_frame = 0

        indice = int(self.indice_camara.get())

        self.estado.configure(
            text="Abriendo camara...",
            fg=AMARILLO
        )

        self.hilo_camara = threading.Thread(
            target=self.leer_camara,
            args=(indice,),
            daemon=True
        )

        self.hilo_camara.start()


    def leer_camara(self, indice):

        camara = None

        try:

            camara = cv2.VideoCapture(
                indice,
                cv2.CAP_DSHOW
            )

            if not camara.isOpened():

                camara.release()

                camara = cv2.VideoCapture(
                    indice
                )

            if not camara.isOpened():

                raise RuntimeError(
                    "No se pudo abrir la camara."
                )

            camara.set(
                cv2.CAP_PROP_FRAME_WIDTH,
                640
            )

            camara.set(
                cv2.CAP_PROP_FRAME_HEIGHT,
                480
            )

            fallos = 0

            while not self.evento_camara.is_set():

                correcto, frame = camara.read()

                if not correcto:

                    fallos += 1

                    if fallos >= 30:

                        raise RuntimeError(
                            "Se perdio la lectura de camara."
                        )

                    time.sleep(0.03)

                    continue

                fallos = 0

                frame = cv2.flip(frame, 1)

                with self.bloqueo_frame:

                    self.ultimo_frame = frame

                    self.numero_frame += 1

                    self.tiempo_frame = (
                        time.monotonic()
                    )

                time.sleep(0.005)

        except Exception as error:

            self.resultados.put(
                ("error_camara", str(error))
            )

        finally:

            if camara is not None:
                camara.release()


    def detener_camara(self):

        self.detener_captura()

        self.generacion += 1

        self.camara_activa = False

        self.evento_camara.set()

        self.puntos_actuales = None
        self.resultado_actual = None

        self.preview.configure(
            image="",
            text="CAMARA APAGADA"
        )

        self.estado.configure(
            text="Camara detenida",
            fg=GRIS
        )


    # ======================================
    # ANALISIS GEOMETRICO
    # ======================================

    def analizar_frame(
        self,
        frame,
        numero,
        tiempo_frame
    ):

        if self.analizando:
            return

        self.analizando = True

        generacion = self.generacion

        def trabajo():

            try:

                resultado = self.detector.analizar(
                    frame
                )

                self.resultados.put((
                    "analisis",
                    generacion,
                    resultado,
                    frame,
                    numero,
                    tiempo_frame
                ))

            except Exception as error:

                self.resultados.put((
                    "error_analisis",
                    generacion,
                    str(error)
                ))

        self.hilo_analisis = threading.Thread(
            target=trabajo,
            daemon=True
        )

        self.hilo_analisis.start()


    # ======================================
    # INICIAR SESION
    # ======================================

    def iniciar_captura(self):

        if self.capturando:
            return

        if not self.camara_activa:

            messagebox.showwarning(
                "Camara",
                "Primero inicia la camara."
            )

            return

        cantidad = int(self.cantidad.get())

        conjunto = self.conjunto.get()

        if cantidad == 1800:

            mensaje = (
                "Se capturaran 1800 fotografias "
                "en una sola sesion y conjunto.\n\n"
                "Para entrenar correctamente es "
                "preferible realizar varias sesiones "
                "independientes.\n\n"
                "¿Continuar?"
            )

            if not messagebox.askyesno(
                "Captura extensa",
                mensaje
            ):
                return

        self.generacion += 1

        self.sesion = (
            datetime.now().strftime(
                "%Y%m%d_%H%M%S"
            )
            + "_"
            + uuid.uuid4().hex[:6]
        )

        self.config_sesion = {
            "sesion": self.sesion,
            "escenario": self.escenario.get(),
            "iluminacion": self.iluminacion.get(),
            "conjunto": conjunto,
            "cantidad": cantidad
        }

        self.meta_por_gesto = cantidad // 6

        self.fotos_sesion = {
            gesto: 0 for gesto in ETIQUETAS
        }

        self.ultima_muestra = {}

        self.indice_gesto = 0

        self.rechazadas = 0
        self.similares = 0
        self.coincidencias = 0

        self.capturando = True

        self.ultimo_guardado = 0

        for control in self.controles:

            control.configure(
                state="disabled"
            )

        self.preparar_gesto()

        self.actualizar_progreso()


    def preparar_gesto(self):

        self.inicio_preparacion = (
            time.monotonic()
        )

        self.coincidencias = 0

        gesto = ETIQUETAS[
            self.indice_gesto
        ]

        self.gesto_objetivo.configure(
            text="SEÑA SOLICITADA: " + GESTOS[gesto]
        )

        self.instruccion.configure(
            text=INSTRUCCIONES[gesto]
        )

        self.estado.configure(
            text="Preparate para la siguiente seña",
            fg=AMARILLO
        )


    def detener_captura(self):

        self.capturando = False

        self.generacion += 1

        self.coincidencias = 0

        for control in self.controles:

            control.configure(
                state="readonly"
            )

        self.contador_tiempo.configure(
            text="CAPTURA DETENIDA",
            fg=GRIS
        )

        self.barra_tiempo["value"] = 0


    # ======================================
    # VALIDAR MANO COMPLETA
    # ======================================

    def validar_imagen(
        self,
        frame,
        resultado,
        objetivo
    ):

        detectado = resultado.get(
            "gesto",
            "NO_RECONOCIDO"
        )

        manos = resultado.get(
            "manos",
            0
        )

        if detectado != objetivo:

            return False, (
                "Realiza la seña solicitada"
            )

        if objetivo == "SIN_MANO":

            if manos != 0:

                return False, (
                    "Retira las manos"
                )

            return True, "Sin mano detectada"

        if manos != 1:

            return False, (
                "Debe aparecer una sola mano"
            )

        puntos = resultado.get(
            "puntos",
            []
        )

        if puntos is None or len(puntos) != 21:

            return False, (
                "Faltan articulaciones"
            )

        puntos = np.asarray(
            puntos,
            dtype=np.float32
        )

        if (
            puntos.ndim != 2
            or puntos.shape[1] < 2
            or not np.isfinite(puntos).all()
        ):

            return False, (
                "Coordenadas invalidas"
            )

        alto, ancho = frame.shape[:2]

        puntos = puntos[:, :2]

        margen = max(
            10,
            int(min(alto, ancho) * 0.025)
        )

        for x, y in puntos:

            if not (
                margen <= x < ancho - margen
                and margen <= y < alto - margen
            ):

                return False, (
                    "Aleja la mano de los bordes"
                )

        minimo = puntos.min(axis=0)
        maximo = puntos.max(axis=0)

        extension = max(
            maximo[0] - minimo[0],
            maximo[1] - minimo[1]
        )

        if extension < min(alto, ancho) * 0.15:

            return False, (
                "Acerca un poco la mano"
            )

        return True, "Seña correcta"


    # ======================================
    # FILTRO DE IMAGENES SIMILARES
    # ======================================

    def obtener_muestra(
        self,
        frame,
        resultado
    ):

        puntos = resultado.get(
            "puntos",
            []
        )

        imagen = frame

        if puntos is not None and len(puntos) == 21:

            puntos = np.asarray(
                puntos,
                dtype=np.float32
            )[:, :2]

            alto, ancho = frame.shape[:2]

            minimo = puntos.min(axis=0)
            maximo = puntos.max(axis=0)

            margen = 15

            x1 = max(
                0,
                int(minimo[0]) - margen
            )

            y1 = max(
                0,
                int(minimo[1]) - margen
            )

            x2 = min(
                ancho,
                int(maximo[0]) + margen
            )

            y2 = min(
                alto,
                int(maximo[1]) + margen
            )

            recorte = frame[y1:y2, x1:x2]

            if recorte.size > 0:

                imagen = recorte

        gris = cv2.cvtColor(
            imagen,
            cv2.COLOR_BGR2GRAY
        )

        return cv2.resize(
            gris,
            (64, 64),
            interpolation=cv2.INTER_AREA
        )


    def imagen_similar(
        self,
        frame,
        resultado,
        gesto
    ):

        muestra = self.obtener_muestra(
            frame,
            resultado
        )

        anterior = self.ultima_muestra.get(
            gesto
        )

        if anterior is None:

            return False, muestra

        diferencia = np.mean(
            cv2.absdiff(
                muestra,
                anterior
            )
        )

        return (
            diferencia < DIFERENCIA_MINIMA,
            muestra
        )


    # ======================================
    # GUARDAR FOTOGRAFIA ORIGINAL
    # ======================================

    def guardar_fotografia(
        self,
        frame,
        resultado,
        gesto,
        muestra
    ):

        conjunto = self.config_sesion[
            "conjunto"
        ]

        carpeta = DATASET / conjunto / gesto

        carpeta.mkdir(
            parents=True,
            exist_ok=True
        )

        nombre = (
            self.sesion
            + "_"
            + gesto
            + "_"
            + str(
                self.fotos_sesion[gesto] + 1
            ).zfill(4)
            + ".jpg"
        )

        ruta = carpeta / nombre

        correcto, buffer = cv2.imencode(
            ".jpg",
            frame,
            [
                cv2.IMWRITE_JPEG_QUALITY,
                95
            ]
        )

        if not correcto:

            raise RuntimeError(
                "No se pudo codificar la imagen."
            )

        temporal = ruta.with_suffix(".tmp")

        buffer.tofile(str(temporal))

        temporal.replace(ruta)

        registro = {
            **self.config_sesion,

            "archivo": str(
                ruta.relative_to(DATASET)
            ),

            "gesto": gesto,

            "gesto_geometrico":
                resultado["gesto"],

            "manos":
                resultado.get("manos", 0),

            "articulaciones":
                len(resultado.get("puntos", [])),

            "fecha":
                datetime.now().isoformat(),

            "resolucion": [
                frame.shape[1],
                frame.shape[0]
            ],

            "validacion": "GEOMETRICA",

            "revision_manual_pendiente": True
        }

        try:

            with open(
                DATASET / "registro_capturas.jsonl",
                "a",
                encoding="utf-8"
            ) as archivo:

                archivo.write(
                    json.dumps(
                        registro,
                        ensure_ascii=False
                    )
                    + "\n"
                )

        except Exception:

            ruta.unlink(missing_ok=True)

            raise

        self.fotos_sesion[gesto] += 1

        self.ultima_muestra[gesto] = muestra

        self.ultimo_guardado = (
            time.monotonic()
        )

        self.estado.configure(
            text=(
                "FOTOGRAFIA GUARDADA | "
                + GESTOS[gesto]
            ),
            fg=VERDE
        )

        self.actualizar_progreso()

        if (
            self.fotos_sesion[gesto]
            >= self.meta_por_gesto
        ):

            self.siguiente_gesto()


    # ======================================
    # PROCESAR RESULTADOS
    # ======================================

    def procesar_resultado(
        self,
        resultado,
        frame,
        tiempo_frame
    ):

        self.resultado_actual = resultado

        gesto = resultado.get(
            "gesto",
            "NO_RECONOCIDO"
        )

        self.gesto_detectado.configure(
            text=(
                "GESTO DETECTADO: "
                + GESTOS.get(
                    gesto,
                    gesto
                )
            ),
            fg=(
                VERDE
                if gesto in ETIQUETAS
                else AMARILLO
            )
        )

        puntos = resultado.get(
            "puntos",
            []
        )

        if puntos is not None and len(puntos) == 21:

            self.puntos_actuales = np.asarray(
                puntos,
                dtype=np.int32
            )[:, :2]

            self.tiempo_puntos = tiempo_frame

        else:

            self.puntos_actuales = None

        if not self.capturando:
            return

        ahora = time.monotonic()

        if ahora - tiempo_frame > 1.5:

            self.coincidencias = 0

            return

        if (
            tiempo_frame
            < self.inicio_preparacion
            + TIEMPO_PREPARACION
        ):

            return

        objetivo = ETIQUETAS[
            self.indice_gesto
        ]

        valido, motivo = self.validar_imagen(
            frame,
            resultado,
            objetivo
        )

        if not valido:

            self.coincidencias = 0

            self.rechazadas += 1

            self.estado.configure(
                text=motivo,
                fg=AMARILLO
            )

            self.actualizar_estadisticas()

            return

        self.coincidencias += 1

        # Exigir tres lecturas correctas consecutivas.

        if self.coincidencias < 3:

            self.estado.configure(
                text="Mantén la seña estable...",
                fg=TURQUESA
            )

            return

        if (
            ahora - self.ultimo_guardado
            < INTERVALO_CAPTURA
        ):

            return

        similar, muestra = self.imagen_similar(
            frame,
            resultado,
            objetivo
        )

        if (
            similar
            and self.filtrar_similares.get()
        ):

            self.similares += 1

            self.estado.configure(
                text=(
                    "Imagen similar. Cambia ligeramente "
                    "la posicion o el angulo."
                ),
                fg=AMARILLO
            )

            self.actualizar_estadisticas()

            return

        try:

            self.guardar_fotografia(
                frame,
                resultado,
                objetivo,
                muestra
            )

        except Exception as error:

            self.detener_captura()

            messagebox.showerror(
                "Error de guardado",
                str(error)
            )


    # ======================================
    # CAMBIAR DE SEÑA
    # ======================================

    def siguiente_gesto(self):

        self.indice_gesto += 1

        if self.indice_gesto >= len(ETIQUETAS):

            total = sum(
                self.fotos_sesion.values()
            )

            self.detener_captura()

            self.contador_tiempo.configure(
                text="SESION COMPLETADA",
                fg=VERDE
            )

            self.gesto_objetivo.configure(
                text="TODAS LAS SEÑAS COMPLETADAS"
            )

            self.instruccion.configure(
                text="Cambia de escenario para otra sesion."
            )

            self.barra_tiempo["value"] = 100

            self.actualizar_totales()

            messagebox.showinfo(
                "Sesion completada",
                f"Fotografias guardadas: {total}\n\n"
                f"Escenario: "
                f"{self.config_sesion['escenario']}\n"
                f"Conjunto: "
                f"{self.config_sesion['conjunto']}\n\n"
                "Las fotografias requieren revision "
                "antes del entrenamiento."
            )

            return

        self.preparar_gesto()


    # ======================================
    # MOSTRAR ARTICULACIONES
    # ======================================

    def dibujar_puntos(self, frame):

        puntos = self.puntos_actuales

        if puntos is None:

            return frame

        if len(puntos) != 21:

            return frame

        for a, b in CONEXIONES:

            cv2.line(
                frame,
                tuple(map(int, puntos[a])),
                tuple(map(int, puntos[b])),
                (0, 230, 100),
                2,
                cv2.LINE_AA
            )

        for i, punto in enumerate(puntos):

            color = (
                (0, 255, 255)
                if i in [4, 8, 12, 16, 20]
                else (255, 255, 255)
            )

            cv2.circle(
                frame,
                tuple(map(int, punto)),
                4,
                color,
                -1,
                cv2.LINE_AA
            )

        return frame


    def mostrar_frame(self, frame):

        vista = frame.copy()

        if (
            self.mostrar_puntos.get()
            and time.monotonic()
            - self.tiempo_puntos < 0.8
        ):

            vista = self.dibujar_puntos(
                vista
            )

        rgb = cv2.cvtColor(
            vista,
            cv2.COLOR_BGR2RGB
        )

        imagen = Image.fromarray(rgb)

        imagen.thumbnail(
            (650, 420),
            Image.Resampling.BILINEAR
        )

        self.foto_tk = ImageTk.PhotoImage(
            imagen
        )

        self.preview.configure(
            image=self.foto_tk,
            text=""
        )


    # ======================================
    # CONTADORES
    # ======================================

    def actualizar_reloj(self):

        if not self.capturando:
            return

        ahora = time.monotonic()

        restante = (
            TIEMPO_PREPARACION
            - (ahora - self.inicio_preparacion)
        )

        if restante > 0:

            self.contador_tiempo.configure(
                text=f"PREPARATE: {restante:.1f} s",
                fg=AMARILLO
            )

            self.barra_tiempo["value"] = (
                100 * (
                    1 - restante
                    / TIEMPO_PREPARACION
                )
            )

        else:

            restante = max(
                0,
                INTERVALO_CAPTURA
                - (ahora - self.ultimo_guardado)
            )

            if restante > 0:

                self.contador_tiempo.configure(
                    text=f"SIGUIENTE FOTO: {restante:.1f} s",
                    fg=TURQUESA
                )

            else:

                self.contador_tiempo.configure(
                    text="ESPERANDO SEÑA VALIDA",
                    fg=VERDE
                )

            self.barra_tiempo["value"] = (
                100 * (
                    1 - restante
                    / INTERVALO_CAPTURA
                )
            )


    def actualizar_estadisticas(self):

        self.estadisticas.configure(
            text=(
                f"Lecturas rechazadas: {self.rechazadas}"
                f" | Similares: {self.similares}"
            )
        )


    def actualizar_progreso(self):

        total = sum(
            self.fotos_sesion.values()
        )

        meta = self.meta_por_gesto * 6

        for gesto in ETIQUETAS:

            cantidad = self.fotos_sesion[gesto]

            self.barras[gesto].configure(
                maximum=self.meta_por_gesto,
                value=cantidad
            )

            self.contadores[gesto].configure(
                text=(
                    f"{cantidad} / "
                    f"{self.meta_por_gesto}"
                )
            )

        self.total_sesion.configure(
            text=f"{total} / {meta} FOTOGRAFIAS"
        )

        self.barra_total.configure(
            maximum=meta,
            value=total
        )

        self.actualizar_estadisticas()

        self.actualizar_totales()


    def actualizar_totales(self):

        cantidades = {}

        for conjunto in CONJUNTOS:

            cantidades[conjunto] = sum(
                1
                for ruta in (
                    DATASET / conjunto
                ).rglob("*.jpg")
            )

        total = sum(cantidades.values())

        self.total_dataset.configure(
            text=f"TOTAL ACUMULADO: {total}"
        )

        self.detalle_dataset.configure(
            text=(
                f"Entrenamiento: "
                f"{cantidades['entrenamiento']}\n"

                f"Validacion: "
                f"{cantidades['validacion']}\n"

                f"Prueba: "
                f"{cantidades['prueba']}"
            )
        )


    # ======================================
    # REINICIAR CON RESPALDO
    # ======================================

    def reiniciar_dataset(self):

        if self.capturando:

            messagebox.showwarning(
                "Captura activa",
                "Deten la captura antes de reiniciar."
            )

            return

        confirmar = messagebox.askyesno(
            "Reiniciar dataset V5",
            "Se creara un respaldo del dataset V5.\n\n"
            "El dataset original y la CNN V4 "
            "no se modificaran.\n\n"
            "¿Deseas continuar?"
        )

        if not confirmar:
            return

        respaldo = BASE / (
            "dataset_v5_respaldo_"
            + datetime.now().strftime(
                "%Y%m%d_%H%M%S"
            )
            + "_"
            + uuid.uuid4().hex[:4]
        )

        try:

            if DATASET.exists():

                DATASET.rename(respaldo)

            crear_carpetas()

        except Exception as error:

            messagebox.showerror(
                "Error",
                str(error)
            )

            return

        self.fotos_sesion = {
            gesto: 0 for gesto in ETIQUETAS
        }

        self.rechazadas = 0
        self.similares = 0

        self.actualizar_progreso()

        messagebox.showinfo(
            "Dataset reiniciado",
            "Dataset V5 preparado.\n\n"
            f"Respaldo:\n{respaldo}"
        )


    # ======================================
    # ACTUALIZACION PRINCIPAL
    # ======================================

    def actualizar(self):

        if self.cerrando:
            return

        try:

            while True:

                mensaje = self.resultados.get_nowait()

                tipo = mensaje[0]

                if tipo == "analisis":

                    self.analizando = False

                    (
                        _,
                        generacion,
                        resultado,
                        frame,
                        numero,
                        tiempo_frame
                    ) = mensaje

                    if generacion == self.generacion:

                        self.procesar_resultado(
                            resultado,
                            frame,
                            tiempo_frame
                        )

                elif tipo == "error_analisis":

                    self.analizando = False

                    if mensaje[1] == self.generacion:

                        self.detener_captura()

                        self.estado.configure(
                            text=mensaje[2],
                            fg=ROJO
                        )

                elif tipo == "error_camara":

                    self.detener_camara()

                    messagebox.showerror(
                        "Camara",
                        mensaje[1]
                    )

        except queue.Empty:
            pass

        if self.camara_activa:

            with self.bloqueo_frame:

                frame = (
                    self.ultimo_frame.copy()
                    if self.ultimo_frame is not None
                    else None
                )

                numero = self.numero_frame

                tiempo_frame = self.tiempo_frame

            if frame is not None:

                self.mostrar_frame(frame)

                ahora = time.monotonic()

                if (
                    not self.analizando
                    and ahora - self.ultimo_analisis
                    >= INTERVALO_ANALISIS
                    and ahora - tiempo_frame < 0.5
                ):

                    self.ultimo_analisis = ahora

                    self.analizar_frame(
                        frame,
                        numero,
                        tiempo_frame
                    )

        self.actualizar_reloj()

        self.root.after(
            33,
            self.actualizar
        )


    # ======================================
    # CERRAR APLICACION
    # ======================================

    def cerrar(self):

        if self.capturando:

            confirmar = messagebox.askyesno(
                "Cerrar",
                "Hay una captura en progreso.\n"
                "Las fotografias guardadas se conservaran.\n\n"
                "¿Cerrar?"
            )

            if not confirmar:
                return

        self.detener_camara()

        self.cerrando = True

        self.esperar_cierre()


    def esperar_cierre(self):

        camara_ocupada = (
            self.hilo_camara is not None
            and self.hilo_camara.is_alive()
        )

        analisis_ocupado = (
            self.hilo_analisis is not None
            and self.hilo_analisis.is_alive()
        )

        if camara_ocupada or analisis_ocupado:

            self.root.after(
                100,
                self.esperar_cierre
            )

            return

        self.detector.cerrar()

        self.root.destroy()


# ==========================================
# EJECUCION
# ==========================================

if __name__ == "__main__":

    root = tk.Tk()

    try:

        app = CapturadorDatasetV5(root)

        root.mainloop()

    except Exception as error:

        messagebox.showerror(
            "MEDGEST AI | Dataset V5",
            str(error)
        )

        root.destroy()
