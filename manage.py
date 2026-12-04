#!/usr/bin/env python
"""Utilidad de línea de comandos de Django para tareas administrativas.

Proyecto: T2_API_Jacobo (TechGear)
Autor: Jacobo Paniagua
"""
import os
import sys


def main():
    """Ejecuta tareas administrativas de Django."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "techgear_web.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "No se pudo importar Django. Verifica que esté instalado y "
            "disponible en PYTHONPATH o activa tu entorno virtual."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
