#!/usr/bin/env python3
"""
ExtractFlow - Production Data Extraction Platform Setup
======================================================

This script sets up the complete ExtractFlow system with all dependencies,
configuration, and production-ready features.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    print("✅ Python version check passed")

def install_dependencies():
    """Install required Python packages"""
    print("📦 Installing dependencies...")
    
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], 
                      check=True, capture_output=True)
        print("✅ Dependencies installed successfully")
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        sys.exit(1)

def setup_directories():
    """Create necessary directories"""
    directories = [
        'uploads',
        'templates',
        'exports',
        'logs',
        'static/css',
        'static/js',
        'static/img'
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✅ Created directory: {directory}")

def check_external_dependencies():
    """Check for external dependencies"""
    print("\n🔍 Checking external dependencies...")
    
    # Check for Tesseract
    try:
        subprocess.run(['tesseract', '--version'], check=True, capture_output=True)
        print("✅ Tesseract OCR is installed")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("⚠️  Tesseract OCR not found. Install for OCR functionality:")
        print("   Ubuntu/Debian: sudo apt-get install tesseract-ocr")
        print("   macOS: brew install tesseract")
        print("   Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki")
    
    # Check for Chrome/Chromium for Selenium
    try:
        subprocess.run(['google-chrome', '--version'], check=True, capture_output=True)
        print("✅ Google Chrome is installed")
    except (subprocess.CalledProcessError, FileNotFoundError):
        try:
            subprocess.run(['chromium-browser', '--version'], check=True, capture_output=True)
            print("✅ Chromium is installed")
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("⚠️  Chrome/Chromium not found. Install for web scraping:")
            print("   Ubuntu/Debian: sudo apt-get install chromium-browser")
            print("   macOS: brew install --cask google-chrome")
    
    # Check for Redis
    try:
        subprocess.run(['redis-server', '--version'], check=True, capture_output=True)
        print("✅ Redis is installed")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("⚠️  Redis not found. Install for background processing:")
        print("   Ubuntu/Debian: sudo apt-get install redis-server")
        print("   macOS: brew install redis")
        print("   Windows: Download from https://redis.io/download")

def create_config_file():
    """Create configuration file"""
    config_content = '''# ExtractFlow Configuration
# Copy this file to .env and modify values for production

# Security
SECRET_KEY=your-secret-key-here-change-in-production
JWT_SECRET_KEY=your-jwt-secret-key-here

# Database
DATABASE_URL=sqlite:///extractflow.db

# Redis (for background tasks)
REDIS_URL=redis://localhost:6379/0

# File Upload Settings
MAX_FILE_SIZE=52428800
UPLOAD_FOLDER=uploads

# Processing Settings
OCR_LANGUAGE=eng
WEB_SCRAPING_TIMEOUT=30
SELENIUM_WAIT_TIME=5

# API Settings
API_RATE_LIMIT=1000 per hour

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/extractflow.log
'''
    
    with open('.env.example', 'w') as f:
        f.write(config_content)
    print("✅ Created configuration file (.env.example)")

def create_startup_script():
    """Create startup script"""
    startup_script = '''#!/usr/bin/env python3
"""
ExtractFlow Startup Script
==========================

