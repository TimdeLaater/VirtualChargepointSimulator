FROM python:3.13-slim
RUN pip install uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --no-dev --frozen
COPY backend/ ./backend/
COPY frontend/ ./frontend/
COPY main.py alembic.ini ./
EXPOSE 8000 8501
CMD ["sh", "-c", "uv run alembic upgrade head && uv run vcps-dev"]
