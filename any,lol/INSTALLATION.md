# ExtractFlow Installation Guide

## 🚀 Quick Installation Options

### Option 1: Demo Version (30 seconds)
Perfect for immediate testing and evaluation:

```bash
git clone https://github.com/yourusername/extractflow.git
cd extractflow
python3 simple_app.py
# Open http://localhost:5000
```

### Option 2: Production Installation
Full-featured installation with all dependencies:

```bash
git clone https://github.com/yourusername/extractflow.git
cd extractflow
pip install -r requirements.txt
python3 app.py
```

### Option 3: Docker Installation
Containerized deployment for production:

```bash
git clone https://github.com/yourusername/extractflow.git
cd extractflow
docker-compose up -d
# Open http://localhost:5000
```

## 📋 System Requirements

### Minimum Requirements
- **Python**: 3.8 or higher
- **Memory**: 512MB RAM
- **Storage**: 100MB disk space
- **OS**: Linux, macOS, Windows

### Recommended Requirements
- **Python**: 3.9 or higher
- **Memory**: 2GB RAM
- **Storage**: 1GB disk space
- **Database**: PostgreSQL 13+ (optional)
- **Cache**: Redis 6+ (optional)

### Optional Dependencies
- **Tesseract**: OCR support
- **Chrome/Chromium**: Selenium web scraping
- **PostgreSQL**: Production database
- **Redis**: Background processing

## 🛠️ Detailed Installation

### Step 1: Clone Repository
```bash
git clone https://github.com/yourusername/extractflow.git
cd extractflow
```

### Step 2: Create Virtual Environment
```bash
# Using venv
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate  # Windows
```

### Step 3: Install Dependencies
```bash
# Core dependencies
pip install -r requirements.txt

# Optional dependencies for full features
pip install pytesseract  # OCR
pip install selenium  # Web scraping
```

### Step 4: Configure Environment
```bash
# Copy environment template
cp .env.example .env

# Edit configuration
nano .env
```

### Step 5: Initialize Database (Optional)
```bash
# For PostgreSQL
python manage.py db init
python manage.py db migrate
python manage.py db upgrade
```

### Step 6: Start the Application
```bash
# Development server
python app.py

# Production server
gunicorn --bind 0.0.0.0:5000 --workers 4 app:app
```

## 🔧 Configuration

### Environment Variables
Create a `.env` file in the project root:

```bash
# Core Configuration
SECRET_KEY=your-secret-key-here
FLASK_ENV=production
DEBUG=False

# File Upload
UPLOAD_FOLDER=uploads
MAX_CONTENT_LENGTH=16777216  # 16MB
ALLOWED_EXTENSIONS=pdf,txt,html,htm,docx

# Database (Optional)
DATABASE_URL=postgresql://user:password@localhost/extractflow

# Redis (Optional)
REDIS_URL=redis://localhost:6379/0

# OCR Configuration
TESSERACT_PATH=/usr/bin/tesseract

# Security
API_RATE_LIMIT=100 per hour
JWT_SECRET_KEY=jwt-secret-key
```

### Database Setup (Optional)
#### PostgreSQL Installation
```bash
# Ubuntu/Debian
sudo apt-get install postgresql postgresql-contrib

# macOS
brew install postgresql

# Create database
createdb extractflow
```

#### Redis Installation (Optional)
```bash
# Ubuntu/Debian
sudo apt-get install redis-server

# macOS
brew install redis

# Start Redis
redis-server
```

## 🐳 Docker Installation

### Prerequisites
- Docker 20.10+
- Docker Compose 2.0+

### Quick Start
```bash
# Clone repository
git clone https://github.com/yourusername/extractflow.git
cd extractflow

# Start all services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f extractflow
```

### Production Deployment
```bash
# Build and start
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Scale workers
docker-compose up -d --scale celery=4

# Update
docker-compose pull && docker-compose up -d
```

## 🖥️ Platform-Specific Instructions

