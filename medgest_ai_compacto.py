import tkinter as tk

from tkinter import ttk, messagebox

from PIL import Image

from medgest_ai_gestual import (
    MedgestAIGestual,
    PREGUNTAS,
    ETIQUETAS,
    NOMBRES_GESTOS,
    FONDO,
    PANEL,
    PANEL_CLARO,
    VERDE,
    VERDE_CLARO,
    BLANCO,
    GRIS,
    ROJO,
    AZUL,
    AMARILLO,
    FUENTE,
    RUTA_DB
)


# ==================================================
# MEDGEST AI V4 - INTERFAZ COMPACTA
# ==================================================

class MedgestAICompacto(MedgestAIGestual):

    def __init__(self, root):

        super().__init__(root)

        self.root.title(
            "MEDGEST AI V4 - Sistema medico gestual"
        )

        self.root.minsize(950, 550)

        try:

            self.root.state("zoomed")

        except tk.TclError:

            self.root.geometry("1200x700")

    # ==============================================
    # BOTONES COMPACTOS
    # ==============================================

    def boton(
        self,
        padre,
        contenido,
        comando,
        color=VERDE
    ):

        return tk.Button(
            padre,
            text=contenido,
            command=comando,
            bg=color,
            fg=BLANCO,
            activebackground=PANEL_CLARO,
            activeforeground=BLANCO,
            font=(FUENTE, 9, "bold"),
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=10,
            pady=6
        )

    # ==============================================
    # PANEL PRINCIPAL
    # ==============================================

    def mostrar_panel(self):

        super().mostrar_panel()

        # Ajustar el encabezado para evitar
        # que el subtitulo quede cortado.

        elementos = self.root.winfo_children()

        if elementos:

            encabezado = elementos[0]

            encabezado.configure(height=85)

    # ==============================================
    # IMAGENES DE TAMANO FIJO
    # ==============================================

    def poner_imagen(
        self,
        widget,
        imagen,
        clave,
        dimensiones
    ):

        tamanos = {

            "principal": (145, 105),

            "silueta": (105, 105),

            "gris": (105, 105)

        }

        ancho, alto = tamanos.get(
            clave,
            dimensiones
        )

        imagen = imagen.convert("RGB")

        imagen.thumbnail(
            (ancho, alto),
            Image.Resampling.LANCZOS
        )

        lienzo = Image.new(
            "RGB",
            (ancho, alto),
            FONDO
        )

        x = (ancho - imagen.width) // 2

        y = (alto - imagen.height) // 2

        lienzo.paste(
            imagen,
            (x, y)
        )

        super().poner_imagen(
            widget,
            lienzo,
            clave,
            (ancho, alto)
        )

    # ==============================================
    # PANTALLA DE CONSULTA
    # ==============================================

    def mostrar_pregunta(self):

        self.generacion += 1

        self.resultado_actual = None

        self.imagen_actual = None

        self.ruta_imagen = None

        self.referencias_imagenes = {}

        self.limpiar_contenido()

        # ==========================================
        # ENCABEZADO COMPACTO
        # ==========================================

        encabezado = tk.Frame(
            self.contenido,
            bg=FONDO
        )

        encabezado.pack(
            fill="x",
            pady=(0, 5)
        )

        self.texto(
            encabezado,
            "Consulta medica gestual",
            21,
            fondo=FONDO,
            negrita=True
        ).pack(side="left")

        self.texto(
            encabezado,
            f"Pregunta {self.pregunta_actual + 1}"
            f" de {len(PREGUNTAS)}",
            11,
            VERDE_CLARO,
            FONDO,
            True
        ).pack(side="right")

        self.texto(
            self.contenido,
            self.paciente["nombre"]
            + " | "
            + self.paciente["id_paciente"],
            10,
            GRIS,
            FONDO
        ).pack(anchor="w", pady=3)

        progreso = ttk.Progressbar(
            self.contenido,
            maximum=len(PREGUNTAS),
            value=len(self.respuestas)
        )

        progreso.pack(
            fill="x",
            pady=(3, 8)
        )

        # ==========================================
        # CONTENEDOR CON DESPLAZAMIENTO
        # ==========================================

        contenedor = tk.Frame(
            self.contenido,
            bg=FONDO
        )

        contenedor.pack(
            fill="both",
            expand=True
        )

        canvas = tk.Canvas(
            contenedor,
            bg=FONDO,
            highlightthickness=0,
            bd=0
        )

        barra_vertical = ttk.Scrollbar(
            contenedor,
            orient="vertical",
            command=canvas.yview
        )

        canvas.configure(
            yscrollcommand=barra_vertical.set
        )

        barra_vertical.pack(
            side="right",
            fill="y"
        )

        canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        cuerpo = tk.Frame(
            canvas,
            bg=FONDO
        )

        ventana_canvas = canvas.create_window(
            (0, 0),
            window=cuerpo,
            anchor="nw"
        )

        def ajustar_scroll(evento=None):

            if canvas.winfo_exists():

                canvas.configure(
                    scrollregion=canvas.bbox("all")
                )

        def ajustar_ancho(evento):

            canvas.itemconfigure(
                ventana_canvas,
                width=evento.width
            )

        cuerpo.bind(
            "<Configure>",
            ajustar_scroll
        )

        canvas.bind(
            "<Configure>",
            ajustar_ancho
        )

        def rueda(evento):

            if canvas.winfo_exists():

                canvas.yview_scroll(
                    int(-evento.delta / 120),
                    "units"
                )

            return "break"

        canvas.bind(
            "<MouseWheel>",
            rueda
        )

        cuerpo.columnconfigure(
            0,
            weight=1,
            uniform="paneles"
        )

        cuerpo.columnconfigure(
            1,
            weight=1,
            uniform="paneles"
        )

        # ==========================================
        # PANEL IZQUIERDO
        # ==========================================

        izquierda = tk.Frame(
            cuerpo,
            bg=PANEL,
            padx=12,
            pady=10
        )

        izquierda.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 5)
        )

        campo, pregunta, opciones = PREGUNTAS[
            self.pregunta_actual
        ]

        tk.Label(
            izquierda,
            text=pregunta,
            bg=PANEL,
            fg=BLANCO,
            font=(FUENTE, 17, "bold"),
            wraplength=340,
            justify="left"
        ).pack(
            anchor="w",
            pady=(0, 10)
        )

        self.botones_opciones = []

        gestos = [

            "UN DEDO",

            "DOS DEDOS",

            "MANO COMPLETA"

        ]

        for i, opcion in enumerate(opciones):

            boton = self.boton(

                izquierda,

                f"{i + 1}. {opcion} | {gestos[i]}",

                lambda indice=i:
                    self.seleccionar_respuesta(
                        indice,
                        "MANUAL"
                    ),

                PANEL_CLARO

            )

            boton.pack(
                fill="x",
                pady=4,
                ipady=5
            )

            self.botones_opciones.append(
                boton
            )

        # ==========================================
        # RESPUESTA PENDIENTE
        # ==========================================

        self.estado_respuesta = tk.Label(
            izquierda,
            text="Selecciona una respuesta.",
            bg=PANEL,
            fg=VERDE_CLARO,
            font=(FUENTE, 10, "bold"),
            wraplength=340,
            justify="left",
            anchor="w"
        )

        self.estado_respuesta.pack(
            fill="x",
            pady=10
        )

        # ==========================================
        # CONFIRMAR Y CANCELAR
        # ==========================================

        acciones = tk.Frame(
            izquierda,
            bg=PANEL
        )

        acciones.pack(
            fill="x",
            pady=3
        )

        acciones.columnconfigure(0, weight=1)

        acciones.columnconfigure(1, weight=1)

        self.boton(

            acciones,

            "CONFIRMAR",

            lambda:
                self.confirmar_respuesta("MANUAL")

        ).grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(0, 3)
        )

        self.boton(

            acciones,

            "CANCELAR",

            lambda:
                self.cancelar_respuesta("MANUAL"),

            ROJO

        ).grid(
            row=0,
            column=1,
            sticky="ew",
            padx=(3, 0)
        )

        # ==========================================
        # GUIA DE GESTOS
        # ==========================================

        guia = tk.Frame(
            izquierda,
            bg=FONDO,
            padx=10,
            pady=7
        )

        guia.pack(
            fill="x",
            pady=10
        )

        self.texto(
            guia,
            "GUIA DE GESTOS",
            9,
            VERDE_CLARO,
            FONDO,
            True
        ).pack(anchor="w")

        instrucciones = [

            "Pulgar arriba: confirmar respuesta",

            "Puno: cancelar respuesta",

            "Sin mano: permanecer en espera"

        ]

        for instruccion in instrucciones:

            self.texto(
                guia,
                instruccion,
                9,
                GRIS,
                FONDO
            ).pack(
                anchor="w",
                pady=2
            )

        # ==========================================
        # RESPUESTAS REGISTRADAS
        # ==========================================

        self.texto(
            izquierda,
            "RESPUESTAS REGISTRADAS",
            10,
            VERDE_CLARO,
            negrita=True
        ).pack(
            anchor="w",
            pady=(4, 5)
        )

        lista_contenedor = tk.Frame(
            izquierda,
            bg=FONDO
        )

        lista_contenedor.pack(
            fill="both",
            expand=True
        )

        self.lista_respuestas = tk.Listbox(
            lista_contenedor,
            bg=FONDO,
            fg=BLANCO,
            font=(FUENTE, 9),
            relief="flat",
            height=5,
            highlightthickness=0
        )

        barra_lista = ttk.Scrollbar(
            lista_contenedor,
            orient="vertical",
            command=self.lista_respuestas.yview
        )

        self.lista_respuestas.configure(
            yscrollcommand=barra_lista.set
        )

        barra_lista.pack(
            side="right",
            fill="y"
        )

        self.lista_respuestas.pack(
            side="left",
            fill="both",
            expand=True
        )

        for clave, titulo, valores in PREGUNTAS:

            if clave in self.respuestas:

                self.lista_respuestas.insert(
                    tk.END,
                    f"{titulo}: "
                    f"{self.respuestas[clave]}"
                )

        if not self.respuestas:

            self.lista_respuestas.insert(
                tk.END,
                "Sin respuestas registradas."
            )

        # ==========================================
        # PANEL DERECHO
        # ==========================================

        derecha = tk.Frame(
            cuerpo,
            bg=PANEL,
            padx=10,
            pady=10
        )

        derecha.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(5, 0)
        )

        self.texto(
            derecha,
            "RECONOCIMIENTO CNN V4",
            13,
            VERDE_CLARO,
            negrita=True
        ).pack(anchor="w")

        self.estado_modelo = self.texto(
            derecha,

            "CNN V4 conectada"

            if self.modelo is not None

            else "Modelo preparado para cargar",

            9,
            GRIS
        )

        self.estado_modelo.pack(
            anchor="w",
            pady=(0, 5)
        )

        # ==========================================
        # TRES IMAGENES EN UNA SOLA FILA
        # ==========================================

        imagenes = tk.Frame(
            derecha,
            bg=PANEL
        )

        imagenes.pack(
            fill="x",
            pady=3
        )

        configuracion_imagenes = [

            ("principal", "Original", (145, 105)),

            ("silueta", "Silueta", (105, 105)),

            ("gris", "Grises", (105, 105))

        ]

        for i, (
            clave,
            titulo,
            dimensiones
        ) in enumerate(configuracion_imagenes):

            bloque = tk.Frame(
                imagenes,
                bg=PANEL
            )

            bloque.grid(
                row=0,
                column=i,
                padx=2,
                sticky="nsew"
            )

            imagenes.columnconfigure(
                i,
                weight=1
            )

            self.texto(
                bloque,
                titulo,
                9,
                GRIS
            ).pack()

            etiqueta = tk.Label(
                bloque,
                bg=FONDO,
                bd=0
            )

            etiqueta.pack(pady=3)

            self.poner_imagen(
                etiqueta,
                Image.new(
                    "RGB",
                    dimensiones,
                    FONDO
                ),
                clave,
                dimensiones
            )

            if clave == "principal":

                self.preview = etiqueta

            elif clave == "silueta":

                self.preview_silueta = etiqueta

            else:

                self.preview_gris = etiqueta

        # ==========================================
        # SELECTOR DE FOTOGRAFIAS DEMO
        # ==========================================

        selector = tk.Frame(
            derecha,
            bg=PANEL
        )

        selector.pack(
            fill="x",
            pady=3
        )

        self.gesto_demo = ttk.Combobox(
            selector,
            values=ETIQUETAS,
            state="readonly",
            font=(FUENTE, 9)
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

        # ==========================================
        # CARGAR Y ANALIZAR
        # ==========================================

        controles = tk.Frame(
            derecha,
            bg=PANEL
        )

        controles.pack(
            fill="x",
            pady=3
        )

        controles.columnconfigure(0, weight=1)

        controles.columnconfigure(1, weight=1)

        self.boton(
            controles,
            "CARGAR FOTO",
            self.cargar_fotografia,
            AZUL
        ).grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(0, 3)
        )

        self.boton_analizar = self.boton(
            controles,
            "ANALIZAR",
            self.analizar_fotografia
        )

        self.boton_analizar.grid(
            row=0,
            column=1,
            sticky="ew",
            padx=(3, 0)
        )

        # ==========================================
        # RESULTADO Y CONFIANZA EN UNA FILA
        # ==========================================

        resultado = tk.Frame(
            derecha,
            bg=FONDO,
            padx=8,
            pady=7
        )

        resultado.pack(
            fill="x",
            pady=5
        )

        self.resultado_gesto = self.texto(
            resultado,
            "Esperando analisis",
            12,
            VERDE_CLARO,
            FONDO,
            True
        )

        self.resultado_gesto.pack(
            side="left"
        )

        self.resultado_confianza = self.texto(
            resultado,
            "Confianza: --",
            10,
            GRIS,
            FONDO,
            True
        )

        self.resultado_confianza.pack(
            side="right"
        )

        # ==========================================
        # SEIS BARRAS DE CONFIANZA
        # ==========================================

        self.texto(
            derecha,
            "PROBABILIDADES POR CATEGORIA",
            9,
            GRIS,
            negrita=True
        ).pack(
            anchor="w",
            pady=(2, 4)
        )

        self.barras_probabilidades = {}

        self.textos_probabilidades = {}

        for etiqueta in ETIQUETAS:

            fila = tk.Frame(
                derecha,
                bg=PANEL
            )

            fila.pack(
                fill="x",
                pady=2
            )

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
                anchor="e",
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
        # ESTADO DEL RECONOCIMIENTO
        # ==========================================

        self.estado_ia = tk.Label(
            derecha,
            text="Carga una fotografia para comenzar.",
            bg=PANEL,
            fg=GRIS,
            font=(FUENTE, 9),
            wraplength=340,
            justify="left",
            anchor="w"
        )

        self.estado_ia.pack(
            fill="x",
            pady=5
        )

        # ==========================================
        # ACEPTAR GESTOS MODERADOS
        # ==========================================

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

        # ==========================================
        # INDICADORES DE CONFIANZA
        # ==========================================

        leyenda = tk.Frame(
            derecha,
            bg=PANEL
        )

        leyenda.pack(
            fill="x",
            pady=(5, 0)
        )

        niveles = [

            ("Alta: 80-100%", VERDE_CLARO),

            ("Media: 50-79%", AMARILLO),

            ("Baja: <50%", "#F87171")

        ]

        for texto, color in niveles:

            tk.Label(
                leyenda,
                text=texto,
                bg=PANEL,
                fg=color,
                font=(FUENTE, 8)
            ).pack(
                side="left",
                expand=True
            )

        # ==========================================
        # ACTIVAR RUEDA DEL RATON
        # ==========================================

        def vincular_rueda(widget):

            if not isinstance(
                widget,
                (tk.Listbox, ttk.Combobox)
            ):

                widget.bind(
                    "<MouseWheel>",
                    rueda
                )

            for hijo in widget.winfo_children():

                vincular_rueda(hijo)

        vincular_rueda(cuerpo)

        # ==========================================
        # AJUSTAR DISTRIBUCION
        # ==========================================

        cuerpo.update_idletasks()

        ajustar_scroll()

        canvas.yview_moveto(0)

    # ==============================================
    # RESALTAR LA CATEGORIA GANADORA
    # ==============================================

    def mostrar_resultado_ia(self, resultado):

        gesto = resultado["gesto"]

        confianza = resultado["confianza"]

        if confianza >= 80:

            color = VERDE_CLARO

        elif confianza >= 50:

            color = AMARILLO

        else:

            color = "#F87171"

        for etiqueta in ETIQUETAS:

            widget = self.textos_probabilidades[
                etiqueta
            ]

            widget.configure(

                fg=color

                if etiqueta == gesto

                else GRIS,

                font=(

                    FUENTE,

                    8,

                    "bold"

                    if etiqueta == gesto

                    else "normal"

                )

            )

        super().mostrar_resultado_ia(
            resultado
        )


# ==================================================
# EJECUCION PRINCIPAL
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

        app = MedgestAICompacto(root)

        root.mainloop()