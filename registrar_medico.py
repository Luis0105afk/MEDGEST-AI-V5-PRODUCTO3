from crear_base_datos import (
    conectar,
    generar_hash,
    autenticar_medico,
    RUTA_DB
)


def main():

    if not RUTA_DB.exists():
        print("ERROR: No se encontro medgest.db")
        return

    identificador = "MED-004"
    nombre = "Dr. Luis Martinez"
    especialidad = "Medicina general"
    password = "Medgest2026#4"

    conexion = conectar()

    try:

        existente = conexion.execute(
            """
            SELECT id_medico, nombre
            FROM medicos
            WHERE id_medico = ?
            """,
            (identificador,)
        ).fetchone()

        if existente:

            print("El identificador ya existe.")
            print("Usuario:", existente["nombre"])

        else:

            salt, password_hash = generar_hash(
                password
            )

            conexion.execute(
                """
                INSERT INTO medicos (
                    id_medico,
                    nombre,
                    especialidad,
                    salt,
                    contrasena_hash,
                    activo
                )
                VALUES (?, ?, ?, ?, ?, 1)
                """,
                (
                    identificador,
                    nombre,
                    especialidad,
                    salt,
                    password_hash
                )
            )

            conexion.commit()

            print("[OK] Medico registrado correctamente.")

        total = conexion.execute(
            "SELECT COUNT(*) FROM medicos"
        ).fetchone()[0]

        print("Total de medicos:", total)

    except Exception as error:

        conexion.rollback()
        print("ERROR:", error)
        return

    finally:

        conexion.close()

    medico = autenticar_medico(
        identificador,
        password
    )

    if medico:

        print("=" * 50)
        print("MEDGEST AI V4")
        print("AUTENTICACION CORRECTA")
        print("=" * 50)
        print("Nombre:", medico["nombre"])
        print("Especialidad:", medico["especialidad"])
        print("Usuario:", identificador)
        print("Contrasena:", password)
        print("=" * 50)
        print("Los datos existentes se conservan.")

    else:

        print("ERROR: No se pudo autenticar al medico.")


if __name__ == "__main__":
    main()