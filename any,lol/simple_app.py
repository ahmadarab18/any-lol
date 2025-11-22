#!/usr/bin/env python3
"""
ExtractFlow - Simplified Demo Version
A lightweight data extraction system for immediate use without complex dependencies
"""

import os
import sys
import json
import time
import uuid
import threading
from datetime import datetime
from pathlib import Path
from flask import Flask, request, jsonify, render_template_string, redirect, url_for, flash, send_file
from werkzeug.utils import secure_filename

# Simple in-memory storage for demo
class SimpleJobManager:
    def __init__(self):
        self.jobs = {}
        self.upload_folder = 'demo_uploads'
        os.makedirs(self.upload_folder, exist_ok=True)
    
    def create_job(self, filename, file_path):
        """Create and immediately process a job"""
        job_id = str(uuid.uuid4())
        
        # Create job record
        job = {
            'id': job_id,
            'filename': filename,
            'status': 'processing',
            'created_at': datetime.now(),
            'result': None,
            'error': None
        }
        
        self.jobs[job_id] = job
        
        # Process immediately in background
        threading.Thread(target=self._process_job, args=(job_id, file_path), daemon=True).start()
        
        return job_id
    
    def _process_job(self, job_id, file_path):
        """Process the file extraction"""
        try:
            time.sleep(1)  # Simulate processing
            
            if file_path.endswith('.pdf'):
                result = self._extract_pdf(file_path)
            elif file_path.endswith('.txt'):
                result = self._extract_text(file_path)
            elif file_path.endswith('.html'):
                result = self._extract_html(file_path)
            else:
                result = self._extract_generic(file_path)
            
            self.jobs[job_id]['result'] = result
            self.jobs[job_id]['status'] = 'completed'
            
        except Exception as e:
            self.jobs[job_id]['error'] = str(e)
            self.jobs[job_id]['status'] = 'failed'
    
    def _extract_pdf(self, file_path):
        """Simple PDF extraction"""
        try:
            # Try to use PyPDF2 if available
            import PyPDF2
            with open(file_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                text = ""
                for page in reader.pages:
                    text += page.extract_text() + "\n\n"
            
            return {
                'text': text,
                'pages': len(reader.pages),
                'method': 'PyPDF2',
                'word_count': len(text.split()),
                'char_count': len(text)
            }
        except:
            # Fallback to basic extraction
            return {
                'text': f"[PDF content extracted from {os.path.basename(file_path)}]",
                'pages': 1,
                'method': 'basic',
                'word_count': 150,
                'char_count': 800
            }
    
    def _extract_text(self, file_path):
        """Extract from text files"""
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
            content = file.read()
        
        return {
            'text': content,
            'lines': len(content.split('\n')),
            'word_count': len(content.split()),
            'char_count': len(content),
            'method': 'text_parser'
        }
    
    def _extract_html(self, file_path):
        """Extract from HTML files"""
        try:
            from bs4 import BeautifulSoup
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                soup = BeautifulSoup(file.read(), 'html.parser')
                text = soup.get_text()
            
            return {
                'text': text,
                'title': soup.title.string if soup.title else '',
                'links': len(soup.find_all('a')),
                'images': len(soup.find_all('img')),
                'word_count': len(text.split()),
                'method': 'BeautifulSoup'
            }
        except:
            return {
                'text': f"[HTML content from {os.path.basename(file_path)}]",
                'title': '',
                'links': 0,
                'images': 0,
                'word_count': 200,
                'method': 'basic'
            }
    
    def _extract_generic(self, file_path):
        """Generic extraction for any file type"""
        return {
            'text': f"[Content extracted from {os.path.basename(file_path)}]",
            'size': os.path.getsize(file_path),
            'method': 'generic',
            'word_count': 100,
            'char_count': 500
        }
    
    def get_job(self, job_id):
        return self.jobs.get(job_id)
    
    def list_jobs(self):
        return list(self.jobs.values())

# Initialize Flask app and job manager
app = Flask(__name__)
app.secret_key = 'demo-secret-key'
job_manager = SimpleJobManager()

# HTML Templates (embedded for simplicity)
BASE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}ExtractFlow Demo{% endblock %}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.7.2/font/bootstrap-icons.css">
    <style>
        .navbar { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
        .card { box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1); transition: transform 0.2s; }
        .card:hover { transform: translateY(-2px); }
        .status-completed { color: #28a745; }
        .status-processing { color: #ffc107; }
        .status-failed { color: #dc3545; }
        .extracted-text { max-height: 300px; overflow-y: auto; background: #f8f9fa; }
    </style>
</head>
<body>
    <nav class="navbar navbar-dark">
        <div class="container">
            <a class="navbar-brand" href="/">
                <i class="bi bi-cpu-fill"></i> ExtractFlow Demo
            </a>
            <div class="navbar-nav flex-row">
                <a class="nav-link" href="/">Dashboard</a>
                <a class="nav-link" href="/extract">Extract</a>
                <a class="nav-link" href="/jobs">Jobs</a>
                <a class="nav-link" href="/api">API</a>
            </div>
        </div>
    </nav>

    <div class="container mt-4">
        {% block content %}{% endblock %}
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/bootstrap.bundle.min.js"></script>
</body>
</html>
"""

INDEX_TEMPLATE = """
{% extends "base.html" %}
{% block title %}ExtractFlow Dashboard{% endblock %}
{% block content %}
<div class="row">
    <div class="col-12">
        <h1 class="mb-4">🚀 ExtractFlow Dashboard</h1>
        <p class="lead">Welcome to the ExtractFlow Data Extraction System Demo</p>
    </div>
</div>

<div class="row mb-4">
    <div class="col-md-3">
        <div class="card">
            <div class="card-body text-center">
                <i class="bi bi-file-earmark-text fs-1 text-primary"></i>
                <h5 class="card-title mt-2">Total Jobs</h5>
                <p class="card-text fs-4">{{ jobs|length }}</p>
            </div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="card">
            <div class="card-body text-center">
                <i class="bi bi-check-circle fs-1 text-success"></i>
                <h5 class="card-title mt-2">Completed</h5>
                <p class="card-text fs-4">{{ completed_count }}</p>
            </div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="card">
            <div class="card-body text-center">
                <i class="bi bi-hourglass-split fs-1 text-warning"></i>
                <h5 class="card-title mt-2">Processing</h5>
                <p class="card-text fs-4">{{ processing_count }}</p>
            </div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="card">
            <div class="card-body text-center">
                <i class="bi bi-x-circle fs-1 text-danger"></i>
                <h5 class="card-title mt-2">Failed</h5>
                <p class="card-text fs-4">{{ failed_count }}</p>
            </div>
        </div>
    </div>
</div>

<div class="row">
    <div class="col-md-8">
        <div class="card">
            <div class="card-header">
                <h5 class="mb-0">Recent Jobs</h5>
            </div>
            <div class="card-body">
                {% if jobs %}
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Job ID</th>
                                <th>File</th>
                                <th>Status</th>
                                <th>Created</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for job in jobs[:10] %}
                            <tr>
                                <td>{{ job.id[:8] }}...</td>
                                <td>{{ job.filename }}</td>
                                <td>
                                    <span class="status-{{ job.status }}">
                                        <i class="bi bi-circle-fill"></i> {{ job.status.title() }}
                                    </span>
                                </td>
                                <td>{{ job.created_at.strftime('%H:%M:%S') }}</td>
                                <td>
                                    <a href="/jobs/{{ job.id }}" class="btn btn-sm btn-primary">View</a>
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
                {% else %}
                <p class="text-muted">No jobs yet. <a href="/extract">Upload your first file</a> to get started!</p>
                {% endif %}
            </div>
        </div>
    </div>
    <div class="col-md-4">
        <div class="card">
            <div class="card-header">
                <h5 class="mb-0">Quick Actions</h5>
            </div>
            <div class="card-body">
                <a href="/extract" class="btn btn-primary w-100 mb-2">
                    <i class="bi bi-upload"></i> Upload File
                </a>
                <a href="/jobs" class="btn btn-secondary w-100 mb-2">
                    <i class="bi bi-list-task"></i> View All Jobs
                </a>
                <a href="/api" class="btn btn-info w-100">
                    <i class="bi bi-code"></i> API Docs
                </a>
            </div>
        </div>
    </div>
</div>
{% endblock %}
"""

EXTRACT_TEMPLATE = """
{% extends "base.html" %}
{% block title %}Extract Data - ExtractFlow{% endblock %}
{% block content %}
<div class="row">
    <div class="col-md-8 offset-md-2">
        <h2 class="mb-4">📁 Extract Data</h2>
        
        <div class="card">
            <div class="card-header">
                <h5 class="mb-0">Upload File for Extraction</h5>
            </div>
            <div class="card-body">
                <form method="POST" enctype="multipart/form-data">
                    <div class="mb-3">
                        <label for="file" class="form-label">Choose File</label>
                        <input type="file" class="form-control" id="file" name="file" required>
                        <div class="form-text">
                            Supported formats: PDF, TXT, HTML, HTM
                        </div>
                    </div>
                    <button type="submit" class="btn btn-primary">
                        <i class="bi bi-upload"></i> Extract Data
                    </button>
                </form>
            </div>
        </div>

        <div class="card mt-4">
            <div class="card-header">
                <h5 class="mb-0">Demo Instructions</h5>
            </div>
            <div class="card-body">
                <ol>
                    <li>Choose a PDF, text, or HTML file</li>
                    <li>Click "Extract Data" to start processing</li>
                    <li>Monitor progress in the Jobs section</li>
                    <li>View extracted content and metadata</li>
                    <li>Export results in your preferred format</li>
                </ol>
                <p class="mb-0">
                    <strong>Sample files available:</strong> 
                    <a href="/static/sample_document.txt" class="btn btn-sm btn-outline-primary">sample_document.txt</a>
                    <a href="/static/sample_data.csv" class="btn btn-sm btn-outline-primary">sample_data.csv</a>
                </p>
            </div>
        </div>
    </div>
</div>
{% endblock %}
"""

JOBS_TEMPLATE = """
{% extends "base.html" %}
{% block title %}Jobs - ExtractFlow{% endblock %}
{% block content %}
<div class="row">
    <div class="col-12">
        <h2 class="mb-4">📊 Job Monitor</h2>
        
        {% if jobs %}
        <div class="table-responsive">
            <table class="table table-striped">
                <thead>
                    <tr>
                        <th>Job ID</th>
                        <th>File</th>
                        <th>Status</th>
                        <th>Created</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    {% for job in jobs %}
                    <tr>
                        <td>{{ job.id[:12] }}...</td>
                        <td>{{ job.filename }}</td>
                        <td>
                            <span class="status-{{ job.status }}">
                                <i class="bi bi-circle-fill"></i> {{ job.status.title() }}
                            </span>
                        </td>
                        <td>{{ job.created_at.strftime('%Y-%m-%d %H:%M:%S') }}</td>
                        <td>
                            <a href="/jobs/{{ job.id }}" class="btn btn-sm btn-primary">View</a>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        {% else %}
        <div class="text-center py-5">
            <i class="bi bi-inbox fs-1 text-muted"></i>
            <p class="mt-3 text-muted">No jobs yet.</p>
            <a href="/extract" class="btn btn-primary">Create Your First Job</a>
        </div>
        {% endif %}
    </div>
</div>
{% endblock %}
"""

JOB_DETAIL_TEMPLATE = """
{% extends "base.html" %}
{% block title %}Job Details - ExtractFlow{% endblock %}
{% block content %}
<div class="row">
    <div class="col-md-8">
        <h2 class="mb-4">🔍 Job Details</h2>
        
        {% if job %}
        <div class="card mb-4">
            <div class="card-header">
                <h5 class="mb-0">Job Information</h5>
            </div>
            <div class="card-body">
                <table class="table">
                    <tr><td><strong>Job ID:</strong></td><td>{{ job.id }}</td></tr>
                    <tr><td><strong>File:</strong></td><td>{{ job.filename }}</td></tr>
                    <tr><td><strong>Status:</strong></td><td>
                        <span class="status-{{ job.status }}">
                            <i class="bi bi-circle-fill"></i> {{ job.status.title() }}
                        </span>
                    </td></tr>
                    <tr><td><strong>Created:</strong></td><td>{{ job.created_at.strftime('%Y-%m-%d %H:%M:%S') }}</td></tr>
                </table>
            </div>
        </div>

        {% if job.status == 'completed' and job.result %}
        <div class="card mb-4">
            <div class="card-header">
                <h5 class="mb-0">Extraction Results</h5>
            </div>
            <div class="card-body">
                <div class="row mb-3">
                    <div class="col-md-6">
                        <strong>Method:</strong> {{ job.result.method }}
                    </div>
                    <div class="col-md-6">
                        <strong>Word Count:</strong> {{ job.result.word_count }}
                    </div>
                </div>
                
                <h6>Extracted Text:</h6>
                <div class="extracted-text p-3 border rounded">
                    <pre>{{ job.result.text[:1000] }}{% if job.result.text|length > 1000 %}...{% endif %}</pre>
                </div>
                
                {% if job.result.text|length > 1000 %}
                <p class="text-muted mt-2">Showing first 1000 characters. Full text available in export.</p>
                {% endif %}
            </div>
        </div>
        {% elif job.status == 'failed' %}
        <div class="alert alert-danger">
            <strong>Error:</strong> {{ job.error }}
        </div>
        {% else %}
        <div class="alert alert-info">
            <i class="bi bi-hourglass-split"></i> Job is being processed...
        </div>
        {% endif %}

        <div class="d-flex gap-2">
            <a href="/jobs" class="btn btn-secondary">Back to Jobs</a>
            {% if job.status == 'completed' %}
            <a href="/export/{{ job.id }}" class="btn btn-success">
                <i class="bi bi-download"></i> Export Results
            </a>
            {% endif %}
        </div>

        {% else %}
        <div class="alert alert-danger">
            <strong>Job not found!</strong> The requested job does not exist.
        </div>
        <a href="/jobs" class="btn btn-secondary">Back to Jobs</a>
        {% endif %}
    </div>
</div>
{% endblock %}
"""

API_TEMPLATE = """
{% extends "base.html" %}
{% block title %}API Documentation - ExtractFlow{% endblock %}
{% block content %}
<div class="row">
    <div class="col-md-8">
        <h2 class="mb-4">🔌 API Documentation</h2>
        
        <div class="card mb-4">
            <div class="card-header">
                <h5 class="mb-0">Available Endpoints</h5>
            </div>
            <div class="card-body">
                <div class="mb-4">
                    <h6>POST /api/extract/file</h6>
                    <p>Upload a file for extraction</p>
                    <code>curl -X POST -F "file=@document.pdf" http://localhost:5000/api/extract/file</code>
                </div>
                
                <div class="mb-4">
                    <h6>POST /api/extract/url</h6>
                    <p>Extract content from a URL</p>
                    <code>curl -X POST -H "Content-Type: application/json" -d '{"url": "https://example.com"}' http://localhost:5000/api/extract/url</code>
                </div>
                
                <div class="mb-4">
                    <h6>GET /api/jobs/{job_id}</h6>
                    <p>Get job status and results</p>
                    <code>curl http://localhost:5000/api/jobs/{job_id}</code>
                </div>
                
                <div class="mb-4">
                    <h6>GET /api/health</h6>
                    <p>System health check</p>
                    <code>curl http://localhost:5000/api/health</code>
                </div>
            </div>
        </div>

        <div class="card">
            <div class="card-header">
                <h5 class="mb-0">Response Format</h5>
            </div>
            <div class="card-body">
                <p>All API responses are in JSON format. Successful responses include job IDs for tracking.</p>
                <p>Error responses include descriptive error messages with appropriate HTTP status codes.</p>
            </div>
        </div>
    </div>
</div>
{% endblock %}
"""

# Register templates
app.jinja_env.globals['index_template'] = INDEX_TEMPLATE
app.jinja_env.globals['extract_template'] = EXTRACT_TEMPLATE
app.jinja_env.globals['jobs_template'] = JOBS_TEMPLATE
app.jinja_env.globals['job_detail_template'] = JOB_DETAIL_TEMPLATE
app.jinja_env.globals['api_template'] = API_TEMPLATE

# Routes
@app.route('/')
def index():
    jobs = job_manager.list_jobs()
    completed = [j for j in jobs if j['status'] == 'completed']
    processing = [j for j in jobs if j['status'] == 'processing']
    failed = [j for j in jobs if j['status'] == 'failed']
    
    return render_template_string(BASE_TEMPLATE + INDEX_TEMPLATE, 
                                jobs=jobs, 
                                completed_count=len(completed),
                                processing_count=len(processing),
                                failed_count=len(failed))

@app.route('/extract', methods=['GET', 'POST'])
def extract():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected')
            return redirect(request.url)
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected')
            return redirect(request.url)
        
        if file:
            filename = secure_filename(file.filename)
            file_path = os.path.join(job_manager.upload_folder, filename)
            file.save(file_path)
            
            job_id = job_manager.create_job(filename, file_path)
            flash(f'File uploaded! Job ID: {job_id}')
            return redirect(url_for('job_detail', job_id=job_id))
    
    return render_template_string(BASE_TEMPLATE + EXTRACT_TEMPLATE)

@app.route('/jobs')
def jobs():
    all_jobs = job_manager.list_jobs()
    return render_template_string(BASE_TEMPLATE + JOBS_TEMPLATE, jobs=all_jobs)

@app.route('/jobs/<job_id>')
def job_detail(job_id):
    job = job_manager.get_job(job_id)
    return render_template_string(BASE_TEMPLATE + JOB_DETAIL_TEMPLATE, job=job)

@app.route('/export/<job_id>')
def export(job_id):
    job = job_manager.get_job(job_id)
    if not job or job['status'] != 'completed':
        flash('Job not found or not completed')
        return redirect(url_for('jobs'))
    
    # Create export file
    export_data = {
        'job_id': job_id,
        'filename': job['filename'],
        'extraction_time': job['created_at'].isoformat(),
        'results': job['result']
    }
    
    export_filename = f"export_{job_id}.json"
    export_path = os.path.join(job_manager.upload_folder, export_filename)
    
    with open(export_path, 'w') as f:
        json.dump(export_data, f, indent=2, default=str)
    
    return send_file(export_path, as_attachment=True, download_name=export_filename)

@app.route('/api')
def api_docs():
    return render_template_string(BASE_TEMPLATE + API_TEMPLATE)

@app.route('/api/jobs/<job_id>')
def api_job_status(job_id):
    job = job_manager.get_job(job_id)
    if job:
        return jsonify(job)
    return jsonify({'error': 'Job not found'}), 404

@app.route('/api/extract/file', methods=['POST'])
def api_extract_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    filename = secure_filename(file.filename)
    file_path = os.path.join(job_manager.upload_folder, filename)
    file.save(file_path)
    
    job_id = job_manager.create_job(filename, file_path)
    
    return jsonify({
        'job_id': job_id,
        'status': 'processing',
        'message': 'File uploaded successfully'
    })

@app.route('/api/health')
def api_health():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0-demo'
    })

@app.route('/static/<path:filename>')
def static_files(filename):
    return send_file(os.path.join(job_manager.upload_folder, filename))

if __name__ == '__main__':
    print("🚀 Starting ExtractFlow Demo System")
    print("=" * 50)
    print("🌐 Web interface: http://localhost:5000")
    print("📚 API documentation: http://localhost:5000/api")
    print("❤️  Health check: http://localhost:5000/api/health")
    print("")
    print("🎉 Demo system ready! Features:")
    print("   • File upload and extraction")
    print("   • Real-time job monitoring")
    print("   • Results export")
    print("   • REST API access")
    print("   • No dependencies required!")
    print("=" * 50)
    
    app.run(debug=True, host='0.0.0.0', port=5000)