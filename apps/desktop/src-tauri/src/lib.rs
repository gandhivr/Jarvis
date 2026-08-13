use std::path::PathBuf;
use std::process::{Child, Command};
use std::sync::Mutex;
use tauri::Manager;

struct ApiProcess(Mutex<Option<Child>>);

#[tauri::command]
fn get_api_key_path() -> String {
    let app_data = std::env::var("APPDATA").unwrap_or_else(|_| ".".into());
    format!("{}\\Jarvis\\.api_key", app_data)
}

#[tauri::command]
fn start_api_sidecar(app: tauri::AppHandle) -> Result<String, String> {
    let state = app.state::<ApiProcess>();
    let mut guard = state.0.lock().map_err(|e| e.to_string())?;
    if guard.is_some() {
        return Ok("already_running".into());
    }

    let api_dir = resolve_api_dir();
    let python = which_python(&api_dir);

    let child = Command::new(&python)
        .args(["-m", "uvicorn", "jarvis.main:app", "--host", "127.0.0.1", "--port", "8765"])
        .current_dir(&api_dir)
        .env("PYTHONPATH", api_dir.to_string_lossy().to_string())
        .spawn()
        .map_err(|e| format!("Failed to start API: {} (dir: {:?})", e, api_dir))?;

    *guard = Some(child);
    Ok("started".into())
}

#[tauri::command]
fn stop_api_sidecar(app: tauri::AppHandle) -> Result<(), String> {
    let state = app.state::<ApiProcess>();
    let mut guard = state.0.lock().map_err(|e| e.to_string())?;
    if let Some(mut child) = guard.take() {
        let _ = child.kill();
    }
    Ok(())
}

fn resolve_api_dir() -> PathBuf {
    if let Ok(manifest) = std::env::var("CARGO_MANIFEST_DIR") {
        let dev = PathBuf::from(&manifest)
            .join("..")
            .join("..")
            .join("..")
            .join("services")
            .join("api");
        if dev.exists() {
            return dev.canonicalize().unwrap_or(dev);
        }
    }
    PathBuf::from(".").join("services").join("api")
}

fn which_python(api_dir: &std::path::Path) -> String {
    let venv_path = if cfg!(windows) {
        api_dir.join(".venv").join("Scripts").join("python.exe")
    } else {
        api_dir.join(".venv").join("bin").join("python")
    };
    if venv_path.exists() {
        venv_path.to_string_lossy().into_owned()
    } else if Command::new("python").arg("--version").output().is_ok() {
        "python".into()
    } else {
        "py".into()
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .manage(ApiProcess(Mutex::new(None)))
        .setup(|app| {
            let _ = start_api_sidecar(app.handle().clone());
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            get_api_key_path,
            start_api_sidecar,
            stop_api_sidecar
        ])
        .run(tauri::generate_context!())
        .expect("error while running JARVIS");
}
