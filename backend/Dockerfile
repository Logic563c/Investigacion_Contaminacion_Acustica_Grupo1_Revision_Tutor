# Imagen del backend. REQUISITOS=requirements-dev.txt (desarrollo, incluye pytest) o requirements.txt (producción).
FROM python:3.12-slim
ARG REQUISITOS=requirements-dev.txt
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
COPY requirements.txt requirements-dev.txt ./
RUN pip install -r ${REQUISITOS}
COPY . .
RUN useradd --create-home --uid 1000 aplicacion && chown -R aplicacion /app
USER aplicacion
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-"]
