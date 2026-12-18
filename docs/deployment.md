# LaravelPy Deployment Guide

## Overview

This guide covers deploying LaravelPy applications to production environments.

## Production Checklist

Before deploying, ensure:

- [ ] `APP_ENV=production` in `.env`
- [ ] `APP_DEBUG=false` in `.env`
- [ ] Strong `APP_KEY` generated
- [ ] Database configured and migrated
- [ ] Cache configuration optimized
- [ ] Queue workers configured
- [ ] SSL/TLS certificates ready
- [ ] Static file serving configured
- [ ] Health checks implemented
- [ ] Logging configured
- [ ] Monitoring/alerting set up

## Environment Configuration

### Production `.env`

```env
APP_NAME=LaravelPy
APP_ENV=production
APP_KEY=base64:your-32-char-key-here
APP_DEBUG=false
APP_URL=https://yourdomain.com

LOG_CHANNEL=stack
LOG_LEVEL=error

DB_CONNECTION=pgsql
DB_HOST=127.0.0.1
DB_PORT=5432
DB_DATABASE=laravelpy
DB_USERNAME=laravelpy
DB_PASSWORD=secure-password

CACHE_DRIVER=redis
CACHE_PREFIX=laravelpy_

SESSION_DRIVER=redis
SESSION_LIFETIME=120
SESSION_SECURE_COOKIE=true

QUEUE_CONNECTION=redis

REDIS_HOST=127.0.0.1
REDIS_PASSWORD=secure-redis-password
REDIS_PORT=6379

MAIL_MAILER=smtp
MAIL_HOST=smtp.mailgun.org
MAIL_PORT=587
MAIL_USERNAME=your-username
MAIL_PASSWORD=your-password
MAIL_ENCRYPTION=tls
MAIL_FROM_ADDRESS=noreply@yourdomain.com
MAIL_FROM_NAME="${APP_NAME}"

BROADCAST_DRIVER=redis
```

## ASGI Server Setup

### Uvicorn (Recommended)

```bash
# Install
pip install uvicorn gunicorn

# Run with Gunicorn (production)
gunicorn -k uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8000 \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --timeout 120 \
    --keep-alive 5 \
    --max-requests 1000 \
    --max-requests-jitter 50 \
    --access-logfile - \
    --error-logfile - \
    bootstrap.app:application

# Or directly with Uvicorn (development/simple)
uvicorn bootstrap.app:application --host 0.0.0.0 --port 8000 --workers 4
```

### Hypercorn (Alternative)

```bash
pip install hypercorn
hypercorn bootstrap.app:application --bind 0.0.0.0:8000 --workers 4
```

## Reverse Proxy Configuration

### Nginx (Recommended)

```nginx
# /etc/nginx/sites-available/laravelpy
server {
    listen 80;
    listen [::]:80;
    server_name yourdomain.com www.yourdomain.com;
    
    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;

    # SSL Certificates (use Let's Encrypt or your CA)
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    
    # SSL Security
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    # Security Headers
    add_header X-Frame-Options "SAMEORIGIN";
    add_header X-Content-Type-Options "nosniff";
    add_header X-XSS-Protection "1; mode=block";
    add_header Referrer-Policy "strict-origin-when-cross-origin";
    add_header Content-Security-Policy "default-src 'self' https: data: 'unsafe-inline' 'unsafe-eval';";

    root /var/www/laravelpy/public;
    index index.php index.html;

    # Gzip Compression
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css text/xml text/javascript application/javascript application/xml+rss application/json;

    # Static Files
    location / {
        try_files $uri $uri/ @laravelpy;
        
        # Cache static assets
        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2)$ {
            expires 1y;
            add_header Cache-Control "public, immutable";
            access_log off;
        }
    }

    # Proxy to ASGI server
    location @laravelpy {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-Port $server_port;
        
        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
        
        # Buffering
        proxy_buffering on;
        proxy_buffer_size 128k;
        proxy_buffers 4 256k;
        proxy_busy_buffers_size 256k;
    }

    # Deny access to sensitive files
    location ~ /\.(env|git|htaccess) {
        deny all;
    }
    
    location ~ /\. {
        deny all;
    }
}
```

### Apache (Alternative)

```apache
<VirtualHost *:80>
    ServerName yourdomain.com
    Redirect permanent / https://yourdomain.com/
</VirtualHost>

<VirtualHost *:443>
    ServerName yourdomain.com
    DocumentRoot /var/www/laravelpy/public
    
    SSLEngine on
    SSLCertificateFile /etc/letsencrypt/live/yourdomain.com/fullchain.pem
    SSLCertificateKeyFile /etc/letsencrypt/live/yourdomain.com/privkey.pem
    
    <Directory /var/www/laravelpy/public>
        Options -Indexes +FollowSymLinks
        AllowOverride All
        Require all granted
    </Directory>
    
    # Proxy to ASGI
    ProxyPreserveHost On
    ProxyPass / http://127.0.0.1:8000/
    ProxyPassReverse / http://127.0.0.1:8000/
    
    # WebSocket
    RewriteEngine On
    RewriteCond %{HTTP:Upgrade} websocket [NC]
    RewriteCond %{HTTP:Connection} upgrade [NC]
    RewriteRule ^/?(.*) ws://127.0.0.1:8000/$1 [P,L]
</VirtualHost>
```

