import tkinter as tk
from tkinter import messagebox

import numpy as np

from PIL import Image

from medgest_ai_compacto import (
    MedgestAICompacto,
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
# CONFIGURACION
# ==================================================

CONFIANZA_ALTA = 80.0
CONFIANZA_MINIMA = 50.0


# ==================================================
# MEDGEST AI V4
# CONSULTA GESTUAL CON REVISION DE RESPUESTAS
# ==================================================

class MedgestAIRevision(MedgestAICompacto):

    def __init__(self, root):

        super().__init__(root)

        self.root.title(
            "MEDGEST AI V4 - Sistema medico gestual"
        )

    # ==============================================
    # INICIAR CONSULTA
    # ==============================================

    def iniciar_consulta(self):

        if self.consulta_activa:

            aceptar = messagebox.askyesno(
                "Consulta en proceso",
                "Ya existe una consulta activa.\n\n"
                "Deseas descartarla e iniciar otra?"
            )

            if not aceptar:
                return

        super().iniciar_consulta()

    # ==============================================
    # MOSTRAR PREGUNTA
    # ==============================================

    def mostrar_pregunta(self):

        self.opcion_pendiente = None

        self.origen_respuesta = "MANUAL"

        super().mostrar_pregunta()

        campo, pregunta, opciones = PREGUNTAS[
            self.pregunta_actual
        ]

        # Recuperar respuesta confirmada.

        respuesta_guardada = self.respuestas.get(
            campo
        )

        if respuesta_guardada in opciones:

            self.opcion_pendiente = opciones.index(
                respuesta_guardada
            )

            if campo in self.respuestas_gestuales:

                self.origen_respuesta = "GESTUAL"

            self.actualizar_opciones()

        else:

            self.estado_respuesta.configure(
                text="Pregunta sin responder.",
                fg=VERDE_CLARO
            )

        # Actualizar instrucciones de gestos.

        self.actualizar_guia(self.contenido)

        # Agregar navegacion manual.

        izquierda = self.estado_respuesta.master

        navegacion = tk.Frame(
            izquierda,
            bg=PANEL
        )

        navegacion.pack(
            fill="x",
            pady=4,
            before=self.estado_respuesta
        )

        navegacion.columnconfigure(
            0,
            weight=1
        )

        navegacion.columnconfigure(
            1,
            weight=1
        )

        self.boton_anterior = self.boton(
            navegacion,
            "ANTERIOR",
            self.pregunta_anterior,
            AZUL
        )

        self.boton_anterior.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(0, 3)
        )

        self.boton_siguiente = self.boton(
            navegacion,
            "SIGUIENTE",
            self.pregunta_siguiente,
            AZUL
        )

        self.boton_siguiente.grid(
            row=0,
            column=1,
            sticky="ew",
            padx=(3, 0)
        )

        if self.pregunta_actual == 0:

            self.boton_anterior.configure(
                state="disabled"
            )

        if self.pregunta_actual == len(PREGUNTAS) - 1:

            self.boton_siguiente.configure(
                text="REVISAR EXPEDIENTE"
            )

        # Mostrar resumen de progreso.

        total = len(self.respuestas)

        pendientes = len(PREGUNTAS) - total

        self.texto(
            izquierda,
            f"Confirmadas: {total}/{len(PREGUNTAS)}"
            f" | Pendientes: {pendientes}",
            9,
            VERDE_CLARO,
            negrita=True
        ).pack(
            anchor="w",
            pady=5
        )

    # ==============================================
    # ACTUALIZAR GUIA DE GESTOS
    # ==============================================

    def actualizar_guia(self, widget):

        cambios = {

            "Pulgar arriba: confirmar respuesta":
                "Pulgar arriba: confirmar y avanzar",

            "Puno: cancelar respuesta":
                "Puno: regresar a la pregunta anterior",

            "Sin mano: permanecer en espera":
                "Sin mano: avanzar sin modificar"

        }

        for hijo in widget.winfo_children():

            if isinstance(hijo, tk.Label):

                texto = hijo.cget("text")

                if texto in cambios:

                    hijo.configure(
                        text=cambios[texto]
                    )

            self.actualizar_guia(hijo)

    # ==============================================
    # ACTUALIZAR RESPUESTAS VISUALES
    # ==============================================

    def actualizar_opciones(self):

        campo, pregunta, opciones = PREGUNTAS[
            self.pregunta_actual
        ]

        guardada = self.respuestas.get(campo)

        pendiente = None

        if self.opcion_pendiente is not None:

            pendiente = opciones[
                self.opcion_pendiente
            ]

        gestos = [

            "UN DEDO",

            "DOS DEDOS",

            "MANO COMPLETA"

        ]

        for i, boton in enumerate(
            self.botones_opciones
        ):

            opcion = opciones[i]

            texto = (
                f"{i + 1}. {opcion}"
                f" | {gestos[i]}"
            )

            color = PANEL_CLARO

            if opcion == guardada:

                texto += " [CONFIRMADA]"

                color = VERDE

            if (
                i == self.opcion_pendiente
                and opcion != guardada
            ):

                texto += " [PENDIENTE]"

                color = "#92600E"

            boton.configure(
                text=texto,
                bg=color,
                fg=BLANCO
            )

        if pendiente is None:

            if guardada is not None:

                mensaje = (
                    f"Respuesta confirmada: {guardada}"
                )

            else:

                mensaje = "Pregunta sin responder."

            color = VERDE_CLARO

        elif pendiente == guardada:

            mensaje = (
                f"Respuesta confirmada: {guardada}"
            )

            color = VERDE_CLARO

        else:

            mensaje = (
                f"Respuesta pendiente: {pendiente}"
            )

            if guardada is not None:

                mensaje += (
                    f"\nAnterior: {guardada}"
                )

            mensaje += (
                "\nConfirma para guardar el cambio."
            )

            color = AMARILLO

        self.estado_respuesta.configure(
            text=mensaje,
            fg=color
        )

    # ==============================================
    # SELECCIONAR RESPUESTA
    # ==============================================

    def seleccionar_respuesta(
        self,
        indice,
        origen="MANUAL"
    ):

        if not self.consulta_activa:
            return

        opciones = PREGUNTAS[
            self.pregunta_actual
        ][2]

        if not 0 <= indice < len(opciones):
            return

        self.opcion_pendiente = indice

        self.origen_respuesta = origen

        self.actualizar_opciones()

    # ==============================================
    # CANCELACION MANUAL
    # CONSERVA LA RESPUESTA ANTERIOR
    # ==============================================

    def cancelar_respuesta(
        self,
        origen="MANUAL"
    ):

        if not self.consulta_activa:
            return

        campo, pregunta, opciones = PREGUNTAS[
            self.pregunta_actual
        ]

        guardada = self.respuestas.get(campo)

        if guardada in opciones:

            self.opcion_pendiente = opciones.index(
                guardada
            )

            self.origen_respuesta = (

                "GESTUAL"

                if campo in self.respuestas_gestuales

                else "MANUAL"

            )

        else:

            self.opcion_pendiente = None

            self.origen_respuesta = "MANUAL"

        self.actualizar_opciones()

    # ==============================================
    # CONFIRMAR RESPUESTA
    # ==============================================

    def confirmar_respuesta(
        self,
        origen="MANUAL"
    ):

        if not self.consulta_activa:
            return

        if self.opcion_pendiente is None:

            messagebox.showwarning(
                "Respuesta requerida",
                "Selecciona primero una respuesta."
            )

            return

        campo, pregunta, opciones = PREGUNTAS[
            self.pregunta_actual
        ]

        respuesta = opciones[
            self.opcion_pendiente
        ]

        # La respuesta solamente cambia aqui.

        self.respuestas[campo] = respuesta

        if (
            origen == "GESTUAL"
            or self.origen_respuesta == "GESTUAL"
        ):

            self.respuestas_gestuales.add(
                campo
            )

        else:

            self.respuestas_gestuales.discard(
                campo
            )

        print(
            "[RESPUESTA CONFIRMADA]",
            campo,
            respuesta
        )

        self.opcion_pendiente = None

        self.origen_respuesta = "MANUAL"

        self.pregunta_siguiente()

    # ==============================================
    # REGRESAR A PREGUNTA ANTERIOR
    # ==============================================

    def pregunta_anterior(self):

        if not self.consulta_activa:
            return

        if self.pregunta_actual <= 0:

            return

        self.generacion += 1

        self.resultado_actual = None

        self.opcion_pendiente = None

        self.pregunta_actual -= 1

        self.mostrar_pregunta()

    # ==============================================
    # AVANZAR A PREGUNTA SIGUIENTE
    # ==============================================

    def pregunta_siguiente(self):

        if not self.consulta_activa:
            return

        self.generacion += 1

        self.resultado_actual = None

        self.opcion_pendiente = None

        if self.pregunta_actual < len(PREGUNTAS) - 1:

            self.pregunta_actual += 1

            self.mostrar_pregunta()

        else:

            self.revisar_expediente()

    # ==============================================
    # REVISAR PREGUNTAS PENDIENTES
    # ==============================================

    def revisar_expediente(self):

        pendientes = [

            i

            for i, (campo, pregunta, opciones)
            in enumerate(PREGUNTAS)

            if campo not in self.respuestas

        ]

        if pendientes:

            messagebox.showinfo(
                "Expediente incompleto",
                f"Faltan {len(pendientes)} "
                "preguntas por confirmar.\n\n"
                "Regresaremos a la primera "
                "pregunta pendiente."
            )

            self.pregunta_actual = pendientes[0]

            self.mostrar_pregunta()

        else:

            self.mostrar_resumen_consulta()

    # ==============================================
    # RESUMEN FINAL CON OPCION DE REVISION
    # ==============================================

    def mostrar_resumen_consulta(self):

        if len(self.respuestas) != len(PREGUNTAS):

            self.revisar_expediente()

            return

        super().mostrar_resumen_consulta()

        self.boton(
            self.contenido,
            "REGRESAR A REVISAR PREGUNTAS",
            self.regresar_desde_resumen,
            AZUL
        ).pack(
            fill="x",
            pady=5
        )

    def regresar_desde_resumen(self):

        if not self.consulta_activa:
            return

        self.pregunta_actual = len(PREGUNTAS) - 1

        self.mostrar_pregunta()

    # ==============================================
    # MOSTRAR RESULTADO REAL DE LA CNN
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

        nombre = NOMBRES_GESTOS[gesto]

        self.resultado_gesto.configure(
            text=nombre,
            fg=color
        )

        self.resultado_confianza.configure(
            text=f"Confianza: {confianza:.2f}%",
            fg=color
        )

        # Mostrar las seis probabilidades.

        for etiqueta, valor in resultado[
            "probabilidades"
        ].items():

            self.barras_probabilidades[
                etiqueta
            ]["value"] = valor

            self.textos_probabilidades[
                etiqueta
            ].configure(

                text=f"{valor:.2f}%",

                fg=(

                    color

                    if etiqueta == gesto

                    else GRIS

                ),

                font=(

                    FUENTE,

                    8,

                    "bold"

                    if etiqueta == gesto

                    else "normal"

                )

            )

        # Mostrar silueta y escala de grises.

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
            (105, 105)
        )

        self.poner_imagen(
            self.preview_gris,
            Image.fromarray(gris),
            "gris",
            (105, 105)
        )

        # ==========================================
        # CONTROL DE CONFIANZA
        # ==========================================

        self.boton_aplicar.configure(
            state="disabled"
        )

        if confianza < CONFIANZA_MINIMA:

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
    # NUEVA INTERPRETACION DE GESTOS
    # ==============================================

    def aplicar_gesto(self, resultado):

        if not self.consulta_activa:
            return

        self.resultado_actual = None

        self.boton_aplicar.configure(
            state="disabled"
        )

        gesto = resultado["gesto"]

        campo, pregunta, opciones = PREGUNTAS[
            self.pregunta_actual
        ]

        opciones_gestuales = {

            "1_DEDO": 0,

            "2_DEDOS": 1,

            "MANO_COMPLETA": 2

        }

        # ==========================================
        # SELECCIONAR UNA RESPUESTA
        # ==========================================

        if gesto in opciones_gestuales:

            indice = opciones_gestuales[gesto]

            if indice >= len(opciones):
                return

            respuesta = opciones[indice]

            self.seleccionar_respuesta(
                indice,
                "GESTUAL"
            )

            self.registrar_gesto(
                resultado,
                "SELECCIONAR_RESPUESTA",
                respuesta
            )

            self.estado_ia.configure(
                text=(
                    "Respuesta pendiente: "
                    + respuesta
                    + ". Confirma con pulgar arriba."
                ),
                fg=VERDE_CLARO
            )

        # ==========================================
        # PULGAR ARRIBA: CONFIRMAR Y AVANZAR
        # ==========================================

        elif gesto == "PULGAR_ARRIBA":

            if self.opcion_pendiente is None:

                self.registrar_gesto(
                    resultado,
                    "SIN_RESPUESTA_PENDIENTE"
                )

                self.estado_ia.configure(
                    text=(
                        "Selecciona primero "
                        "una respuesta."
                    ),
                    fg=AMARILLO
                )

                return

            respuesta = opciones[
                self.opcion_pendiente
            ]

            anterior = self.respuestas.get(
                campo
            )

            if anterior is None:

                accion = "CONFIRMAR_RESPUESTA"

            elif anterior != respuesta:

                accion = "MODIFICAR_RESPUESTA"

            else:

                accion = "RECONFIRMAR_RESPUESTA"

            self.registrar_gesto(
                resultado,
                accion,
                respuesta
            )

            self.confirmar_respuesta(
                "GESTUAL"
            )

        # ==========================================
        # PUNO: REGRESAR
        # ==========================================

        elif gesto == "PUNO":

            if self.pregunta_actual == 0:

                self.registrar_gesto(
                    resultado,
                    "LIMITE_PRIMERA_PREGUNTA",
                    self.respuestas.get(campo)
                )

                self.estado_ia.configure(
                    text=(
                        "Ya estas en la primera "
                        "pregunta."
                    ),
                    fg=AMARILLO
                )

                return

            self.registrar_gesto(
                resultado,
                "PREGUNTA_ANTERIOR",
                self.respuestas.get(campo)
            )

            self.pregunta_anterior()

        # ==========================================
        # SIN MANO: AVANZAR SIN MODIFICAR
        # ==========================================

        elif gesto == "SIN_MANO":

            self.registrar_gesto(
                resultado,
                "PREGUNTA_SIGUIENTE",
                self.respuestas.get(campo)
            )

            self.pregunta_siguiente()

    # ==============================================
    # INFORMACION DEL MODELO
    # ==============================================

    def mostrar_ia(self):

        super().mostrar_ia()

        self.texto(
            self.contenido,
            "NUEVAS FUNCIONES GESTUALES",
            13,
            VERDE_CLARO,
            FONDO,
            True
        ).pack(
            anchor="w",
            pady=(10, 5)
        )

        instrucciones = [

            "Un dedo: primera respuesta.",

            "Dos dedos: segunda respuesta.",

            "Mano completa: tercera respuesta.",

            "Pulgar arriba: confirmar y avanzar.",

            "Puno: regresar a la pregunta anterior.",

            "Sin mano: avanzar sin modificar.",

            "Las respuestas confirmadas se conservan."

        ]

        for instruccion in instrucciones:

            self.texto(
                self.contenido,
                instruccion,
                10,
                GRIS,
                FONDO
            ).pack(
                anchor="w",
                pady=2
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

        app = MedgestAIRevision(root)

        root.mainloop()