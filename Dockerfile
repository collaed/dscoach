FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir --only-binary :all: \
    psycopg2-binary==2.9.13 argon2-cffi==25.1.0 argon2-cffi-bindings==26.2.0 cffi==2.1.1 pycparser==3.12
COPY lib/ /app/lib/
COPY src/ /app/src/
COPY static/ /app/static/
ENV PYTHONPATH=/app/lib:/app/src
RUN useradd --system --no-create-home app && mkdir -p /data/attachments && chown app /data/attachments
USER app
EXPOSE 8000
CMD ["python", "-u", "src/server.py"]
