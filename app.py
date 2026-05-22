# =====================================================
# MALATESTA PARABRISAS WEB v2.0
# By Albert Miguel Bello Diaz
# =====================================================
from flask import Flask, render_template, request, redirect, send_file, session
import sqlite3
import pandas as pd
from datetime import datetime
import os
import json
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
from reportlab.lib import colors

# =====================================================
# CONFIG
# =====================================================

app = Flask(__name__)
app.secret_key = "malatesta_secret"
@app.route("/login", methods=["GET","POST"])
def login():

    if request.method == "POST":

        usuario = request.form["usuario"]
        password = request.form["password"]

        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()

        cursor.execute("""
        SELECT * FROM usuarios
        WHERE usuario=? AND password=?
        """,(usuario,password))

        user = cursor.fetchone()

        conn.close()

        if user:

            session["usuario"] = usuario
            session["rol"] = user[3]

            return redirect("/")

    return render_template("login.html")

DATABASE = "database.db"
UPLOAD_FOLDER = "uploads"
CONFIG_FILE = "config_planilla.json"

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# =====================================================
# SQLITE
# =====================================================

def conectar():
    return sqlite3.connect(DATABASE)

def crear_db():

    conn = conectar()
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario TEXT,
    password TEXT,
    rol TEXT
)
""")

cursor.execute("""
INSERT INTO usuarios (usuario,password,rol)
VALUES ('admin','1234','admin')
""")

conn.commit()
conn.close()

    # REMITOS

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS remitos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cliente TEXT,
        remito TEXT,
        fecha TEXT,
        venta REAL,
        costo REAL,
        ganancia REAL
    )
    """)

    # PRODUCTOS

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS productos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cliente TEXT,
        remito TEXT,
        codigo TEXT,
        descripcion TEXT,
        precio_lista REAL,
        precio_cliente REAL
    )
    """)

    conn.commit()
    conn.close()

crear_db()

# =====================================================
# HELPERS
# =====================================================

def pesos(numero):

    try:
        return "$ {:,.2f}".format(float(numero))\
            .replace(",", "X")\
            .replace(".", ",")\
            .replace("X", ".")
    except:
        return "$ 0,00"

# =====================================================
# PLANILLA
# =====================================================

def guardar_ruta_planilla(ruta):

    with open(CONFIG_FILE, "w") as f:
        json.dump({
            "ruta_planilla": ruta
        }, f)

def leer_ruta_planilla():

    if not os.path.exists(CONFIG_FILE):
        return None

    try:
        with open(CONFIG_FILE) as f:
            return json.load(f).get("ruta_planilla")
    except:
        return None

def obtener_clientes_planilla():

    ruta = leer_ruta_planilla()

    if not ruta:
        return []

    try:

        excel = pd.ExcelFile(ruta)

        hojas = []

        for h in excel.sheet_names:

            if h not in [
                "HOJA MODELO",
                "HOJA MODELO ",
                "ROSARIO",
                "REMITOS ROSARIO",
                "Hoja1",
                "Hoja2",
                "Hoja3"
            ]:
                hojas.append(h)

        return hojas

    except:
        return []

# =====================================================
# HOME
# =====================================================
@app.route("/")
def index():

    # =====================================================
    # LOGIN OBLIGATORIO
    # =====================================================

    if "usuario" not in session:
        return redirect("/login")

    buscar = request.args.get("buscar", "")

    conn = conectar()

    if buscar:

        query = """
        SELECT *
        FROM remitos
        WHERE cliente LIKE ?
        OR remito LIKE ?
        ORDER BY id DESC
        """

        remitos = pd.read_sql(
            query,
            conn,
            params=(
                f"%{buscar}%",
                f"%{buscar}%"
            )
        )

    else:

        remitos = pd.read_sql("""
        SELECT *
        FROM remitos
        ORDER BY id DESC
        """, conn)

    ventas = remitos["venta"].sum() if not remitos.empty else 0
    costos = remitos["costo"].sum() if not remitos.empty else 0
    ganancias = remitos["ganancia"].sum() if not remitos.empty else 0

    conn.close()

    return render_template(
        "index.html",
        remitos=remitos.values.tolist(),
        ventas=pesos(ventas),
        costos=pesos(costos),
        ganancias=pesos(ganancias),
        clientes=obtener_clientes_planilla(),
        pesos=pesos,
        buscar=buscar,
        datetime=datetime
    )

    conn = conectar()

    if buscar:

        query = """
        SELECT *
        FROM remitos
        WHERE cliente LIKE ?
        OR remito LIKE ?
        ORDER BY id DESC
        """

        remitos = pd.read_sql(
            query,
            conn,
            params=(
                f"%{buscar}%",
                f"%{buscar}%"
            )
        )

    else:

        remitos = pd.read_sql("""
        SELECT *
        FROM remitos
        ORDER BY id DESC
        """, conn)

    ventas = remitos["venta"].sum() if not remitos.empty else 0
    costos = remitos["costo"].sum() if not remitos.empty else 0
    ganancias = remitos["ganancia"].sum() if not remitos.empty else 0

    conn.close()

    return render_template(
    "index.html",
    remitos=remitos.values.tolist(),
    ventas=pesos(ventas),
    costos=pesos(costos),
    ganancias=pesos(ganancias),
    clientes=obtener_clientes_planilla(),
    pesos=pesos,
    buscar=buscar,
    datetime=datetime
)

# =====================================================
# SUBIR PLANILLA
# =====================================================

@app.route("/subir_planilla", methods=["POST"])
def subir_planilla():

    archivo = request.files["planilla"]

    if archivo:

        ruta = os.path.join(
            UPLOAD_FOLDER,
            archivo.filename
        )

        archivo.save(ruta)

        guardar_ruta_planilla(ruta)

    return redirect("/")

# =====================================================
# IMPORTAR REMITOS
# =====================================================

@app.route("/importar", methods=["POST"])
def importar():

    cliente = request.form["cliente"]

    archivos = request.files.getlist("archivo")

    conn = conectar()
    cursor = conn.cursor()

    for archivo in archivos:

        if archivo.filename == "":
            continue

        ruta = os.path.join(
            UPLOAD_FOLDER,
            archivo.filename
        )

        archivo.save(ruta)

        try:

            hoja1 = pd.read_excel(
                ruta,
                sheet_name=0,
                header=None
            )

            hoja_costos = pd.read_excel(
                ruta,
                sheet_name="COSTOS",
                header=None
            )

            nombre = archivo.filename.replace(".xlsx", "")
            partes = nombre.split()

            remito = str(partes[-2])
            fecha = partes[-1] + "-2026"

            venta = round(
                float(hoja1.iloc[48, 8]),
                2
            )

            costo = round(
                float(hoja_costos.iloc[45, 8]),
                2
            )

            ganancia = round(
                venta - costo,
                2
            )

            # DUPLICADO

            cursor.execute("""
            SELECT *
            FROM remitos
            WHERE remito=?
            """, (remito,))

            existe = cursor.fetchone()

            if existe:
                continue

            # INSERTAR REMITO

            cursor.execute("""
            INSERT INTO remitos
            (
                cliente,
                remito,
                fecha,
                venta,
                costo,
                ganancia
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """, (
                cliente,
                remito,
                fecha,
                venta,
                costo,
                ganancia
            ))

            # PRODUCTOS

            for fila in range(13, 28):

                codigo = hoja1.iloc[fila, 3]
                descripcion = hoja1.iloc[fila, 4]
                precio_lista = hoja1.iloc[fila, 5]
                precio_cliente = hoja1.iloc[fila, 7]

                if pd.isna(codigo):
                    continue

                cursor.execute("""
                INSERT INTO productos
                (
                    cliente,
                    remito,
                    codigo,
                    descripcion,
                    precio_lista,
                    precio_cliente
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    cliente,
                    remito,
                    str(codigo),
                    str(descripcion),
                    float(precio_lista),
                    float(precio_cliente)
                ))

        except Exception as e:
            print("ERROR:", e)

    conn.commit()
    conn.close()

    return redirect("/")

