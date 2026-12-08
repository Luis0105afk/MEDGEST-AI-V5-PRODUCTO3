
import tkinter as tk
from tkinter import messagebox

from medgest_ai_senas import (
    MedgestAIFinal,
    PREGUNTAS,
    RUTA_DB,
    AMARILLO
)


# ==================================================
# MEDGEST AI V4
# VALIDACION DE RESPUESTAS CONFIRMADAS
# ==================================================

class MedgestAIValidado(MedgestAIFinal):

    def __init__(self, root):

        super().__init__(root)

        self.root.title(
            "MEDGEST AI V4 - Sistema medico gestual"
        )

    # ==============================================
    # MOSTRAR PREGUNTA
    # ==============================================

    def mostrar_pregunta(self):

        super().mostrar_pregunta()

        self.actualizar_guia_final(
            self.contenido
        )

    # ==============================================
    # ACTUALIZAR GUIA DE GESTOS
    # ==============================================

    def actualizar_guia_final(self, widget):

        cambios = {

            "Sin mano: avanzar sin modificar":
                "Sin mano: avanzar si ya esta confirmada",

            "Sin mano: avanzar sin modificar.":
                "Sin mano: avanzar si ya esta confirmada.",

            "Sin mano: permanecer en espera":
                "Sin mano: avanzar si ya esta confirmada"

        }

        for hijo in widget.winfo_children():

            if isinstance(hijo, tk.Label):

                texto = str(
                    hijo.cget("text")
                )

                if texto in cambios:

                    hijo.configure(
                        text=cambios[texto]
                    )

            self.actualizar_guia_final(hijo)

    # ==============================================
    # COMPROBAR RESPUESTA CONFIRMADA
    # ==============================================

    def pregunta_confirmada(self):

        campo = PREGUNTAS[
            self.pregunta_actual
        ][0]

        return campo in self.respuestas

    # ==============================================
    # MOSTRAR AVISO
    # ==============================================

    def aviso_respuesta_pendiente(self):

        mensaje = (
            "No puedes avanzar sin confirmar "
            "la respuesta actual.\n"
            "Selecciona una opcion y confirma "
            "con PULGAR ARRIBA."
        )

        self.estado_ia.configure(
            text=mensaje,
            fg=AMARILLO
        )

        print(
            "[AVANCE BLOQUEADO]",
            "Pregunta",
            self.pregunta_actual + 1,
            "sin respuesta confirmada."
        )

    # ==============================================
    # VALIDAR AVANCE MANUAL Y GESTUAL
    # ==============================================

    def pregunta_siguiente(self):

        if not self.consulta_activa:
            return

        if not self.pregunta_confirmada():

            self.aviso_respuesta_pendiente()

            return

        super().pregunta_siguiente()

    # ==============================================
    # VALIDAR GESTO SIN MANO
    # ==============================================

    def aplicar_gesto(self, resultado):

        if not self.consulta_activa:
            return

        gesto = resultado["gesto"]

        if gesto == "SIN_MANO":

            if not self.pregunta_confirmada():

                self.resultado_actual = None

                self.boton_aplicar.configure(
                    state="disabled"
                )

                self.registrar_gesto(
                    resultado,
                    "AVANCE_BLOQUEADO_SIN_CONFIRMAR"
                )

                self.aviso_respuesta_pendiente()

                return

        # Los demas gestos conservan
        # exactamente su funcionamiento anterior.

        super().aplicar_gesto(resultado)

    # ==============================================
    # ACTUALIZAR INFORMACION DE LA IA
    # ==============================================

    def mostrar_ia(self):

        super().mostrar_ia()

        self.actualizar_guia_final(
            self.contenido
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

        app = MedgestAIValidado(root)

        root.mainloop()
