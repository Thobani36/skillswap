# SkillSwap as a normal Flet web server (Python runs on the server, not in the browser).
#   docker build -t skillswap .
#   docker run -p 8550:8550 -e SKILLSWAP_API_URL="https://<your-id>.mockapi.io/api/v1" skillswap
# Without SKILLSWAP_API_URL it uses a JSON file inside the container, which is wiped
# whenever the container restarts (free hosts restart often), so use mockapi.io online.
FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt "flet[web]==1.1.4"
COPY . .

ENV PYTHONUNBUFFERED=1 \
    FLET_FORCE_WEB_SERVER=true \
    FLET_SERVER_IP=0.0.0.0
EXPOSE 8550
# Hosts like Render tell the app which port to use in $PORT; default 8550.
CMD ["sh", "-c", "FLET_SERVER_PORT=${PORT:-8550} exec python main.py"]
