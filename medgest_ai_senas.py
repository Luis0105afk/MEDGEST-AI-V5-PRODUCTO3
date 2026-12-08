
import tkinter as tk
from tkinter import messagebox

from medgest_ai_revision import (
    MedgestAIRevision,
    PREGUNTAS,
    RUTA_DB,
    FUENTE,
    VERDE_CLARO,
    AMARILLO,
    AZUL
)


# ==================================================
# MEDGEST AI V4
# REGISTRO DE SENAS Y CONFIRMACIONES
# ==================================================

class MedgestAIFinal(MedgestAIRevision):

    def __init__(self, root):

        self.registro_senas = {}
        self.referencia_respuestas = None
        self.seleccion_nueva = False

        super().__init__(root)

        self.root.title(
            "MEDGEST AI V4 - Sistema medico gestual"
        )

    # ==============================================
    # NOMBRES DE LAS SENAS
    # ==============================================

    def nombre_sena(self, indice, origen):

        if origen != "GESTUAL":
            return "Seleccion manual"

        nombres = {
            0: "UN DEDO",
            1: "DOS DEDOS",
            2: "MANO COMPLETA"
        }

        return nombres.get(
            indice,
            "No registrada"
        )

    # ==============================================
    # MOSTRAR PREGUNTA
    # ==============================================

    def mostrar_pregunta(self):

        if (
            self.referencia_respuestas is not self.respuestas
            or not self.respuestas
        ):

            self.registro_senas.clear()

            self.referencia_respuestas = self.respuestas

        self.seleccion_nueva = False

        super().mostrar_pregunta()

        self.actualizar_lista_respuestas()

        self.mostrar_detalle_actual()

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

        self.seleccion_nueva = True

        super().seleccionar_respuesta(
            indice,
            origen
        )

        self.mostrar_detalle_actual()

    # ==============================================
    # MOSTRAR SENA DE LA RESPUESTA ACTUAL
    # ==============================================

    def mostrar_detalle_actual(self):

        campo, pregunta, opciones = PREGUNTAS[
            self.pregunta_actual
        ]

        respuesta_guardada = self.respuestas.get(
            campo
        )

        if self.seleccion_nueva:

            if self.opcion_pendiente is None:
                return

            respuesta = opciones[
                self.opcion_pendiente
            ]

            sena = self.nombre_sena(
                self.opcion_pendiente,
                self.origen_respuesta
            )

            mensaje = (
                f"Respuesta pendiente: {respuesta}\n"
                f"Sena utilizada: {sena}\n"
                "Confirma para guardar el cambio."
            )

            if respuesta_guardada is not None:

                mensaje += (
                    f"\nRespuesta anterior: "
                    f"{respuesta_guardada}"
                )

            self.estado_respuesta.configure(
                text=mensaje,
                fg=AMARILLO
            )

        elif respuesta_guardada is not None:

            registro = self.registro_senas.get(
                campo,
                {}
            )

            sena = registro.get(
                "seleccion",
                "No registrada"
            )

            confirmacion = registro.get(
                "confirmacion",
                "No registrada"
            )

            self.estado_respuesta.configure(
                text=(
                    f"Respuesta confirmada: "
                    f"{respuesta_guardada}\n"
                    f"Sena: {sena}\n"
                    f"Confirmacion: {confirmacion}"
                ),
                fg=VERDE_CLARO
            )

    # ==============================================
    # CANCELAR CAMBIO PENDIENTE
    # ==============================================

    def cancelar_respuesta(
        self,
        origen="MANUAL"
    ):

        self.seleccion_nueva = False

        super().cancelar_respuesta(origen)

        self.mostrar_detalle_actual()

    # ==============================================
    # CONFIRMAR RESPUESTA Y REGISTRAR SENA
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

        indice = self.opcion_pendiente

        respuesta = opciones[indice]

        registro_anterior = self.registro_senas.get(
            campo
        )

        # Conservar la sena original si solamente
        # estamos revisando una respuesta confirmada.

        if (
            not self.seleccion_nueva
            and registro_anterior is not None
        ):

            sena = registro_anterior["seleccion"]

        else:

            sena = self.nombre_sena(
                indice,
                self.origen_respuesta
            )

        # Diferenciar confirmacion gestual y manual.

        if origen == "GESTUAL":

            confirmacion = "PULGAR ARRIBA"

        else:

            confirmacion = "Confirmacion manual"

        # Guardar el detalle de la respuesta.

        self.registro_senas[campo] = {
            "pregunta": pregunta,
            "respuesta": respuesta,
            "seleccion": sena,
            "confirmacion": confirmacion
        }

        self.seleccion_nueva = False

        print("=" * 50)
        print("RESPUESTA CONFIRMADA")
        print("Pregunta:", pregunta)
        print("Respuesta:", respuesta)
        print("Sena:", sena)
        print("Confirmacion:", confirmacion)
        print("=" * 50)

        # Mantener la logica original de confirmacion.

        super().confirmar_respuesta(origen)

    # ==============================================
    # RESPUESTAS REGISTRADAS
    # ==============================================

    def actualizar_lista_respuestas(self):

        if not hasattr(self, "lista_respuestas"):
            return

        self.lista_respuestas.delete(
            0,
            tk.END
        )

        if not self.respuestas:

            self.lista_respuestas.insert(
                tk.END,
                "Sin respuestas registradas."
            )

            return

        for campo, pregunta, opciones in PREGUNTAS:

            if campo not in self.respuestas:
                continue

            respuesta = self.respuestas[campo]

            registro = self.registro_senas.get(
                campo,
                {}
            )

            sena = registro.get(
                "seleccion",
                "No registrada"
            )

            confirmacion = registro.get(
                "confirmacion",
                "No registrada"
            )

            self.lista_respuestas.insert(
                tk.END,
                f"{pregunta}: {respuesta}"
            )

            self.lista_respuestas.insert(
                tk.END,
                f"   Sena: {sena}"
            )

            self.lista_respuestas.insert(
                tk.END,
                f"   Confirmacion: {confirmacion}"
            )

            self.lista_respuestas.insert(
                tk.END,
                ""
            )

        self.lista_respuestas.see(tk.END)

    # ==============================================
    # REGRESAR A LA PREGUNTA ANTERIOR
    # ==============================================

    def pregunta_anterior(self):

        if not self.consulta_activa:
            return

        self.seleccion_nueva = False

        super().pregunta_anterior()

    # ==============================================
    # AVANZAR SIN MODIFICAR RESPUESTAS
    # ==============================================

    def pregunta_siguiente(self):

        if not self.consulta_activa:
            return

        self.seleccion_nueva = False

        super().pregunta_siguiente()

    # ==============================================
    # REVISION FINAL DE LA CONSULTA
    # ==============================================

    def mostrar_resumen_consulta(self):

        if len(self.respuestas) != len(PREGUNTAS):

            self.revisar_expediente()

            return

        super().mostrar_resumen_consulta()

        preguntas_por_nombre = {

            pregunta: campo

            for campo, pregunta, opciones
            in PREGUNTAS

        }

        # Buscar las etiquetas de las preguntas
        # en la pantalla original de revision.

        def modificar_etiquetas(widget):

            for hijo in widget.winfo_children():

                if isinstance(hijo, tk.Label):

                    texto = str(
                        hijo.cget("text")
                    )

                    campo = preguntas_por_nombre.get(
                        texto
                    )

                    if campo is not None:

                        registro = self.registro_senas.get(
                            campo,
                            {}
                        )

                        sena = registro.get(
                            "seleccion",
                            "No registrada"
                        )

                        confirmacion = registro.get(
                            "confirmacion",
                            "No registrada"
                        )

                        hijo.configure(
                            text=(
                                f"{texto}"
                                f" | Sena: {sena}"
                                f" | Confirmacion: "
                                f"{confirmacion}"
                            ),
                            font=(FUENTE, 10)
                        )

                modificar_etiquetas(hijo)

        modificar_etiquetas(
            self.contenido
        )

        # Buscar los botones del resumen.

        def buscar_boton(widget, nombre):

            for hijo in widget.winfo_children():

                if isinstance(hijo, tk.Button):

                    texto = str(
                        hijo.cget("text")
                    )

                    if texto.upper() == nombre:

                        return hijo

                encontrado = buscar_boton(
                    hijo,
                    nombre
                )

                if encontrado is not None:

                    return encontrado

            return None

        # Reutilizar el boton de repetir valoracion
        # para regresar sin eliminar respuestas.

        boton_repetir = buscar_boton(
            self.contenido,
            "REPETIR VALORACION"
        )

        if boton_repetir is not None:

            boton_repetir.configure(
                text="REVISAR PREGUNTAS",
                command=self.regresar_desde_resumen
            )

        # Evitar duplicar el boton de revision.

        boton_adicional = buscar_boton(
            self.contenido,
            "REGRESAR A REVISAR PREGUNTAS"
        )

        if (
            boton_adicional is not None
            and boton_repetir is not None
        ):

            boton_adicional.destroy()

        # Mostrar el registro completo en terminal.

        print("\n" + "=" * 60)
        print("REVISION FINAL DE LA CONSULTA")
        print("=" * 60)

        for campo, pregunta, opciones in PREGUNTAS:

            registro = self.registro_senas.get(
                campo,
                {}
            )

            print("Pregunta:", pregunta)

            print(
                "Respuesta:",
                self.respuestas.get(campo)
            )

            print(
                "Sena:",
                registro.get(
                    "seleccion",
                    "No registrada"
                )
            )

            print(
                "Confirmacion:",
                registro.get(
                    "confirmacion",
                    "No registrada"
                )
            )

            print("-" * 60)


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

        app = MedgestAIFinal(root)

        root.mainloop()
