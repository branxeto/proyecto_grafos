"""Hace importables los paquetes del repo (api, main, tests._main_original) al correr pytest."""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)


def pytest_configure(config):
    # Registro aquí y no en pyproject.toml: ese archivo está en .gitignore y lo regenera el
    # builder Python de Vercel.
    config.addinivalue_line(
        "markers",
        "perf: pruebas de rendimiento del planificador (lentas); excluir con -m 'not perf'",
    )
