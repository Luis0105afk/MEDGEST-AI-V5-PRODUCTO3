
import tkinter as tk

from tkinter import ttk, messagebox
from PIL import Image, ImageTk
from collections import deque
from pathlib import Path

import threading
import queue
import time
import cv2
import numpy as np

from medgest_ai_medico_v5 import MedgestAIMedicoV5

from medgest_ai_gestual import (
    PREGUNTAS,
    NOMBRES_GESTOS,
    FONDO,
    PANEL,
    PANEL_CLARO,
    VERDE_CLARO,
    BLANCO,
    GRIS,
    ROJO,
    AMARILLO,
    RUTA_DB,
    fecha_actual,
    conectar
)


# ==========================================================
# CONFIGURACION GENERAL
# ==========================================================

BASE = Path(__file__).resolve().parent

AZUL = "#2563EB"
VERDE = "#0D9488"

TIEMPO_ESTABLE = 1.0
TIEMPO_LIBERACION = 0.7
MINIMO_OBSERVACIONES = 4

GESTOS_VALIDOS = {

    "1_DEDO",
    "2_DEDOS",
    "MANO_COMPLETA",
    "PULGAR_ARRIBA",
    "PUNO"

}


# ==========================================================
# SISTEMA MEDICO DEFINITIVO
# ==========================================================

