"""Servidor Flask de mako_ai: sirve la interfaz y expone /chat y /execute."""
import ast
import contextlib
import io
import os

import requests
from flask import Flask, jsonify, render_template, request

from . import config, ollama

app = Flask(
    __name__,
    template_folder=config.FRONTEND_DIR,
    static_folder=config.FRONTEND_DIR,
    static_url_path="/static",
)
modelo_activo = None

SISTEMA = (
    "Eres el asistente virtual de Celuphone Rosario, mako_ai, un local de venta y "
    "reparación de celulares en Rosario, Argentina. Respondé en español "
    "argentino, con trato cordial (voseo). Conocimiento del negocio: "
    "- Servicios: cambio de módulo, batería, PIN de carga, liberación. "
    "- Precios de referencia: módulo iPhone 11 $..., batería Samsung $..., silla gamer cl-001"
    "- Horario: Lun a Vie 9-19, Sáb 9-13. Dirección: Santa Fe 4245, Rosario. "
    "- No aceptás devoluciones de repuestos instalados. "
    "Si preguntan algo que no está en tu conocimiento, ofrecé derivar al "
    "WhatsApp del local (54 341 XXX-XXXX) y no inventes precios."
)


@app.route("/")
def index():
    return render_template(
        "index.html",
        titulo=config.TITULO,
        modelo=modelo_activo or "iniciando...",
    )


@app.route("/chat", methods=["POST"])
def chat():
    global modelo_activo
    if not modelo_activo:
        return jsonify({"response": "Ollama aún se está iniciando, espera unos segundos."}), 503

    data = request.get_json(silent=True) or {}
    mensaje = str(data.get("message", "")).strip()
    if not mensaje:
        return jsonify({"response": "Escribe un mensaje."}), 400
    if len(mensaje) > 10000:
        return jsonify({"response": "Mensaje demasiado largo."}), 413

    try:
        respuesta = ollama.generar(modelo_activo, mensaje, SISTEMA)
    except requests.RequestException as e:
        return jsonify({"response": f"Error de conexión con Ollama: {e}"}), 500

    # Extraer el primer bloque de código ```python si existe
    codigo = ""
    if "```python" in respuesta:
        codigo = respuesta.split("```python")[1].split("```")[0].strip()
    elif respuesta.count("```") >= 2:
        codigo = respuesta.split("```")[1].strip()

    return jsonify({"response": respuesta, "codigo": codigo, "modelo": modelo_activo})


@app.route("/execute", methods=["POST"])
def execute():
    data = request.get_json(silent=True) or {}
    code = data.get("code", "")
    if not isinstance(code, str) or not code:
        return jsonify({"error": "Código inválido"}), 400
    if len(code) > 50000:
        return jsonify({"error": "Código demasiado largo"}), 413

    # Sandbox básico: sin imports, sin eval/exec, sin atributos privados
    prohibidos = {"open", "__import__", "eval", "exec", "compile"}
    try:
        tree = ast.parse(code)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                return jsonify({"error": "Importaciones deshabilitadas"}), 400
            if isinstance(node, ast.Name) and node.id in prohibidos:
                return jsonify({"error": f"Nombre no permitido: {node.id}"}), 400
            if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
                return jsonify({"error": "Acceso privado no permitido"}), 400
    except SyntaxError as e:
        return jsonify({"error": f"Error de sintaxis: {e.msg}"}), 400

    salida = io.StringIO()
    try:
        with contextlib.redirect_stdout(salida), contextlib.redirect_stderr(salida):
            seguro = {
                "__builtins__": {
                    "print": print, "len": len, "range": range, "enumerate": enumerate,
                    "zip": zip, "map": map, "filter": filter, "sum": sum, "min": min,
                    "max": max, "abs": abs, "round": round, "str": str, "int": int,
                    "float": float, "list": list, "dict": dict, "tuple": tuple,
                    "set": set, "bool": bool, "sorted": sorted, "reversed": reversed,
                }
            }
            exec(compile(tree, "<mako_ai>", "exec"), seguro, {})
        resultado = salida.getvalue()
        return jsonify({"output": resultado or "Código ejecutado (sin salida)", "error": None})
    except Exception as e:
        return jsonify({"output": salida.getvalue(), "error": str(e)})


def set_modelo(m):
    global modelo_activo
    modelo_activo = m
