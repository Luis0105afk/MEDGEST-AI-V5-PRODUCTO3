import sqlite3
import hashlib
import secrets
import hmac

from pathlib import Path
from datetime import datetime

# ==================================================
# CONFIGURACION GENERAL
# ==================================================

BASE = Path(__file__).resolve().parent
RUTA_DB = BASE / "medgest.db"

ITERACIONES = 600000

# ==================================================
# CONEXION A LA BASE DE DATOS
# ==================================================

def conectar():

    conexion = sqlite3.connect(str(RUTA_DB))

    conexion.row_factory = sqlite3.Row

    conexion.execute("PRAGMA foreign_keys = ON")

    return conexion


# ==================================================
# SEGURIDAD DE CONTRASENAS
# ==================================================

def generar_hash(contrasena):

    salt = secrets.token_bytes(16)

    resultado = hashlib.pbkdf2_hmac(
        "sha256",
        contrasena.encode("utf-8"),
        salt,
        ITERACIONES
    )

    return salt.hex(), resultado.hex()


def verificar_contrasena(
    contrasena,
    salt,
    hash_guardado
):

    resultado = hashlib.pbkdf2_hmac(
        "sha256",
        contrasena.encode("utf-8"),
        bytes.fromhex(salt),
        ITERACIONES
    )

    return hmac.compare_digest(
        resultado.hex(),
        hash_guardado
    )


# ==================================================
# CREACION DE TABLAS
# ==================================================

def crear_tablas(conexion):

    conexion.executescript("""

        CREATE TABLE IF NOT EXISTS medicos (

            id_medico TEXT PRIMARY KEY,
            nombre TEXT NOT NULL,
            especialidad TEXT NOT NULL,
            salt TEXT NOT NULL,
            contrasena_hash TEXT NOT NULL,
            activo INTEGER NOT NULL DEFAULT 1

        );


        CREATE TABLE IF NOT EXISTS pacientes (

            id_paciente TEXT PRIMARY KEY,
            nombre TEXT NOT NULL,
            edad INTEGER NOT NULL,
            sexo TEXT NOT NULL,
            tipo_sangre TEXT,
            telefono TEXT,
            motivo_consulta TEXT,
            antecedentes TEXT,
            alergias TEXT,
            tratamiento TEXT,
            fecha_registro TEXT NOT NULL

        );


        CREATE TABLE IF NOT EXISTS signos_vitales (

            id_signos INTEGER PRIMARY KEY AUTOINCREMENT,
            id_paciente TEXT NOT NULL,
            frecuencia_cardiaca INTEGER,
            presion_arterial TEXT,
            temperatura REAL,
            saturacion INTEGER,
            peso REAL,
            estatura REAL,
            fecha TEXT NOT NULL,

            FOREIGN KEY (id_paciente)
                REFERENCES pacientes(id_paciente)

        );


        CREATE TABLE IF NOT EXISTS consultas (

            id_consulta INTEGER PRIMARY KEY AUTOINCREMENT,
            id_paciente TEXT NOT NULL,
            id_medico TEXT NOT NULL,
            fecha TEXT NOT NULL,

            intensidad_dolor TEXT,
            estado_conciencia TEXT,
            movilidad TEXT,
            presencia_sintomas TEXT,
            evolucion TEXT,
            estado_general TEXT,
            seguimiento TEXT,

            diagnostico TEXT,
            observaciones TEXT,

            modalidad TEXT NOT NULL,
            estado TEXT NOT NULL DEFAULT 'BORRADOR',

            FOREIGN KEY (id_paciente)
                REFERENCES pacientes(id_paciente),

            FOREIGN KEY (id_medico)
                REFERENCES medicos(id_medico)

        );


        CREATE TABLE IF NOT EXISTS registros_gestuales (

            id_registro INTEGER PRIMARY KEY AUTOINCREMENT,
            id_consulta INTEGER NOT NULL,
            id_medico TEXT NOT NULL,

            fecha TEXT NOT NULL,
            gesto TEXT NOT NULL,
            confianza REAL NOT NULL,
            campo TEXT,
            respuesta TEXT,
            accion TEXT NOT NULL,
            origen TEXT,

            FOREIGN KEY (id_consulta)
                REFERENCES consultas(id_consulta),

            FOREIGN KEY (id_medico)
                REFERENCES medicos(id_medico)

        );


        CREATE TABLE IF NOT EXISTS historial_actividad (

            id_actividad INTEGER PRIMARY KEY AUTOINCREMENT,
            id_medico TEXT NOT NULL,
            id_paciente TEXT,

            fecha TEXT NOT NULL,
            accion TEXT NOT NULL,
            descripcion TEXT,

            FOREIGN KEY (id_medico)
                REFERENCES medicos(id_medico),

            FOREIGN KEY (id_paciente)
                REFERENCES pacientes(id_paciente)

        );

    """)

    conexion.commit()

    print("[OK] Tablas creadas correctamente.")


