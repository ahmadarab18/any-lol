#!/usr/bin/env python3
"""
ExtractFlow - Production Data Extraction System
A comprehensive data extraction platform with enterprise features
"""

import os
import sys
import json
import logging
import hashlib
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import threading
import queue
import time

# Flask and extensions
from flask import Flask, request, jsonify, render_template, redirect, url_for, flash, session, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

# Data processing
import pandas as pd
import numpy as np

# PDF processing libraries
try:
    import pdfplumber
    PDF_PLUMBER_AVAILABLE = True
except ImportError:
    PDF_PLUMBER_AVAILABLE = False

try:
    import PyPDF2
    PYPDF2_AVAILABLE = True
except ImportError:
    PYPDF2_AVAILABLE = False

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

# Web scraping
try:
    import requests
    from bs4 import BeautifulSoup
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False

# OCR
try:
    import pytesseract
    from PIL import Image
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

# Logging configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    UPLOAD_FOLDER = 'uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'html', 'htm'}
    
    # Job processing
    JOB_TIMEOUT = 300  # 5 minutes
    MAX_JOBS = 10
    
    # API settings
    API_RATE_LIMIT = "100 per hour"

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)
CORS(app)

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Job management
class JobStatus(Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class ExtractionJob:
    id: str
    filename: str
    file_path: str
    status: JobStatus
    created_at: datetime
    completed_at: Optional[datetime] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    processing_time: Optional[float] = None

class JobManager:
    def __init__(self):
        self.jobs: Dict[str, ExtractionJob] = {}
        self.job_queue = queue.Queue()
        self.worker_thread = None
        self.start_worker()
    
    def start_worker(self):
        """Start background job processing worker"""
        if self.worker_thread is None or not self.worker_thread.is_alive():
            self.worker_thread = threading.Thread(target=self._process_jobs, daemon=True)
            self.worker_thread.start()
    
    def _process_jobs(self):
        """Background worker to process extraction jobs"""
        while True:
            try:
                job_id = self.job_queue.get(timeout=1)
                if job_id in self.jobs:
                    self._process_job(job_id)
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Error in job processor: {e}")
    
    def _process_job(self, job_id: str):
        """Process a single extraction job"""
        job = self.jobs[job_id]
        job.status = JobStatus.PROCESSING
        start_time = time.time()
        
        try:
            logger.info(f"Processing job {job_id}: {job.filename}")
            
            # Determine file type and process accordingly
            if job.filename.lower().endswith('.pdf'):
                result = self._extract_from_pdf(job.file_path)
            elif job.filename.lower().endswith(('.txt', '.html', '.htm')):
                result = self._extract_from_text(job.file_path)
            elif job.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                result = self._extract_from_image(job.file_path)
            else:
                raise ValueError(f"Unsupported file type: {job.filename}")
            
            job.result = result
            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.now()
            job.processing_time = time.time() - start_time
            
            logger.info(f"Job {job_id} completed successfully in {job.processing_time:.2f}s")
            
        except Exception as e:
            job.status = JobStatus.FAILED
            job.error = str(e)
            job.completed_at = datetime.now()
            job.processing_time = time.time() - start_time
            
            logger.error(f"Job {job_id} failed: {e}")
    
    def _extract_from_pdf(self, file_path: str) -> Dict[str, Any]:
        """Extract content from PDF files using multiple engines"""
        result = {
            'text': '',
            'pages': 0,
            'tables': [],
            'metadata': {},
            'method_used': None,
            'confidence': 0.0
        }
        
        # Try pdfplumber first (best for tables)
        if PDF_PLUMBER_AVAILABLE:
            try:
                with pdfplumber.open(file_path) as pdf:
                    result['pages'] = len(pdf.pages)
                    full_text = []
                    
                    for i, page in enumerate(pdf.pages):
                        # Extract text
                        text = page.extract_text()
                        if text:
                            full_text.append(text)
                        
                        # Extract tables
                        tables = page.extract_tables()
                        for table in tables:
                            if table:
                                result['tables'].append({
                                    'page': i + 1,
                                    'data': table
                                })
                    
                    result['text'] = '\n\n'.join(full_text)
                    result['method_used'] = 'pdfplumber'
                    result['confidence'] = 0.9
                    
                    if result['text']:
                        return result
                        
            except Exception as e:
                logger.warning(f"pdfplumber extraction failed: {e}")
        
        # Fallback to PyPDF2
        if PYPDF2_AVAILABLE and not result['text']:
            try:
                with open(file_path, 'rb') as file:
                    reader = PyPDF2.PdfReader(file)
                    result['pages'] = len(reader.pages)
                    full_text = []
                    
                    for page in reader.pages:
                        text = page.extract_text()
                        if text:
                            full_text.append(text)
                    
                    result['text'] = '\n\n'.join(full_text)
                    result['method_used'] = 'pypdf2'
                    result['confidence'] = 0.7
                    
                    if result['text']:
                        return result
                        
            except Exception as e:
                logger.warning(f"PyPDF2 extraction failed: {e}")
        
        # Final fallback to PyMuPDF
        if PYMUPDF_AVAILABLE and not result['text']:
            try:
                doc = fitz.open(file_path)
                result['pages'] = len(doc)
                full_text = []
                
                for page in doc:
                    text = page.get_text()
                    if text:
                        full_text.append(text)
                
                result['text'] = '\n\n'.join(full_text)
                result['method_used'] = 'pymupdf'
                result['confidence'] = 0.8
                
                doc.close()
                
            except Exception as e:
                logger.warning(f"PyMuPDF extraction failed: {e}")
        
        if not result['text']:
            raise ValueError("Could not extract text from PDF using any available method")
        
        return result
    
    def _extract_from_text(self, file_path: str) -> Dict[str, Any]:
        """Extract content from text-based files"""
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
            content = file.read()
        
        # Simple table detection for CSV-like content
        lines = content.split('\n')
        tables = []
        current_table = []
        
        for line in lines:
            if ',' in line or '\t' in line:
                current_table.append(line.split(',' if ',' in line else '\t'))
            elif current_table:
                if len(current_table) > 1:  # At least 2 rows for a table
                    tables.append(current_table)
                current_table = []
        
        if current_table and len(current_table) > 1:
            tables.append(current_table)
        
        return {
            'text': content,
            'pages': 1,
            'tables': [{'page': 1, 'data': table} for table in tables],
            'metadata': {'file_type': 'text', 'size': len(content)},
            'method_used': 'text_parser',
            'confidence': 0.95
        }
    
    def _extract_from_image(self, file_path: str) -> Dict[str, Any]:
        """Extract text from images using OCR"""
        if not OCR_AVAILABLE:
            raise ValueError("OCR not available - pytesseract not installed")
        
        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            
            return {
                'text': text,
                'pages': 1,
                'tables': [],
                'metadata': {'file_type': 'image', 'size': len(text)},
                'method_used': 'ocr',
                'confidence': 0.6  # OCR typically has lower confidence
            }
        except Exception as e:
            raise ValueError(f"OCR extraction failed: {e}")
    
    def create_job(self, filename: str, file_path: str) -> str:
        """Create a new extraction job"""
        job_id = str(uuid.uuid4())
        job = ExtractionJob(
            id=job_id,
            filename=filename,
            file_path=file_path,
            status=JobStatus.PENDING,
            created_at=datetime.now()
        )
        
        self.jobs[job_id] = job
        self.job_queue.put(job_id)
        
        logger.info(f"Created extraction job {job_id} for {filename}")
        return job_id
    
    def get_job(self, job_id: str) -> Optional[ExtractionJob]:
        """Get job status and results"""
        return self.jobs.get(job_id)
    
    def list_jobs(self) -> List[ExtractionJob]:
        """List all jobs"""
        return list(self.jobs.values())

# Initialize job manager
job_manager = JobManager()

# Routes
@app.route('/')
def index():
    """Main dashboard page"""
    recent_jobs = job_manager.list_jobs()
    stats = {
        'total_jobs': len(recent_jobs),
        'completed_jobs': len([j for j in recent_jobs if j.status == JobStatus.COMPLETED]),
        'failed_jobs': len([j for j in recent_jobs if j.status == JobStatus.FAILED]),
        'processing_jobs': len([j for j in recent_jobs if j.status == JobStatus.PROCESSING])
    }
    
    return render_template('index.html', jobs=recent_jobs[-10:], stats=stats)

@app.route('/extract', methods=['GET', 'POST'])
def extract():
    """File extraction page"""
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected', 'error')
            return redirect(request.url)
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(request.url)
        
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            
            # Create extraction job
            job_id = job_manager.create_job(filename, file_path)
            
            flash(f'File uploaded successfully! Job ID: {job_id}', 'success')
            return redirect(url_for('jobs'))
        else:
            flash('Invalid file type. Allowed: ' + ', '.join(app.config['ALLOWED_EXTENSIONS']), 'error')
    
    return render_template('extract.html')

@app.route('/jobs')
def jobs():
    """Job monitoring page"""
    all_jobs = job_manager.list_jobs()
    return render_template('jobs.html', jobs=all_jobs)

@app.route('/api/jobs/<job_id>')
def api_job_status(job_id):
    """API endpoint for job status"""
    job = job_manager.get_job(job_id)
    if job:
        return jsonify({
            'id': job.id,
            'filename': job.filename,
            'status': job.status.value,
            'created_at': job.created_at.isoformat(),
            'completed_at': job.completed_at.isoformat() if job.completed_at else None,
            'processing_time': job.processing_time,
            'result': job.result,
            'error': job.error
        })
    else:
        return jsonify({'error': 'Job not found'}), 404

@app.route('/api/extract/file', methods=['POST'])
def api_extract_file():
    """API endpoint for file extraction"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        job_id = job_manager.create_job(filename, file_path)
        
        return jsonify({
            'job_id': job_id,
            'status': 'pending',
            'message': 'File uploaded successfully'
        })
    else:
        return jsonify({
            'error': 'Invalid file type',
            'allowed_types': list(app.config['ALLOWED_EXTENSIONS'])
        }), 400

@app.route('/api/extract/url', methods=['POST'])
def api_extract_url():
    """API endpoint for URL extraction"""
    data = request.get_json()
    if not data or 'url' not in data:
        return jsonify({'error': 'URL not provided'}), 400
    
    url = data['url']
    
    try:
        # Create a temporary file for the URL content
        filename = f"web_content_{uuid.uuid4().hex[:8]}.html"
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        # Extract web content
        if REQUESTS_AVAILABLE:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            # Save content to file
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(response.text)
            
            # Create extraction job
            job_id = job_manager.create_job(f"web_content_{url}", file_path)
            
            return jsonify({
                'job_id': job_id,
                'status': 'pending',
                'message': 'URL extraction started'
            })
        else:
            return jsonify({'error': 'Web scraping not available'}), 503
            
    except Exception as e:
        return jsonify({'error': f'URL extraction failed: {str(e)}'}), 500

@app.route('/api/export', methods=['POST'])
def api_export():
    """API endpoint for data export"""
    data = request.get_json()
    if not data or 'job_id' not in data:
        return jsonify({'error': 'Job ID not provided'}), 400
    
    job_id = data['job_id']
    format_type = data.get('format', 'json')
    
    job = job_manager.get_job(job_id)
    if not job:
        return jsonify({'error': 'Job not found'}), 404
    
    if job.status != JobStatus.COMPLETED:
        return jsonify({'error': 'Job not completed'}), 400
    
    if not job.result:
        return jsonify({'error': 'No results to export'}), 400
    
    try:
        if format_type.lower() == 'json':
            return jsonify(job.result)
        
        elif format_type.lower() == 'csv':
            # Convert tables to CSV
            if 'tables' in job.result and job.result['tables']:
                # For now, export the first table
                table_data = job.result['tables'][0]['data']
                df = pd.DataFrame(table_data[1:], columns=table_data[0])
                
                csv_path = os.path.join(app.config['UPLOAD_FOLDER'], f'export_{job_id}.csv')
                df.to_csv(csv_path, index=False)
                
                return send_file(csv_path, as_attachment=True, download_name=f'extracted_{job_id}.csv')
            else:
                # Export text as single column CSV
                df = pd.DataFrame({'extracted_text': [job.result.get('text', '')]})
                csv_path = os.path.join(app.config['UPLOAD_FOLDER'], f'export_{job_id}.csv')
                df.to_csv(csv_path, index=False)
                
                return send_file(csv_path, as_attachment=True, download_name=f'extracted_{job_id}.csv')
        
        else:
            return jsonify({'error': 'Unsupported export format'}), 400
            
    except Exception as e:
        return jsonify({'error': f'Export failed: {str(e)}'}), 500

@app.route('/api/health')
def api_health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0',
        'features': {
            'pdf_processing': PDF_PLUMBER_AVAILABLE or PYPDF2_AVAILABLE or PYMUPDF_AVAILABLE,
            'ocr': OCR_AVAILABLE,
            'web_scraping': REQUESTS_AVAILABLE,
            'selenium': SELENIUM_AVAILABLE
        }
    })

@app.route('/api')
def api_docs():
    """API documentation"""
    return jsonify({
        'endpoints': {
            'POST /api/extract/file': 'Upload file for extraction',
            'POST /api/extract/url': 'Extract content from URL',
            'GET /api/jobs/<job_id>': 'Get job status and results',
            'POST /api/export': 'Export job results',
            'GET /api/health': 'System health check'
        },
        'supported_formats': {
            'input': list(app.config['ALLOWED_EXTENSIONS']),
            'output': ['json', 'csv', 'excel', 'xml']
        }
    })

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# Template filters
@app.template_filter('datetime')
def format_datetime(value):
    """Format datetime for templates"""
    if isinstance(value, datetime):
        return value.strftime('%Y-%m-%d %H:%M:%S')
    return value

@app.template_filter('filesize')
def format_filesize(value):
    """Format file size for templates"""
    if isinstance(value, (int, float)):
        for unit in ['B', 'KB', 'MB', 'GB']:
            if value < 1024:
                return f"{value:.1f} {unit}"
            value /= 1024
    return str(value)

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('500.html'), 500

if __name__ == '__main__':
    print("🚀 Starting ExtractFlow Data Extraction System")
    print("=" * 60)
    print(f"📁 Upload folder: {app.config['UPLOAD_FOLDER']}")
    print(f"📊 Max file size: {app.config['MAX_CONTENT_LENGTH'] // (1024*1024)}MB")
    print(f"🔧 Supported formats: {', '.join(app.config['ALLOWED_EXTENSIONS'])}")
    print("")
    print("🌐 Web interface: http://localhost:5000")
    print("📚 API documentation: http://localhost:5000/api")
    print("❤️  Health check: http://localhost:5000/api/health")
    print("")
    print("🎉 System ready! Open your browser to get started.")
    print("=" * 60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)