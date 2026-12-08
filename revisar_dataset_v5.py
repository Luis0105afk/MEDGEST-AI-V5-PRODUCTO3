
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from collections import Counter
from PIL import Image, ImageTk
import cv2
import numpy as np
import threading
import queue
import hashlib
import csv
import time

from detector_gestos_v5 import DetectorGestosV5

# =====================================================
# CONFIGURACION
# =====================================================

BASE = Path(__file__).resolve().parent
DATASET = BASE / "dataset_v5"
REPORTE = BASE / "reporte_dataset_v5.csv"

GESTOS = [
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
    "PUNO": "PUÑO",
    "SIN_MANO": "SIN MANO",
    "NO_RECONOCIDO": "NO RECONOCIDO"
}

CONJUNTOS = ["entrenamiento", "validacion"]

EXTENSIONES = {".jpg", ".jpeg", ".png", ".webp"}

UMBRAL_NITIDEZ = 45.0

FONDO = "#101827"
PANEL = "#1C2637"
PANEL_CLARO = "#334155"
TURQUESA = "#5EEAD4"
VERDE = "#4ADE80"
AMARILLO = "#FBBF24"
ROJO = "#EF4444"
BLANCO = "#F8FAFC"
GRIS = "#94A3B8"

CONEXIONES = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17)
]

# =====================================================
# FUNCIONES AUXILIARES
# =====================================================

def leer_imagen(ruta):
    try:
        datos = np.fromfile(str(ruta), dtype=np.uint8)
        return cv2.imdecode(datos, cv2.IMREAD_COLOR)
    except Exception:
        return None

def calcular_nitidez(imagen):
    gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)

    gris = cv2.resize(gris, (256, 256))

    return float(
        cv2.Laplacian(gris, cv2.CV_64F).var()
    )

