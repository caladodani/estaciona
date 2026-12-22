# App "Estaciona-PT" — Python stdlib puro (sem dependencias a instalar).
FROM python:3.12-alpine

WORKDIR /app

# Codigo: api/ (servidor + logica), app/ (PWA), dados/ (geojson das zonas)
COPY api/ ./api/
COPY app/ ./app/

# Correr como user nao-root
RUN adduser -D -H appuser
USER appuser

ENV PORT=8000
EXPOSE 8000

# Healthcheck: app viva a servir o PWA em / (200)
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD wget -qO- http://127.0.0.1:8000/ > /dev/null || exit 1

# servidor.py escuta em 0.0.0.0:8000 e serve app/ + /zona
CMD ["python3", "api/servidor.py"]