## Process Management

### Systemd Service

```ini
# /etc/systemd/system/laravelpy.service
[Unit]
Description=LaravelPy Application
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/var/www/laravelpy
Environment="PATH=/var/www/laravelpy/venv/bin"
ExecStart=/var/www/laravelpy/venv/bin/gunicorn \
    -k uvicorn.workers.UvicornWorker \
    --bind 127.0.0.1:8000 \
    --workers 4 \
    --timeout 120 \
    --keep-alive 5 \
    --max-requests 1000 \
    --max-requests-jitter 50 \
    --access-logfile /var/log/laravelpy/access.log \
    --error-logfile /var/log/laravelpy/error.log \
    bootstrap.app:application
ExecReload=/bin/kill -s HUP $MAINPID
KillMode=mixed
TimeoutStopSec=5
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start
sudo systemctl daemon-reload
sudo systemctl enable laravelpy
sudo systemctl start laravelpy
sudo systemctl status laravelpy
```

### Supervisor (Alternative)

```ini
# /etc/supervisor/conf.d/laravelpy.conf
[program:laravelpy]
command=/var/www/laravelpy/venv/bin/gunicorn -k uvicorn.workers.UvicornWorker --bind 127.0.0.1:8000 --workers 4 bootstrap.app:application
directory=/var/www/laravelpy
user=www-data
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/laravelpy/access.log
stderr_logfile=/var/log/laravelpy/error.log
environment=PATH="/var/www/laravelpy/venv/bin"
```

## Queue Workers

### Systemd Service for Queue Workers

```ini
# /etc/systemd/system/laravelpy-queue@.service
[Unit]
Description=LaravelPy Queue Worker %i
After=network.target

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/var/www/laravelpy
Environment="PATH=/var/www/laravelpy/venv/bin"
ExecStart=/var/www/laravelpy/venv/bin/python -m laravelpy_cli queue:work --queue=default --timeout=60 --sleep=3
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
# Start multiple workers
sudo systemctl enable laravelpy-queue@1
sudo systemctl start laravelpy-queue@1
sudo systemctl enable laravelpy-queue@2
sudo systemctl start laravelpy-queue@2
```

## Scheduler

### Systemd Timer for Scheduler

```ini
# /etc/systemd/system/laravelpy-scheduler.service
[Unit]
Description=LaravelPy Scheduler
After=network.target

[Service]
Type=oneshot
User=www-data
Group=www-data
WorkingDirectory=/var/www/laravelpy
Environment="PATH=/var/www/laravelpy/venv/bin"
ExecStart=/var/www/laravelpy/venv/bin/python -m laravelpy_cli schedule:run

[Install]
WantedBy=multi-user.target
```

```ini
# /etc/systemd/system/laravelpy-scheduler.timer
[Unit]
Description=Run LaravelPy Scheduler every minute

[Timer]
OnBootSec=1min
OnUnitActiveSec=1min
Persistent=true

[Install]
WantedBy=timers.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable laravelpy-scheduler.timer
sudo systemctl start laravelpy-scheduler.timer
```

## Docker Deployment

### Dockerfile

```dockerfile
# Dockerfile
FROM python:3.12-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Install Python dependencies
COPY pyproject.toml poetry.lock* ./
RUN pip install --no-cache-dir poetry && \
    poetry config virtualenvs.create false && \
    poetry install --no-dev --no-interaction --no-ansi

# Copy application
COPY . .

# Create non-root user
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app
USER appuser

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run application
CMD ["gunicorn", "-k", "uvicorn.workers.UvicornWorker", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "4", \
     "--timeout", "120", \
     "--keep-alive", "5", \
     "--max-requests", "1000", \
     "--max-requests-jitter", "50", \
     "bootstrap.app:application"]
```

### Docker Compose

