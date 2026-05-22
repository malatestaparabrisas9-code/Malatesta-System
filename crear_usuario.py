import sqlite3

conn = sqlite3.connect("malatesta.db")

cursor = conn.cursor()

usuario = input("Usuario: ")
password = input("Password: ")
rol = input("Rol: ")

cursor.execute("""
INSERT INTO usuarios(
usuario,
password,
rol
)
VALUES(?,?,?)
""",(usuario,password,rol))

conn.commit()

conn.close()

print("✅ Usuario creado")