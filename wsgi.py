"""WSGI entrypoint for production servers (Gunicorn, Render, PythonAnywhere)."""

from app import app as application

app = application
