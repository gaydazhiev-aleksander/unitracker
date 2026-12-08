#!/usr/bin/env bash
set -o errexit

celery -A config worker --beat --loglevel=info --concurrency=1 &
exec gunicorn config.wsgi:application