# ==================================================
# REGISTRO DE MEDICOS
# ==================================================

def registrar_medicos(conexion):

    medicos = [

        (
            "MED-001",
            "Dr. Alejandro Hernandez",
            "Medicina general",
            "Medgest2026#1"
        ),

        (
            "MED-002",
            "Dra. Valeria Martinez",
            "Medicina interna",
            "Medgest2026#2"
        ),

        (
            "MED-003",
            "Dr. Daniel Ramirez",
            "Cardiologia",
            "Medgest2026#3"
        )

    ]

    for identificador, nombre, especialidad, password in medicos:

        existente = conexion.execute(

            """
            SELECT id_medico
            FROM medicos
            WHERE id_medico = ?
            """,

            (identificador,)

        ).fetchone()

        if existente:

            print(
                f"[INFO] {identificador} ya existe."
            )

            continue

        salt, password_hash = generar_hash(password)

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

        print(
            f"[OK] Medico registrado: {nombre}"
        )

    conexion.commit()


# ==================================================
# REGISTRO DE PACIENTES FICTICIOS
# ==================================================

def registrar_pacientes(conexion):

    pacientes = [

        (
            "PAC-001",
            "Carlos Mendoza Lopez",
            45,
            "Masculino",
            "O+",
            "SIM-001",
            "Revision por hipertension",
            "Antecedente de hipertension arterial",
            "Ninguna registrada",
            "Seguimiento medico simulado"
        ),

        (
            "PAC-002",
            "Maria Gonzalez Ruiz",
            32,
            "Femenino",
            "A+",
            "SIM-002",
            "Consulta general",
            "Sin antecedentes relevantes registrados",
            "Penicilina",
            "Sin tratamiento registrado"
        ),

        (
            "PAC-003",
            "Jose Ramirez Torres",
            58,
            "Masculino",
            "B+",
            "SIM-003",
            "Seguimiento de diabetes tipo 2",
            "Diabetes tipo 2",
            "Ninguna registrada",
            "Seguimiento medico simulado"
        ),

        (
            "PAC-004",
            "Ana Martinez Flores",
            27,
            "Femenino",
            "O-",
            "SIM-004",
            "Dolor de cabeza recurrente",
            "Antecedentes de migrana",
            "Ninguna registrada",
            "Pendiente de valoracion"
        ),

        (
            "PAC-005",
            "Roberto Sanchez Diaz",
            62,
            "Masculino",
            "A-",
            "SIM-005",
            "Revision cardiologica",
            "Antecedente de hipertension",
            "Ninguna registrada",
            "Seguimiento cardiologico simulado"
        ),

        (
            "PAC-006",
            "Sofia Hernandez Cruz",
            24,
            "Femenino",
            "AB+",
            "SIM-006",
            "Revision general",
            "Sin antecedentes relevantes registrados",
            "Ninguna registrada",
            "Sin tratamiento registrado"
        ),

        (
            "PAC-007",
            "Miguel Garcia Romero",
            39,
            "Masculino",
            "O+",
            "SIM-007",
            "Dolor lumbar",
            "Molestias lumbares recurrentes",
            "Ninguna registrada",
            "Pendiente de valoracion"
        ),

        (
            "PAC-008",
            "Laura Perez Morales",
            48,
            "Femenino",
            "B-",
            "SIM-008",
            "Seguimiento de anemia",
            "Antecedente de anemia",
            "Ninguna registrada",
            "Seguimiento medico simulado"
        ),

        (
            "PAC-009",
            "Fernando Lopez Vargas",
            35,
            "Masculino",
            "A+",
            "SIM-009",
            "Dolor muscular",
            "Sin antecedentes relevantes registrados",
            "Ninguna registrada",
            "Pendiente de valoracion"
        ),

        (
            "PAC-010",
            "Daniela Torres Reyes",
            29,
            "Femenino",
            "O+",
            "SIM-010",
            "Revision preventiva",
            "Sin antecedentes relevantes registrados",
            "Ninguna registrada",
            "Sin tratamiento registrado"
        )

    ]

    fecha = datetime.now().isoformat(
        timespec="seconds"
    )

    for paciente in pacientes:

        cursor = conexion.execute(

            """
            INSERT OR IGNORE INTO pacientes (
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

            paciente + (fecha,)

        )

        if cursor.rowcount == 1:

            print(
                f"[OK] Paciente registrado: "
                f"{paciente[0]} - {paciente[1]}"
            )

        else:

            print(
                f"[INFO] {paciente[0]} ya existe."
            )

    conexion.commit()


# ==================================================
# REGISTRO DE SIGNOS VITALES SIMULADOS
# ==================================================

def registrar_signos_vitales(conexion):

    signos = [

        ("PAC-001", 82, "138/88", 36.5, 97, 84, 1.75),
        ("PAC-002", 74, "118/76", 36.6, 99, 62, 1.64),
        ("PAC-003", 80, "130/85", 36.7, 97, 79, 1.70),
        ("PAC-004", 88, "120/78", 36.8, 98, 58, 1.62),
        ("PAC-005", 78, "142/90", 36.4, 96, 86, 1.73),
        ("PAC-006", 72, "110/72", 36.5, 99, 55, 1.60),
        ("PAC-007", 85, "125/82", 36.7, 98, 80, 1.78),
        ("PAC-008", 92, "115/75", 36.6, 98, 65, 1.65),
        ("PAC-009", 76, "122/80", 36.5, 99, 77, 1.76),
        ("PAC-010", 70, "112/74", 36.4, 99, 60, 1.67)

    ]

    fecha = datetime.now().isoformat(
        timespec="seconds"
    )

    for registro in signos:

        existente = conexion.execute(

            """
            SELECT id_signos
            FROM signos_vitales
            WHERE id_paciente = ?
            LIMIT 1
            """,

            (registro[0],)

        ).fetchone()

        if existente:
            continue

        conexion.execute(

            """
            INSERT INTO signos_vitales (
                id_paciente,
                frecuencia_cardiaca,
                presion_arterial,
                temperatura,
                saturacion,
                peso,
                estatura,
                fecha
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,

            registro + (fecha,)

        )

        print(
            f"[OK] Signos vitales: {registro[0]}"
        )

    conexion.commit()


# ==================================================
# AUTENTICACION MEDICA
# ==================================================

def autenticar_medico(id_medico, contrasena):

    conexion = conectar()

    try:

        medico = conexion.execute(

            """
            SELECT *
            FROM medicos
            WHERE id_medico = ?
            AND activo = 1
            """,

            (id_medico.strip().upper(),)

        ).fetchone()

        if medico is None:
            return None

        valido = verificar_contrasena(
            contrasena,
            medico["salt"],
            medico["contrasena_hash"]
        )

        if not valido:
            return None

        return {

            "id_medico": medico["id_medico"],
            "nombre": medico["nombre"],
            "especialidad": medico["especialidad"]

        }

    finally:

        conexion.close()


# ==================================================
# PRUEBAS DE AUTENTICACION
# ==================================================

def probar_autenticacion():

    print("\n" + "=" * 60)
    print("PRUEBAS DE AUTENTICACION")
    print("=" * 60)

    pruebas = [

        (
            "MED-001",
            "Medgest2026#1",
            True
        ),

        (
            "MED-002",
            "Medgest2026#2",
            True
        ),

        (
            "MED-003",
            "Medgest2026#3",
            True
        ),

        (
            "MED-001",
            "incorrecta",
            False
        ),

        (
            "MED-999",
            "Medgest2026#1",
            False
        ),

        (
            "PAC-001",
            "Medgest2026#1",
            False
        )

    ]

    correctas = 0

    for usuario, password, esperado in pruebas:

        resultado = autenticar_medico(
            usuario,
            password
        )

        acceso = resultado is not None

        correcta = acceso == esperado

        if correcta:
            correctas += 1

        estado = "CORRECTO" if correcta else "ERROR"

        mensaje = (
            "ACCESO PERMITIDO"
            if acceso
            else "ACCESO DENEGADO"
        )

        print(
            f"{usuario} | "
            f"{mensaje:20s} | "
            f"{estado}"
        )

    print(
        f"\nPruebas superadas: "
        f"{correctas}/{len(pruebas)}"
    )


# ==================================================
# MOSTRAR RESUMEN DE LA BASE DE DATOS
# ==================================================

def mostrar_resumen(conexion):

    tablas = [

        "medicos",
        "pacientes",
        "signos_vitales",
        "consultas",
        "registros_gestuales",
        "historial_actividad"

    ]

    print("\n" + "=" * 60)
    print("RESUMEN DE LA BASE DE DATOS")
    print("=" * 60)

    for tabla in tablas:

        cantidad = conexion.execute(

            f"SELECT COUNT(*) FROM {tabla}"

        ).fetchone()[0]

        print(
            f"{tabla:25s}: {cantidad}"
        )

    print("\nPACIENTES DISPONIBLES")
    print("-" * 60)

    pacientes = conexion.execute(

        """
        SELECT id_paciente, nombre, edad
        FROM pacientes
        ORDER BY id_paciente
        """

    ).fetchall()

    for paciente in pacientes:

        print(

            f"{paciente['id_paciente']} | "

            f"{paciente['nombre']:28s} | "

            f"{paciente['edad']} anios"

        )

    integridad = conexion.execute(

        "PRAGMA integrity_check"

    ).fetchone()[0]

    errores_fk = conexion.execute(

        "PRAGMA foreign_key_check"

    ).fetchall()

    print("\nINTEGRIDAD DE LA BASE DE DATOS:")

    print(
        "Estado:",
        integridad
    )

    print(
        "Errores de relaciones:",
        len(errores_fk)
    )


# ==================================================
# PROGRAMA PRINCIPAL
# ==================================================

def main():

    print("=" * 60)
    print("MEDGEST AI V4")
    print("INICIALIZACION DE BASE DE DATOS")
    print("=" * 60)

    conexion = conectar()

    try:

        crear_tablas(conexion)

        print("\nREGISTRANDO MEDICOS...\n")

        registrar_medicos(conexion)

        print("\nREGISTRANDO PACIENTES...\n")

        registrar_pacientes(conexion)

        print("\nREGISTRANDO SIGNOS VITALES...\n")

        registrar_signos_vitales(conexion)

        mostrar_resumen(conexion)

    finally:

        conexion.close()

    probar_autenticacion()

    print("\n" + "=" * 60)
    print("PROCESO FINALIZADO")
    print("=" * 60)

    print("Base de datos:", RUTA_DB)

    print(
        "Los datos existentes se conservan."
    )

    print(
        "Sistema preparado para la siguiente fase."
    )


if __name__ == "__main__":

    main()