class MedgestAIMedicoFinal(MedgestAIMedicoV5):

    def __init__(self, root):

        self.camara_activa = False
        self.camara_hilo = None
        self.camara_evento = None

        self.cola_camara = queue.Queue(maxsize=1)

        self.sesion_camara = 0

        self.gesto_candidato = None
        self.inicio_gesto = None
        self.observaciones_gesto = 0

        self.inicio_liberacion = None
        self.gesto_bloqueado = True

        self.historial_geometrico = deque(maxlen=10)

        self.preview_camara = None
        self.foto_camara = None

        self.en_pregunta = False
        self.reconstruyendo = False

        self.after_camara = None

        super().__init__(root)

        self.root.title(
            "MEDGEST AI V5 | Sistema medico definitivo"
        )

        self.root.geometry("1320x800")

        try:
            self.root.state("zoomed")
        except tk.TclError:
            pass

        self.actualizar_version(self.root)

        self.after_camara = self.root.after(
            60,
            self.revisar_camara
        )

    # ======================================================
    # CORREGIR ENCABEZADOS V4
    # ======================================================

    def actualizar_version(self, widget):

        for hijo in widget.winfo_children():

            try:

                texto = str(hijo.cget("text"))

                nuevo = texto.replace(
                    "MEDGEST AI V4",
                    "MEDGEST AI V5"
                ).replace(
                    "CNN V4",
                    "CNN V5"
                )

                if nuevo != texto:

                    hijo.configure(text=nuevo)

            except tk.TclError:
                pass

            self.actualizar_version(hijo)

    def mostrar_panel(self):

        super().mostrar_panel()

        self.actualizar_version(self.root)

    def mostrar_login(self):

        self.detener_camara()

        super().mostrar_login()

        self.actualizar_version(self.root)

    # ======================================================
    # LIMPIAR PANTALLAS
    # ======================================================

    def limpiar_contenido(self):

        if not self.reconstruyendo:

            self.en_pregunta = False

            self.detener_camara()

        super().limpiar_contenido()

    # ======================================================
    # NUEVA DISTRIBUCION DE LA CONSULTA
    # ======================================================

    def mostrar_pregunta(self):

        self.reconstruyendo = True

        try:

            super().mostrar_pregunta()

        finally:

            self.reconstruyendo = False

        self.en_pregunta = True

        izquierda = self.estado_respuesta.master

        derecha = self.estado_modelo.master

        cuerpo = izquierda.master

        canvas = cuerpo.master

        self.canvas_consulta = canvas

        # Reorganizar los paneles anteriores.

        izquierda.grid_forget()

        derecha.grid_forget()

        cuerpo.columnconfigure(
            0,
            weight=1,
            uniform=""
        )

        cuerpo.columnconfigure(
            1,
            weight=1,
            uniform=""
        )

        # ==============================================
        # SECCION 1: VALORACION DEL PACIENTE
        # ==============================================

        izquierda.configure(
            padx=20,
            pady=18
        )

        izquierda.grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="ew",
            padx=8,
            pady=(8, 15)
        )

        encabezado = tk.Label(

            izquierda,

            text="01. VALORACION DEL PACIENTE",

            bg=PANEL,

            fg=VERDE_CLARO,

            font=("Segoe UI", 13, "bold")

        )

        elementos = izquierda.pack_slaves()

        if elementos:

            encabezado.pack(

                anchor="w",

                pady=(0, 15),

                before=elementos[0]

            )

        else:

            encabezado.pack(anchor="w")

        # ==============================================
        # SECCION 2: CAMARA EN VIVO
        # ==============================================

        panel_camara = tk.Frame(

            cuerpo,

            bg=PANEL,

            padx=20,

            pady=20

        )

        panel_camara.grid(

            row=1,

            column=0,

            columnspan=2,

            sticky="ew",

            padx=8,

            pady=(0, 15)

        )

        self.crear_panel_camara(panel_camara)

        # ==============================================
        # SECCION 3: DETECTOR DE FOTOGRAFIAS
        # ==============================================

        derecha.configure(

            padx=20,

            pady=20

        )

        derecha.grid(

            row=2,

            column=0,

            columnspan=2,

            sticky="ew",

            padx=8,

            pady=(0, 20)

        )

        encabezado_fotos = tk.Label(

            derecha,

            text="03. RECONOCIMIENTO POR FOTOGRAFIAS",

            bg=PANEL,

            fg=VERDE_CLARO,

            font=("Segoe UI", 13, "bold")

        )

        elementos = derecha.pack_slaves()

        if elementos:

            encabezado_fotos.pack(

                anchor="w",

                pady=(0, 12),

                before=elementos[0]

            )

        else:

            encabezado_fotos.pack(anchor="w")

        # Mantener las probabilidades reales de la CNN.

        self.estado_ia.configure(

            text=(

                "Modo fotografias: confianza minima "

                "del 80% y coincidencia con MediaPipe."

            ),

            fg=GRIS

        )

        self.agregar_botones_scroll(canvas)

        self.actualizar_version(self.root)

        # Restablecer la deteccion entre preguntas.

        self.reiniciar_estabilidad()

        if self.camara_activa:

            self.estado_camara.configure(

                text="Camara activa. Retira la mano para continuar.",

                fg=AMARILLO

            )

        cuerpo.update_idletasks()

        canvas.configure(

            scrollregion=canvas.bbox("all")

        )

        canvas.yview_moveto(0)

    # ======================================================
    # BOTONES DE DESPLAZAMIENTO
    # ======================================================

    def agregar_botones_scroll(self, canvas):

        padre = canvas.master

        lateral = tk.Frame(

            padre,

            bg=PANEL,

            width=34

        )

        lateral.pack(

            side="right",

            fill="y",

            padx=(3, 0)

        )

        tk.Button(

            lateral,

            text="▲",

            bg=PANEL_CLARO,

            fg=BLANCO,

            relief="flat",

            command=lambda: canvas.yview_scroll(

                -4, "units"

            )

        ).pack(

            fill="x",

            pady=3

        )

        tk.Button(

            lateral,

            text="▼",

            bg=PANEL_CLARO,

            fg=BLANCO,

            relief="flat",

            command=lambda: canvas.yview_scroll(

                4, "units"

            )

        ).pack(

            side="bottom",

            fill="x",

            pady=3

        )

    # ======================================================
    # PANEL DE RECONOCIMIENTO EN VIVO
    # ======================================================

    def crear_panel_camara(self, padre):

        tk.Label(

            padre,

            text="02. RECONOCIMIENTO EN VIVO",

            bg=PANEL,

            fg=VERDE_CLARO,

            font=("Segoe UI", 16, "bold")

        ).pack(anchor="w")

        tk.Label(

            padre,

            text=(

                "MediaPipe V5.3 | Reconocimiento geometrico "

                "de 21 articulaciones"

            ),

            bg=PANEL,

            fg=GRIS,

            font=("Segoe UI", 10)

        ).pack(

            anchor="w",

            pady=(3, 15)

        )

        contenido = tk.Frame(

            padre,

            bg=PANEL

        )

        contenido.pack(fill="x")

        contenido.columnconfigure(0, weight=3)

        contenido.columnconfigure(1, weight=2)

        # Vista de la camara.

        visor = tk.Frame(

            contenido,

            bg=FONDO,

            padx=5,

            pady=5

        )

        visor.grid(

            row=0,

            column=0,

            sticky="nsew",

            padx=(0, 15)

        )

        self.preview_camara = tk.Label(

            visor,

            bg=FONDO,

            fg=GRIS,

            font=("Segoe UI", 12)

        )

        self.preview_camara.pack()

        self.mostrar_camara_vacia()

        # Panel de informacion.

        datos = tk.Frame(

            contenido,

            bg=PANEL_CLARO,

            padx=18,

            pady=18

        )

        datos.grid(

            row=0,

            column=1,

            sticky="nsew"

        )

        tk.Label(

            datos,

            text="GESTO DETECTADO",

            bg=PANEL_CLARO,

            fg=GRIS,

            font=("Segoe UI", 10, "bold")

        ).pack(anchor="w")

        self.gesto_camara = tk.Label(

            datos,

            text="Esperando",

            bg=PANEL_CLARO,

            fg=VERDE_CLARO,

            font=("Segoe UI", 22, "bold")

        )

        self.gesto_camara.pack(

            anchor="w",

            pady=(5, 15)

        )

        self.estabilidad_camara = tk.Label(

            datos,

            text="Estabilidad geometrica: --",

            bg=PANEL_CLARO,

            fg=BLANCO,

            font=("Segoe UI", 11)

        )

        self.estabilidad_camara.pack(anchor="w")

        self.barra_estabilidad = ttk.Progressbar(

            datos,

            maximum=100,

            mode="determinate"

        )

        self.barra_estabilidad.pack(

            fill="x",

            pady=(7, 15)

        )

        self.datos_camara = tk.Label(

            datos,

            text="Manos: 0\nArticulaciones: 0",

            bg=PANEL_CLARO,

            fg=GRIS,

            justify="left",

            font=("Segoe UI", 10)

        )

        self.datos_camara.pack(anchor="w")

        self.estado_camara = tk.Label(

            datos,

            text="Camara detenida",

            bg=PANEL_CLARO,

            fg=AMARILLO,

            justify="left",

            wraplength=280,

            font=("Segoe UI", 11, "bold")

        )

        self.estado_camara.pack(

            anchor="w",

            pady=(18, 10)

        )

        # Botones de camara.

        botones = tk.Frame(

            padre,

            bg=PANEL

        )

        botones.pack(

            fill="x",

            pady=(18, 10)

        )

        botones.columnconfigure(0, weight=1)

        botones.columnconfigure(1, weight=1)

        self.boton(

            botones,

            "INICIAR CAMARA",

            self.iniciar_camara,

            VERDE

        ).grid(

            row=0,

            column=0,

            sticky="ew",

            padx=(0, 5)

        )

        self.boton(

            botones,

            "DETENER CAMARA",

            self.detener_camara,

            ROJO

        ).grid(

            row=0,

            column=1,

            sticky="ew",

            padx=(5, 0)

        )

        # Instrucciones.

        guia = tk.Frame(

            padre,

            bg=FONDO,

            padx=15,

            pady=15

        )

        guia.pack(

            fill="x",

            pady=(10, 0)

        )

        tk.Label(

            guia,

            text="INSTRUCCIONES DE RECONOCIMIENTO",

            bg=FONDO,

            fg=VERDE_CLARO,

            font=("Segoe UI", 11, "bold")

        ).pack(anchor="w")

        instrucciones = [

            "Un dedo: seleccionar primera respuesta.",

            "Dos dedos: seleccionar segunda respuesta.",

            "Mano completa: seleccionar tercera respuesta.",

            "Pulgar arriba: confirmar y avanzar.",

            "Puno: regresar a la pregunta anterior.",

            "Sin mano: esperar y habilitar la siguiente sena.",

            "Manten cada sena estable durante un segundo.",

            "Retira la mano antes de realizar otra accion."

        ]

        for instruccion in instrucciones:

            tk.Label(

                guia,

                text=instruccion,

                bg=FONDO,

                fg=BLANCO,

                font=("Segoe UI", 10)

            ).pack(

                anchor="w",

                pady=3

            )

    # ======================================================
    # IMAGEN VACIA DE CAMARA
    # ======================================================

    def mostrar_camara_vacia(self):

        widget = self.preview_camara

        if widget is None:

            return

        if not widget.winfo_exists():

            return

        imagen = Image.new(

            "RGB",

            (480, 300),

            "#0B1220"

        )

        self.foto_camara = ImageTk.PhotoImage(imagen)

        widget.configure(

            image=self.foto_camara,

            text="CAMARA DETENIDA",

            compound="center"

        )

    # ======================================================
    # REINICIAR ESTABILIDAD
    # ======================================================

    def reiniciar_estabilidad(self):

        self.gesto_candidato = None

        self.inicio_gesto = None

        self.observaciones_gesto = 0

        self.inicio_liberacion = None

        self.gesto_bloqueado = True

        self.historial_geometrico.clear()

    # ======================================================
    # INICIAR CAMARA
    # ======================================================

    def iniciar_camara(self):

        if not self.consulta_activa:

            return

        if not self.en_pregunta:

            return

        if self.analizando:

            messagebox.showinfo(

                "Analisis en proceso",

                "Espera a que termine la CNN."

            )

            return

        if self.camara_activa:

            return

        if (

            self.camara_hilo is not None

            and self.camara_hilo.is_alive()

        ):

            messagebox.showinfo(

                "Camara",

                "Espera a que termine de liberarse la camara."

            )

            return

        self.sesion_camara += 1

        sesion = self.sesion_camara

        self.camara_evento = threading.Event()

        self.camara_activa = True

        self.reiniciar_estabilidad()

        self.estado_camara.configure(

            text="Iniciando MediaPipe y camara...",

            fg=AMARILLO

        )

        self.camara_hilo = threading.Thread(

            target=self.trabajador_camara,

            args=(sesion, self.camara_evento),

            daemon=True

        )

        self.camara_hilo.start()

    # ======================================================
    # ENVIAR EL RESULTADO MAS RECIENTE
    # ======================================================

    def enviar_camara(self, datos):

        try:

            self.cola_camara.put_nowait(datos)

        except queue.Full:

            try:

                self.cola_camara.get_nowait()

            except queue.Empty:

                pass

            try:

                self.cola_camara.put_nowait(datos)

            except queue.Full:

                pass

    # ======================================================
    # PROCESAMIENTO DE CAMARA EN SEGUNDO PLANO
    # ======================================================

    def trabajador_camara(self, sesion, detener):

        camara = None

        detector = None

        try:

            from detector_gestos_v5 import DetectorGestosV5

            detector = DetectorGestosV5()

            if detener.is_set():

                return

            camara = cv2.VideoCapture(

                0,

                cv2.CAP_DSHOW

            )

            if not camara.isOpened():

                camara.release()

                camara = cv2.VideoCapture(0)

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

            while not detener.is_set():

                correcto, imagen = camara.read()

                if not correcto:

                    raise RuntimeError(

                        "No se pudo obtener una imagen."

                    )

                imagen = cv2.flip(imagen, 1)

                resultado = detector.analizar(imagen)

                dibujo = imagen.copy()

                salida = detector.dibujar(

                    dibujo,

                    resultado

                )

                if isinstance(salida, np.ndarray):

                    dibujo = salida

                self.enviar_camara({

                    "tipo": "IMAGEN",

                    "sesion": sesion,

                    "imagen": dibujo,

                    "resultado": resultado,

                    "instante": time.monotonic()

                })

                detener.wait(0.02)

        except Exception as error:

            self.enviar_camara({

                "tipo": "ERROR",

                "sesion": sesion,

                "mensaje": str(error)

            })

        finally:

            if camara is not None:

                camara.release()

            if detector is not None:

                try:

                    detector.cerrar()

                except Exception:

                    pass

    # ======================================================
    # ACTUALIZAR INTERFAZ DE CAMARA
    # ======================================================

    def revisar_camara(self):

        try:

            while True:

                datos = self.cola_camara.get_nowait()

                if datos["sesion"] != self.sesion_camara:

                    continue

                if not self.camara_activa:

                    continue

                if datos["tipo"] == "ERROR":

                    self.detener_camara()

                    messagebox.showerror(

                        "Error de camara",

                        datos["mensaje"]

                    )

                    continue

                if not self.consulta_activa:

                    self.detener_camara()

                    continue

                if not self.en_pregunta:

                    self.detener_camara()

                    continue

                self.mostrar_frame_camara(datos)

        except queue.Empty:

            pass

        finally:

            try:

                if self.root.winfo_exists():

                    self.after_camara = self.root.after(

                        60,

                        self.revisar_camara

                    )

            except tk.TclError:

                pass

    # ======================================================
    # MOSTRAR ARTICULACIONES Y RESULTADOS
    # ======================================================

    def mostrar_frame_camara(self, datos):

        if self.preview_camara is None:

            return

        if not self.preview_camara.winfo_exists():

            return

        resultado = datos["resultado"]

        imagen = datos["imagen"]

        rgb = cv2.cvtColor(

            imagen,

            cv2.COLOR_BGR2RGB

        )

        foto = Image.fromarray(rgb)

        foto.thumbnail(

            (480, 330),

            Image.Resampling.LANCZOS

        )

        lienzo = Image.new(

            "RGB",

            (480, 330),

            "#0B1220"

        )

        lienzo.paste(

            foto,

            (

                (480 - foto.width) // 2,

                (330 - foto.height) // 2

            )

        )

        self.foto_camara = ImageTk.PhotoImage(lienzo)

        self.preview_camara.configure(

            image=self.foto_camara,

            text=""

        )

        gesto = resultado.get(

            "gesto",

            "NO_RECONOCIDO"

        )

        nombre = NOMBRES_GESTOS.get(

            gesto,

            gesto.replace("_", " ")

        )

        self.gesto_camara.configure(

            text=nombre,

            fg=(

                VERDE_CLARO

                if gesto in GESTOS_VALIDOS

                else AMARILLO

            )

        )

        puntos = resultado.get("puntos")

        cantidad_puntos = (

            len(puntos)

            if puntos is not None

            else 0

        )

        manos = resultado.get("manos", 0)

        tiempo = resultado.get("tiempo_ms", 0)

        self.datos_camara.configure(

            text=(

                f"Manos: {manos}\n"

                f"Articulaciones: {cantidad_puntos}\n"

                f"Procesamiento: {tiempo:.0f} ms"

            )

        )

        self.validar_estabilidad(

            gesto,

            datos["instante"]

        )

    # ======================================================
    # VALIDACION TEMPORAL DE SENAS
    # ======================================================

    def validar_estabilidad(self, gesto, instante):

        self.historial_geometrico.append(gesto)

        estabilidad = (

            self.historial_geometrico.count(gesto)

            / len(self.historial_geometrico)

        ) * 100

        self.estabilidad_camara.configure(

            text=f"Coincidencia temporal: {estabilidad:.0f}%"

        )

        self.barra_estabilidad["value"] = estabilidad

        # Sin mano nunca ejecuta una accion.

        if gesto == "SIN_MANO":

            self.gesto_candidato = None

            self.inicio_gesto = None

            self.observaciones_gesto = 0

            if self.inicio_liberacion is None:

                self.inicio_liberacion = instante

            if (

                instante - self.inicio_liberacion

                >= TIEMPO_LIBERACION

            ):

                self.gesto_bloqueado = False

                self.estado_camara.configure(

                    text="Listo. Realiza una nueva sena.",

                    fg=VERDE_CLARO

                )

            return

        self.inicio_liberacion = None

        if gesto not in GESTOS_VALIDOS:

            self.gesto_candidato = None

            self.inicio_gesto = None

            self.observaciones_gesto = 0

            self.estado_camara.configure(

                text="Sena no reconocida. Ajusta la mano.",

                fg=AMARILLO

            )

            return

        if self.gesto_bloqueado:

            self.estado_camara.configure(

                text="Retira la mano antes de otra accion.",

                fg=AMARILLO

            )

            return

        if gesto != self.gesto_candidato:

            self.gesto_candidato = gesto

            self.inicio_gesto = instante

            self.observaciones_gesto = 1

            return

        self.observaciones_gesto += 1

        duracion = instante - self.inicio_gesto

        self.estado_camara.configure(

            text=(

                f"Manten la sena: "

                f"{min(duracion, TIEMPO_ESTABLE):.1f}"

                f"/{TIEMPO_ESTABLE:.1f} s"

            ),

            fg=VERDE_CLARO

        )

        if (

            duracion >= TIEMPO_ESTABLE

            and self.observaciones_gesto

            >= MINIMO_OBSERVACIONES

            and estabilidad >= 80

        ):

            self.gesto_bloqueado = True

            self.estado_camara.configure(

                text="Sena validada geometricamente.",

                fg=VERDE_CLARO

            )

            self.ejecutar_gesto_camara(

                gesto,

                estabilidad

            )

    # ======================================================
    # EJECUTAR ACCIONES GEOMETRICAS
    # ======================================================

    def ejecutar_gesto_camara(self, gesto, estabilidad):

        if not self.consulta_activa:

            return

        if not self.en_pregunta:

            return

        # La estabilidad es una medida temporal,
        # no una probabilidad de la CNN.

        resultado = {

            "gesto": gesto,

            "fecha": fecha_actual(),

            "confianza": float(estabilidad),

            "ruta": "CAMARA | ESTABILIDAD GEOMETRICA"

        }

        opciones = {

            "1_DEDO": 0,

            "2_DEDOS": 1,

            "MANO_COMPLETA": 2

        }

        if gesto in opciones:

            indice = opciones[gesto]

            respuesta = PREGUNTAS[

                self.pregunta_actual

            ][2][indice]

            self.seleccionar_respuesta(

                indice,

                "GESTUAL"

            )

            self.registrar_gesto(

                resultado,

                "CAMARA_SELECCIONAR_RESPUESTA",

                respuesta

            )

        elif gesto == "PULGAR_ARRIBA":

            if self.opcion_pendiente is None:

                self.estado_camara.configure(

                    text="Primero selecciona una respuesta.",

                    fg=AMARILLO

                )

                return

            respuesta = PREGUNTAS[

                self.pregunta_actual

            ][2][self.opcion_pendiente]

            self.registrar_gesto(

                resultado,

                "CAMARA_CONFIRMAR_RESPUESTA",

                respuesta

            )

            self.confirmar_respuesta("GESTUAL")

        elif gesto == "PUNO":

            if self.pregunta_actual <= 0:

                self.estado_camara.configure(

                    text="Ya estas en la primera pregunta.",

                    fg=AMARILLO

                )

                return

            self.registrar_gesto(

                resultado,

                "CAMARA_PREGUNTA_ANTERIOR"

            )

            self.pregunta_anterior()

    # ======================================================
    # DETENER CAMARA
    # ======================================================

    def detener_camara(self):

        self.camara_activa = False

        self.sesion_camara += 1

        if self.camara_evento is not None:

            self.camara_evento.set()

        self.reiniciar_estabilidad()

        try:

            if (

                self.preview_camara is not None

                and self.preview_camara.winfo_exists()

            ):

                self.mostrar_camara_vacia()

                self.gesto_camara.configure(

                    text="Esperando"

                )

                self.estado_camara.configure(

                    text="Camara detenida",

                    fg=AMARILLO

                )

                self.estabilidad_camara.configure(

                    text="Estabilidad geometrica: --"

                )

                self.barra_estabilidad["value"] = 0

                self.datos_camara.configure(

                    text="Manos: 0\nArticulaciones: 0"

                )

        except tk.TclError:

            pass

    # ======================================================
    # FOTOGRAFIAS COMO METODO ALTERNATIVO
    # ======================================================

    def cargar_fotografia(self):

        self.detener_camara()

        super().cargar_fotografia()

    def analizar_imagen(self, *args, **kwargs):

        self.detener_camara()

        return super().analizar_imagen(

            *args,

            **kwargs

        )

    def trabajador_ia(self, imagen, ruta, generacion):

        # Conservar el procesamiento original CNN V5.

        super().trabajador_ia(

            imagen,

            ruta,

            generacion

        )

    # ======================================================
    # EXPEDIENTE MEDICO ACTUALIZADO
    # ======================================================

    def mostrar_expediente(self):

        self.detener_camara()

        super().mostrar_expediente()

        if self.paciente is None:

            return

        pestanas = None

        for widget in self.contenido.winfo_children():

            if isinstance(widget, ttk.Notebook):

                pestanas = widget

                break

        if pestanas is None:

            return

        # Consultar siempre la ultima valoracion guardada.

        conexion = conectar()

        try:

            ultima = conexion.execute(

                """

                SELECT *

                FROM consultas

                WHERE id_paciente = ?

                AND estado = 'FINALIZADA'

                ORDER BY id_consulta DESC

                LIMIT 1

                """,

                (

                    self.paciente["id_paciente"],

                )

            ).fetchone()

            total = conexion.execute(

                """

                SELECT COUNT(*)

                FROM consultas

                WHERE id_paciente = ?

                AND estado = 'FINALIZADA'

                """,

                (

                    self.paciente["id_paciente"],

                )

            ).fetchone()[0]

        except Exception as error:

            messagebox.showerror(

                "Error de expediente",

                str(error)

            )

            return

        finally:

            conexion.close()

        # Nueva pestana del expediente.

        pestana = tk.Frame(

            pestanas,

            bg=PANEL

        )

        pestanas.add(

            pestana,

            text="Valoracion actual"

        )

        canvas = tk.Canvas(

            pestana,

            bg=PANEL,

            highlightthickness=0

        )

        barra = ttk.Scrollbar(

            pestana,

            orient="vertical",

            command=canvas.yview

        )

        barra.pack(

            side="right",

            fill="y"

        )

        canvas.pack(

            side="left",

            fill="both",

            expand=True

        )

        canvas.configure(

            yscrollcommand=barra.set

        )

        contenido = tk.Frame(

            canvas,

            bg=PANEL,

            padx=22,

            pady=20

        )

        ventana = canvas.create_window(

            (0, 0),

            window=contenido,

            anchor="nw"

        )

        contenido.bind(

            "<Configure>",

            lambda evento: canvas.configure(

                scrollregion=canvas.bbox("all")

            )

        )

        canvas.bind(

            "<Configure>",

            lambda evento: canvas.itemconfigure(

                ventana,

                width=evento.width

            )

        )

        self.texto(

            contenido,

            "ULTIMA VALORACION MEDICA",

            20,

            VERDE_CLARO,

            negrita=True

        ).pack(anchor="w")

        self.texto(

            contenido,

            f"Consultas finalizadas: {total}",

            11,

            GRIS

        ).pack(

            anchor="w",

            pady=(5, 15)

        )

        if ultima is None:

            self.texto(

                contenido,

                "El paciente todavia no tiene consultas guardadas.",

                12,

                AMARILLO

            ).pack(

                anchor="w",

                pady=15

            )

        else:

            self.crear_campo_expediente(

                contenido,

                "Numero de consulta",

                ultima["id_consulta"]

            )

            self.crear_campo_expediente(

                contenido,

                "Fecha de actualizacion",

                ultima["fecha"]

            )

            self.crear_campo_expediente(

                contenido,

                "Medico responsable",

                ultima["id_medico"]

            )

            for campo, titulo, opciones in PREGUNTAS:

                self.crear_campo_expediente(

                    contenido,

                    titulo,

                    ultima[campo]

                )

            self.crear_campo_expediente(

                contenido,

                "Diagnostico",

                ultima["diagnostico"]

                or "Sin diagnostico registrado"

            )

            self.crear_campo_expediente(

                contenido,

                "Observaciones",

                ultima["observaciones"]

                or "Sin observaciones"

            )

            self.crear_campo_expediente(

                contenido,

                "Modalidad",

                ultima["modalidad"]

            )

            self.crear_campo_expediente(

                contenido,

                "Estado de consulta",

                ultima["estado"]

            )

        self.texto(

            contenido,

            "La informacion se actualiza al guardar "

            "una nueva consulta. Las valoraciones anteriores "

            "permanecen en el historial.",

            10,

            GRIS

        ).pack(

            anchor="w",

            pady=18

        )

        self.boton(

            contenido,

            "VER HISTORIAL DE CONSULTAS",

            self.mostrar_historial,

            AZUL

        ).pack(

            fill="x",

            pady=5

        )

        # Mostrar primero la valoracion actual.

        pestanas.select(pestana)

    # ======================================================
    # CAMPOS DEL EXPEDIENTE
    # ======================================================

    def crear_campo_expediente(self, padre, titulo, valor):

        fila = tk.Frame(

            padre,

            bg=PANEL_CLARO,

            padx=15,

            pady=12

        )

        fila.pack(

            fill="x",

            pady=4

        )

        tk.Label(

            fila,

            text=titulo,

            bg=PANEL_CLARO,

            fg=GRIS,

            font=("Segoe UI", 10, "bold")

        ).pack(anchor="w")

        tk.Label(

            fila,

            text=str(valor),

            bg=PANEL_CLARO,

            fg=VERDE_CLARO,

            justify="left",

            wraplength=750,

            font=("Segoe UI", 13, "bold")

        ).pack(

            anchor="w",

            pady=(5, 0)

        )

    # ======================================================
    # GUARDAR Y ACTUALIZAR EXPEDIENTE
    # ======================================================

    def guardar_consulta(self):

        self.detener_camara()

        estaba_activa = self.consulta_activa

        super().guardar_consulta()

        # Solo abrir el expediente si la consulta
        # realmente se guardo correctamente.

        if (

            estaba_activa

            and not self.consulta_activa

            and self.paciente is not None

        ):

            self.mostrar_expediente()

    # ======================================================
    # INFORMACION DE INTELIGENCIA ARTIFICIAL
    # ======================================================

    def mostrar_ia(self):

        self.detener_camara()

        super().mostrar_ia()

        panel = tk.Frame(

            self.contenido,

            bg=PANEL,

            padx=18,

            pady=15

        )

        panel.pack(

            fill="x",

            pady=10

        )

        self.texto(

            panel,

            "RECONOCIMIENTO GEOMETRICO EN VIVO",

            15,

            VERDE_CLARO,

            negrita=True

        ).pack(anchor="w")

        datos = [

            "Motor geometrico: MediaPipe V5.3",

            "Articulaciones por mano: 21",

            "Estabilidad temporal minima: 80%",

            "Tiempo minimo de permanencia: 1 segundo",

            "Liberacion de mano: 0.7 segundos",

            "Fotografias: CNN V5 con umbral del 80%",

            "Sin mano: ninguna accion automatica",

            "Expediente: ultima consulta finalizada",

            "Historial: conservacion de consultas anteriores"

        ]

        for dato in datos:

            self.texto(

                panel,

                dato,

                11,

                BLANCO

            ).pack(

                anchor="w",

                pady=4

            )

    # ======================================================
    # CERRAR APLICACION
    # ======================================================

    def cerrar_aplicacion(self):

        if self.analizando:

            messagebox.showinfo(

                "Analisis en proceso",

                "Espera a que termine el analisis."

            )

            return

        self.detener_camara()

        super().cerrar_aplicacion()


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

        app = MedgestAIMedicoFinal(root)

        root.mainloop()
