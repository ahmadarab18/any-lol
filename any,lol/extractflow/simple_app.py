#!/usr/bin/env python3
"""
ExtractFlow Simple Demo - No Dependencies Required
=================================================

This is a simplified version of ExtractFlow that demonstrates
the core functionality without requiring complex dependencies.

Perfect for immediate testing and demonstration.
"""

import os
import sys
import json
import time
import uuid
from datetime import datetime
from pathlib import Path

# Simple Flask app without complex dependencies
try:
    from flask import Flask, request, jsonify, render_template_string, send_file, session, redirect, url_for
    from werkzeug.utils import secure_filename
except ImportError:
    print("❌ Flask not installed. Run: pip install flask")
    sys.exit(1)

app = Flask(__name__)
app.secret_key = 'demo-secret-key'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB

# Create necessary directories
os.makedirs('uploads', exist_ok=True)
os.makedirs('exports', exist_ok=True)

# In-memory storage for demo
demo_users = {}
demo_jobs = {}

# Simple HTML templates
INDEX_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ExtractFlow Demo</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        body { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }
        .container { padding: 2rem 0; }
        .card { background: white; border-radius: 15px; box-shadow: 0 10px 30px rgba(0,0,0,0.2); }
        .upload-area { border: 2px dashed #dee2e6; border-radius: 15px; padding: 3rem 2rem; text-align: center; background: #f8f9fa; cursor: pointer; transition: all 0.3s ease; }
        .upload-area:hover { border-color: #007bff; background: #f8f9ff; }
        .upload-area.dragover { border-color: #28a745; background: #f8fff8; }
        .upload-icon { font-size: 3rem; color: #6c757d; margin-bottom: 1rem; }
        .feature-card { background: white; border-radius: 10px; padding: 2rem; box-shadow: 0 5px 15px rgba(0,0,0,0.1); margin-bottom: 1rem; transition: transform 0.3s ease; }
        .feature-card:hover { transform: translateY(-5px); }
        .feature-icon { width: 60px; height: 60px; background: #007bff; border-radius: 50%; display: flex; align-items: center; justify-content: center; margin-bottom: 1rem; color: white; font-size: 1.5rem; }
        .hero-section { background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%); color: white; padding: 4rem 0; margin-bottom: 2rem; }
        .results-area { display: none; }
        .job-item { border: 1px solid #dee2e6; border-radius: 8px; padding: 1rem; margin-bottom: 1rem; background: white; }
        .job-status { display: inline-block; padding: 0.25rem 0.5rem; border-radius: 15px; font-size: 0.75rem; font-weight: bold; }
        .status-completed { background: #d4edda; color: #155724; }
        .status-processing { background: #fff3cd; color: #856404; }
        .status-failed { background: #f8d7da; color: #721c24; }
        .spinner-border { width: 1.5rem; height: 1.5rem; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-primary">
        <div class="container">
            <a class="navbar-brand" href="/">
                <i class="fas fa-cogs"></i> ExtractFlow Demo
            </a>
            <div class="navbar-nav ms-auto">
                <a class="nav-link" href="/jobs">
                    <i class="fas fa-tasks"></i> Jobs
                </a>
                <a class="nav-link" href="/api/health">
                    <i class="fas fa-heartbeat"></i> API
                </a>
            </div>
        </div>
    </nav>

    <div class="hero-section">
        <div class="container text-center">
            <h1 class="display-4 fw-bold mb-4">
                <i class="fas fa-cogs"></i>
                ExtractFlow Demo
            </h1>
            <p class="lead mb-4">
                Production-ready data extraction without complex dependencies
            </p>
            <a href="/extract" class="btn btn-primary btn-lg">
                <i class="fas fa-rocket"></i> Start Extracting
            </a>
        </div>
    </div>

    <div class="container">
        <div class="row">
            <div class="col-md-4">
                <div class="feature-card text-center">
                    <div class="feature-icon mx-auto">
                        <i class="fas fa-file-pdf"></i>
                    </div>
                    <h4>PDF Processing</h4>
                    <p>Extract text, tables, and metadata from PDF documents with multiple strategies.</p>
                </div>
            </div>
            <div class="col-md-4">
                <div class="feature-card text-center">
                    <div class="feature-icon mx-auto">
                        <i class="fas fa-globe"></i>
                    </div>
                    <h4>Web Scraping</h4>
                    <p>Extract data from websites with static and dynamic content support.</p>
                </div>
            </div>
            <div class="col-md-4">
                <div class="feature-card text-center">
                    <div class="feature-icon mx-auto">
                        <i class="fas fa-database"></i>
                    </div>
                    <h4>Data Export</h4>
                    <p>Export extracted data in multiple formats: JSON, CSV, Excel, and more.</p>
                </div>
            </div>
        </div>
    </div>
</body>
</html>
'''

EXTRACT_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Extract Data - ExtractFlow Demo</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        body { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }
        .container { padding: 2rem 0; }
        .card { background: white; border-radius: 15px; box-shadow: 0 10px 30px rgba(0,0,0,0.2); }
        .upload-area { border: 2px dashed #dee2e6; border-radius: 15px; padding: 3rem 2rem; text-align: center; background: #f8f9fa; cursor: pointer; transition: all 0.3s ease; }
        .upload-area:hover { border-color: #007bff; background: #f8f9ff; }
        .upload-area.dragover { border-color: #28a745; background: #f8fff8; }
        .upload-icon { font-size: 3rem; color: #6c757d; margin-bottom: 1rem; }
        .nav-tabs .nav-link { color: #495057; }
        .nav-tabs .nav-link.active { color: #007bff; font-weight: bold; }
        .results-area { display: none; }
        .job-item { border: 1px solid #dee2e6; border-radius: 8px; padding: 1rem; margin-bottom: 1rem; background: white; }
        .job-status { display: inline-block; padding: 0.25rem 0.5rem; border-radius: 15px; font-size: 0.75rem; font-weight: bold; }
        .status-completed { background: #d4edda; color: #155724; }
        .status-processing { background: #fff3cd; color: #856404; }
        .status-failed { background: #f8d7da; color: #721c24; }
        .spinner-border { width: 1.5rem; height: 1.5rem; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-primary">
        <div class="container">
            <a class="navbar-brand" href="/">
                <i class="fas fa-cogs"></i> ExtractFlow Demo
            </a>
            <div class="navbar-nav ms-auto">
                <a class="nav-link" href="/">
                    <i class="fas fa-home"></i> Home
                </a>
                <a class="nav-link active" href="/extract">
                    <i class="fas fa-upload"></i> Extract
                </a>
                <a class="nav-link" href="/jobs">
                    <i class="fas fa-tasks"></i> Jobs
                </a>
            </div>
        </div>
    </nav>

    <div class="container">
        <div class="card">
            <div class="card-header">
                <ul class="nav nav-tabs card-header-tabs" id="extractionTabs">
                    <li class="nav-item">
                        <a class="nav-link active" data-bs-toggle="tab" href="#file-tab">
                            <i class="fas fa-file-upload"></i> File Upload
                        </a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" data-bs-toggle="tab" href="#url-tab">
                            <i class="fas fa-link"></i> Web URL
                        </a>
                    </li>
                </ul>
            </div>
            
            <div class="card-body">
                <div class="tab-content">
                    <!-- File Upload Tab -->
                    <div class="tab-pane fade show active" id="file-tab">
                        <form id="fileUploadForm" enctype="multipart/form-data">
                            <div class="upload-area" id="uploadArea">
                                <input type="file" id="fileInput" name="file" accept=".pdf,.txt,.docx" style="display: none;">
                                <div class="upload-icon">
                                    <i class="fas fa-cloud-upload-alt"></i>
                                </div>
                                <h4>Drop files here or click to upload</h4>
                                <p class="text-muted">
                                    Supports PDF, TXT, DOCX files up to 16MB
                                </p>
                                <button type="button" class="btn btn-primary">
                                    <i class="fas fa-file-upload"></i> Choose Files
                                </button>
                            </div>
                            
                            <div id="fileInfo" style="display: none;" class="mt-3 p-3 bg-light border rounded">
                                <h6>Selected File:</h6>
                                <div class="row">
                                    <div class="col-md-4">
                                        <strong>Name:</strong> <span id="fileName"></span>
                                    </div>
                                    <div class="col-md-4">
                                        <strong>Size:</strong> <span id="fileSize"></span>
                                    </div>
                                    <div class="col-md-4">
                                        <strong>Type:</strong> <span id="fileType"></span>
                                    </div>
                                </div>
                            </div>
                            
                            <div class="row mt-4">
                                <div class="col-md-6">
                                    <div class="form-check mb-3">
                                        <input class="form-check-input" type="checkbox" id="extractText" checked>
                                        <label class="form-check-label" for="extractText">
                                            <i class="fas fa-font"></i> Extract Text
                                        </label>
                                    </div>
                                </div>
                                <div class="col-md-6">
                                    <div class="form-check mb-3">
                                        <input class="form-check-input" type="checkbox" id="extractMetadata" checked>
                                        <label class="form-check-label" for="extractMetadata">
                                            <i class="fas fa-info-circle"></i> Extract Metadata
                                        </label>
                                    </div>
                                </div>
                            </div>
                            
                            <div class="text-center mt-4">
                                <button type="button" id="extractBtn" class="btn btn-primary btn-lg" disabled>
                                    <i class="fas fa-rocket"></i> Start Extraction
                                </button>
                            </div>
                        </form>
                    </div>
                    
                    <!-- URL Tab -->
                    <div class="tab-pane fade" id="url-tab">
                        <form id="urlExtractForm">
                            <div class="mb-4">
                                <label for="urlInput" class="form-label fw-bold">
                                    <i class="fas fa-link"></i> Website URL
                                </label>
                                <input type="url" class="form-control form-control-lg" id="urlInput" 
                                       placeholder="https://example.com" required>
                                <div class="form-text">
                                    Enter the full URL including http:// or https://
                                </div>
                            </div>
                            
                            <div class="row">
                                <div class="col-md-6">
                                    <div class="form-check mb-3">
                                        <input class="form-check-input" type="checkbox" id="extractWebLinks" checked>
                                        <label class="form-check-label" for="extractWebLinks">
                                            <i class="fas fa-external-link-alt"></i> Extract Links
                                        </label>
                                    </div>
                                </div>
                                <div class="col-md-6">
                                    <div class="form-check mb-3">
                                        <input class="form-check-input" type="checkbox" id="extractWebImages">
                                        <label class="form-check-label" for="extractWebImages">
                                            <i class="fas fa-images"></i> Extract Images
                                        </label>
                                    </div>
                                </div>
                            </div>
                            
                            <div class="text-center mt-4">
                                <button type="button" onclick="extractFromURL()" class="btn btn-primary btn-lg">
                                    <i class="fas fa-spider"></i> Extract from URL
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Results Area -->
        <div id="resultsArea" class="results-area mt-4">
            <div class="card">
                <div class="card-header">
                    <h5 class="mb-0">
                        <i class="fas fa-chart-bar"></i>
                        Extraction Results
                    </h5>
                </div>
                <div class="card-body" id="resultsContent">
                    <!-- Results will be displayed here -->
                </div>
            </div>
        </div>
    </div>
</body>
</html>
'''

JOBS_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Jobs - ExtractFlow Demo</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        body { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }
        .container { padding: 2rem 0; }
        .card { background: white; border-radius: 15px; box-shadow: 0 10px 30px rgba(0,0,0,0.2); }
        .job-item { border: 1px solid #dee2e6; border-radius: 8px; padding: 1rem; margin-bottom: 1rem; background: white; }
        .job-status { display: inline-block; padding: 0.25rem 0.5rem; border-radius: 15px; font-size: 0.75rem; font-weight: bold; }
        .status-completed { background: #d4edda; color: #155724; }
        .status-processing { background: #fff3cd; color: #856404; }
        .status-failed { background: #f8d7da; color: #721c24; }
        .spinner-border { width: 1.5rem; height: 1.5rem; }
        .page-header { background: white; border-radius: 15px; padding: 2rem; box-shadow: 0 10px 30px rgba(0,0,0,0.2); margin-bottom: 2rem; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-primary">
        <div class="container">
            <a class="navbar-brand" href="/">
                <i class="fas fa-cogs"></i> ExtractFlow Demo
            </a>
            <div class="navbar-nav ms-auto">
                <a class="nav-link" href="/">
                    <i class="fas fa-home"></i> Home
                </a>
                <a class="nav-link" href="/extract">
                    <i class="fas fa-upload"></i> Extract
                </a>
                <a class="nav-link active" href="/jobs">
                    <i class="fas fa-tasks"></i> Jobs
                </a>
            </div>
        </div>
    </nav>

    <div class="container">
        <div class="page-header">
            <div class="row align-items-center">
                <div class="col-md-8">
                    <h1 class="display-6 fw-bold">
                        <i class="fas fa-tasks text-primary"></i>
                        Extraction Jobs
                    </h1>
                    <p class="lead">Monitor and manage your data extraction jobs</p>
                </div>
                <div class="col-md-4 text-end">
                    <a href="/extract" class="btn btn-primary">
                        <i class="fas fa-plus"></i> New Job
                    </a>
                </div>
            </div>
        </div>

        <div class="card">
            <div class="card-header d-flex justify-content-between align-items-center">
                <h5 class="mb-0">
                    <i class="fas fa-list"></i>
                    Job History
                </h5>
                <div class="d-flex gap-2">
                    <button type="button" class="btn btn-sm btn-outline-primary" onclick="refreshJobs()">
                        <i class="fas fa-sync-alt"></i> Refresh
                    </button>
                </div>
            </div>
            
            <div class="card-body">
                <div id="jobsList">
                    <div class="text-center py-5">
                        <div class="spinner-border text-primary" role="status">
                            <span class="visually-hidden">Loading...</span>
                        </div>
                        <p class="mt-3">Loading jobs...</p>
                    </div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>
'''

# Core extraction functions (simplified)
class SimpleExtractor:
    @staticmethod
    def extract_from_text(content, filename):
        """Extract basic information from text content"""
        return {
            'text': content,
            'word_count': len(content.split()),
            'char_count': len(content),
            'line_count': len(content.split('\\n')),
            'filename': filename,
            'extracted_at': datetime.now().isoformat()
        }
    
    @staticmethod
    def extract_from_web(url):
        """Mock web extraction"""
        return {
            'url': url,
            'title': f'Extracted from {url}',
            'text': f'This is extracted content from {url}. In a full implementation, this would contain the actual page content, links, and images.',
            'links': ['http://example.com/link1', 'http://example.com/link2'],
            'images': ['http://example.com/image1.jpg', 'http://example.com/image2.jpg'],
            'extracted_at': datetime.now().isoformat()
        }

# Routes
@app.route('/')
def index():
    return render_template_string(INDEX_TEMPLATE)

@app.route('/extract')
def extract_page():
    return render_template_string(EXTRACT_TEMPLATE)

@app.route('/jobs')
def jobs_page():
    return render_template_string(JOBS_TEMPLATE)

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Handle file upload and extraction"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Validate file
        filename = secure_filename(file.filename)
        file_ext = os.path.splitext(filename)[1].lower()
        allowed_extensions = ['.pdf', '.txt', '.docx']
        
        if file_ext not in allowed_extensions:
            return jsonify({'error': f'File type not allowed. Allowed: {", ".join(allowed_extensions)}'}), 400
        
        # Read file content
        content = file.read().decode('utf-8', errors='ignore')
        
        # Create extraction job
        job_id = str(uuid.uuid4())
        job = {
            'id': job_id,
            'source_type': 'file',
            'source_path': filename,
            'status': 'processing',
            'created_at': datetime.now().isoformat(),
            'extract_text': True,
            'extract_metadata': True
        }
        
        demo_jobs[job_id] = job
        
        # Simulate processing delay
        import threading
        def process_file():
            time.sleep(2)  # Simulate processing
            
            # Extract data
            extracted_data = SimpleExtractor.extract_from_text(content, filename)
            
            # Update job
            job['status'] = 'completed'
            job['completed_at'] = datetime.now().isoformat()
            job['processing_time'] = 2.0
            job['text_length'] = len(extracted_data['text'])
            job['extracted_data'] = extracted_data
            
            demo_jobs[job_id] = job
        
        threading.Thread(target=process_file).start()
        
        return jsonify({
            'job_id': job_id,
            'filename': filename,
            'status': 'processing',
            'message': 'File uploaded and extraction started'
        }), 202
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/extract', methods=['POST'])
def extract_from_url():
    """Handle URL extraction"""
    try:
        data = request.get_json()
        url = data.get('source')
        
        if not url:
            return jsonify({'error': 'URL is required'}), 400
        
        # Create extraction job
        job_id = str(uuid.uuid4())
        job = {
            'id': job_id,
            'source_type': 'web',
            'source_path': url,
            'status': 'processing',
            'created_at': datetime.now().isoformat(),
            'extract_links': data.get('extract_links', True),
            'extract_images': data.get('extract_images', False)
        }
        
        demo_jobs[job_id] = job
        
        # Simulate processing delay
        import threading
        def process_url():
            time.sleep(3)  # Simulate processing
            
            # Extract data
            extracted_data = SimpleExtractor.extract_from_web(url)
            
            # Update job
            job['status'] = 'completed'
            job['completed_at'] = datetime.now().isoformat()
            job['processing_time'] = 3.0
            job['text_length'] = len(extracted_data['text'])
            job['extracted_data'] = extracted_data
            
            demo_jobs[job_id] = job
        
        threading.Thread(target=process_url).start()
        
        return jsonify({
            'job_id': job_id,
            'url': url,
            'status': 'processing',
            'message': 'URL extraction started'
        }), 202
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/jobs/<job_id>', methods=['GET'])
def get_job_status(job_id):
    """Get job status and results"""
    job = demo_jobs.get(job_id)
    
    if not job:
        return jsonify({'error': 'Job not found'}), 404
    
    return jsonify({
        'id': job['id'],
        'source_type': job['source_type'],
        'source_path': job['source_path'],
        'status': job['status'],
        'created_at': job['created_at'],
        'completed_at': job.get('completed_at'),
        'processing_time': job.get('processing_time'),
        'text_length': job.get('text_length', 0),
        'extracted_data': job.get('extracted_data')
    })

@app.route('/api/jobs', methods=['GET'])
def list_jobs():
    """List all jobs"""
    jobs = list(demo_jobs.values())
    jobs.sort(key=lambda x: x['created_at'], reverse=True)
    
    return jsonify({
        'jobs': jobs,
        'total': len(jobs)
    })

@app.route('/api/export/<job_id>', methods=['POST'])
def export_job(job_id):
    """Export job results"""
    job = demo_jobs.get(job_id)
    
    if not job:
        return jsonify({'error': 'Job not found'}), 404
    
    if job['status'] != 'completed':
        return jsonify({'error': 'Job not completed'}), 400
    
    data = request.get_json()
    format_type = data.get('format', 'json')
    
    if format_type == 'json':
        export_data = {
            'job_id': job['id'],
            'source_type': job['source_type'],
            'source_path': job['source_path'],
            'extracted_at': job.get('completed_at'),
            'results': job.get('extracted_data', {})
        }
        
        # Create temporary file
        temp_file = f"exports/{job_id}_export.json"
        os.makedirs('exports', exist_ok=True)
        
        with open(temp_file, 'w') as f:
            json.dump(export_data, f, indent=2, default=str)
        
        return send_file(temp_file, as_attachment=True, download_name=f"extractflow_{job_id}_export.json")
    
    else:
        return jsonify({'error': 'Export format not supported'}), 400

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0-demo',
        'features': {
            'file_upload': True,
            'url_extraction': True,
            'job_tracking': True,
            'data_export': True
        }
    })

# JavaScript for frontend functionality
JS_FUNCTIONS = '''
<script>
// File upload handling
let currentJobId = null;

document.addEventListener('DOMContentLoaded', function() {
    initializeFileUpload();
    loadJobs();
});

function initializeFileUpload() {
    const fileInput = document.getElementById('fileInput');
    const uploadArea = document.getElementById('uploadArea');
    const extractBtn = document.getElementById('extractBtn');
    
    if (!fileInput || !uploadArea) return;
    
    // File input change
    fileInput.addEventListener('change', handleFileSelect);
    
    // Drag and drop
    uploadArea.addEventListener('dragover', handleDragOver);
    uploadArea.addEventListener('dragleave', handleDragLeave);
    uploadArea.addEventListener('drop', handleDrop);
    
    // Click to select file
    uploadArea.addEventListener('click', () => fileInput.click());
    
    // Extract button
    if (extractBtn) {
        extractBtn.addEventListener('click', startFileExtraction);
    }
}

function handleFileSelect(event) {
    const file = event.target.files[0];
    if (file) {
        displayFileInfo(file);
        enableExtraction();
    }
}

function handleDragOver(event) {
    event.preventDefault();
    event.currentTarget.classList.add('dragover');
}

function handleDragLeave(event) {
    event.currentTarget.classList.remove('dragover');
}

function handleDrop(event) {
    event.preventDefault();
    event.currentTarget.classList.remove('dragover');
    
    const files = event.dataTransfer.files;
    if (files.length > 0) {
        const fileInput = document.getElementById('fileInput');
        fileInput.files = files;
        handleFileSelect({ target: { files } });
    }
}

function displayFileInfo(file) {
    const fileInfo = document.getElementById('fileInfo');
    const fileName = document.getElementById('fileName');
    const fileSize = document.getElementById('fileSize');
    const fileType = document.getElementById('fileType');
    
    if (fileInfo && fileName && fileSize && fileType) {
        fileName.textContent = file.name;
        fileSize.textContent = formatFileSize(file.size);
        fileType.textContent = file.type || 'Unknown';
        fileInfo.style.display = 'block';
    }
}

function enableExtraction() {
    const extractBtn = document.getElementById('extractBtn');
    if (extractBtn) {
        extractBtn.disabled = false;
    }
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

async function startFileExtraction() {
    const fileInput = document.getElementById('fileInput');
    const extractBtn = document.getElementById('extractBtn');
    
    if (!fileInput || !fileInput.files[0]) {
        showNotification('Please select a file', 'warning');
        return;
    }
    
    const file = fileInput.files[0];
    
    // Create form data
    const formData = new FormData();
    formData.append('file', file);
    formData.append('extract_text', document.getElementById('extractText').checked);
    formData.append('extract_metadata', document.getElementById('extractMetadata').checked);
    
    // Disable button and show loading
    extractBtn.disabled = true;
    extractBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Extracting...';
    
    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showNotification('Extraction started successfully!', 'success');
            currentJobId = data.job_id;
            
            // Redirect to jobs page after delay
            setTimeout(() => {
                window.location.href = '/jobs';
            }, 2000);
        } else {
            showNotification('Extraction failed: ' + data.error, 'danger');
        }
    } catch (error) {
        showNotification('Network error: ' + error.message, 'danger');
    } finally {
        extractBtn.disabled = false;
        extractBtn.innerHTML = '<i class="fas fa-rocket"></i> Start Extraction';
    }
}

async function extractFromURL() {
    const urlInput = document.getElementById('urlInput');
    
    if (!urlInput.value) {
        showNotification('Please enter a URL', 'warning');
        return;
    }
    
    const data = {
        source: urlInput.value,
        source_type: 'web',
        extract_links: document.getElementById('extractWebLinks').checked,
        extract_images: document.getElementById('extractWebImages').checked
    };
    
    try {
        const response = await fetch('/api/extract', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            showNotification('Extraction started successfully!', 'success');
            currentJobId = result.job_id;
            
            // Redirect to jobs page
            setTimeout(() => {
                window.location.href = '/jobs';
            }, 2000);
        } else {
            showNotification('Extraction failed: ' + result.error, 'danger');
        }
    } catch (error) {
        showNotification('Network error: ' + error.message, 'danger');
    }
}

async function loadJobs() {
    try {
        const response = await fetch('/api/jobs');
        const data = await response.json();
        
        if (response.ok) {
            displayJobs(data.jobs);
        }
    } catch (error) {
        console.error('Failed to load jobs:', error);
        document.getElementById('jobsList').innerHTML = `
            <div class="text-center py-5 text-danger">
                <i class="fas fa-exclamation-triangle fa-3x mb-3"></i>
                <h4>Failed to load jobs</h4>
                <p>${error.message}</p>
            </div>
        `;
    }
}

function displayJobs(jobs) {
    const container = document.getElementById('jobsList');
    
    if (jobs.length === 0) {
        container.innerHTML = `
            <div class="text-center py-5">
                <i class="fas fa-inbox fa-3x text-muted mb-3"></i>
                <h4>No jobs yet</h4>
                <p>Create your first extraction job to get started.</p>
                <a href="/extract" class="btn btn-primary">
                    <i class="fas fa-plus"></i> Create New Job
                </a>
            </div>
        `;
        return;
    }
    
    const jobsHTML = jobs.map(job => renderJobItem(job)).join('');
    container.innerHTML = `
        <div class="table-responsive">
            <table class="table table-hover">
                <thead>
                    <tr>
                        <th>Status</th>
                        <th>Type</th>
                        <th>Source</th>
                        <th>Created</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    ${jobsHTML}
                </tbody>
            </table>
        </div>
    `;
}

function renderJobItem(job) {
    const statusColor = getStatusColor(job.status);
    const createdAt = new Date(job.created_at).toLocaleString();
    const sourceName = job.source_path.split('/').pop() || job.source_path;
    
    return `
        <tr>
            <td>
                <span class="job-status status-${job.status}">
                    ${job.status.toUpperCase()}
                </span>
            </td>
            <td>
                <i class="fas fa-${getTypeIcon(job.source_type)}"></i>
                ${job.source_type.toUpperCase()}
            </td>
            <td title="${job.source_path}">
                <div class="text-truncate" style="max-width: 200px;">
                    ${sourceName}
                </div>
            </td>
            <td>
                <small class="text-muted">${createdAt}</small>
            </td>
            <td>
                <div class="btn-group btn-group-sm">
                    <button class="btn btn-outline-primary" onclick="viewJob('${job.id}')" title="View Details">
                        <i class="fas fa-eye"></i>
                    </button>
                    ${job.status === 'completed' ? `
                        <button class="btn btn-outline-success" onclick="exportJob('${job.id}')" title="Export">
                            <i class="fas fa-download"></i>
                        </button>
                    ` : ''}
                </div>
            </td>
        </tr>
    `;
}

function getStatusColor(status) {
    switch(status) {
        case 'completed': return 'success';
        case 'processing': return 'warning';
        case 'failed': return 'danger';
        case 'pending': return 'secondary';
        default: return 'secondary';
    }
}

function getTypeIcon(type) {
    switch(type) {
        case 'pdf': return 'file-pdf';
        case 'web': return 'globe';
        case 'email': return 'envelope';
        default: return 'file';
    }
}

async function viewJob(jobId) {
    try {
        const job = await fetch(`/api/jobs/${jobId}`).then(r => r.json());
        
        if (job) {
            alert(`Job Details:\\n\\nID: ${job.id}\\nStatus: ${job.status}\\nType: ${job.source_type}\\nSource: ${job.source_path}\\n\\nThis is a demo - full details would be shown in a modal.`);
        }
    } catch (error) {
        showNotification('Failed to load job details', 'danger');
    }
}

async function exportJob(jobId) {
    try {
        const response = await fetch(`/api/export/${jobId}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ format: 'json' })
        });
        
        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `extractflow_${jobId}_export.json`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
            
            showNotification('Export downloaded successfully!', 'success');
        } else {
            showNotification('Export failed', 'danger');
        }
    } catch (error) {
        showNotification('Export failed', 'danger');
    }
}

function refreshJobs() {
    loadJobs();
    showNotification('Jobs refreshed', 'info');
}

function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    notification.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(notification);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.parentNode.removeChild(notification);
        }
    }, 5000);
}
</script>
'''

@app.route('/static/<path:filename>')
def static_files(filename):
    """Serve static files"""
    return send_file(f'static/{filename}')

if __name__ == '__main__':
    print("🚀 Starting ExtractFlow Demo...")
    print("📱 Web Interface: http://localhost:5000")
    print("🔌 API Endpoint: http://localhost:5000/api")
    print("📊 Health Check: http://localhost:5000/api/health")
    print()
    print("Features available:")
    print("✅ File upload extraction")
    print("✅ Web URL extraction") 
    print("✅ Job monitoring")
    print("✅ Data export")
    print("✅ Health checks")
    print()
    print("Press Ctrl+C to stop the server")
    print("=" * 50)
    
    app.run(host='0.0.0.0', port=5000, debug=True)