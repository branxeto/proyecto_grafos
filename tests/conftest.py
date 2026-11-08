"""Hace importables los paquetes del repo (api, main, tests._main_original) al correr pytest."""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
