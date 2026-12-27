"""
Production WSGI entrypoint for Milk Hub Backend (Gunicorn / Waitress / Zoho AppSail).
Usage:
    gunicorn --chdir backend wsgi:app --bind 0.0.0.0:${PORT:-5000} --workers 3 --threads 2 --timeout 120
"""
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)

from app import app  # noqa: E402, F401
