import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from crear_base_datos import (
    conectar,
    autenticar_medico,
    RUTA_DB
)

# ==================================================
# COLORES Y CONFIGURACION
# ==================================================

FONDO = "#0F172A"
PANEL = "#1E293B"
PANEL_CLARO = "#334155"

VERDE = "#0D9488"
VERDE_CLARO = "#5EEAD4"

BLANCO = "#F8FAFC"
GRIS = "#94A3B8"

ROJO = "#DC2626"
AZUL = "#2563EB"

FUENTE = "Segoe UI"

PREGUNTAS = [

    (
        "intensidad_dolor",
        "Intensidad del dolor",
        ["Leve", "Moderado", "Severo"]
    ),

    (
        "estado_conciencia",
        "Estado de conciencia",
        ["Alerta", "Responde a estimulos", "Sin respuesta"]
    ),

    (
        "movilidad",
        "Movilidad",
        ["Normal", "Limitada", "Ausente"]
    ),

    (
        "presencia_sintomas",
        "Presencia de sintomas",
        ["Ninguno", "Leves", "Intensos"]
    ),

    (
        "evolucion",
        "Evolucion del paciente",
        ["Mejoria", "Sin cambios", "Empeoramiento"]
    ),

    (
        "estado_general",
        "Estado general observado",
        ["Estable", "Regular", "Comprometido"]
    ),

    (
        "seguimiento",
        "Seguimiento indicado por el medico",
        ["Rutinario", "Prioritario", "Inmediato"]
    )

]


def fecha_actual():

    return datetime.now().isoformat(
        timespec="seconds"
    )


# ==================================================
# APLICACION PRINCIPAL
# ==================================================

