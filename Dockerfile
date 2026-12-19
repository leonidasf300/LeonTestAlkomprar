# App image: Streamlit UI and the aicomprar CLI. The sentiment comparison (torch) is left out on purpose:
# it is an offline analysis run on the host (uv sync installs it there by default).
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /uvx /bin/
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1
WORKDIR /app

# Dependencies first, so code changes do not reinstall them.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-default-groups --no-install-project

COPY aicomprar ./aicomprar
COPY config ./config
COPY sql ./sql
COPY scripts ./scripts
COPY .streamlit ./.streamlit
RUN uv sync --frozen --no-default-groups

EXPOSE 8501
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"
CMD ["streamlit", "run", "aicomprar/ui.py", "--server.address=0.0.0.0", "--server.port=8501"]
