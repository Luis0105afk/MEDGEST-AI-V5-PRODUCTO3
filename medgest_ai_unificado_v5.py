
import os

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import tkinter as tk

from tkinter import ttk, messagebox
from pathlib import Path

import threading
import traceback


# ==========================================================
# CONFIGURACION GENERAL
# ==========================================================

BASE = Path(__file__).resolve().parent

FONDO = "#0F172A"
PANEL = "#1E293B"
PANEL_CLARO = "#334155"

TURQUESA = "#5EEAD4"
VERDE = "#0D9488"
VERDE_CLARO = "#4ADE80"
AZUL = "#2563EB"
BLANCO = "#F8FAFC"
GRIS = "#94A3B8"
AMARILLO = "#FBBF24"
ROJO = "#B91C1C"

FUENTE = "Segoe UI"


MODULOS = {

    1: "CAPTURADOR DE DATASET",

    2: "DETECTOR DE SEÑAS",

    3: "SISTEMA MEDICO"

}


# ==========================================================
# VENTANA INTEGRADA
# ==========================================================

class VentanaIntegrada(tk.Frame):

    def __init__(self, padre, ventana_principal):

        super().__init__(
            padre,
            bg=FONDO,
            highlightthickness=0
        )

        self.ventana_principal = ventana_principal
        self.titulo_interno = ""
        self.protocolos = {}
        self.callbacks = set()
        self.destruida = False

    def title(self, texto=None):

        if texto is None:
            return self.titulo_interno

        self.titulo_interno = texto

    def wm_title(self, texto=None):

        return self.title(texto)

    def geometry(self, geometria=None):

        if geometria is None:

            return (
                f"{self.winfo_width()}x"
                f"{self.winfo_height()}"
            )

    def minsize(self, *args):

        if not args:
            return (900, 600)

    def maxsize(self, *args):

        if not args:

            return (
                self.winfo_screenwidth(),
                self.winfo_screenheight()
            )

    def resizable(self, *args):

        if not args:
            return (True, True)

    def state(self, estado=None):

        if estado is None:
            return "normal"

    def protocol(self, nombre=None, funcion=None):

        if nombre is None:
            return tuple(self.protocolos)

        if funcion is None:
            return self.protocolos.get(nombre)

        self.protocolos[nombre] = funcion

    def wm_protocol(self, nombre=None, funcion=None):

        return self.protocol(nombre, funcion)

    def iconbitmap(self, *args, **kwargs):

        pass

    def iconphoto(self, *args, **kwargs):

        pass

    def attributes(self, *args):

        pass

    def withdraw(self):

        pass

    def deiconify(self):

        pass

    def focus_force(self):

        self.ventana_principal.focus_force()

    # ======================================================
    # CONTROL DE ACTUALIZACIONES PROGRAMADAS
    # ======================================================

    def after(self, ms, funcion=None, *args):

        if funcion is None:

            return super().after(ms)

        if self.destruida:

            return None

        referencia = {}

        def ejecutar():

            identificador = referencia.get("id")

            if identificador is not None:

                self.callbacks.discard(identificador)

            if not self.destruida:

                funcion(*args)

        identificador = super().after(
            ms,
            ejecutar
        )

        referencia["id"] = identificador

        self.callbacks.add(identificador)

        return identificador

    def after_cancel(self, identificador):

        if identificador is None:

            return

        self.callbacks.discard(identificador)

        try:

            super().after_cancel(identificador)

        except tk.TclError:

            pass

    def cancelar_callbacks(self):

        for identificador in list(self.callbacks):

            self.after_cancel(identificador)

        self.callbacks.clear()

    def destroy(self):

        if self.destruida:

            return

        self.destruida = True

        self.cancelar_callbacks()

        super().destroy()


# ==========================================================
# MEDGEST AI V5 UNIFICADO
# ==========================================================

