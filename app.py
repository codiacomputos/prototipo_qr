import os
import sqlite3
import qrcode
from flask import Flask, render_template, request, redirect, url_for
from flask import Flask, render_template, request, jsonify
from datetime import datetime

app = Flask(__name__)

# Carpeta donde guardamos los QR
QR_FOLDER = "static/qrcodes"
if not os.path.exists(QR_FOLDER):
    os.makedirs(QR_FOLDER)

# Base de datos SQLite
DB_FILE = "invitados.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS invitados (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo TEXT,
                    nombre TEXT,
                    telefono TEXT,
                    correo TEXT,
                    asistencia TEXT,
                    hora_entrada TEXT
                )''')
    conn.commit()
    conn.close()

init_db()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/registrar", methods=["POST"])
def registrar():
    nombre = request.form["nombre"]
    telefono = request.form["telefono"]
    correo = request.form["correo"]

    # Crear código interno
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM invitados")
    count = c.fetchone()[0] + 1
    codigo = f"EVT-{count:04d}"

    # Guardar en base de datos
    c.execute("INSERT INTO invitados (codigo, nombre, telefono, correo, asistencia) VALUES (?, ?, ?, ?, ?)",
              (codigo, nombre, telefono, correo, "No"))
    conn.commit()
    conn.close()

    # Generar QR
    qr_path = os.path.join(QR_FOLDER, f"{codigo}.png")
    qr_img = qrcode.make(codigo)
    qr_img.save(qr_path)

    return render_template("etiqueta.html", codigo=codigo, nombre=nombre, qr=f"{codigo}.png")

@app.route("/scan")
def scan():
    return render_template("scan.html")

@app.route("/validar", methods=["POST"])
def validar():
    codigo = request.form.get("codigo")

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT nombre, asistencia FROM invitados WHERE codigo=?", (codigo,))
    invitado = c.fetchone()

    if invitado:
        nombre, asistencia = invitado
        if asistencia == "No":
            c.execute("UPDATE invitados SET asistencia=?, hora_entrada=? WHERE codigo=?",
                      ("Sí", datetime.now().strftime("%Y-%m-%d %H:%M:%S"), codigo))
            conn.commit()
            conn.close()
            return f"{nombre} ✅ Entrada registrada"
        else:
            conn.close()
            return f"{nombre} ⚠️ Ya ingresó"
    else:
        conn.close()
        return "❌ Invitado no encontrado"

if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)