# =====================================================
# DETALLE REMITO
# =====================================================

@app.route("/detalle/<remito>")
def detalle(remito):

    conn = conectar()

    productos = pd.read_sql("""
    SELECT *
    FROM productos
    WHERE remito=?
    """, conn, params=(remito,))

    conn.close()

    return render_template(
        "detalle.html",
        productos=productos.values.tolist(),
        remito=remito,
        pesos=pesos
    )

# =====================================================
# ELIMINAR
# =====================================================

@app.route("/eliminar/<id>")
def eliminar(id):

    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT remito
    FROM remitos
    WHERE id=?
    """, (id,))

    r = cursor.fetchone()

    if r:

        remito = r[0]

        cursor.execute("""
        DELETE FROM productos
        WHERE remito=?
        """, (remito,))

    cursor.execute("""
    DELETE FROM remitos
    WHERE id=?
    """, (id,))

    conn.commit()
    conn.close()

    return redirect("/")

# =====================================================
# RESUMEN CLIENTES
# =====================================================

@app.route("/resumen")
def resumen():

    conn = conectar()

    resumen = pd.read_sql("""
    SELECT
        cliente,
        COUNT(remito) as cantidad,
        SUM(venta) as venta,
        SUM(costo) as costo,
        SUM(ganancia) as ganancia
    FROM remitos
    GROUP BY cliente
    ORDER BY venta DESC
    """, conn)

    conn.close()

    return render_template(
        "resumen.html",
        resumen=resumen.values.tolist(),
        pesos=pesos
    )

# =====================================================
# EXPORTAR EXCEL
# =====================================================

@app.route("/exportar_excel")
def exportar_excel():

    conn = conectar()

    remitos = pd.read_sql(
        "SELECT * FROM remitos",
        conn
    )

    productos = pd.read_sql(
        "SELECT * FROM productos",
        conn
    )

    conn.close()

    archivo = "reporte.xlsx"

    with pd.ExcelWriter(archivo) as writer:

        remitos.to_excel(
            writer,
            sheet_name="Remitos",
            index=False
        )

        productos.to_excel(
            writer,
            sheet_name="Productos",
            index=False
        )

    return send_file(
        archivo,
        as_attachment=True
    )

# =====================================================
# EXPORTAR PDF
# =====================================================

@app.route("/exportar_pdf")
def exportar_pdf():

    conn = conectar()

    remitos = pd.read_sql("""
    SELECT *
    FROM remitos
    """, conn)

    conn.close()

    archivo = "reporte.pdf"

    doc = SimpleDocTemplate(
        archivo,
        pagesize=A4
    )

    data = [[
        "Cliente",
        "Remito",
        "Fecha",
        "Venta",
        "Costo",
        "Ganancia"
    ]]

    for _, r in remitos.iterrows():

        data.append([
            r["cliente"],
            r["remito"],
            r["fecha"],
            pesos(r["venta"]),
            pesos(r["costo"]),
            pesos(r["ganancia"])
        ])

    tabla = Table(data)

    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.grey),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("GRID", (0,0), (-1,-1), 1, colors.black),
    ]))

    elementos = [tabla]

    doc.build(elementos)

    return send_file(
        archivo,
        as_attachment=True
    )
# =====================================================
# LOGOUT
# =====================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")
# =====================================================
# MAIN
# =====================================================

if __name__ == "__main__":
    app.run()