class MedgestAIUnificadoV5:

    def __init__(self, root):

        self.root = root

        self.root.title(
            "MEDGEST AI V5 | Sistema integral"
        )

        self.root.geometry("1400x850")

        self.root.minsize(1050, 650)

        self.root.configure(bg=FONDO)

        try:

            self.root.state("zoomed")

        except tk.TclError:

            pass

        self.modulo_actual = None

        self.aplicaciones = {}

        self.ventanas = {}

        self.botones_modulos = {}

        self.cambiando = False

        self.cerrando = False

        self.destino_pendiente = None

        self.crear_estilos()

        self.crear_interfaz()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.cerrar
        )

        self.root.bind(
            "<MouseWheel>",
            self.mover_rueda,
            add="+"
        )

        self.root.after(
            200,
            lambda: self.mostrar_modulo(1)
        )

    # ======================================================
    # ESTILOS
    # ======================================================

    def crear_estilos(self):

        estilo = ttk.Style()

        try:

            estilo.theme_use("clam")

        except tk.TclError:

            pass

        estilo.configure(

            "Vertical.TScrollbar",

            background=PANEL_CLARO,

            troughcolor=FONDO,

            bordercolor=FONDO,

            arrowcolor=BLANCO,

            lightcolor=PANEL_CLARO,

            darkcolor=PANEL_CLARO,

            width=16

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
        color=PANEL_CLARO
    ):

        return tk.Button(

            padre,

            text=contenido,

            command=comando,

            bg=color,

            fg=BLANCO,

            activebackground=VERDE,

            activeforeground=BLANCO,

            disabledforeground=GRIS,

            relief="flat",

            cursor="hand2",

            font=(FUENTE, 10, "bold"),

            padx=12,

            pady=8

        )

    # ======================================================
    # INTERFAZ PRINCIPAL DEFINITIVA
    # ======================================================

    def crear_interfaz(self):

        # ==============================================
        # ENCABEZADO GENERAL
        # ==============================================

        encabezado = tk.Frame(

            self.root,

            bg=PANEL,

            padx=18,

            pady=7

        )

        encabezado.pack(fill="x")

        izquierda = tk.Frame(
            encabezado,
            bg=PANEL
        )

        izquierda.pack(side="left")

        self.texto(

            izquierda,

            "MEDGEST AI V5",

            22,

            TURQUESA,

            negrita=True

        ).pack(anchor="w")

        self.texto(

            izquierda,

            "Sistema integral de reconocimiento gestual",

            10,

            GRIS

        ).pack(anchor="w")

        derecha = tk.Frame(
            encabezado,
            bg=PANEL
        )

        derecha.pack(side="right")

        self.texto(

            derecha,

            "CNN V5 + MEDIAPIPE V5.3",

            11,

            VERDE_CLARO,

            negrita=True

        ).pack(anchor="e")

        self.texto(

            derecha,

            "PROTOTIPO ACADEMICO",

            9,

            GRIS

        ).pack(anchor="e")

        # Estado general integrado en el encabezado.
        # No ocupa una barra adicional.

        self.estado_general = self.texto(

            derecha,

            "Preparando sistema...",

            9,

            GRIS

        )

        self.estado_general.pack(anchor="e")

        # ==============================================
        # NAVEGACION SUPERIOR
        # ==============================================

        navegacion = tk.Frame(

            self.root,

            bg=FONDO,

            padx=10,

            pady=7

        )

        navegacion.pack(fill="x")

        for columna in range(3):

            navegacion.columnconfigure(

                columna,

                weight=1,

                uniform="modulos"

            )

        for numero, nombre in MODULOS.items():

            boton = self.boton(

                navegacion,

                f"{numero:02d} | {nombre}",

                lambda n=numero: self.mostrar_modulo(n)

            )

            boton.grid(

                row=0,

                column=numero - 1,

                sticky="ew",

                padx=4

            )

            self.botones_modulos[numero] = boton

        # ==============================================
        # CONTENEDOR CENTRAL
        # ==============================================
        #
        # Sin barra inferior.
        # Sin botones anterior y siguiente.
        # Sin Canvas general.
        # Sin barra de desplazamiento adicional.
        #
        # Cada modulo utiliza todo el espacio disponible.
        #
        # ==============================================

        self.contenedor = tk.Frame(

            self.root,

            bg=FONDO,

            highlightthickness=0

        )

        self.contenedor.pack(

            fill="both",

            expand=True,

            padx=8,

            pady=(0, 5)

        )

        self.pantalla_carga = tk.Label(

            self.contenedor,

            text="INICIANDO MEDGEST AI V5...",

            bg=FONDO,

            fg=TURQUESA,

            font=(FUENTE, 20, "bold")

        )

        self.pantalla_carga.pack(

            fill="both",

            expand=True

        )

    # ======================================================
    # DESPLAZAMIENTO CON RUEDA DEL RATON
    # ======================================================

    def mover_rueda(self, evento):

        if self.cerrando or self.cambiando:

            return

        if self.modulo_actual is None:

            return

        if isinstance(

            evento.widget,

            (
                tk.Text,
                tk.Listbox,
                tk.Entry,
                ttk.Entry,
                ttk.Combobox,
                ttk.Treeview,
                tk.Spinbox
            )

        ):

            return

        ventana = self.ventanas.get(
            self.modulo_actual
        )

        if ventana is None:

            return

        widget = evento.widget

        pertenece = False

        # Comprobar que el raton este dentro
        # del modulo actualmente seleccionado.

        while widget is not None:

            if widget == ventana:

                pertenece = True

                break

            widget = getattr(
                widget,
                "master",
                None
            )

        if not pertenece:

            return

        # Buscar el Canvas interno mas cercano.

        widget = evento.widget

        while widget is not None:

            if isinstance(widget, tk.Canvas):

                try:

                    inicio, final = widget.yview()

                    if final - inicio < 0.999:

                        widget.yview_scroll(

                            -int(evento.delta / 120),

                            "units"

                        )

                        return "break"

                except tk.TclError:

                    pass

            if widget == ventana:

                break

            widget = getattr(
                widget,
                "master",
                None
            )

        # Localizar el Canvas interno de la aplicacion.

        aplicacion = self.aplicaciones.get(
            self.modulo_actual
        )

        for nombre in (

            "canvas_consulta",

            "canvas",

            "canvas_principal",

            "canvas_scroll"

        ):

            canvas = getattr(

                aplicacion,

                nombre,

                None

            )

            if not isinstance(canvas, tk.Canvas):

                continue

            try:

                if not canvas.winfo_exists():

                    continue

                if not canvas.winfo_ismapped():

                    continue

                inicio, final = canvas.yview()

                if final - inicio < 0.999:

                    canvas.yview_scroll(

                        -int(evento.delta / 120),

                        "units"

                    )

                    return "break"

            except tk.TclError:

                continue

    # ======================================================
    # CARGAR MODULOS
    # ======================================================

    def cargar_modulo(self, numero):

        if numero in self.aplicaciones:

            return

        ventana = VentanaIntegrada(

            self.contenedor,

            self.root

        )

        try:

            # ==========================================
            # MODULO 1: CAPTURADOR DE DATASET
            # ==========================================

            if numero == 1:

                from capturar_dataset_v5 import (
                    CapturadorDatasetV5
                )

                aplicacion = CapturadorDatasetV5(
                    ventana
                )

            # ==========================================
            # MODULO 2: DETECTOR DE SEÑAS
            # ==========================================

            elif numero == 2:

                from medgest_ai_detector_final import (
                    MedgestDetectorFinal
                )

                aplicacion = MedgestDetectorFinal(
                    ventana
                )

            # ==========================================
            # MODULO 3: SISTEMA MEDICO
            # ==========================================

            elif numero == 3:

                from medgest_ai_medico_final import (
                    MedgestAIMedicoFinal
                )

                aplicacion = MedgestAIMedicoFinal(
                    ventana
                )

            else:

                raise ValueError(
                    "Modulo no disponible."
                )

        except Exception:

            ventana.destroy()

            raise

        self.ventanas[numero] = ventana

        self.aplicaciones[numero] = aplicacion

    # ======================================================
    # VERIFICAR HILOS Y PROCESOS
    # ======================================================

    def hilo_activo(self, hilo):

        return (

            isinstance(hilo, threading.Thread)

            and hilo.is_alive()

        )

    def camara_ocupada(self, aplicacion):

        nombres = (

            "hilo_camara",

            "camara_hilo",

            "thread_camara",

            "hilo_video",

            "camera_thread"

        )

        for nombre in nombres:

            hilo = getattr(

                aplicacion,

                nombre,

                None

            )

            if self.hilo_activo(hilo):

                return True

        return False

    def analisis_ocupado(self, aplicacion):

        for nombre in (

            "analizando",

            "procesando"

        ):

            if getattr(

                aplicacion,

                nombre,

                False

            ):

                return True

        for nombre in (

            "hilo_analisis",

            "hilo_ia",

            "hilo_procesamiento"

        ):

            if self.hilo_activo(

                getattr(

                    aplicacion,

                    nombre,

                    None

                )

            ):

                return True

        return False

    # ======================================================
    # DETENER CAMARAS
    # ======================================================

    def detener_recursos(self, aplicacion):

        detener = getattr(

            aplicacion,

            "detener_camara",

            None

        )

        if callable(detener):

            detener()

    # ======================================================
    # VALIDAR CAMBIO DE MODULO
    # ======================================================

    def permitir_cambio(self):

        if self.modulo_actual is None:

            return True

        aplicacion = self.aplicaciones.get(
            self.modulo_actual
        )

        if aplicacion is None:

            return True

        # ==========================================
        # CAPTURADOR
        # ==========================================

        if self.modulo_actual == 1:

            if getattr(

                aplicacion,

                "capturando",

                False

            ):

                confirmar = messagebox.askyesno(

                    "Captura en progreso",

                    "Hay una sesion de captura activa.\n\n"

                    "Al cambiar de modulo se detendra "

                    "la captura, pero las fotografias "

                    "guardadas se conservaran.\n\n"

                    "¿Deseas continuar?"

                )

                if not confirmar:

                    return False

        # ==========================================
        # DETECTOR
        # ==========================================

        if self.modulo_actual == 2:

            if getattr(

                aplicacion,

                "procesando",

                False

            ):

                messagebox.showinfo(

                    "Analisis en progreso",

                    "Espera a que termine el analisis "

                    "de la fotografia."

                )

                return False

        # ==========================================
        # SISTEMA MEDICO
        # ==========================================

        if self.modulo_actual == 3:

            if getattr(

                aplicacion,

                "analizando",

                False

            ):

                messagebox.showinfo(

                    "Analisis en progreso",

                    "Espera a que termine la CNN "

                    "del sistema medico."

                )

                return False

        return True

    # ======================================================
    # CAMBIAR DE MODULO
    # ======================================================

    def mostrar_modulo(self, numero):

        if self.cerrando:

            return

        if self.cambiando:

            return

        if numero not in MODULOS:

            return

        if numero == self.modulo_actual:

            return

        if not self.permitir_cambio():

            return

        self.cambiando = True

        self.destino_pendiente = numero

        self.actualizar_botones()

        self.estado_general.configure(

            text="Preparando cambio de modulo...",

            fg=AMARILLO

        )

        if self.modulo_actual is not None:

            aplicacion = self.aplicaciones.get(
                self.modulo_actual
            )

            if aplicacion is not None:

                try:

                    self.detener_recursos(
                        aplicacion
                    )

                except Exception as error:

                    self.cancelar_cambio(
                        str(error)
                    )

                    return

        self.esperar_cambio()

    # ======================================================
    # ESPERAR LIBERACION DE CAMARA
    # ======================================================

    def esperar_cambio(self):

        if self.cerrando:

            return

        if self.modulo_actual is not None:

            aplicacion = self.aplicaciones.get(
                self.modulo_actual
            )

            if aplicacion is not None:

                if (

                    self.camara_ocupada(aplicacion)

                    or self.analisis_ocupado(aplicacion)

                ):

                    self.estado_general.configure(

                        text="Esperando liberacion de recursos...",

                        fg=AMARILLO

                    )

                    self.root.after(

                        100,

                        self.esperar_cambio

                    )

                    return

        self.finalizar_cambio()

    # ======================================================
    # CANCELAR CAMBIO
    # ======================================================

    def cancelar_cambio(self, error):

        self.cambiando = False

        self.destino_pendiente = None

        self.actualizar_botones()

        self.estado_general.configure(

            text="No se pudo cambiar de modulo",

            fg=AMARILLO

        )

        messagebox.showerror(

            "Error de integracion",

            error

        )

    # ======================================================
    # MOSTRAR MODULO SELECCIONADO
    # ======================================================

    def finalizar_cambio(self):

        numero = self.destino_pendiente

        if numero is None:

            self.cambiando = False

            self.actualizar_botones()

            return

        self.estado_general.configure(

            text="Cargando modulo seleccionado...",

            fg=AMARILLO

        )

        self.root.update_idletasks()

        try:

            self.cargar_modulo(numero)

        except Exception as error:

            traceback.print_exc()

            self.cancelar_cambio(

                f"No se pudo cargar el modulo {numero}.\n\n"

                f"{type(error).__name__}: {error}"

            )

            return

        self.pantalla_carga.pack_forget()

        # Ocultar los modulos anteriores.

        for ventana in self.ventanas.values():

            ventana.pack_forget()

        # Mostrar el modulo seleccionado ocupando
        # todo el espacio disponible.

        ventana = self.ventanas[numero]

        ventana.pack(

            fill="both",

            expand=True

        )

        self.modulo_actual = numero

        self.destino_pendiente = None

        self.cambiando = False

        self.estado_general.configure(

            text="Sistema disponible",

            fg=VERDE_CLARO

        )

        self.actualizar_botones()

        self.root.update_idletasks()

    # ======================================================
    # ACTUALIZAR BOTONES SUPERIORES
    # ======================================================

    def actualizar_botones(self):

        bloqueado = (

            self.cambiando

            or self.cerrando

        )

        for numero, boton in (
            self.botones_modulos.items()
        ):

            boton.configure(

                bg=(

                    VERDE

                    if numero == self.modulo_actual

                    else PANEL_CLARO

                ),

                state=(

                    "disabled"

                    if bloqueado

                    else "normal"

                )

            )

    # ======================================================
    # CIERRE SEGURO DE LA APLICACION
    # ======================================================

    def cerrar(self):

        if self.cerrando:

            return

        if self.cambiando:

            messagebox.showinfo(

                "Cambio de modulo",

                "Espera a que termine el cambio de modulo."

            )

            return

        medico = self.aplicaciones.get(3)

        capturador = self.aplicaciones.get(1)

        detector = self.aplicaciones.get(2)

        # No cerrar mientras se ejecuta la CNN.

        for aplicacion in (detector, medico):

            if aplicacion is None:

                continue

            if self.analisis_ocupado(aplicacion):

                messagebox.showinfo(

                    "Proceso activo",

                    "Espera a que termine el analisis "

                    "antes de cerrar MEDGEST AI."

                )

                return

        advertencias = []

        # Verificar consultas medicas pendientes.

        if medico is not None:

            if getattr(

                medico,

                "consulta_activa",

                False

            ):

                advertencias.append(

                    "Existe una consulta medica sin guardar."

                )

        # Verificar sesiones de captura pendientes.

        if capturador is not None:

            if getattr(

                capturador,

                "capturando",

                False

            ):

                advertencias.append(

                    "Existe una captura de dataset activa."

                )

        mensaje = "¿Deseas cerrar MEDGEST AI V5?"

        if advertencias:

            mensaje = (

                "\n\n".join(advertencias)

                + "\n\nLos datos previamente guardados "

                "se conservaran.\n\n"

                "¿Deseas cerrar de todas formas?"

            )

        if not messagebox.askyesno(

            "Cerrar MEDGEST AI",

            mensaje

        ):

            return

        self.cerrando = True

        self.actualizar_botones()

        self.estado_general.configure(

            text="Liberando camaras y recursos...",

            fg=AMARILLO

        )

        for aplicacion in self.aplicaciones.values():

            try:

                self.detener_recursos(
                    aplicacion
                )

            except Exception:

                traceback.print_exc()

        self.esperar_cierre()

    # ======================================================
    # ESPERAR CIERRE DE LOS HILOS
    # ======================================================

    def esperar_cierre(self):

        for aplicacion in self.aplicaciones.values():

            if (

                self.camara_ocupada(aplicacion)

                or self.analisis_ocupado(aplicacion)

            ):

                self.root.after(

                    100,

                    self.esperar_cierre

                )

                return

        self.liberar_recursos_finales()

    # ======================================================
    # LIBERAR MOTORES Y ACTUALIZACIONES
    # ======================================================

    def liberar_recursos_finales(self):

        recursos_cerrados = set()

        for aplicacion in self.aplicaciones.values():

            if hasattr(aplicacion, "cerrando"):

                aplicacion.cerrando = True

            for nombre in (

                "detector",

                "detector_v5",

                "motor",

                "motor_hibrido"

            ):

                recurso = getattr(

                    aplicacion,

                    nombre,

                    None

                )

                if recurso is None:

                    continue

                if id(recurso) in recursos_cerrados:

                    continue

                cerrar = getattr(

                    recurso,

                    "cerrar",

                    None

                )

                if callable(cerrar):

                    try:

                        cerrar()

                        recursos_cerrados.add(
                            id(recurso)
                        )

                    except Exception:

                        traceback.print_exc()

        # Cancelar actualizaciones programadas.

        for ventana in self.ventanas.values():

            ventana.cancelar_callbacks()

        self.root.destroy()