### Ubuntu/Debian
```bash
# Install system dependencies
sudo apt-get update
sudo apt-get install python3 python3-pip python3-venv
sudo apt-get install tesseract-ocr libtesseract-dev

# Install Chrome for Selenium
wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | sudo apt-key add -
sudo sh -c 'echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" >> /etc/apt/sources.list.d/google-chrome.list'
sudo apt-get update
sudo apt-get install google-chrome-stable
```

### macOS
```bash
# Install Homebrew
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install dependencies
brew install python tesseract redis postgresql

# Install Chrome
curl -o googlechrome.dmg https://dl.google.com/chrome/mac/stable/GGRO/googlechrome.dmg
```

### Windows
```bash
# Install Python from python.org
# Install Tesseract from https://github.com/UB-Mannheim/tesseract/wiki
# Install Redis from https://github.com/microsoftarchive/redis/releases
```

## 🔍 Verification

### Test Installation
```bash
# Run system tests
python test_system.py

# Check health endpoint
curl http://localhost:5000/api/health

# Test file upload
curl -X POST -F "file=@test.pdf" http://localhost:5000/api/extract/file
```

### Sample Data
The system includes sample files for testing:
- `sample_document.txt` - Text extraction demo
- `sample_data.csv` - Table extraction demo
- `sample_page.html` - Web content demo

## 🚀 Production Deployment

### Server Configuration
```bash
# Using systemd (Linux)
sudo cp extractflow.service /etc/systemd/system/
sudo systemctl enable extractflow
sudo systemctl start extractflow

# Using supervisor
sudo cp extractflow.conf /etc/supervisor/conf.d/
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start extractflow
```

### Reverse Proxy (Nginx)
```nginx
server {
    listen 80;
    server_name extractflow.yourdomain.com;
    
    location / {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### SSL/TLS Configuration
```bash
# Using Let's Encrypt
sudo apt-get install certbot python3-certbot-nginx
sudo certbot --nginx -d extractflow.yourdomain.com
```

## 🔧 Troubleshooting

### Common Issues

#### Port Already in Use
```bash
# Find process using port 5000
lsof -i :5000
# Kill process
kill -9 <PID>
```

#### Database Connection Error
```bash
# Check PostgreSQL status
sudo systemctl status postgresql
# Start PostgreSQL
sudo systemctl start postgresql
```

#### Redis Connection Error
```bash
# Check Redis status
sudo systemctl status redis
# Start Redis
sudo systemctl start redis
```

#### OCR Not Working
```bash
# Check Tesseract installation
tesseract --version
# Install language packs
sudo apt-get install tesseract-ocr-eng tesseract-ocr-fra
```

### Performance Optimization
```bash
# Increase worker processes
gunicorn --workers 8 --worker-class gevent app:app

# Enable compression
# Add to nginx.conf
gzip on;
gzip_types text/plain text/css application/json application/javascript;

# Optimize database
# Add to postgresql.conf
shared_buffers = 256MB
effective_cache_size = 1GB
```

## 📚 Next Steps

### Getting Started
1. **Upload Test Files**: Use the web interface
2. **Test API**: Try the REST endpoints
3. **Monitor Jobs**: Check the job dashboard
4. **Export Results**: Download in various formats

### Advanced Configuration
- **Custom Extractors**: Add new file type support
- **Authentication**: Set up user management
- **Monitoring**: Configure health checks
- **Scaling**: Set up load balancing

### Production Checklist
- [ ] Security configuration
- [ ] Database backup strategy
- [ ] Monitoring and alerting
- [ ] Performance optimization
- [ ] Documentation updates

## 📞 Support

### Getting Help
- **Documentation**: [https://extractflow.readthedocs.io](https://extractflow.readthedocs.io)
- **Issues**: [GitHub Issues](https://github.com/yourusername/extractflow/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/extractflow/discussions)
- **Email**: support@extractflow.com

### Community
- **Contributors**: See [CONTRIBUTORS.md](CONTRIBUTORS.md)
- **Changelog**: See [CHANGELOG.md](CHANGELOG.md)
- **Roadmap**: See [ROADMAP.md](ROADMAP.md)

---

**ExtractFlow** - Professional data extraction made simple. 🚀

*Ready to transform your documents into actionable intelligence?*