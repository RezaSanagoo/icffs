"""Gunicorn configuration for the Django backend."""
import os

# The deployment runner loads this file without always passing an app URI.
# Setting wsgi_app prevents Gunicorn from falling back to the invalid ':application'.
wsgi_app = "config.wsgi:application"
chdir = "/app"
bind = "0.0.0.0:8000"

# Tunable from the environment; defaults suit a small container.
workers = int(os.environ.get("WEB_CONCURRENCY", 2))
threads = int(os.environ.get("GUNICORN_THREADS", 4))
timeout = 120