```yaml
# docker-compose.yml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - APP_ENV=production
      - DB_CONNECTION=pgsql
      - DB_HOST=db
      - DB_DATABASE=laravelpy
      - DB_USERNAME=laravelpy
      - DB_PASSWORD=${DB_PASSWORD}
      - REDIS_HOST=redis
      - CACHE_DRIVER=redis
      - SESSION_DRIVER=redis
      - QUEUE_CONNECTION=redis
    depends_on:
      - db
      - redis
    volumes:
      - ./storage:/app/storage
    restart: unless-stopped

  queue:
    build: .
    command: python -m laravelpy_cli queue:work --queue=default --timeout=60
    environment:
      - APP_ENV=production
      - DB_CONNECTION=pgsql
      - DB_HOST=db
      - DB_DATABASE=laravelpy
      - DB_USERNAME=laravelpy
      - DB_PASSWORD=${DB_PASSWORD}
      - REDIS_HOST=redis
      - QUEUE_CONNECTION=redis
    depends_on:
      - db
      - redis
    volumes:
      - ./storage:/app/storage
    restart: unless-stopped
    deploy:
      replicas: 2

  scheduler:
    build: .
    command: python -m laravelpy_cli schedule:work
    environment:
      - APP_ENV=production
      - DB_CONNECTION=pgsql
      - DB_HOST=db
      - DB_DATABASE=laravelpy
      - DB_USERNAME=laravelpy
      - DB_PASSWORD=${DB_PASSWORD}
      - REDIS_HOST=redis
    depends_on:
      - db
      - redis
    volumes:
      - ./storage:/app/storage
    restart: unless-stopped

  db:
    image: postgres:16
    environment:
      - POSTGRES_DB=laravelpy
      - POSTGRES_USER=laravelpy
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    command: redis-server --requirepass ${REDIS_PASSWORD}
    volumes:
      - redis_data:/data
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/letsencrypt:ro
    depends_on:
      - app
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
```

## SSL/TLS Certificates

### Let's Encrypt (Certbot)

```bash
# Install certbot
sudo apt-get install certbot python3-certbot-nginx

# Obtain certificate
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# Auto-renewal
sudo certbot renew --dry-run
# Add to crontab: 0 12 * * * /usr/bin/certbot renew --quiet
```

## Database Migrations

```bash
# Run migrations
laravelpy migrate --force

# Or in Docker
docker-compose run --rm app laravelpy migrate --force
```

## Cache Optimization

```bash
# Cache configuration
laravelpy config:cache

# Cache routes
laravelpy route:cache

# Cache views
laravelpy view:cache
```

## Health Checks

### Application Health Endpoint

```python
# routes/api.py
from laravelpy_core import Route

Route.get("/health", lambda: {"status": "healthy", "service": "laravelpy"})
Route.get("/health/ready", lambda: {"status": "ready", "database": "connected", "cache": "connected"})
```

### Docker Health Check

```dockerfile
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health/ready || exit 1
```

## Logging

### Production Logging Config

```python
# config/logging.py
import logging.config

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "()": "pythonjsonlogger.jsonlogger.JsonFormatter",
            "format": "%(asctime)s %(levelname)s %(name)s %(message)s",
        },
        "verbose": {
            "format": "{levelname} {asctime}s {module} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": "/var/log/laravelpy/app.log",
            "maxBytes": 10485760,  # 10MB
            "backupCount": 10,
            "formatter": "json",
        },
    },
    "root": {
        "handlers": ["console", "file"],
        "level": "INFO",
    },
    "loggers": {
        "laravelpy": {
            "handlers": ["console", "file"],
            "level": "INFO",
            "propagate": False,
        },
    },
}

logging.config.dictConfig(LOGGING)
```

## Monitoring

### Prometheus Metrics

```bash
pip install prometheus-client
```

```python
# Add to your app
from prometheus_client import Counter, Histogram, generate_latest

REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP Requests', ['method', 'endpoint', 'status'])
REQUEST_LATENCY = Histogram('http_request_duration_seconds', 'HTTP Request Latency', ['method', 'endpoint'])

# In middleware
@REQUEST_LATENCY.time()
def handle_request(request):
    ...
```

### Grafana Dashboards

Import LaravelPy dashboard (JSON available in docs/dashboards/)

## Backup Strategy

### Database Backup

```bash
#!/bin/bash
# backup.sh
DATE=$(date +%Y%m%d_%H%M%S)
pg_dump -h localhost -U laravelpy laravelpy | gzip > /backups/laravelpy_${DATE}.sql.gz

# Keep last 30 days
find /backups -name "laravelpy_*.sql.gz" -mtime +30 -delete
```

### Storage Backup

```bash
# Backup storage directory
tar -czf /backups/storage_${DATE}.tar.gz /var/www/laravelpy/storage
```

## Rollback Procedure

```bash
# 1. Deploy previous version
docker-compose pull
docker-compose up -d

# 2. Run migrations (if needed)
docker-compose run --rm app laravelpy migrate --force

# 3. Clear caches
docker-compose run --rm app laravelpy config:clear
docker-compose run --rm app laravelpy route:clear
docker-compose run --rm app laravelpy view:clear

# 4. Restart queue workers
docker-compose restart queue
```

## Security Hardening

- Use strong passwords for all services
- Enable firewall (ufw/iptables)
- Disable root SSH login
- Use SSH keys only
- Regular security updates
- Monitor logs for suspicious activity
- Implement rate limiting
- Use WAF (Cloudflare, ModSecurity)

---

For more details, see the [Architecture Document](architecture.md) and [Installation Guide](installation.md).