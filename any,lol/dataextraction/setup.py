#!/usr/bin/env python3
"""
Data Extraction System Setup Script
===================================

This script sets up the complete data extraction system with all dependencies.
Run this to get your production-ready data extraction system running.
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
        'data'
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✅ Created directory: {directory}")

def check_external_dependencies():
    """Check for external dependencies like Tesseract"""
    print("\n🔍 Checking external dependencies...")
    
    # Check for Tesseract
    try:
        subprocess.run(['tesseract', '--version'], check=True, capture_output=True)
        print("✅ Tesseract OCR is installed")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("⚠️  Tesseract OCR not found. Install it for OCR functionality:")
        print("   Ubuntu/Debian: sudo apt-get install tesseract-ocr")
        print("   macOS: brew install tesseract")
        print("   Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki")
    
    # Check for Java (required for some PDF libraries)
    try:
        subprocess.run(['java', '-version'], check=True, capture_output=True)
        print("✅ Java is installed")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("⚠️  Java not found. Install it for full PDF table extraction:")
        print("   Ubuntu/Debian: sudo apt-get install default-jre")
        print("   macOS: brew install openjdk")
        print("   Windows: Download from https://adoptopenjdk.net/")

def create_config_file():
    """Create configuration file"""
    config_content = '''# Data Extraction System Configuration

# Database
DATABASE_PATH = "data/extraction_jobs.db"

# File upload settings
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB
UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {'.pdf', '.eml', '.txt'}

# Extraction settings
DEFAULT_OCR_LANGUAGE = 'eng'
WEB_SCRAPING_TIMEOUT = 30
SELENIUM_WAIT_TIME = 3

# API settings
API_HOST = '0.0.0.0'
API_PORT = 5000
API_DEBUG = True

# Logging
LOG_LEVEL = 'INFO'
LOG_FILE = 'logs/extraction_system.log'
'''
    
    with open('config.py', 'w') as f:
        f.write(config_content)
    print("✅ Created configuration file")

def create_startup_script():
    """Create startup script"""
    startup_script = '''#!/usr/bin/env python3
"""
Data Extraction System Startup Script
=====================================

Run this script to start the data extraction system.
"""

import os
import sys
from system import app

def main():
    print("🚀 Starting Data Extraction System...")
    print("📡 Web interface: http://localhost:5000")
    print("🔌 API endpoint: http://localhost:5000/api")
    print("📊 Health check: http://localhost:5000/api/health")
    print()
    print("Press Ctrl+C to stop the server")
    print("=" * 50)
    
    # Run the Flask application
    app.run(host='0.0.0.0', port=5000, debug=True)

if __name__ == "__main__":
    main()
'''
    
    with open('run.py', 'w') as f:
        f.write(startup_script)
    
    # Make it executable
    os.chmod('run.py', 0o755)
    print("✅ Created startup script")

def create_demo_files():
    """Create demo files for testing"""
    demo_content = '''This is a demo text file for testing the data extraction system.

You can upload this file to test the text extraction capabilities.

Features demonstrated:
- Text extraction
- File upload handling
- Basic processing pipeline

Contact: demo@example.com
Phone: +1 (555) 123-4567
Date: 2024-01-15
'''
    
    with open('uploads/demo.txt', 'w') as f:
        f.write(demo_content)
    print("✅ Created demo file")

def print_usage_instructions():
    """Print usage instructions"""
    print("\n" + "="*60)
    print("🎉 DATA EXTRACTION SYSTEM READY!")
    print("="*60)
    print()
    print("📁 Directory Structure:")
    print("├── system.py          # Main application")
    print("├── run.py             # Startup script")
    print("├── config.py          # Configuration")
    print("├── requirements.txt   # Python dependencies")
    print("├── uploads/           # File uploads")
    print("├── templates/         # Web interface")
    print("├── exports/           # Exported data")
    print("├── logs/              # System logs")
    print("└── data/              # Database")
    print()
    print("🚀 Quick Start:")
    print("1. Run: python run.py")
    print("2. Open: http://localhost:5000")
    print("3. Upload a PDF, EML, or TXT file")
    print("4. Configure extraction options")
    print("5. Start extraction and view results")
    print()
    print("🔌 API Usage:")
    print("POST /api/extract/upload - Upload and extract file")
    print("POST /api/extract - Extract from URL")
    print("GET  /api/jobs/{id} - Get job status")
    print("GET  /api/health - Health check")
    print()
    print("⚡ Features:")
    print("✅ PDF text and table extraction")
    print("✅ Email parsing and attachments")
    print("✅ Web scraping with Selenium")
    print("✅ OCR for scanned documents")
    print("✅ Multiple export formats")
    print("✅ Job tracking and monitoring")
    print("✅ REST API interface")
    print("✅ Web-based UI")
    print()
    print("📚 Documentation:")
    print("- Check logs/extraction_system.log for detailed logs")
    print("- Modify config.py for custom settings")
    print("- Extend system.py for new extraction methods")
    print("- Use API endpoints for integration")
    print()

if __name__ == "__main__":
    print("🛠️  Data Extraction System Setup")
    print("=" * 40)
    
    # Run setup steps
    check_python_version()
    install_dependencies()
    setup_directories()
    check_external_dependencies()
    create_config_file()
    create_startup_script()
    create_demo_files()
    
    print_usage_instructions()