
import tkinter as tk

from tkinter import filedialog, messagebox
from pathlib import Path

from medgest_ai_detector_v5 import (
    MedgestDetectorV5,
    CARPETA_FOTOS,
    VERDE_CLARO,
    PANEL_CLARO,
    AMARILLO,
    GRIS,
    ROJO
)


# ==========================================================
# MEDGEST AI - DETECTOR FINAL
# ==========================================================

class MedgestDetectorFinal(MedgestDetectorV5):

    def __init__(self, root):

        super().__init__(root)

        self.root.title(
            "MEDGEST AI | Detector final V5"
        )

    # ======================================================
    # SIMPLIFICAR INTERFAZ
    # ======================================================

    def crear_interfaz(self):

        super().crear_interfaz()

        # Localizar los paneles de selección
        # de señas y fotografías.

        paneles = set()

        for boton in self.botones_gestos.values():

            paneles.add(boton.master)

        for boton in self.botones_fotos:

            paneles.add(boton.master)

        # Ocultar los botones de demostración.

        for panel in paneles:

            panel.pack_forget()

        # Eliminar los encabezados correspondientes.

        izquierda = self.preview.master

        for widget in izquierda.winfo_children():

            if isinstance(widget, tk.Label):

                contenido = str(
                    widget.cget("text")
                ).strip().upper()

                if contenido in (

                    "SEÑAS DISPONIBLES",

                    "FOTOGRAFÍAS DE DEMOSTRACIÓN"

                ):

                    widget.pack_forget()

        self.info_foto.configure(

            text="Carga una fotografía para analizar"

        )

        # Agregar información sobre la carpeta.

        aviso = self.texto(

            izquierda,

            "Selecciona una fotografía desde tu equipo.\n"
            "Después presiona ANALIZAR CNN V5.",

            11,

            GRIS

        )

        aviso.pack(

            pady=(5, 15)

        )

    # ======================================================
    # EVITAR CARGA AUTOMATICA DE FOTOGRAFIAS
    # ======================================================

    def seleccionar_gesto(self, gesto):

        # El detector anterior cargaba una fotografía
        # automáticamente al iniciar.
        #
        # Ahora esperamos a que el usuario seleccione
        # manualmente una imagen.

        self.imagen_actual = None

        self.resultado_actual = None

        self.origen_actual = ""

        self.limpiar_resultados()

        self.info_foto.configure(

            text="Ninguna fotografía seleccionada"

        )

        self.estado.configure(

            text="Sistema preparado. Carga una fotografía.",

            fg=VERDE_CLARO

        )

        self.boton_analizar.configure(

            state="disabled"

        )

    # ======================================================
    # CARGAR FOTOGRAFIA MANUALMENTE
    # ======================================================

    def cargar_fotografia(self):

        if self.procesando:

            return

        if not self.preparado:

            messagebox.showwarning(

                "Espera",

                "El modelo todavía está cargando."

            )

            return

        if self.camara_activa:

            self.detener_camara()

        # Abrir directamente la carpeta que contiene
        # las 30 fotografías seleccionadas.

        carpeta_inicial = (

            CARPETA_FOTOS

            if CARPETA_FOTOS.exists()

            else Path(__file__).resolve().parent

        )

        ruta = filedialog.askopenfilename(

            title="Seleccionar fotografía para MEDGEST AI",

            initialdir=str(carpeta_inicial),

            filetypes=[

                (
                    "Archivos de imagen",
                    "*.jpg *.jpeg *.png *.webp"
                ),

                ("Todos los archivos", "*.*")

            ]

        )

        if not ruta:

            return

        try:

            imagen = self.leer_imagen(ruta)

        except Exception as error:

            messagebox.showerror(

                "Error",

                f"No se pudo abrir la fotografía:\n{error}"

            )

            return

        if imagen is None:

            messagebox.showerror(

                "Error",

                "La fotografía no es válida."

            )

            return

        self.modo_fotografias()

        self.imagen_actual = imagen

        self.origen_actual = Path(ruta).name

        self.resultado_actual = None

        self.limpiar_resultados()

        self.poner_imagen(

            self.preview,

            imagen,

            480,

            350

        )

        self.info_foto.configure(

            text=self.origen_actual

        )

        self.boton_analizar.configure(

            state="normal"

        )

        self.estado.configure(

            text="Fotografía cargada. Lista para analizar.",

            fg=VERDE_CLARO

        )

    # ======================================================
    # ANALIZAR FOTOGRAFIA
    # ======================================================

    def analizar_fotografia(self):

        if self.camara_activa:

            messagebox.showinfo(

                "Cámara activa",

                "Utiliza CAPTURAR Y ANALIZAR para "
                "analizar una imagen de la cámara."

            )

            return

        if self.imagen_actual is None:

            messagebox.showwarning(

                "Aviso",

                "Primero debes cargar una fotografía."

            )

            return

        super().analizar_fotografia()

    # ======================================================
    # CAMARA
    # ======================================================

    def iniciar_camara(self):

        super().iniciar_camara()

        if self.camara_activa:

            self.imagen_actual = None

            self.resultado_actual = None

            self.boton_analizar.configure(

                state="disabled"

            )

    def detener_camara(self):

        super().detener_camara()

        if self.imagen_actual is not None:

            self.boton_analizar.configure(

                state="normal"

            )

        else:

            self.boton_analizar.configure(

                state="disabled"

            )

    # ======================================================
    # RESULTADOS
    # ======================================================

    def mostrar_resultado(self, resultado):

        super().mostrar_resultado(resultado)

        gesto_cnn = resultado["gesto"]

        gesto_geometrico = resultado["geometria"]

        confianza = resultado["confianza"]

        if confianza < 70:

            self.estado.configure(

                text="Análisis finalizado | Confianza inferior al 70%",

                fg=AMARILLO

            )

        elif gesto_cnn != gesto_geometrico:

            self.estado.configure(

                text="Análisis finalizado | Discrepancia entre CNN y MediaPipe",

                fg=AMARILLO

            )

        else:

            self.estado.configure(

                text="Análisis finalizado | Ambos métodos coinciden",

                fg=VERDE_CLARO

            )


# ==========================================================
# EJECUTAR APLICACION
# ==========================================================

if __name__ == "__main__":

    root = tk.Tk()

    app = MedgestDetectorFinal(root)

    root.mainloop()