Run this script to start the ExtractFlow data extraction platform.
"""

import os
import sys
import subprocess
from pathlib import Path

def check_environment():
    """Check if environment is ready"""
    print("🔍 Checking environment...")
    
    # Check if .env file exists
    if not os.path.exists('.env'):
        print("⚠️  .env file not found. Copy .env.example to .env and configure")
        print("   cp .env.example .env")
        return False
    
    # Check if Redis is running
    try:
        import redis
        r = redis.Redis.from_url(os.environ.get('REDIS_URL', 'redis://localhost:6379/0'))
        r.ping()
        print("✅ Redis connection successful")
    except:
        print("❌ Redis not accessible. Start Redis server:")
        print("   redis-server")
        return False
    
    return True

def start_celery():
    """Start Celery worker"""
    print("🚀 Starting Celery worker...")
    celery_cmd = [
        sys.executable, '-m', 'celery',
        '-A', 'app.celery',
        'worker',
        '--loglevel=info',
        '--concurrency=4'
    ]
    
    try:
        subprocess.Popen(celery_cmd)
        print("✅ Celery worker started")
        return True
    except Exception as e:
        print(f"❌ Failed to start Celery: {e}")
        return False

def start_flask():
    """Start Flask application"""
    print("🌐 Starting Flask application...")
    
    from app import app
    
    print("🎯 ExtractFlow is ready!")
    print("📱 Web Interface: http://localhost:5000")
    print("🔌 API Endpoint: http://localhost:5000/api")
    print("📊 Health Check: http://localhost:5000/api/health")
    print()
    print("Press Ctrl+C to stop the server")
    print("=" * 50)
    
    app.run(host='0.0.0.0', port=5000, debug=False)

def main():
    print("🚀 ExtractFlow - Production Data Extraction Platform")
    print("=" * 60)
    
    if not check_environment():
        sys.exit(1)
    
    # Start Celery in background
    if not start_celery():
        print("⚠️  Continuing without background processing...")
    
    # Start Flask application
    start_flask()

if __name__ == "__main__":
    main()
'''
    
    with open('run.py', 'w') as f:
        f.write(startup_script)
    
    # Make it executable
    os.chmod('run.py', 0o755)
    print("✅ Created startup script (run.py)")

def create_demo_files():
    """Create demo files for testing"""
    # Demo text file
    demo_content = '''ExtractFlow Demo Document
========================

This is a demonstration document to showcase the capabilities of ExtractFlow.

Features Demonstrated:
- Text extraction from various document types
- Table recognition and extraction
- Metadata analysis
- Data transformation and export
- Batch processing capabilities

Sample Data Table:
Item,Category,Value,Date
Document 1,PDF,$1,250.00,2024-01-15
Invoice A,Finance,$850.50,2024-01-10
Report Q4,Business,$2,100.00,2024-01-05
Receipt 123,Expense,$45.99,2024-01-12
Contract X,Legal,$5,000.00,2024-01-08

Contact Information:
Email: demo@extractflow.com
Phone: +1 (555) 123-4567
Website: www.extractflow.com

Processing Instructions:
1. Upload document to ExtractFlow
2. Select extraction options
3. Start processing
4. Review results
5. Export data in desired format
'''
    
    with open('uploads/demo.txt', 'w') as f:
        f.write(demo_content)
    print("✅ Created demo file (uploads/demo.txt)")

def create_docker_files():
    """Create Docker configuration"""
    dockerfile = '''FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    gcc \\
    g++ \\
    curl \\
    wget \\
    tesseract-ocr \\
    tesseract-ocr-eng \\
    chromium-browser \\
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p uploads exports logs static/css static/js static/img

# Set environment variables
ENV PYTHONPATH=/app
ENV FLASK_APP=app.py
ENV FLASK_ENV=production

# Expose port
EXPOSE 5000

# Run the application
CMD ["python", "run.py"]
'''
    
    with open('Dockerfile', 'w') as f:
        f.write(dockerfile)
    print("✅ Created Dockerfile")
    
    # Docker Compose file
    compose_file = '''version: '3.8'

services:
  web:
    build: .
    ports:
      - "5000:5000"
    environment:
      - REDIS_URL=redis://redis:6379/0
      - DATABASE_URL=postgresql://extractflow:password@db:5432/extractflow
    depends_on:
      - redis
      - db
    volumes:
      - ./uploads:/app/uploads
      - ./exports:/app/exports
      - ./logs:/app/logs

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  db:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: extractflow
      POSTGRES_USER: extractflow
      POSTGRES_PASSWORD: password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  celery:
    build: .
    command: celery -A app.celery worker --loglevel=info --concurrency=4
    environment:
      - REDIS_URL=redis://redis:6379/0
      - DATABASE_URL=postgresql://extractflow:password@db:5432/extractflow
    depends_on:
      - redis
      - db
    volumes:
      - ./uploads:/app/uploads
      - ./exports:/app/exports
      - ./logs:/app/logs

volumes:
  redis_data:
  postgres_data:
'''
    
    with open('docker-compose.yml', 'w') as f:
        f.write(compose_file)
    print("✅ Created Docker Compose file")

def create_nginx_config():
    """Create Nginx configuration for production"""
    nginx_config = '''server {
    listen 80;
    server_name extractflow.com;
    
    client_max_body_size 50M;
    
    location / {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    location /static {
        alias /path/to/extractflow/static;
        expires 30d;
    }
    
    location /uploads {
        alias /path/to/extractflow/uploads;
        expires 7d;
    }
    
    location /exports {
        alias /path/to/extractflow/exports;
        expires 1d;
    }
}
'''
    
    with open('nginx.conf', 'w') as f:
        f.write(nginx_config)
    print("✅ Created Nginx configuration")

def print_usage_instructions():
    """Print usage instructions"""
    print("\n" + "="*70)
    print("🎉 EXTRACTFLOW - PRODUCTION DATA EXTRACTION PLATFORM")
    print("="*70)
    print()
    print("📁 Directory Structure:")
    print("├── app.py              # Main application")
    print("├── run.py              # Startup script")
    print("├── requirements.txt    # Python dependencies")
    print("├── setup.py            # Setup script")
    print("├── uploads/            # File uploads")
    print("├── templates/          # Web interface")
    print("├── exports/            # Exported data")
    print("├── logs/               # System logs")
    print("├── static/             # CSS, JS, images")
    print("├── Dockerfile          # Container configuration")
    print("├── docker-compose.yml  # Multi-service deployment")
    print("└── nginx.conf          # Production web server config")
    print()
    print("🚀 Quick Start:")
    print("1. Configure environment: cp .env.example .env")
    print("2. Edit .env file with your settings")
    print("3. Start Redis server: redis-server")
    print("4. Run the application: python run.py")
    print("5. Open browser: http://localhost:5000")
    print()
    print("🔌 API Usage:")
    print("POST /api/register      # Register new user")
    print("POST /api/login         # User login")
    print("POST /api/upload        # Upload file for extraction")
    print("POST /api/extract       # Extract from URL")
    print("GET  /api/jobs          # List extraction jobs")
    print("GET  /api/jobs/<id>     # Get job status")
    print("POST /api/export/<id>   # Export job data")
    print("GET  /api/health        # Health check")
    print()
    print("⚡ Features:")
    print("✅ PDF text and table extraction")
    print("✅ Email parsing and attachments")
    print("✅ Web scraping with Selenium")
    print("✅ OCR for scanned documents")
    print("✅ Multiple export formats (CSV, JSON, Excel, SQL, XML, Parquet)")
    print("✅ Background job processing")
    print("✅ User authentication and API keys")
    print("✅ Job tracking and monitoring")
    print("✅ REST API interface")
    print("✅ Web-based dashboard")
    print("✅ Docker deployment ready")
    print("✅ Production Nginx configuration")
    print()
    print("🐳 Docker Deployment:")
    print("docker-compose up -d")
    print()
    print("📚 Production Deployment:")
    print("1. Set up PostgreSQL database")
    print("2. Configure Redis for caching")
    print("3. Deploy with Docker or direct installation")
    print("4. Use Nginx as reverse proxy")
    print("5. Set up SSL certificates")
    print()

if __name__ == "__main__":
    print("🛠️  ExtractFlow - Production Setup")
    print("=" * 50)
    
    # Run setup steps
    check_python_version()
    install_dependencies()
    setup_directories()
    check_external_dependencies()
    create_config_file()
    create_startup_script()
    create_demo_files()
    create_docker_files()
    create_nginx_config()
    
    print_usage_instructions()