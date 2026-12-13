// main.rs — lanzador nativo de mako_ai escrito en Rust.
// Compila: cargo build --release  (dentro de launchers/rust)
// El binario arranca el backend Python y abre la interfaz en el navegador.

use std::net::TcpStream;
use std::process::{Command, Stdio};
use std::thread;
use std::time::Duration;

const URL: &str = "http://127.0.0.1:5000";

fn main() {
    // Arrancar el backend Python (run.py en la raíz del proyecto)
    let python = if cfg!(windows) { "python" } else { "python3" };
    let base_dir = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .parent() // launchers/
        .and_then(|p| p.parent()) // raíz del proyecto
        .expect("No se encontró la raíz del proyecto");

    let _hijo = Command::new(python)
        .arg("run.py")
        .current_dir(base_dir)
        .stdout(Stdio::inherit())
        .stderr(Stdio::inherit())
        .spawn()
        .expect("No se pudo iniciar Python. Instálalo y asegúrate de estar en el proyecto.");

    println!("[mako_ai] Backend iniciado, esperando servidor...");

    // Esperar a que el puerto 5000 responda
    for _ in 0..60 {
        if TcpStream::connect("127.0.0.1:5000").is_ok() {
            println!("[mako_ai] Servidor listo en {}", URL);
            abrir_navegador(URL);
            return;
        }
        thread::sleep(Duration::from_secs(1));
    }
    eprintln!("[mako_ai] El servidor no respondió a tiempo.");
}

fn abrir_navegador(url: &str) {
    let ok = if cfg!(target_os = "windows") {
        Command::new("cmd").args(["/C", "start", "", url]).spawn().is_ok()
    } else if cfg!(target_os = "macos") {
        Command::new("open").arg(url).spawn().is_ok()
    } else {
        Command::new("xdg-open").arg(url).spawn().is_ok()
    };
    if !ok {
        println!("[mako_ai] Abre manualmente: {}", url);
    }
}
