import sqlite3

# =====================================================
# CONEXION
# =====================================================

conn = sqlite3.connect("malatesta.db")

cursor = conn.cursor()

# =====================================================
# TABLA REMITOS
# =====================================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS remitos(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente TEXT,
    remito TEXT,
    fecha TEXT,
    venta REAL,
    costo REAL,
    ganancia REAL
)
""")

# =====================================================
# TABLA PRODUCTOS
# =====================================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS productos(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente TEXT,
    remito TEXT,
    codigo TEXT,
    descripcion TEXT,
    precio_lista REAL,
    precio_cliente REAL,
    costo REAL
)
""")

# =====================================================
# TABLA USUARIOS
# =====================================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS usuarios(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario TEXT UNIQUE,
    password TEXT,
    rol TEXT
)
""")

# =====================================================
# USUARIO ADMIN
# =====================================================

cursor.execute("""
INSERT OR IGNORE INTO usuarios(
usuario,
password,
rol
)
VALUES(
'admin',
'1234',
'admin'
)
""")

# =====================================================
# GUARDAR
# =====================================================

conn.commit()

conn.close()

print("✅ BASE DE DATOS CREADA")