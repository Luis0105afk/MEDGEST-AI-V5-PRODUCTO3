
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from collections import Counter
from datetime import datetime
import csv
import shutil
import cv2
import numpy as np
from PIL import Image, ImageTk

from detector_gestos_v5 import DetectorGestosV5

BASE = Path(__file__).resolve().parent
DATASET = BASE / "dataset_v5"
PROGRESO = BASE / "progreso_depuracion_v5.csv"

ETIQUETAS = [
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

FONDO = "#111827"
PANEL = "#1C2637"
TURQUESA = "#5EEAD4"
VERDE = "#16A34A"
ROJO = "#B91C1C"
AMARILLO = "#FACC15"
BLANCO = "#FFFFFF"
GRIS = "#94A3B8"


class DepuradorDataset:

    def __init__(self, root):

        self.root = root
        self.root.title("MEDGEST AI | Depurador Dataset V5")
        self.root.geometry("1280x850")
        self.root.minsize(1000, 650)
        self.root.configure(bg=FONDO)

        try:
            self.root.state("zoomed")
        except tk.TclError:
            pass

        self.registros = []
        self.alertas = []
        self.indice = 0
        self.detector = None
        self.campos = []
        self.fotos = {}
        self.reporte = None

        self.crear_interfaz()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.cerrar
        )

    def texto(self, padre, texto, tamano=12,
              color=BLANCO, fondo=PANEL):

        return tk.Label(
            padre,
            text=texto,
            font=("Segoe UI", tamano),
            fg=color,
            bg=fondo
        )

    def boton(self, padre, texto, comando,
              color="#0D9488"):

        return tk.Button(
            padre,
            text=texto,
            command=comando,
            bg=color,
            fg=BLANCO,
            activebackground=color,
            activeforeground=BLANCO,
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            padx=15,
            pady=12,
            cursor="hand2"
        )

    def crear_interfaz(self):

        encabezado = tk.Frame(self.root, bg=PANEL)
        encabezado.pack(fill="x")

        self.texto(
            encabezado,
            "MEDGEST AI | DEPURADOR DATASET V5",
            25,
            TURQUESA
        ).pack(anchor="w", padx=20, pady=(12, 4))

        self.texto(
            encabezado,
            "Revisión y control de calidad de fotografías",
            11,
            GRIS
        ).pack(anchor="w", padx=20)

        herramientas = tk.Frame(encabezado, bg=PANEL)
        herramientas.pack(fill="x", padx=15, pady=12)

        self.boton(
            herramientas,
            "CARGAR REPORTE",
            self.cargar_reporte
        ).pack(side="left", padx=4)

        self.boton(
            herramientas,
            "GUARDAR PROGRESO",
            self.guardar_progreso
        ).pack(side="left", padx=4)

        self.boton(
            herramientas,
            "GENERAR DATASET DEPURADO",
            self.generar_dataset,
            VERDE
        ).pack(side="right", padx=4)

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
            "#334155"
        ).pack(fill="x")

        barra = ttk.Scrollbar(
            lateral,
            orient="vertical",
            command=self.canvas.yview
        )
        barra.pack(fill="y", expand=True)

        self.boton(
            lateral,
            "▼",
            lambda: self.canvas.yview_scroll(3, "units"),
            "#334155"
        ).pack(fill="x")

        self.canvas.configure(
            yscrollcommand=barra.set
        )

        self.contenido = tk.Frame(
            self.canvas,
            bg=FONDO
        )

        ventana = self.canvas.create_window(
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
                ventana, width=e.width
            )
        )

        self.root.bind_all(
            "<MouseWheel>",
            lambda e: self.canvas.yview_scroll(
                int(-e.delta / 120), "units"
            )
        )

        indicadores = tk.Frame(
            self.contenido,
            bg=FONDO
        )
        indicadores.pack(fill="x", padx=12, pady=10)

        self.indicadores = {}

        for nombre, color in [
            ("TOTAL", TURQUESA),
            ("SIN ALERTAS", "#4ADE80"),
            ("PENDIENTES", AMARILLO),
            ("REVISADAS", TURQUESA)
        ]:

            tarjeta = tk.Frame(
                indicadores,
                bg=PANEL
            )
            tarjeta.pack(
                side="left",
                fill="both",
                expand=True,
                padx=4
            )

            self.texto(
                tarjeta,
                nombre,
                11,
                color
            ).pack(pady=(10, 2))

            valor = self.texto(
                tarjeta,
                "0",
                25,
                color
            )
            valor.pack(pady=(0, 10))

            self.indicadores[nombre] = valor

        imagenes = tk.Frame(
            self.contenido,
            bg=FONDO
        )
        imagenes.pack(fill="x", padx=12)

        self.visores = {}

        for clave, titulo in [
            ("original", "FOTOGRAFÍA ORIGINAL"),
            ("articulaciones", "ARTICULACIONES DETECTADAS")
        ]:

            panel = tk.Frame(imagenes, bg=PANEL)
            panel.pack(
                side="left",
                fill="both",
                expand=True,
                padx=5
            )

            self.texto(
                panel,
                titulo,
                13,
                TURQUESA
            ).pack(pady=12)

            visor = tk.Label(
                panel,
                bg="#0B1220",
                fg=GRIS,
                text="Sin fotografía"
            )
            visor.pack(padx=10, pady=(0, 12))

            self.visores[clave] = visor

        informacion = tk.Frame(
            self.contenido,
            bg=PANEL
        )
        informacion.pack(fill="x", padx=17, pady=10)

        self.lbl_posicion = self.texto(
            informacion,
            "Carga el reporte CSV para comenzar",
            14,
            TURQUESA
        )
        self.lbl_posicion.pack(pady=10)

        self.lbl_info = self.texto(
            informacion,
            "",
            12
        )
        self.lbl_info.pack(pady=5)

        self.lbl_alerta = self.texto(
            informacion,
            "",
            12,
            AMARILLO
        )
        self.lbl_alerta.pack(pady=5)

        self.lbl_decision = self.texto(
            informacion,
            "",
            12,
            TURQUESA
        )
        self.lbl_decision.pack(pady=5)

        decisiones = tk.Frame(
            informacion,
            bg=PANEL
        )
        decisiones.pack(pady=10)

        self.boton(
            decisiones,
            "CONSERVAR",
            lambda: self.decidir("CONSERVAR"),
            VERDE
        ).pack(side="left", padx=5)

        self.boton(
            decisiones,
            "EXCLUIR",
            lambda: self.decidir("EXCLUIR"),
            ROJO
        ).pack(side="left", padx=5)

        self.etiqueta_nueva = tk.StringVar(
            value=ETIQUETAS[0]
        )

        ttk.Combobox(
            decisiones,
            textvariable=self.etiqueta_nueva,
            values=ETIQUETAS,
            state="readonly",
            width=18
        ).pack(side="left", padx=5)

        self.boton(
            decisiones,
            "CORREGIR ETIQUETA",
            lambda: self.decidir("CORREGIR"),
            "#B45309"
        ).pack(side="left", padx=5)

        navegacion = tk.Frame(
            informacion,
            bg=PANEL
        )
        navegacion.pack(pady=(0, 12))

        self.boton(
            navegacion,
            "◀ ANTERIOR",
            lambda: self.mover(-1),
            "#334155"
        ).pack(side="left", padx=5)

        self.boton(
            navegacion,
            "SIGUIENTE ▶",
            lambda: self.mover(1),
            "#334155"
        ).pack(side="left", padx=5)

        self.boton(
            navegacion,
            "SIGUIENTE PENDIENTE",
            self.siguiente_pendiente
        ).pack(side="left", padx=5)

        self.boton(
            navegacion,
            "DESHACER DECISIÓN",
            lambda: self.decidir("PENDIENTE"),
            "#475569"
        ).pack(side="left", padx=5)

        self.estado = self.texto(
            self.root,
            "Dataset original protegido",
            10,
            GRIS,
            FONDO
        )
        self.estado.pack(fill="x", pady=5)

    def cargar_reporte(self):

        ruta = filedialog.askopenfilename(
            initialdir=BASE,
            title="Seleccionar reporte de revisión",
            filetypes=[
                ("Reportes CSV", "*.csv"),
                ("Archivos de texto", "*.txt"),
                ("Todos los archivos", "*.*")
            ]
        )

        if not ruta:
            return

        try:

            with open(
                ruta,
                "r",
                encoding="utf-8-sig",
                newline=""
            ) as archivo:

                lector = csv.DictReader(archivo)

                requeridos = {
                    "archivo",
                    "conjunto",
                    "etiqueta",
                    "detectado",
                    "estado",
                    "alertas",
                    "nitidez"
                }

                campos = list(lector.fieldnames or [])

                if not requeridos.issubset(campos):
                    raise ValueError(
                        "El reporte no contiene las columnas necesarias."
                    )

                registros = list(lector)

            if not registros:
                raise ValueError("El reporte está vacío.")

            for registro in registros:

                registro.setdefault(
                    "decision", "PENDIENTE"
                )
                registro.setdefault(
                    "etiqueta_corregida", ""
                )

                if not registro["decision"]:
                    registro["decision"] = "PENDIENTE"

            self.registros = registros
            self.campos = campos

            for campo in [
                "decision",
                "etiqueta_corregida"
            ]:
                if campo not in self.campos:
                    self.campos.append(campo)

            self.reporte = Path(ruta)

            self.alertas = [
                r for r in self.registros
                if r["estado"] == "REVISAR"
            ]

            self.indice = 0

            self.actualizar_indicadores()
            self.siguiente_pendiente()

            self.estado.config(
                text=f"Reporte cargado: {self.reporte.name}"
            )

        except Exception as error:

            messagebox.showerror(
                "Error al cargar",
                str(error)
            )

    def ruta_fotografia(self, registro):

        ruta = Path(registro["archivo"])

        if ruta.is_file():
            return ruta

        nombre = registro["archivo"].replace(
            "\\", "/"
        ).split("/")[-1]

        return (
            DATASET
            / registro["conjunto"]
            / registro["etiqueta"]
            / nombre
        )

    def actualizar_indicadores(self):

        sin_alertas = sum(
            r["estado"] == "SIN_ALERTAS"
            for r in self.registros
        )

        revisadas = sum(
            r["decision"] in {
                "CONSERVAR",
                "EXCLUIR",
                "CORREGIR"
            }
            for r in self.alertas
        )

        valores = {
            "TOTAL": len(self.registros),
            "SIN ALERTAS": sin_alertas,
            "PENDIENTES": len(self.alertas) - revisadas,
            "REVISADAS": revisadas
        }

        for nombre, valor in valores.items():

            self.indicadores[nombre].config(
                text=str(valor)
            )

    def poner_imagen(self, clave, imagen):

        rgb = cv2.cvtColor(
            imagen,
            cv2.COLOR_BGR2RGB
        )

        foto = Image.fromarray(rgb)
        foto.thumbnail((450, 320))

        fondo = Image.new(
            "RGB",
            (450, 320),
            "#0B1220"
        )

        fondo.paste(
            foto,
            (
                (450 - foto.width) // 2,
                (320 - foto.height) // 2
            )
        )

        self.fotos[clave] = ImageTk.PhotoImage(
            fondo
        )

        self.visores[clave].config(
            image=self.fotos[clave],
            text=""
        )

    def mostrar_actual(self):

        if not self.alertas:

            self.lbl_posicion.config(
                text="No hay fotografías con alertas."
            )
            return

        registro = self.alertas[self.indice]

        ruta = self.ruta_fotografia(registro)

        self.lbl_posicion.config(
            text=(
                f"Fotografía {self.indice + 1}"
                f" / {len(self.alertas)}"
            )
        )

        original = NOMBRES.get(
            registro["etiqueta"],
            registro["etiqueta"]
        )

        detectado = NOMBRES.get(
            registro["detectado"],
            registro["detectado"]
        )

        self.lbl_info.config(
            text=(
                f"Conjunto: {registro['conjunto']}\n"
                f"Etiqueta original: {original}\n"
                f"Geometría del reporte: {detectado}\n"
                f"Nitidez: {registro['nitidez']}\n"
                f"Archivo: {ruta.name}"
            )
        )

        self.lbl_alerta.config(
            text=f"Alertas: {registro['alertas']}"
        )

        decision = registro["decision"]

        if decision == "CORREGIR":

            decision += (
                " → " + registro["etiqueta_corregida"]
            )

        self.lbl_decision.config(
            text=f"Decisión: {decision}"
        )

        self.etiqueta_nueva.set(
            registro["etiqueta_corregida"]
            or registro["etiqueta"]
        )

        for visor in self.visores.values():

            visor.config(
                image="",
                text="Cargando fotografía..."
            )

        try:

            imagen = cv2.imdecode(
                np.fromfile(
                    str(ruta),
                    dtype=np.uint8
                ),
                cv2.IMREAD_COLOR
            )

            if imagen is None:
                raise ValueError(
                    "No se pudo leer la fotografía."
                )

            self.poner_imagen(
                "original",
                imagen
            )

        except Exception as error:

            self.estado.config(
                text=f"Error de fotografía: {error}"
            )
            return

        try:

            if self.detector is None:
                self.detector = DetectorGestosV5()

            resultado = self.detector.analizar(
                imagen
            )

            dibujo = imagen.copy()

            puntos = resultado.get("puntos")

            if puntos is not None:

                puntos = np.asarray(puntos)

                if (
                    puntos.ndim == 2
                    and puntos.shape[0] >= 21
                    and puntos.shape[1] >= 2
                ):

                    conexiones = [
                        (0, 1), (1, 2), (2, 3), (3, 4),
                        (0, 5), (5, 6), (6, 7), (7, 8),
                        (5, 9), (9, 10), (10, 11), (11, 12),
                        (9, 13), (13, 14), (14, 15), (15, 16),
                        (13, 17), (17, 18), (18, 19), (19, 20),
                        (17, 0)
                    ]

                    for a, b in conexiones:

                        pa = tuple(
                            puntos[a, :2].astype(int)
                        )

                        pb = tuple(
                            puntos[b, :2].astype(int)
                        )

                        cv2.line(
                            dibujo, pa, pb,
                            (0, 255, 0), 2
                        )

                    for punto in puntos:

                        posicion = tuple(
                            punto[:2].astype(int)
                        )

                        cv2.circle(
                            dibujo,
                            posicion,
                            4,
                            (255, 255, 255),
                            -1
                        )

            self.poner_imagen(
                "articulaciones",
                dibujo
            )

            self.estado.config(
                text=(
                    "Nuevo análisis geométrico: "
                    + str(resultado.get("gesto", ""))
                )
            )

        except Exception as error:

            self.visores["articulaciones"].config(
                image="",
                text="Articulaciones no disponibles"
            )

            self.estado.config(
                text=f"Error geométrico: {error}"
            )

    def decidir(self, decision):

        if not self.alertas:
            return

        registro = self.alertas[self.indice]

        if decision == "CORREGIR":

            nueva = self.etiqueta_nueva.get()

            if nueva not in ETIQUETAS:
                return

            if nueva == registro["etiqueta"]:

                messagebox.showinfo(
                    "Etiqueta",
                    "Si la etiqueta es correcta, usa CONSERVAR."
                )
                return

            registro["etiqueta_corregida"] = nueva

        else:

            registro["etiqueta_corregida"] = ""

        registro["decision"] = decision

        self.actualizar_indicadores()

        if not self.guardar_progreso(silencioso=True):
            self.mostrar_actual()
            return

        if decision == "PENDIENTE":

            self.mostrar_actual()

        else:

            self.siguiente_pendiente()

    def mover(self, direccion):

        if not self.alertas:
            return

        self.indice = max(
            0,
            min(
                self.indice + direccion,
                len(self.alertas) - 1
            )
        )

        self.mostrar_actual()

    def siguiente_pendiente(self):

        if not self.alertas:

            self.mostrar_actual()
            return

        cantidad = len(self.alertas)

        for desplazamiento in range(cantidad):

            posicion = (
                self.indice + desplazamiento
            ) % cantidad

            if (
                self.alertas[posicion]["decision"]
                not in {
                    "CONSERVAR",
                    "EXCLUIR",
                    "CORREGIR"
                }
            ):

                self.indice = posicion
                self.mostrar_actual()
                return

        self.mostrar_actual()

        self.estado.config(
            text="Todas las alertas fueron revisadas."
        )

    def guardar_progreso(self, silencioso=False):

        if not self.registros:

            if not silencioso:

                messagebox.showwarning(
                    "Aviso",
                    "Primero carga un reporte."
                )

            return False

        try:

            temporal = PROGRESO.with_suffix(".tmp")

            with open(
                temporal,
                "w",
                encoding="utf-8-sig",
                newline=""
            ) as archivo:

                escritor = csv.DictWriter(
                    archivo,
                    fieldnames=self.campos,
                    extrasaction="ignore"
                )

                escritor.writeheader()
                escritor.writerows(self.registros)

            temporal.replace(PROGRESO)

            if not silencioso:

                messagebox.showinfo(
                    "Progreso guardado",
                    str(PROGRESO)
                )

            return True

        except Exception as error:

            messagebox.showerror(
                "Error al guardar",
                str(error)
            )

            return False

    def generar_dataset(self):

        if not self.registros:

            messagebox.showwarning(
                "Aviso",
                "Primero carga el reporte."
            )
            return

        pendientes = [
            r for r in self.alertas
            if r["decision"] not in {
                "CONSERVAR",
                "EXCLUIR",
                "CORREGIR"
            }
        ]

        if pendientes:

            messagebox.showwarning(
                "Revisión incompleta",
                f"Todavía faltan {len(pendientes)} fotografías."
            )
            return

        if not self.guardar_progreso(silencioso=True):
            return

        destino = BASE / (
            "dataset_v5_depurado_"
            + datetime.now().strftime(
                "%Y%m%d_%H%M%S_%f"
            )
        )

        confirmar = messagebox.askyesno(
            "Generar dataset",
            "Se creará una copia depurada.\n"
            "Las fotografías originales no se modificarán.\n\n"
            "¿Continuar?"
        )

        if not confirmar:
            return

        conteo = Counter()
        excluidas = 0
        corregidas = 0
        faltantes = []

        try:

            for conjunto in [
                "entrenamiento",
                "validacion",
                "prueba"
            ]:

                for etiqueta in ETIQUETAS:

                    (
                        destino
                        / conjunto
                        / etiqueta
                    ).mkdir(
                        parents=True,
                        exist_ok=True
                    )

            for registro in self.registros:

                decision = registro["decision"]

                if (
                    decision == "EXCLUIR"
                    or registro["estado"] == "EXCLUIDA"
                ):

                    excluidas += 1
                    continue

                origen = self.ruta_fotografia(
                    registro
                )

                conjunto = registro["conjunto"]
                etiqueta = registro["etiqueta"]

                if decision == "CORREGIR":

                    etiqueta = registro[
                        "etiqueta_corregida"
                    ]

                if (
                    etiqueta not in ETIQUETAS
                    or conjunto not in {
                        "entrenamiento",
                        "validacion",
                        "prueba"
                    }
                ):

                    faltantes.append(str(origen))
                    continue

                if not origen.is_file():

                    faltantes.append(str(origen))
                    continue

                salida = (
                    destino
                    / conjunto
                    / etiqueta
                    / origen.name
                )

                if salida.exists():

                    salida = salida.with_name(
                        salida.stem
                        + "_"
                        + str(sum(conteo.values()))
                        + salida.suffix
                    )

                shutil.copy2(origen, salida)

                conteo[(conjunto, etiqueta)] += 1

                if decision == "CORREGIR":
                    corregidas += 1

            total = sum(conteo.values())

            lineas = [
                "MEDGEST AI - DATASET V5 DEPURADO",
                "",
                f"Registros originales: {len(self.registros)}",
                f"Fotografías copiadas: {total}",
                f"Fotografías excluidas: {excluidas}",
                f"Etiquetas corregidas: {corregidas}",
                f"Archivos faltantes o inválidos: {len(faltantes)}",
                ""
            ]

            for conjunto in [
                "entrenamiento",
                "validacion",
                "prueba"
            ]:

                lineas.append(conjunto.upper())

                for etiqueta in ETIQUETAS:

                    lineas.append(
                        f"{etiqueta}: "
                        f"{conteo[(conjunto, etiqueta)]}"
                    )

                lineas.append("")

            if faltantes:

                lineas.append("ARCHIVOS FALTANTES")

                lineas.extend(faltantes)

            (destino / "resumen_depuracion.txt").write_text(
                "\n".join(lineas),
                encoding="utf-8"
            )

            shutil.copy2(
                PROGRESO,
                destino / "decisiones_depuracion.csv"
            )

            mensaje = (
                f"Fotografías copiadas: {total}\n"
                f"Excluidas: {excluidas}\n"
                f"Corregidas: {corregidas}\n"
                f"Faltantes: {len(faltantes)}\n\n"
                f"Carpeta:\n{destino}"
            )

            if faltantes:

                messagebox.showwarning(
                    "Dataset incompleto",
                    mensaje
                )

            else:

                messagebox.showinfo(
                    "Dataset generado",
                    mensaje
                )

            self.estado.config(
                text=f"Dataset generado: {destino.name}"
            )

        except Exception as error:

            messagebox.showerror(
                "Error durante la generación",
                f"{error}\n\n"
                "La carpeta de salida podría estar incompleta.\n"
                "El dataset original permanece intacto."
            )

    def cerrar(self):

        if self.registros:

            if not self.guardar_progreso(silencioso=True):
                return

        if self.detector is not None:

            try:
                self.detector.cerrar()
            except Exception:
                pass

        self.root.destroy()


if __name__ == "__main__":

    root = tk.Tk()
    app = DepuradorDataset(root)
    root.mainloop()
