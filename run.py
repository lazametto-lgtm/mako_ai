"""
run.py — punto de entrada de mako_ai.

UNA SOLA VENTANA: usa pywebview para mostrar la interfaz web dentro de una
ventana de escritorio titulada "mako_ai" (sin Tkinter, sin navegador aparte).

Ejecutar:
    pip install -r requirements.txt
    python run.py
"""
import threading
import webbrowser

from mako import config, ollama, server

try:
    import webview  # pywebview: ventana nativa con el HTML dentro
except ImportError:
    webview = None


def iniciar_backend():
    """Arranca Ollama + modelo y luego el servidor Flask."""
    modelo = ollama.inicializar()
    server.set_modelo(modelo)

    def correr_flask():
        server.app.run(host=config.HOST, port=config.PUERTO, use_reloader=False)

    threading.Thread(target=correr_flask, daemon=True).start()


def main():
    threading.Thread(target=iniciar_backend, daemon=True).start()
    url = f"http://{config.HOST}:{config.PUERTO}"

    if webview:
        webview.create_window(config.TITULO, url, width=config.ANCHO, height=config.ALTO)
        webview.start()
    else:
        # Fallback: abre el navegador por defecto (instala pywebview para ventana nativa)
        print(f"[mako_ai] pywebview no instalado, abriendo navegador: {url}")
        webbrowser.open(url)
        try:
            while True:
                threading.Event().wait(3600)
        except KeyboardInterrupt:
            pass

    ollama.detener_servidor()


if __name__ == "__main__":
    main()
