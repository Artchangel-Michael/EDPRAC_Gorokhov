FROM python:3.12-slim
RUN useradd --create-home --uid 10001 tenantdesk
WORKDIR /app
ENV TENANTDESK_DATA=/app/data/sample
COPY pyproject.toml ./
COPY src ./src
COPY data ./data
RUN pip install --no-cache-dir .
USER tenantdesk
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"
CMD ["tenantdesk", "serve", "--port", "8000"]
