# --- Stage 1: Build React Frontend ---
FROM node:20-alpine AS frontend-build
WORKDIR /app/frontend

COPY frontend/package*.json ./
RUN npm ci

COPY frontend/ ./
ENV VITE_API_URL=""
RUN npm run build

# --- Stage 2: FastAPI + Nginx Runtime ---
FROM python:3.12-slim
WORKDIR /app

# Install Nginx for serving frontend & proxying /api/
RUN apt-get update && apt-get install -y --no-install-recommends nginx \
    && rm -rf /var/lib/apt/lists/* \
    && rm -f /etc/nginx/sites-enabled/default

# Install Python backend dependencies
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

# Copy backend code & built frontend assets
COPY backend/ /app/backend/
COPY --from=frontend-build /app/frontend/dist /app/frontend_dist
COPY nginx.conf.template /etc/nginx/nginx.conf.template

# Enable RBAC login-protected Admin & Instructor studio out of the box (set to false to disable)
ENV ENABLE_ADMIN=true
ENV PORT=8080

EXPOSE 8080

CMD ["sh", "-c", "sed \"s/__PORT__/${PORT:-8080}/g\" /etc/nginx/nginx.conf.template > /etc/nginx/conf.d/default.conf && nginx && cd /app/backend && exec uvicorn main:app --host 127.0.0.1 --port 8000"]
