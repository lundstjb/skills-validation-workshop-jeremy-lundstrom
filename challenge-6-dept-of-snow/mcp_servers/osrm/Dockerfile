FROM python:3.12-slim

WORKDIR /app
RUN pip install --no-cache-dir "mcp>=1.24,<2" "httpx>=0.28"
COPY mcp_servers ./mcp_servers
RUN useradd --create-home --uid 10001 appuser
USER appuser

ENV PORT=8080
EXPOSE 8080
CMD ["python", "-m", "mcp_servers.osrm.server"]