class MedgestAI:

    def __init__(self, root):

        self.root = root

        self.root.title(
            "MEDGEST AI V4 - Sistema medico"
        )

        self.root.geometry("1180x700")

        self.root.minsize(1000, 620)

        self.root.configure(bg=FONDO)

        self.medico = None
        self.paciente = None

        self.respuestas = {}
        self.pregunta_actual = 0

        self.consulta_activa = False

        self.configurar_estilos()

        self.mostrar_login()

    # ==============================================
    # ESTILOS
    # ==============================================

    def configurar_estilos(self):

        estilo = ttk.Style()

        estilo.theme_use("clam")

        estilo.configure(
            "Treeview",
            background=PANEL,
            foreground=BLANCO,
            fieldbackground=PANEL,
            rowheight=32,
            font=(FUENTE, 10),
            borderwidth=0
        )

        estilo.configure(
            "Treeview.Heading",
            background=PANEL_CLARO,
            foreground=BLANCO,
            font=(FUENTE, 10, "bold"),
            relief="flat"
        )

        estilo.map(
            "Treeview",
            background=[
                ("selected", VERDE)
            ]
        )

        estilo.configure(
            "TProgressbar",
            background=VERDE,
            troughcolor=PANEL_CLARO,
            borderwidth=0
        )

    # ==============================================
    # COMPONENTES GRAFICOS
    # ==============================================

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
            ),
            justify="left",
            anchor="w"
        )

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
            font=(FUENTE, 10, "bold"),
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=15,
            pady=11
        )

    def entrada(self, padre, ocultar=False):

        return tk.Entry(
            padre,
            bg=FONDO,
            fg=BLANCO,
            insertbackground=BLANCO,
            font=(FUENTE, 12),
            relief="flat",
            show="*" if ocultar else ""
        )

    def limpiar_ventana(self):

        for widget in self.root.winfo_children():

            widget.destroy()

    def limpiar_contenido(self):

        for widget in self.contenido.winfo_children():

            widget.destroy()

    # ==============================================
    # REGISTRO DE ACTIVIDAD
    # ==============================================

    def registrar_actividad(
        self,
        accion,
        descripcion="",
        paciente_id=None
    ):

        if self.medico is None:
            return

        conexion = conectar()

        try:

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
                    paciente_id,
                    fecha_actual(),
                    accion,
                    descripcion
                )
            )

            conexion.commit()

        finally:

            conexion.close()

    # ==============================================
    # INICIO DE SESION
    # ==============================================

    def mostrar_login(self):

        self.limpiar_ventana()

        self.medico = None
        self.paciente = None

        self.consulta_activa = False

        contenedor = tk.Frame(
            self.root,
            bg=PANEL,
            padx=45,
            pady=35
        )

        contenedor.place(
            relx=0.5,
            rely=0.5,
            anchor="center",
            width=450
        )

        self.texto(
            contenedor,
            "+",
            40,
            VERDE_CLARO,
            negrita=True
        ).pack()

        self.texto(
            contenedor,
            "MEDGEST AI",
            30,
            VERDE_CLARO,
            negrita=True
        ).pack()

        self.texto(
            contenedor,
            "Sistema inteligente de gestion medica",
            11,
            GRIS
        ).pack(pady=(0, 25))

        self.texto(
            contenedor,
            "ACCESO MEDICO",
            17,
            negrita=True
        ).pack(pady=10)

        self.texto(
            contenedor,
            "Identificador del medico"
        ).pack(anchor="w", pady=5)

        self.usuario_entry = self.entrada(
            contenedor
        )

        self.usuario_entry.pack(
            fill="x",
            ipady=10
        )

        self.texto(
            contenedor,
            "Contrasena"
        ).pack(anchor="w", pady=(15, 5))

        self.password_entry = self.entrada(
            contenedor,
            ocultar=True
        )

        self.password_entry.pack(
            fill="x",
            ipady=10
        )

        self.boton(
            contenedor,
            "INICIAR SESION",
            self.iniciar_sesion
        ).pack(fill="x", pady=25)

        self.texto(
            contenedor,
            "Acceso exclusivo para personal autorizado",
            10,
            GRIS
        ).pack()

        self.texto(
            contenedor,
            "Prototipo academico - Datos simulados",
            9,
            GRIS
        ).pack(pady=5)

        self.usuario_entry.focus_set()

        self.password_entry.bind(
            "<Return>",
            lambda evento: self.iniciar_sesion()
        )

    def iniciar_sesion(self):

        usuario = self.usuario_entry.get().strip()

        password = self.password_entry.get()

        if not usuario or not password:

            messagebox.showwarning(
                "Datos incompletos",
                "Ingresa tu ID medico y contrasena."
            )

            return

        try:

            medico = autenticar_medico(
                usuario,
                password
            )

        except Exception as error:

            messagebox.showerror(
                "Error",
                str(error)
            )

            return

        if medico is None:

            messagebox.showerror(
                "Acceso denegado",
                "ID medico o contrasena incorrectos."
            )

            self.password_entry.delete(
                0,
                tk.END
            )

            return

        self.medico = medico

        self.registrar_actividad(
            "INICIO_SESION",
            "Autenticacion correcta"
        )

        self.mostrar_panel()

    # ==============================================
    # PANEL PRINCIPAL
    # ==============================================

    def mostrar_panel(self):

        if self.medico is None:
            return

        self.limpiar_ventana()

        encabezado = tk.Frame(
            self.root,
            bg=PANEL,
            height=75
        )

        encabezado.pack(fill="x")

        encabezado.pack_propagate(False)

        marca = tk.Frame(
            encabezado,
            bg=PANEL
        )

        marca.pack(
            side="left",
            padx=25,
            pady=10
        )

        self.texto(
            marca,
            "MEDGEST AI V4",
            23,
            VERDE_CLARO,
            negrita=True
        ).pack(anchor="w")

        self.texto(
            marca,
            "Sistema medico gestual",
            10,
            GRIS
        ).pack(anchor="w")

        perfil = tk.Frame(
            encabezado,
            bg=PANEL
        )

        perfil.pack(
            side="right",
            padx=25
        )

        self.texto(
            perfil,
            self.medico["nombre"],
            12,
            negrita=True
        ).pack(anchor="e")

        self.texto(
            perfil,
            self.medico["especialidad"]
            + " | "
            + self.medico["id_medico"],
            10,
            GRIS
        ).pack(anchor="e")

        cuerpo = tk.Frame(
            self.root,
            bg=FONDO
        )

        cuerpo.pack(
            fill="both",
            expand=True
        )

        menu = tk.Frame(
            cuerpo,
            bg=PANEL,
            width=220
        )

        menu.pack(
            side="left",
            fill="y"
        )

        menu.pack_propagate(False)

        self.texto(
            menu,
            "MENU PRINCIPAL",
            11,
            GRIS,
            negrita=True
        ).pack(
            anchor="w",
            padx=18,
            pady=20
        )

        opciones = [

            ("Inicio", self.mostrar_inicio),

            ("Buscar pacientes",
             self.mostrar_pacientes),

            ("Registrar paciente",
             self.registrar_paciente),

            ("Expediente medico",
             self.mostrar_expediente),

            ("Nueva consulta",
             self.iniciar_consulta),

            ("Historial de consultas",
             self.mostrar_historial),

            ("Informacion de IA",
             self.mostrar_ia)

        ]

        for nombre, comando in opciones:

            self.boton(
                menu,
                nombre,
                lambda c=comando: self.navegar(c),
                PANEL_CLARO
            ).pack(
                fill="x",
                padx=12,
                pady=4
            )

        self.boton(
            menu,
            "Cerrar sesion",
            self.cerrar_sesion,
            ROJO
        ).pack(
            side="bottom",
            fill="x",
            padx=12,
            pady=15
        )

        self.contenido = tk.Frame(
            cuerpo,
            bg=FONDO,
            padx=22,
            pady=18
        )

        self.contenido.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.mostrar_inicio()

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
            self.respuestas = {}

        comando()

    # ==============================================
    # PANTALLA DE INICIO
    # ==============================================

    def mostrar_inicio(self):

        self.limpiar_contenido()

        self.texto(
            self.contenido,
            "Panel medico",
            26,
            fondo=FONDO,
            negrita=True
        ).pack(anchor="w")

        self.texto(
            self.contenido,
            "Bienvenido, " + self.medico["nombre"],
            13,
            GRIS,
            FONDO
        ).pack(anchor="w", pady=8)

        conexion = conectar()

        try:

            pacientes = conexion.execute(
                "SELECT COUNT(*) FROM pacientes"
            ).fetchone()[0]

            consultas = conexion.execute(
                """
                SELECT COUNT(*)
                FROM consultas
                WHERE estado = 'FINALIZADA'
                """
            ).fetchone()[0]

            propias = conexion.execute(
                """
                SELECT COUNT(*)
                FROM consultas
                WHERE id_medico = ?
                AND estado = 'FINALIZADA'
                """,
                (self.medico["id_medico"],)
            ).fetchone()[0]

        finally:

            conexion.close()

        tarjetas = tk.Frame(
            self.contenido,
            bg=FONDO
        )

        tarjetas.pack(fill="x", pady=15)

        datos = [

            ("Pacientes", pacientes),

            ("Consultas totales", consultas),

            ("Mis consultas", propias)

        ]

        for titulo, valor in datos:

            tarjeta = tk.Frame(
                tarjetas,
                bg=PANEL,
                padx=20,
                pady=20
            )

            tarjeta.pack(
                side="left",
                fill="both",
                expand=True,
                padx=5
            )

            self.texto(
                tarjeta,
                titulo,
                12,
                GRIS
            ).pack(anchor="w")

            self.texto(
                tarjeta,
                str(valor),
                32,
                VERDE_CLARO,
                negrita=True
            ).pack(anchor="w")

        bloque = tk.Frame(
            self.contenido,
            bg=PANEL,
            padx=25,
            pady=25
        )

        bloque.pack(
            fill="x",
            pady=15
        )

        self.texto(
            bloque,
            "Asistencia medica mediante gestos",
            20,
            negrita=True
        ).pack(anchor="w")

        mensaje = (

            "MEDGEST AI busca reducir el contacto con "
            "el teclado y el raton durante la consulta.\n\n"

            "Selecciona un paciente para consultar su "
            "expediente o iniciar una nueva valoracion.\n\n"

            "En esta etapa, el registro es manual. "
            "La CNN V4 se integrara en la siguiente fase."

        )

        self.texto(
            bloque,
            mensaje,
            12,
            GRIS
        ).pack(
            anchor="w",
            pady=15
        )

        self.boton(
            bloque,
            "BUSCAR PACIENTE",
            self.mostrar_pacientes
        ).pack(anchor="w")

    # ==============================================
    # BUSQUEDA DE PACIENTES
    # ==============================================

    def mostrar_pacientes(self):

        self.limpiar_contenido()

        self.texto(
            self.contenido,
            "Busqueda de pacientes",
            25,
            fondo=FONDO,
            negrita=True
        ).pack(anchor="w")

        barra = tk.Frame(
            self.contenido,
            bg=PANEL,
            padx=15,
            pady=15
        )

        barra.pack(fill="x", pady=15)

        self.busqueda = self.entrada(barra)

        self.busqueda.pack(
            side="left",
            fill="x",
            expand=True,
            ipady=10,
            padx=(0, 10)
        )

        self.boton(
            barra,
            "BUSCAR",
            self.buscar_pacientes
        ).pack(side="left")

        self.busqueda.bind(
            "<Return>",
            lambda evento: self.buscar_pacientes()
        )

        columnas = (
            "id",
            "nombre",
            "edad",
            "motivo"
        )

        self.tabla_pacientes = ttk.Treeview(
            self.contenido,
            columns=columnas,
            show="headings"
        )

        titulos = [
            "ID paciente",
            "Nombre",
            "Edad",
            "Motivo de consulta"
        ]

        anchos = [100, 230, 60, 260]

        for columna, titulo, ancho in zip(
            columnas,
            titulos,
            anchos
        ):

            self.tabla_pacientes.heading(
                columna,
                text=titulo
            )

            self.tabla_pacientes.column(
                columna,
                width=ancho
            )

        self.tabla_pacientes.pack(
            fill="both",
            expand=True
        )

        self.tabla_pacientes.bind(
            "<Double-1>",
            lambda evento: self.seleccionar_paciente()
        )

        self.boton(
            self.contenido,
            "ABRIR EXPEDIENTE",
            self.seleccionar_paciente
        ).pack(
            anchor="e",
            pady=15
        )

        self.buscar_pacientes()

    def buscar_pacientes(self):

        termino = self.busqueda.get().strip()

        for fila in self.tabla_pacientes.get_children():

            self.tabla_pacientes.delete(fila)

        conexion = conectar()

        try:

            pacientes = conexion.execute(
                """
                SELECT
                    id_paciente,
                    nombre,
                    edad,
                    motivo_consulta
                FROM pacientes
                WHERE id_paciente LIKE ?
                OR nombre LIKE ?
                ORDER BY id_paciente
                """,
                (
                    f"%{termino}%",
                    f"%{termino}%"
                )
            ).fetchall()

        finally:

            conexion.close()

        for paciente in pacientes:

            self.tabla_pacientes.insert(
                "",
                "end",
                values=tuple(paciente)
            )

    def seleccionar_paciente(self):

        seleccion = self.tabla_pacientes.selection()

        if not seleccion:

            messagebox.showwarning(
                "Paciente",
                "Selecciona un paciente."
            )

            return

        valores = self.tabla_pacientes.item(
            seleccion[0],
            "values"
        )

        paciente_id = valores[0]

        conexion = conectar()

        try:

            paciente = conexion.execute(
                """
                SELECT *
                FROM pacientes
                WHERE id_paciente = ?
                """,
                (paciente_id,)
            ).fetchone()

        finally:

            conexion.close()

        if paciente is None:
            return

        self.paciente = dict(paciente)

        self.registrar_actividad(
            "ABRIR_EXPEDIENTE",
            "Consulta de informacion del paciente",
            paciente_id
        )

        self.mostrar_expediente()

    # ==============================================
    # EXPEDIENTE MEDICO
    # ==============================================

    def mostrar_expediente(self):

        if self.paciente is None:

            self.mostrar_pacientes()

            return

        self.limpiar_contenido()

        p = self.paciente

        self.texto(
            self.contenido,
            "Expediente medico",
            25,
            fondo=FONDO,
            negrita=True
        ).pack(anchor="w")

        perfil = tk.Frame(
            self.contenido,
            bg=PANEL,
            padx=20,
            pady=15
        )

        perfil.pack(fill="x", pady=10)

        self.texto(
            perfil,
            p["nombre"],
            21,
            VERDE_CLARO,
            negrita=True
        ).pack(anchor="w")

        self.texto(
            perfil,
            f'{p["id_paciente"]} | '
            f'{p["edad"]} anios | '
            f'{p["sexo"]} | '
            f'Sangre: {p["tipo_sangre"]}',
            11,
            GRIS
        ).pack(anchor="w", pady=5)

        pestanas = ttk.Notebook(
            self.contenido
        )

        pestanas.pack(
            fill="both",
            expand=True
        )

        datos = tk.Frame(
            pestanas,
            bg=PANEL,
            padx=20,
            pady=15
        )

        signos = tk.Frame(
            pestanas,
            bg=PANEL,
            padx=20,
            pady=15
        )

        pestanas.add(
            datos,
            text="Informacion clinica"
        )

        pestanas.add(
            signos,
            text="Signos vitales"
        )

        campos = [

            ("Motivo de consulta",
             p["motivo_consulta"]),

            ("Antecedentes",
             p["antecedentes"]),

            ("Alergias",
             p["alergias"]),

            ("Tratamiento",
             p["tratamiento"]),

            ("Telefono",
             p["telefono"])

        ]

        for titulo, valor in campos:

            self.texto(
                datos,
                titulo,
                11,
                VERDE_CLARO,
                negrita=True
            ).pack(anchor="w", pady=(5, 1))

            self.texto(
                datos,
                valor or "Sin registro",
                11
            ).pack(anchor="w", pady=(0, 7))

        conexion = conectar()

        try:

            registro = conexion.execute(
                """
                SELECT *
                FROM signos_vitales
                WHERE id_paciente = ?
                ORDER BY id_signos DESC
                LIMIT 1
                """,
                (p["id_paciente"],)
            ).fetchone()

        finally:

            conexion.close()

        if registro:

            valores = [

                (
                    "Frecuencia cardiaca",
                    f'{registro["frecuencia_cardiaca"]} lpm'
                ),

                (
                    "Presion arterial",
                    f'{registro["presion_arterial"]} mmHg'
                ),

                (
                    "Temperatura",
                    f'{registro["temperatura"]} C'
                ),

                (
                    "Saturacion de oxigeno",
                    f'{registro["saturacion"]}%'
                ),

                (
                    "Peso",
                    f'{registro["peso"]} kg'
                ),

                (
                    "Estatura",
                    f'{registro["estatura"]} m'
                )

            ]

            for i, (titulo, valor) in enumerate(valores):

                tarjeta = tk.Frame(
                    signos,
                    bg=PANEL_CLARO,
                    padx=15,
                    pady=12
                )

                tarjeta.grid(
                    row=i // 3,
                    column=i % 3,
                    sticky="nsew",
                    padx=5,
                    pady=5
                )

                self.texto(
                    tarjeta,
                    titulo,
                    10,
                    GRIS,
                    PANEL_CLARO
                ).pack(anchor="w")

                self.texto(
                    tarjeta,
                    valor,
                    21,
                    VERDE_CLARO,
                    PANEL_CLARO,
                    True
                ).pack(anchor="w")

            for columna in range(3):

                signos.columnconfigure(
                    columna,
                    weight=1
                )

        else:

            self.texto(
                signos,
                "No hay signos vitales registrados."
            ).pack()

        botones = tk.Frame(
            self.contenido,
            bg=FONDO
        )

        botones.pack(fill="x", pady=12)

        self.boton(
            botones,
            "INICIAR CONSULTA",
            self.iniciar_consulta
        ).pack(side="left", padx=5)

        self.boton(
            botones,
            "VER HISTORIAL",
            self.mostrar_historial,
            AZUL
        ).pack(side="left", padx=5)

    # ==============================================
    # REGISTRO DE NUEVOS PACIENTES
    # ==============================================

    def registrar_paciente(self):

        self.limpiar_contenido()

        self.texto(
            self.contenido,
            "Registrar nuevo paciente",
            25,
            fondo=FONDO,
            negrita=True
        ).pack(anchor="w")

        formulario = tk.Frame(
            self.contenido,
            bg=PANEL,
            padx=20,
            pady=15
        )

        formulario.pack(
            fill="both",
            expand=True,
            pady=12
        )

        campos = [

            ("Nombre completo", "nombre"),

            ("Edad", "edad"),

            ("Sexo", "sexo"),

            ("Tipo de sangre", "sangre"),

            ("Telefono", "telefono"),

            ("Motivo de consulta", "motivo"),

            ("Antecedentes", "antecedentes"),

            ("Alergias", "alergias"),

            ("Tratamiento", "tratamiento")

        ]

        self.entradas_paciente = {}

        for i, (titulo, clave) in enumerate(campos):

            bloque = tk.Frame(
                formulario,
                bg=PANEL
            )

            bloque.grid(
                row=i // 2,
                column=i % 2,
                sticky="ew",
                padx=10,
                pady=7
            )

            self.texto(
                bloque,
                titulo
            ).pack(anchor="w", pady=3)

            entrada = self.entrada(bloque)

            entrada.pack(
                fill="x",
                ipady=7
            )

            self.entradas_paciente[clave] = entrada

        formulario.columnconfigure(0, weight=1)
        formulario.columnconfigure(1, weight=1)

        self.boton(
            self.contenido,
            "GUARDAR PACIENTE",
            self.guardar_paciente
        ).pack(anchor="e")

    def guardar_paciente(self):

        datos = {

            clave: entrada.get().strip()

            for clave, entrada
            in self.entradas_paciente.items()

        }

        if not datos["nombre"] or not datos["sexo"]:

            messagebox.showwarning(
                "Datos incompletos",
                "Completa nombre, edad y sexo."
            )

            return

        try:

            edad = int(datos["edad"])

            if edad < 0 or edad > 120:

                raise ValueError

        except ValueError:

            messagebox.showwarning(
                "Edad incorrecta",
                "Ingresa una edad valida."
            )

            return

        conexion = conectar()

        try:

            conexion.execute("BEGIN IMMEDIATE")

            registros = conexion.execute(
                "SELECT id_paciente FROM pacientes"
            ).fetchall()

            numeros = []

            for registro in registros:

                identificador = registro["id_paciente"]

                if identificador.startswith("PAC-"):

                    parte = identificador[4:]

                    if parte.isdigit():

                        numeros.append(int(parte))

            siguiente = max(numeros, default=0) + 1

            paciente_id = f"PAC-{siguiente:03d}"

            conexion.execute(
                """
                INSERT INTO pacientes (
                    id_paciente,
                    nombre,
                    edad,
                    sexo,
                    tipo_sangre,
                    telefono,
                    motivo_consulta,
                    antecedentes,
                    alergias,
                    tratamiento,
                    fecha_registro
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    paciente_id,
                    datos["nombre"],
                    edad,
                    datos["sexo"],
                    datos["sangre"],
                    datos["telefono"],
                    datos["motivo"],
                    datos["antecedentes"],
                    datos["alergias"],
                    datos["tratamiento"],
                    fecha_actual()
                )
            )

            conexion.commit()

        except Exception as error:

            conexion.rollback()

            messagebox.showerror(
                "Error",
                str(error)
            )

            return

        finally:

            conexion.close()

        self.registrar_actividad(
            "REGISTRAR_PACIENTE",
            datos["nombre"],
            paciente_id
        )

        messagebox.showinfo(
            "Paciente registrado",
            f"Paciente guardado correctamente.\n\n"
            f"ID asignado: {paciente_id}"
        )

        self.mostrar_pacientes()

    # ==============================================
    # INICIAR CONSULTA
    # ==============================================

    def iniciar_consulta(self):

        if self.paciente is None:

            messagebox.showinfo(
                "Paciente requerido",
                "Selecciona primero un paciente."
            )

            self.mostrar_pacientes()

            return

        self.consulta_activa = True

        self.respuestas = {}

        self.pregunta_actual = 0

        self.opcion_pendiente = None

        self.mostrar_pregunta()

    # ==============================================
    # CUESTIONARIO MEDICO
    # ==============================================

    def mostrar_pregunta(self):

        self.limpiar_contenido()

        self.texto(
            self.contenido,
            "Consulta medica",
            25,
            fondo=FONDO,
            negrita=True
        ).pack(anchor="w")

        self.texto(
            self.contenido,
            self.paciente["nombre"]
            + " | "
            + self.paciente["id_paciente"],
            12,
            GRIS,
            FONDO
        ).pack(anchor="w", pady=8)

        progreso = ttk.Progressbar(
            self.contenido,
            maximum=len(PREGUNTAS),
            value=len(self.respuestas)
        )

        progreso.pack(
            fill="x",
            pady=10
        )

        self.texto(
            self.contenido,
            f"Pregunta {self.pregunta_actual + 1}"
            f" de {len(PREGUNTAS)}",
            11,
            VERDE_CLARO,
            FONDO
        ).pack(anchor="w")

        campo, pregunta, opciones = PREGUNTAS[
            self.pregunta_actual
        ]

        panel = tk.Frame(
            self.contenido,
            bg=PANEL,
            padx=25,
            pady=20
        )

        panel.pack(
            fill="both",
            expand=True,
            pady=12
        )

        self.texto(
            panel,
            pregunta,
            23,
            negrita=True
        ).pack(anchor="w", pady=10)

        self.botones_opciones = []

        gestos = [

            "UN DEDO",

            "DOS DEDOS",

            "MANO COMPLETA"

        ]

        for i, opcion in enumerate(opciones):

            boton = self.boton(
                panel,
                f"{i + 1}. {opcion}   |   {gestos[i]}",
                lambda indice=i:
                    self.seleccionar_respuesta(indice),
                PANEL_CLARO
            )

            boton.pack(
                fill="x",
                pady=6
            )

            self.botones_opciones.append(boton)

        self.estado_respuesta = self.texto(
            panel,
            "Selecciona una respuesta.",
            12,
            VERDE_CLARO
        )

        self.estado_respuesta.pack(
            anchor="w",
            pady=15
        )

        acciones = tk.Frame(
            panel,
            bg=PANEL
        )

        acciones.pack(fill="x")

        self.boton(
            acciones,
            "CONFIRMAR - PULGAR ARRIBA",
            self.confirmar_respuesta
        ).pack(side="left", padx=5)

        self.boton(
            acciones,
            "CANCELAR - PUNO",
            self.cancelar_respuesta,
            ROJO
        ).pack(side="left", padx=5)

        self.texto(
            panel,
            "Modalidad actual: manual.\n"
            "Los botones representan los futuros gestos.",
            10,
            GRIS
        ).pack(anchor="w", pady=15)

    def seleccionar_respuesta(self, indice):

        self.opcion_pendiente = indice

        opciones = PREGUNTAS[
            self.pregunta_actual
        ][2]

        for i, boton in enumerate(
            self.botones_opciones
        ):

            boton.configure(
                bg=VERDE if i == indice
                else PANEL_CLARO
            )

        self.estado_respuesta.configure(
            text="Respuesta pendiente: "
            + opciones[indice]
        )

    def cancelar_respuesta(self):

        self.opcion_pendiente = None

        for boton in self.botones_opciones:

            boton.configure(
                bg=PANEL_CLARO
            )

        self.estado_respuesta.configure(
            text="Respuesta cancelada. Selecciona otra."
        )

    def confirmar_respuesta(self):

        if self.opcion_pendiente is None:

            messagebox.showwarning(
                "Respuesta requerida",
                "Selecciona una opcion."
            )

            return

        campo, pregunta, opciones = PREGUNTAS[
            self.pregunta_actual
        ]

        self.respuestas[campo] = opciones[
            self.opcion_pendiente
        ]

        self.pregunta_actual += 1

        self.opcion_pendiente = None

        if self.pregunta_actual >= len(PREGUNTAS):

            self.mostrar_resumen_consulta()

        else:

            self.mostrar_pregunta()

    # ==============================================
    # RESUMEN DE LA CONSULTA
    # ==============================================

    def mostrar_resumen_consulta(self):

        self.limpiar_contenido()

        self.texto(
            self.contenido,
            "Revision de la consulta",
            25,
            fondo=FONDO,
            negrita=True
        ).pack(anchor="w")

        panel = tk.Frame(
            self.contenido,
            bg=PANEL,
            padx=20,
            pady=12
        )

        panel.pack(fill="x", pady=10)

        for campo, pregunta, opciones in PREGUNTAS:

            fila = tk.Frame(
                panel,
                bg=PANEL
            )

            fila.pack(fill="x", pady=4)

            self.texto(
                fila,
                pregunta,
                11
            ).pack(side="left")

            self.texto(
                fila,
                self.respuestas[campo],
                11,
                VERDE_CLARO,
                negrita=True
            ).pack(side="right")

        self.texto(
            self.contenido,
            "Diagnostico registrado por el medico",
            11,
            fondo=FONDO
        ).pack(anchor="w", pady=4)

        self.diagnostico = self.entrada(
            self.contenido
        )

        self.diagnostico.configure(
            bg=PANEL_CLARO
        )

        self.diagnostico.pack(
            fill="x",
            ipady=8
        )

        self.texto(
            self.contenido,
            "Observaciones medicas",
            11,
            fondo=FONDO
        ).pack(anchor="w", pady=6)

        self.observaciones = tk.Text(
            self.contenido,
            height=4,
            bg=PANEL,
            fg=BLANCO,
            insertbackground=BLANCO,
            font=(FUENTE, 11),
            relief="flat"
        )

        self.observaciones.pack(
            fill="both",
            expand=True
        )

        acciones = tk.Frame(
            self.contenido,
            bg=FONDO
        )

        acciones.pack(fill="x", pady=10)

        self.boton(
            acciones,
            "GUARDAR CONSULTA",
            self.guardar_consulta
        ).pack(side="right", padx=5)

        self.boton(
            acciones,
            "REPETIR VALORACION",
            self.repetir_valoracion,
            AZUL
        ).pack(side="left", padx=5)

    def repetir_valoracion(self):

        if messagebox.askyesno(
            "Repetir valoracion",
            "Deseas volver a responder las preguntas?"
        ):

            self.iniciar_consulta()

    # ==============================================
    # GUARDAR CONSULTA EN SQLITE
    # ==============================================

    def guardar_consulta(self):

        if not self.consulta_activa:
            return

        if len(self.respuestas) != len(PREGUNTAS):

            messagebox.showwarning(
                "Consulta incompleta",
                "Completa toda la valoracion."
            )

            return

        if not messagebox.askyesno(
            "Confirmar",
            "Revisaste los datos?\n"
            "Deseas guardar la consulta?"
        ):

            return

        diagnostico = self.diagnostico.get().strip()

        observaciones = self.observaciones.get(
            "1.0",
            tk.END
        ).strip()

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
                    ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?
                )
                """,
                (
                    self.paciente["id_paciente"],
                    self.medico["id_medico"],
                    fecha_actual(),
                    self.respuestas["intensidad_dolor"],
                    self.respuestas["estado_conciencia"],
                    self.respuestas["movilidad"],
                    self.respuestas["presencia_sintomas"],
                    self.respuestas["evolucion"],
                    self.respuestas["estado_general"],
                    self.respuestas["seguimiento"],
                    diagnostico,
                    observaciones,
                    "MANUAL",
                    "FINALIZADA"
                )
            )

            consulta_id = cursor.lastrowid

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
                    f"Consulta numero {consulta_id}"
                )
            )

            conexion.commit()

        except Exception as error:

            conexion.rollback()

            messagebox.showerror(
                "Error al guardar",
                str(error)
            )

            return

        finally:

            conexion.close()

        self.consulta_activa = False

        self.respuestas = {}

        messagebox.showinfo(
            "Consulta guardada",
            f"Consulta guardada correctamente.\n\n"
            f"Numero de consulta: {consulta_id}"
        )

        self.mostrar_historial()

    # ==============================================
    # HISTORIAL DE CONSULTAS
    # ==============================================

    def mostrar_historial(self):

        self.limpiar_contenido()

        self.texto(
            self.contenido,
            "Historial de consultas",
            25,
            fondo=FONDO,
            negrita=True
        ).pack(anchor="w")

        filtro = (
            self.paciente["nombre"]
            if self.paciente
            else "Todos los pacientes"
        )

        self.texto(
            self.contenido,
            filtro,
            12,
            GRIS,
            FONDO
        ).pack(anchor="w", pady=8)

        columnas = (
            "id",
            "paciente",
            "medico",
            "fecha",
            "modalidad"
        )

        tabla = ttk.Treeview(
            self.contenido,
            columns=columnas,
            show="headings"
        )

        titulos = [
            "Consulta",
            "Paciente",
            "Medico",
            "Fecha",
            "Modalidad"
        ]

        anchos = [65, 190, 190, 150, 90]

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

        tabla.pack(
            fill="both",
            expand=True,
            pady=10
        )

        conexion = conectar()

        try:

            sql = """
                SELECT
                    c.id_consulta,
                    p.nombre AS paciente,
                    m.nombre AS medico,
                    c.fecha,
                    c.modalidad
                FROM consultas c
                JOIN pacientes p
                    ON c.id_paciente = p.id_paciente
                JOIN medicos m
                    ON c.id_medico = m.id_medico
                WHERE c.estado = 'FINALIZADA'
            """

            parametros = ()

            if self.paciente:

                sql += " AND c.id_paciente = ?"

                parametros = (
                    self.paciente["id_paciente"],
                )

            sql += " ORDER BY c.id_consulta DESC"

            consultas = conexion.execute(
                sql,
                parametros
            ).fetchall()

        finally:

            conexion.close()

        for consulta in consultas:

            tabla.insert(
                "",
                "end",
                values=tuple(consulta)
            )

        def abrir():

            seleccion = tabla.selection()

            if not seleccion:

                messagebox.showwarning(
                    "Consulta",
                    "Selecciona una consulta."
                )

                return

            valores = tabla.item(
                seleccion[0],
                "values"
            )

            self.ver_detalle_consulta(
                valores[0]
            )

        tabla.bind(
            "<Double-1>",
            lambda evento: abrir()
        )

        acciones = tk.Frame(
            self.contenido,
            bg=FONDO
        )

        acciones.pack(fill="x")

        self.boton(
            acciones,
            "VER CONSULTA",
            abrir
        ).pack(side="right")

        self.boton(
            acciones,
            "MOSTRAR TODAS",
            self.mostrar_todas_consultas,
            AZUL
        ).pack(side="left")

    def mostrar_todas_consultas(self):

        self.paciente = None

        self.mostrar_historial()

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
            f"Consulta {consulta_id}"
        )

        ventana.geometry("650x620")

        ventana.configure(bg=PANEL)

        ventana.transient(self.root)

        ventana.grab_set()

        self.texto(
            ventana,
            f"Consulta medica #{consulta_id}",
            22,
            VERDE_CLARO,
            negrita=True
        ).pack(pady=15)

        texto = tk.Text(
            ventana,
            bg=FONDO,
            fg=BLANCO,
            font=(FUENTE, 12),
            relief="flat",
            wrap="word",
            padx=20,
            pady=15
        )

        texto.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=10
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

        texto.configure(state="disabled")

        self.boton(
            ventana,
            "CERRAR",
            ventana.destroy
        ).pack(pady=10)

    # ==============================================
    # INFORMACION DE INTELIGENCIA ARTIFICIAL
    # ==============================================

    def mostrar_ia(self):

        self.limpiar_contenido()

        self.texto(
            self.contenido,
            "Inteligencia artificial",
            25,
            fondo=FONDO,
            negrita=True
        ).pack(anchor="w")

        panel = tk.Frame(
            self.contenido,
            bg=PANEL,
            padx=25,
            pady=20
        )

        panel.pack(fill="x", pady=15)

        datos = [

            ("Modelo", "CNN V4"),

            ("Dataset", "1,800 fotografias"),

            ("Entrenamiento", "1,200 fotografias"),

            ("Validacion", "300 fotografias"),

            ("Prueba", "300 fotografias"),

            ("Exactitud de prueba", "77.67%"),

            ("Clasificaciones correctas", "233 de 300"),

            ("Categorias", "6 gestos"),

            ("Integracion", "Pendiente de siguiente fase")

        ]

        for titulo, valor in datos:

            fila = tk.Frame(
                panel,
                bg=PANEL
            )

            fila.pack(fill="x", pady=7)

            self.texto(
                fila,
                titulo,
                12
            ).pack(side="left")

            self.texto(
                fila,
                valor,
                12,
                VERDE_CLARO,
                negrita=True
            ).pack(side="right")

        self.texto(
            self.contenido,
            "El modelo reconoce gestos, no enfermedades.\n"
            "Los datos medicos son registrados por el medico.\n"
            "Sistema exclusivamente academico.",
            11,
            GRIS,
            FONDO
        ).pack(anchor="w", pady=10)

    # ==============================================
    # CERRAR SESION
    # ==============================================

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

        self.registrar_actividad(
            "CIERRE_SESION",
            "Sesion finalizada"
        )

        self.medico = None
        self.paciente = None
        self.respuestas = {}

        self.consulta_activa = False

        self.mostrar_login()


# ==================================================
# EJECUCION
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

        app = MedgestAI(root)

        root.mainloop()