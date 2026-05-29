FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY requirements.txt pyproject.toml ./
COPY src ./src
COPY configs ./configs
COPY data ./data

RUN pip install --upgrade pip && pip install . && pip install uvicorn

RUN useradd -u 10001 -m -s /sbin/nologin bfsi
USER bfsi

EXPOSE 8100
ENV HOST=0.0.0.0 PORT=8100
ENTRYPOINT ["bfsi-serve"]