def calcular_hash(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()

def dibujar_articulaciones(imagen, puntos):
    salida = imagen.copy()

    if puntos is None or len(puntos) != 21:
        return salida

    for a, b in CONEXIONES:
        p1 = tuple(map(int, puntos[a][:2]))
        p2 = tuple(map(int, puntos[b][:2]))

        cv2.line(
            salida, p1, p2,
            (0, 255, 0), 2
        )

    for i, punto in enumerate(puntos):
        x, y = map(int, punto[:2])

        color = (
            (0, 255, 255)
            if i in [4, 8, 12, 16, 20]
            else (255, 255, 255)
        )

        cv2.circle(salida, (x, y), 4, color, -1)

    return salida

# =====================================================
# APLICACION
# =====================================================

class RevisorDatasetV5:

    def __init__(self, root):

        self.root = root
        self.root.title("MEDGEST AI | Revisor Dataset V5")
        self.root.geometry("1280x850")
        self.root.minsize(1000, 650)
        self.root.configure(bg=FONDO)

        try:
            self.root.state("zoomed")
        except Exception:
            pass

        self.dataset = DATASET

        self.resultados = []
        self.resultados_visibles = []

        self.cola = queue.Queue()
        self.cancelar = threading.Event()

        self.analizando = False
        self.indice = 0
        self.inicio = 0

        self.filtro = tk.StringVar(value="TODAS")

        self.crear_interfaz()

        self.root.after(100, self.revisar_cola)

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.cerrar
        )

    # =================================================
    # INTERFAZ
    # =================================================

    def texto(self, padre, contenido, tamano=12,
              color=BLANCO, fondo=PANEL):

        return tk.Label(
            padre,
            text=contenido,
            font=("Segoe UI", tamano),
            fg=color,
            bg=fondo
        )

    def boton(self, padre, contenido, comando,
              color="#0D9488"):

        return tk.Button(
            padre,
            text=contenido,
            command=comando,
            bg=color,
            fg=BLANCO,
            activebackground=color,
            activeforeground=BLANCO,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=15,
            pady=10,
            cursor="hand2"
        )

    def crear_interfaz(self):

        encabezado = tk.Frame(self.root, bg=PANEL)
        encabezado.pack(fill="x")

        self.texto(
            encabezado,
            "MEDGEST AI | REVISOR DATASET V5",
            24,
            TURQUESA
        ).pack(anchor="w", padx=18, pady=(12, 2))

        self.texto(
            encabezado,
            "Control de calidad para aprendizaje automatico",
            11,
            GRIS
        ).pack(anchor="w", padx=18)

        controles = tk.Frame(encabezado, bg=PANEL)
        controles.pack(fill="x", padx=12, pady=12)

        self.boton(
            controles,
            "SELECCIONAR DATASET",
            self.seleccionar_dataset,
            PANEL_CLARO
        ).pack(side="left", padx=4)

        self.btn_iniciar = self.boton(
            controles,
            "INICIAR REVISION",
            self.iniciar_revision
        )
        self.btn_iniciar.pack(side="left", padx=4)

        self.boton(
            controles,
            "DETENER",
            self.detener_revision,
            "#B91C1C"
        ).pack(side="left", padx=4)

        self.boton(
            controles,
            "GUARDAR REPORTE",
            self.guardar_reporte
        ).pack(side="right", padx=4)

        # Area desplazable

        area = tk.Frame(self.root, bg=FONDO)
        area.pack(fill="both", expand=True)

        lateral = tk.Frame(area, bg=PANEL)
        lateral.pack(side="right", fill="y")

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
            lambda: self.canvas.yview_scroll(-3, "units"),
            PANEL_CLARO
        ).pack(fill="x")

        self.scroll = ttk.Scrollbar(
            lateral,
            orient="vertical",
            command=self.canvas.yview
        )
        self.scroll.pack(fill="y", expand=True)

        self.boton(
            lateral,
            "▼",
            lambda: self.canvas.yview_scroll(3, "units"),
            PANEL_CLARO
        ).pack(fill="x")

        self.canvas.configure(
            yscrollcommand=self.scroll.set
        )

        self.contenido = tk.Frame(
            self.canvas,
            bg=FONDO
        )

        self.ventana_canvas = self.canvas.create_window(
            (0, 0),
            window=self.contenido,
            anchor="nw"
        )

        self.contenido.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )

        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(
                self.ventana_canvas,
                width=e.width
            )
        )

        self.root.bind_all(
            "<MouseWheel>",
            self.rueda
        )

        # Progreso

        progreso = tk.Frame(self.contenido, bg=PANEL)
        progreso.pack(fill="x", padx=12, pady=8)

        self.lbl_ruta = self.texto(
            progreso,
            str(self.dataset),
            10,
            GRIS
        )
        self.lbl_ruta.pack(pady=8)

        self.lbl_progreso = self.texto(
            progreso,
            "0 / 0 FOTOGRAFIAS",
            23,
            TURQUESA
        )
        self.lbl_progreso.pack(pady=6)

        self.barra = ttk.Progressbar(
            progreso,
            maximum=100
        )
        self.barra.pack(
            fill="x",
            padx=20,
            pady=8
        )

        self.lbl_tiempo = self.texto(
            progreso,
            "Tiempo: 0 segundos",
            11,
            GRIS
        )
        self.lbl_tiempo.pack(pady=5)

        self.lbl_estado = self.texto(
            progreso,
            "Esperando revision",
            11,
            AMARILLO
        )
        self.lbl_estado.pack(pady=(0, 12))

        # Estadisticas

        estadisticas = tk.Frame(
            self.contenido,
            bg=FONDO
        )
        estadisticas.pack(fill="x", padx=12, pady=5)

        self.tarjetas = {}

        datos = [
            ("TOTAL", TURQUESA),
            ("SIN ALERTAS", VERDE),
            ("REVISAR", AMARILLO),
            ("EXCLUIDAS", ROJO)
        ]

        for i, (nombre, color) in enumerate(datos):

            estadisticas.columnconfigure(i, weight=1)

            tarjeta = tk.Frame(
                estadisticas,
                bg=PANEL
            )
            tarjeta.grid(
                row=0,
                column=i,
                sticky="nsew",
                padx=4
            )

            self.texto(
                tarjeta,
                nombre,
                11,
                color
            ).pack(pady=(12, 2))

            etiqueta = self.texto(
                tarjeta,
                "0",
                26,
                color
            )
            etiqueta.pack(pady=(0, 12))

            self.tarjetas[nombre] = etiqueta

        # Tabla por conjunto y gesto

        panel_tabla = tk.Frame(
            self.contenido,
            bg=PANEL
        )
        panel_tabla.pack(fill="x", padx=12, pady=8)

        self.texto(
            panel_tabla,
            "DISTRIBUCION DEL DATASET",
            16,
            TURQUESA
        ).pack(pady=12)

        columnas = (
            "gesto",
            "entrenamiento",
            "validacion",
            "total"
        )

        self.tabla = ttk.Treeview(
            panel_tabla,
            columns=columnas,
            show="headings",
            height=7
        )

        for columna, titulo in zip(
            columnas,
            ["SEÑA", "ENTRENAMIENTO", "VALIDACION", "TOTAL"]
        ):
            self.tabla.heading(columna, text=titulo)
            self.tabla.column(
                columna,
                anchor="center",
                width=180
            )

        self.tabla.pack(
            fill="x",
            padx=15,
            pady=(0, 15)
        )

        # Visor

        visor = tk.Frame(self.contenido, bg=PANEL)
        visor.pack(fill="x", padx=12, pady=8)

        self.texto(
            visor,
            "REVISION VISUAL DE FOTOGRAFIAS",
            17,
            TURQUESA
        ).pack(pady=12)

        filtros = tk.Frame(visor, bg=PANEL)
        filtros.pack(fill="x", padx=15)

        self.texto(
            filtros,
            "Mostrar:",
            11
        ).pack(side="left", padx=8)

        selector = ttk.Combobox(
            filtros,
            textvariable=self.filtro,
            values=[
                "TODAS",
                "REVISAR",
                "SIN ALERTAS",
                "APROBADAS",
                "EXCLUIDAS"
            ],
            state="readonly",
            width=20
        )
        selector.pack(side="left")

        selector.bind(
            "<<ComboboxSelected>>",
            lambda e: self.aplicar_filtro()
        )

        imagenes = tk.Frame(visor, bg=PANEL)
        imagenes.pack(fill="x", pady=12)

        imagenes.columnconfigure(0, weight=1)
        imagenes.columnconfigure(1, weight=1)

        izquierda = tk.Frame(imagenes, bg=PANEL)
        izquierda.grid(row=0, column=0, sticky="nsew")

        derecha = tk.Frame(imagenes, bg=PANEL)
        derecha.grid(row=0, column=1, sticky="nsew")

        self.texto(
            izquierda,
            "FOTOGRAFIA ORIGINAL",
            13,
            TURQUESA
        ).pack(pady=8)

        self.texto(
            derecha,
            "ARTICULACIONES DETECTADAS",
            13,
            TURQUESA
        ).pack(pady=8)

        self.imagen_original = tk.Label(
            izquierda,
            bg="#050A14",
            fg=GRIS,
            text="Sin fotografia"
        )
        self.imagen_original.pack(padx=10, pady=5)

        self.imagen_articulaciones = tk.Label(
            derecha,
            bg="#050A14",
            fg=GRIS,
            text="Sin analisis"
        )
        self.imagen_articulaciones.pack(padx=10, pady=5)

        self.lbl_indice = self.texto(
            visor,
            "Fotografia 0 / 0",
            12,
            TURQUESA
        )
        self.lbl_indice.pack(pady=8)

        self.lbl_detalles = self.texto(
            visor,
            "Esperando resultados",
            12
        )
        self.lbl_detalles.configure(
            justify="center",
            wraplength=850
        )
        self.lbl_detalles.pack(pady=8)

        navegacion = tk.Frame(visor, bg=PANEL)
        navegacion.pack(pady=12)

        self.boton(
            navegacion,
            "ANTERIOR",
            self.anterior,
            PANEL_CLARO
        ).pack(side="left", padx=5)

        self.boton(
            navegacion,
            "APROBAR",
            lambda: self.cambiar_decision("APROBADA"),
            "#15803D"
        ).pack(side="left", padx=5)

        self.boton(
            navegacion,
            "EXCLUIR",
            lambda: self.cambiar_decision("EXCLUIDA"),
            "#B91C1C"
        ).pack(side="left", padx=5)

        self.boton(
            navegacion,
            "SIGUIENTE",
            self.siguiente,
            PANEL_CLARO
        ).pack(side="left", padx=5)

        self.actualizar_tabla()

    # =================================================
    # SELECCION DEL DATASET
    # =================================================

    def rueda(self, evento):

        if isinstance(
            evento.widget,
            (ttk.Treeview, ttk.Combobox)
        ):
            return

        self.canvas.yview_scroll(
            int(-evento.delta / 120),
            "units"
        )

    def seleccionar_dataset(self):

        if self.analizando:
            return

        carpeta = filedialog.askdirectory(
            title="Seleccionar carpeta dataset V5",
            initialdir=str(BASE)
        )

        if carpeta:
            self.dataset = Path(carpeta)
            self.lbl_ruta.config(text=str(self.dataset))
            self.actualizar_tabla()

    def obtener_archivos(self):

        archivos = []

        for conjunto in CONJUNTOS:

            for gesto in GESTOS:

                carpeta = self.dataset / conjunto / gesto

                if not carpeta.exists():
                    continue

                for ruta in sorted(carpeta.rglob("*")):

                    if (
                        ruta.is_file()
                        and ruta.suffix.lower() in EXTENSIONES
                    ):
                        archivos.append(
                            (ruta, conjunto, gesto)
                        )

        return archivos

    def actualizar_tabla(self):

        for item in self.tabla.get_children():
            self.tabla.delete(item)

        conteo = Counter(
            (conjunto, gesto)
            for _, conjunto, gesto
            in self.obtener_archivos()
        )

        total_entrenamiento = 0
        total_validacion = 0

        for gesto in GESTOS:

            entrenamiento = conteo[
                ("entrenamiento", gesto)
            ]

            validacion = conteo[
                ("validacion", gesto)
            ]

            total_entrenamiento += entrenamiento
            total_validacion += validacion

            self.tabla.insert(
                "",
                "end",
                values=(
                    NOMBRES[gesto],
                    entrenamiento,
                    validacion,
                    entrenamiento + validacion
                )
            )

        self.tabla.insert(
            "",
            "end",
            values=(
                "TOTAL",
                total_entrenamiento,
                total_validacion,
                total_entrenamiento + total_validacion
            )
        )

    # =================================================
    # ANALISIS EN SEGUNDO PLANO
    # =================================================

    def iniciar_revision(self):

        if self.analizando:
            return

        archivos = self.obtener_archivos()

        if not archivos:

            messagebox.showwarning(
                "Dataset",
                "No se encontraron fotografias.\n"
                "Selecciona la carpeta correcta del dataset V5."
            )
            return

        if self.resultados:

            respuesta = messagebox.askyesno(
                "Nueva revision",
                "Se reiniciaran los resultados en pantalla.\n"
                "¿Deseas continuar?"
            )

            if not respuesta:
                return

        self.resultados.clear()
        self.resultados_visibles.clear()

        self.indice = 0
        self.cancelar.clear()
        self.analizando = True
        self.inicio = time.monotonic()

        self.btn_iniciar.config(state="disabled")

        self.barra["value"] = 0

        self.lbl_estado.config(
            text="Cargando detector geometrico...",
            fg=AMARILLO
        )

        self.actualizar_tabla()
        self.actualizar_estadisticas()

        hilo = threading.Thread(
            target=self.procesar_dataset,
            args=(archivos,),
            daemon=True
        )

        hilo.start()

    def procesar_dataset(self, archivos):

        detector = None
        hashes = {}

        total = len(archivos)

        try:

            detector = DetectorGestosV5()

            for numero, (ruta, conjunto, esperado) in enumerate(
                archivos, start=1
            ):

                if self.cancelar.is_set():
                    break

                registro = {
                    "archivo": str(ruta),
                    "conjunto": conjunto,
                    "etiqueta": esperado,
                    "detectado": "",
                    "manos": 0,
                    "nitidez": 0.0,
                    "ancho": 0,
                    "alto": 0,
                    "duplicado_de": "",
                    "alertas": "",
                    "estado": "SIN_ALERTAS",
                    "decision": "PENDIENTE",
                    "puntos": []
                }

                alertas = []

                try:

                    imagen = leer_imagen(ruta)

                    if imagen is None:

                        registro["estado"] = "REVISAR"
                        registro["alertas"] = "ARCHIVO_DAÑADO"
                        registro["decision"] = "EXCLUIDA"

                    else:

                        alto, ancho = imagen.shape[:2]

                        registro["ancho"] = ancho
                        registro["alto"] = alto

                        nitidez = calcular_nitidez(imagen)

                        registro["nitidez"] = round(
                            nitidez, 2
                        )

                        if nitidez < UMBRAL_NITIDEZ:
                            alertas.append("BAJA_NITIDEZ")

                        if min(alto, ancho) < 128:
                            alertas.append("BAJA_RESOLUCION")

                        huella = calcular_hash(ruta)

                        if huella in hashes:

                            anterior = hashes[huella]

                            registro["duplicado_de"] = str(
                                anterior[0]
                            )

                            alertas.append("DUPLICADO_EXACTO")

                            if anterior[1] != conjunto:

                                alertas.append(
                                    "DUPLICADO_ENTRE_CONJUNTOS"
                                )

                            if anterior[2] != esperado:

                                alertas.append(
                                    "ETIQUETAS_CONTRADICTORIAS"
                                )

                        else:

                            hashes[huella] = (
                                ruta,
                                conjunto,
                                esperado
                            )

                        resultado = detector.analizar(imagen)

                        detectado = resultado.get(
                            "gesto",
                            "NO_RECONOCIDO"
                        )

                        manos = resultado.get("manos", 0)

                        registro["detectado"] = detectado
                        registro["manos"] = manos

                        puntos = resultado.get("puntos")

                        if puntos is not None:

                            registro["puntos"] = [
                                list(map(float, p))
                                for p in puntos
                            ]

                        if detectado != esperado:

                            alertas.append(
                                "DISCREPANCIA_GEOMETRICA"
                            )

                        if esperado != "SIN_MANO":

                            if manos == 0:

                                alertas.append(
                                    "MANO_NO_DETECTADA"
                                )

                            elif manos > 1:

                                alertas.append(
                                    "VARIAS_MANOS"
                                )

                        elif manos > 0:

                            alertas.append(
                                "MANO_EN_CLASE_SIN_MANO"
                            )

                        registro["alertas"] = " | ".join(
                            alertas
                        )

                        if alertas:
                            registro["estado"] = "REVISAR"

                except Exception as error:

                    registro["estado"] = "REVISAR"

                    registro["alertas"] = (
                        "ERROR_ANALISIS: " + str(error)
                    )

                self.cola.put(
                    (
                        "resultado",
                        registro,
                        numero,
                        total
                    )
                )

        except Exception as error:

            self.cola.put(
                ("error", str(error))
            )

        finally:

            if detector is not None:

                try:
                    detector.cerrar()
                except Exception:
                    pass

            self.cola.put(
                ("finalizado", self.cancelar.is_set())
            )

    def revisar_cola(self):

        try:

            for _ in range(100):

                mensaje = self.cola.get_nowait()

                tipo = mensaje[0]

                if tipo == "resultado":

                    registro = mensaje[1]
                    numero = mensaje[2]
                    total = mensaje[3]

                    self.resultados.append(registro)

                    porcentaje = numero / total * 100

                    self.barra["value"] = porcentaje

                    self.lbl_progreso.config(
                        text=f"{numero} / {total} FOTOGRAFIAS"
                    )

                    segundos = time.monotonic() - self.inicio

                    restante = (
                        segundos / numero
                        * (total - numero)
                    )

                    self.lbl_tiempo.config(
                        text=(
                            f"Tiempo: {segundos:.1f} s"
                            f" | Restante estimado: "
                            f"{restante:.1f} s"
                        )
                    )

                    self.lbl_estado.config(
                        text=(
                            registro["conjunto"]
                            + " | "
                            + NOMBRES[registro["etiqueta"]]
                        ),
                        fg=TURQUESA
                    )

                    self.actualizar_estadisticas()

                elif tipo == "error":

                    messagebox.showerror(
                        "Error de analisis",
                        mensaje[1]
                    )

                elif tipo == "finalizado":

                    self.analizando = False

                    self.btn_iniciar.config(state="normal")

                    detenido = mensaje[1]

                    self.lbl_estado.config(
                        text=(
                            "Revision detenida"
                            if detenido
                            else "Revision terminada"
                        ),
                        fg=AMARILLO if detenido else VERDE
                    )

                    self.aplicar_filtro()

                    if self.resultados:

                        self.guardar_reporte(
                            automatico=True
                        )

        except queue.Empty:
            pass

        self.root.after(100, self.revisar_cola)

    def detener_revision(self):

        if self.analizando:

            self.cancelar.set()

            self.lbl_estado.config(
                text="Deteniendo revision...",
                fg=AMARILLO
            )

    # =================================================
    # ESTADISTICAS
    # =================================================

    def actualizar_estadisticas(self):

        total = len(self.resultados)

        excluidas = sum(
            r["decision"] == "EXCLUIDA"
            for r in self.resultados
        )

        revisar = sum(
            r["estado"] == "REVISAR"
            and r["decision"] == "PENDIENTE"
            for r in self.resultados
        )

        sin_alertas = sum(
            r["estado"] == "SIN_ALERTAS"
            and r["decision"] != "EXCLUIDA"
            for r in self.resultados
        )

        self.tarjetas["TOTAL"].config(text=str(total))

        self.tarjetas["SIN ALERTAS"].config(
            text=str(sin_alertas)
        )

        self.tarjetas["REVISAR"].config(
            text=str(revisar)
        )

        self.tarjetas["EXCLUIDAS"].config(
            text=str(excluidas)
        )

    # =================================================
    # VISUALIZACION
    # =================================================

    def aplicar_filtro(self):

        filtro = self.filtro.get()

        if filtro == "TODAS":

            self.resultados_visibles = list(
                self.resultados
            )

        elif filtro == "REVISAR":

            self.resultados_visibles = [
                r for r in self.resultados
                if r["estado"] == "REVISAR"
                and r["decision"] == "PENDIENTE"
            ]

        elif filtro == "SIN ALERTAS":

            self.resultados_visibles = [
                r for r in self.resultados
                if r["estado"] == "SIN_ALERTAS"
                and r["decision"] != "EXCLUIDA"
            ]

        elif filtro == "APROBADAS":

            self.resultados_visibles = [
                r for r in self.resultados
                if r["decision"] == "APROBADA"
            ]

        elif filtro == "EXCLUIDAS":

            self.resultados_visibles = [
                r for r in self.resultados
                if r["decision"] == "EXCLUIDA"
            ]

        self.indice = 0

        self.mostrar_fotografia()

    def poner_imagen(self, etiqueta, imagen):

        rgb = cv2.cvtColor(
            imagen,
            cv2.COLOR_BGR2RGB
        )

        foto = Image.fromarray(rgb)

        foto.thumbnail(
            (430, 320),
            Image.Resampling.LANCZOS
        )

        fondo = Image.new(
            "RGB",
            (430, 320),
            "#050A14"
        )

        x = (430 - foto.width) // 2
        y = (320 - foto.height) // 2

        fondo.paste(foto, (x, y))

        imagen_tk = ImageTk.PhotoImage(fondo)

        etiqueta.config(
            image=imagen_tk,
            text=""
        )

        etiqueta.image = imagen_tk

    def mostrar_fotografia(self):

        if not self.resultados_visibles:

            self.lbl_indice.config(
                text="Fotografia 0 / 0"
            )

            self.lbl_detalles.config(
                text="No hay fotografias en este filtro."
            )

            for etiqueta in (
                self.imagen_original,
                self.imagen_articulaciones
            ):

                etiqueta.config(
                    image="",
                    text="Sin fotografia"
                )

                etiqueta.image = None

            return

        registro = self.resultados_visibles[self.indice]

        imagen = leer_imagen(
            Path(registro["archivo"])
        )

        if imagen is not None:

            self.poner_imagen(
                self.imagen_original,
                imagen
            )

            articulaciones = dibujar_articulaciones(
                imagen,
                registro["puntos"]
            )

            self.poner_imagen(
                self.imagen_articulaciones,
                articulaciones
            )

        else:

            for etiqueta in (
                self.imagen_original,
                self.imagen_articulaciones
            ):

                etiqueta.config(
                    image="",
                    text="Archivo dañado"
                )

                etiqueta.image = None

        esperado = NOMBRES.get(
            registro["etiqueta"],
            registro["etiqueta"]
        )

        detectado = NOMBRES.get(
            registro["detectado"],
            registro["detectado"]
        )

        alertas = registro["alertas"] or "Ninguna"

        color = (
            ROJO
            if registro["decision"] == "EXCLUIDA"
            else VERDE
            if registro["decision"] == "APROBADA"
            or registro["estado"] == "SIN_ALERTAS"
            else AMARILLO
        )

        self.lbl_indice.config(
            text=(
                f"Fotografia {self.indice + 1}"
                f" / {len(self.resultados_visibles)}"
            )
        )

        self.lbl_detalles.config(
            text=(
                f"Conjunto: {registro['conjunto']}\n"
                f"Etiqueta original: {esperado}\n"
                f"Geometria: {detectado}\n"
                f"Nitidez: {registro['nitidez']:.2f}\n"
                f"Resolucion: {registro['ancho']}"
                f" x {registro['alto']}\n"
                f"Alertas: {alertas}\n"
                f"Decision: {registro['decision']}\n"
                f"Archivo: {Path(registro['archivo']).name}"
            ),
            fg=color
        )

    def anterior(self):

        if self.indice > 0:

            self.indice -= 1
            self.mostrar_fotografia()

    def siguiente(self):

        if self.indice < len(self.resultados_visibles) - 1:

            self.indice += 1
            self.mostrar_fotografia()

    def cambiar_decision(self, decision):

        if not self.resultados_visibles:
            return

        registro = self.resultados_visibles[self.indice]

        if (
            decision == "APROBADA"
            and leer_imagen(Path(registro["archivo"])) is None
        ):

            messagebox.showwarning(
                "Archivo dañado",
                "No es posible aprobar un archivo ilegible."
            )
            return

        registro["decision"] = decision

        self.actualizar_estadisticas()
        self.mostrar_fotografia()

        self.guardar_reporte(automatico=True)

        self.siguiente()

    # =================================================
    # REPORTE CSV
    # =================================================

    def guardar_reporte(self, automatico=False):

        if not self.resultados:

            if not automatico:

                messagebox.showwarning(
                    "Reporte",
                    "Todavia no existen resultados."
                )

            return

        campos = [
            "archivo",
            "conjunto",
            "etiqueta",
            "detectado",
            "manos",
            "nitidez",
            "ancho",
            "alto",
            "duplicado_de",
            "alertas",
            "estado",
            "decision"
        ]

        try:

            temporal = REPORTE.with_suffix(".tmp")

            with open(
                temporal,
                "w",
                newline="",
                encoding="utf-8-sig"
            ) as archivo:

                escritor = csv.DictWriter(
                    archivo,
                    fieldnames=campos,
                    extrasaction="ignore"
                )

                escritor.writeheader()
                escritor.writerows(self.resultados)

            temporal.replace(REPORTE)

            if not automatico:

                messagebox.showinfo(
                    "Reporte guardado",
                    f"Archivo generado:\n\n{REPORTE}"
                )

        except Exception as error:

            messagebox.showerror(
                "Error al guardar",
                str(error)
            )

    def cerrar(self):

        if self.analizando:

            messagebox.showwarning(
                "Revision activa",
                "Deten la revision y espera a que termine."
            )
            return

        if self.resultados:

            self.guardar_reporte(
                automatico=True
            )

        self.root.destroy()

# =====================================================
# EJECUCION
# =====================================================

if __name__ == "__main__":

    root = tk.Tk()

    app = RevisorDatasetV5(root)

    root.mainloop()