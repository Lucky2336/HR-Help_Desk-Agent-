FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY requirements.txt ./requirements.txt
RUN python -m pip install --upgrade pip \
    && python -m pip install --no-cache-dir --force-reinstall -r requirements.txt \
    && python -c "from uvicorn.main import main; import importlib.metadata as md; print('Verified Uvicorn', md.version('uvicorn'))"
COPY backend ./backend
COPY mcp_server ./mcp_server
COPY policies ./policies
COPY supabase ./supabase

EXPOSE 8000 8001
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