# ==========================================================
# VERIFICAR ARCHIVOS DEL PROYECTO
# ==========================================================

def verificar_archivos():

    archivos = [

        "capturar_dataset_v5.py",

        "detector_gestos_v5.py",

        "medgest_ai_detector_final.py",

        "medgest_ai_detector_v5.py",

        "medgest_ai_medico_final.py",

        "medgest_ai_medico_v5.py",

        "modelo_gestos_v5.keras",

        "etiquetas_v5.json",

        "hand_landmarker.task",

        "medgest.db"

    ]

    faltantes = []

    for archivo in archivos:

        if not (BASE / archivo).exists():

            faltantes.append(archivo)

    return faltantes


# ==========================================================
# EJECUTAR MEDGEST AI V5
# ==========================================================

if __name__ == "__main__":

    root = tk.Tk()

    faltantes = verificar_archivos()

    if faltantes:

        root.withdraw()

        messagebox.showerror(

            "Archivos faltantes",

            "No se encontraron los siguientes archivos:\n\n"

            + "\n".join(faltantes)

            + "\n\nVerifica la carpeta MEDGEST_AI."

        )

        root.destroy()

    else:

        try:

            app = MedgestAIUnificadoV5(root)

            root.mainloop()

        except Exception as error:

            traceback.print_exc()

            messagebox.showerror(

                "Error de MEDGEST AI V5",

                str(error)

            )

            try:

                root.destroy()

            except tk.TclError:

                pass
