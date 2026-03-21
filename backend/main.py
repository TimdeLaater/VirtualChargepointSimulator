import subprocess
import sys
import time


def run_backend():
    import uvicorn

    from backend.config import settings

    uvicorn.run(
        "backend.app:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
    )


def run_frontend():
    from backend.config import settings

    subprocess.run(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "frontend/app.py",
            "--server.port",
            str(settings.streamlit_port),
            "--server.headless",
            "true",
        ],
        check=True,
    )


def run_dev():
    from backend.config import settings

    backend_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.app:app",
         "--host", settings.api_host, "--port", str(settings.api_port), "--reload"],
    )
    frontend_proc = None
    try:
        frontend_proc = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "frontend/app.py",
             "--server.port", str(settings.streamlit_port), "--server.headless", "true"],
        )
        while True:
            if backend_proc.poll() is not None:
                break
            if frontend_proc.poll() is not None:
                break
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        backend_proc.terminate()
        backend_proc.wait()
        if frontend_proc is not None:
            frontend_proc.terminate()
            frontend_proc.wait()


if __name__ == "__main__":
    run_dev()
