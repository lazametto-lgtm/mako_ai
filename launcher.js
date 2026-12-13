// launcher.js — lanzador alternativo de mako_ai hecho en Node.js.
// Arranca el backend Python (run.py) y abre la interfaz en el navegador.
// Uso: node launcher.js

const { spawn } = require('child_process');
const http = require('http');
const path = require('path');

const URL = 'http://127.0.0.1:5000';
const BASE = path.resolve(__dirname, '..', '..');

function esperarServidor(intentos = 60) {
    http.get(`${URL}/`, () => {
        console.log('[mako_ai] Servidor listo en ' + URL);
        abrirNavegador(URL);
    }).on('error', () => {
        if (intentos > 0) setTimeout(() => esperarServidor(intentos - 1), 1000);
        else console.error('[mako_ai] El servidor no respondió a tiempo.');
    });
}

function abrirNavegador(url) {
    const cmd = process.platform === 'win32' ? 'cmd' : process.platform === 'darwin' ? 'open' : 'xdg-open';
    const args = process.platform === 'win32' ? ['/c', 'start', '', url] : [url];
    spawn(cmd, args, { detached: true }).unref();
}

const python = process.platform === 'win32' ? 'python' : 'python3';
const proc = spawn(python, ['run.py'], { cwd: BASE, stdio: 'inherit' });

proc.on('error', () => console.error('[mako_ai] No se encontró Python. Instálalo primero.'));
console.log('[mako_ai] Iniciando backend...');
esperarServidor();
