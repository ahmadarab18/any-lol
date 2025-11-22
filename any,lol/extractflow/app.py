"""
ExtractFlow - Production Data Extraction Platform
================================================

A comprehensive data extraction system built for production deployment.
Handles PDF processing, web scraping, email parsing, and data transformation
with enterprise-grade features including authentication, monitoring, and scaling.
"""

import os
import sys
import json
import logging
import asyncio
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, asdict
from enum import Enum
import hashlib
import uuid
import tempfile
import shutil
from pathlib import Path

# Core Flask and web framework
from flask import Flask, request, jsonify, render_template, send_file, session, redirect, url_for, flash
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, FileField, TextAreaField, SelectField, BooleanField
from wtforms.validators import DataRequired, Email, Length, ValidationError
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
from functools import wraps

# Data processing and extraction
import pandas as pd
import numpy as np
from PIL import Image
import cv2

# PDF processing
import PyPDF2
import pdfplumber
import fitz  # PyMuPDF

# Email processing
import imaplib
import email
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Web scraping
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# OCR and AI processing
try:
    import pytesseract
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    print("⚠️  PyTesseract not available. OCR functionality disabled.")

# Database and ORM
try:
    from flask_sqlalchemy import SQLAlchemy
    DB_AVAILABLE = True
except ImportError:
    DB_AVAILABLE = False
    print("⚠️  Flask-SQLAlchemy not available. Database functionality disabled.")

# Configuration and utilities
from datetime import datetime, timedelta
import redis
from celery import Celery
from celery.result import AsyncResult

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('extractflow.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Configuration
class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///extractflow.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = 'uploads'
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB
    ALLOWED_EXTENSIONS = {'.pdf', '.eml', '.txt', '.docx', '.png', '.jpg', '.jpeg'}
    
    # Redis configuration for caching and job queues
    REDIS_URL = os.environ.get('REDIS_URL') or 'redis://localhost:6379/0'
    
    # Celery configuration
    CELERY_BROKER_URL = REDIS_URL
    CELERY_RESULT_BACKEND = REDIS_URL
    
    # Security settings
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or SECRET_KEY
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    
    # Processing settings
    OCR_LANGUAGE = 'eng'
    WEB_SCRAPING_TIMEOUT = 30
    SELENIUM_WAIT_TIME = 5
    
    # API settings
    API_RATE_LIMIT = "1000 per hour"

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
if DB_AVAILABLE:
    db = SQLAlchemy(app)
else:
    db = None

CORS(app, resources={r"/api/*": {"origins": "*"}})

# Initialize Celery for background tasks
celery = Celery(
    app.import_name,
    broker=app.config['CELERY_BROKER_URL'],
    backend=app.config['CELERY_RESULT_BACKEND']
)

# Login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Create upload directory
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('exports', exist_ok=True)
os.makedirs('logs', exist_ok=True)

# Data Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    jobs = db.relationship('ExtractionJob', backref='user', lazy=True)
    api_keys = db.relationship('APIKey', backref='user', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class APIKey(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(255), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_used = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    permissions = db.Column(db.JSON, default=lambda: ['read', 'write'])

class ExtractionJob(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    source_type = db.Column(db.String(50), nullable=False)  # pdf, email, web, api
    source_path = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, processing, completed, failed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    extracted_data = db.Column(db.JSON)
    error_message = db.Column(db.Text)
    file_hash = db.Column(db.String(64))
    processing_time = db.Column(db.Float)  # seconds
    
    # Processing options
    extract_tables = db.Column(db.Boolean, default=True)
    extract_images = db.Column(db.Boolean, default=False)
    use_ocr = db.Column(db.Boolean, default=False)
    
    # Results metadata
    text_length = db.Column(db.Integer)
    table_count = db.Column(db.Integer)
    page_count = db.Column(db.Integer)
    image_count = db.Column(db.Integer)

# Forms
class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    submit = SubmitField('Register')
    
    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Username already taken.')
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email already registered.')

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class ExtractionForm(FlaskForm):
    source_type = SelectField('Source Type', choices=[
        ('pdf', 'PDF Document'),
        ('web', 'Web URL'),
        ('email', 'Email File')
    ], validators=[DataRequired()])
    source_input = StringField('Source (URL or description)')
    file_upload = FileField('Or Upload File')
    extract_tables = BooleanField('Extract Tables', default=True)
    extract_images = BooleanField('Extract Images')
    use_ocr = BooleanField('Use OCR')
    submit = SubmitField('Start Extraction')

# Authentication decorators
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        if 'Authorization' in request.headers:
            token = request.headers['Authorization'].split(' ')[1]
        
        if not token:
            return jsonify({'message': 'Token is missing'}), 401
        
        try:
            data = jwt.decode(token, app.config['JWT_SECRET_KEY'], algorithms=['HS256'])
            current_user = User.query.get(data['user_id'])
            if not current_user:
                raise RuntimeError('User not found')
        except:
            return jsonify({'message': 'Token is invalid'}), 401
        
        return f(current_user, *args, **kwargs)
    
    return decorated

# Core Extraction Classes
class DataExtractor:
    """Base class for all data extraction methods"""
    
    def __init__(self):
        self.supported_formats = []
        self.name = "BaseExtractor"
    
    def can_extract(self, source: str) -> bool:
        """Check if this extractor can handle the source"""
        raise NotImplementedError
    
    def extract(self, source: str, **kwargs) -> Dict[str, Any]:
        """Extract data from source"""
        raise NotImplementedError

class PDFExtractor(DataExtractor):
    """Advanced PDF data extraction with multiple strategies"""
    
    def __init__(self):
        super().__init__()
        self.name = "PDFExtractor"
        self.supported_formats = ['.pdf']
    
    def can_extract(self, source: str) -> bool:
        return source.lower().endswith('.pdf')
    
    def extract(self, source: str, extract_tables: bool = True, 
                extract_images: bool = False, use_ocr: bool = False) -> Dict[str, Any]:
        """Extract data from PDF using multiple strategies"""
        
        results = {
            'text': '',
            'tables': [],
            'metadata': {},
            'pages': [],
            'images': [],
            'extracted_at': datetime.utcnow().isoformat()
        }
        
        try:
            # Method 1: pdfplumber for text and tables
            text_content, tables = self._extract_with_pdfplumber(source, extract_tables)
            results['text'] = text_content
            results['tables'] = tables
            
            # Method 2: PyPDF2 for metadata
            metadata = self._extract_metadata(source)
            results['metadata'] = metadata
            
            # Method 3: Extract images if requested
            if extract_images:
                images = self._extract_images(source)
                results['images'] = images
            
            # Method 4: OCR if requested and available
            if use_ocr and OCR_AVAILABLE:
                ocr_text = self._extract_with_ocr(source)
                if ocr_text:
                    results['text'] += f"\n\n[OCR Text]\n{ocr_text}"
            
            # Extract page-level information
            results['pages'] = self._extract_page_info(source)
            
            logger.info(f"PDF extraction completed: {len(results['text'])} chars, {len(results['tables'])} tables")
            
        except Exception as e:
            logger.error(f"PDF extraction failed: {str(e)}")
            raise Exception(f"PDF extraction failed: {str(e)}")
        
        return results
    
    def _extract_with_pdfplumber(self, pdf_path: str, extract_tables: bool) -> tuple:
        """Extract text and tables using pdfplumber"""
        text_content = ""
        tables = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    # Extract text
                    page_text = page.extract_text()
                    if page_text:
                        text_content += f"\n[Page {page_num}]\n{page_text}\n"
                    
                    # Extract tables
                    if extract_tables:
                        page_tables = page.extract_tables()
                        for table_idx, table in enumerate(page_tables):
                            if table:
                                table_data = {
                                    'page': page_num,
                                    'table_index': table_idx,
                                    'data': table,
                                    'bbox': page.find_tables()[table_idx].bbox if page.find_tables() else None
                                }
                                tables.append(table_data)
        except Exception as e:
            logger.error(f"pdfplumber extraction failed: {str(e)}")
        
        return text_content, tables
    
    def _extract_metadata(self, pdf_path: str) -> Dict[str, Any]:
        """Extract PDF metadata using PyPDF2"""
        metadata = {}
        
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                
                # Basic metadata
                metadata['page_count'] = len(reader.pages)
                metadata['encrypted'] = reader.is_encrypted
                
                # Document metadata
                if reader.metadata:
                    metadata['title'] = reader.metadata.get('/Title', '')
                    metadata['author'] = reader.metadata.get('/Author', '')
                    metadata['subject'] = reader.metadata.get('/Subject', '')
                    metadata['creator'] = reader.metadata.get('/Creator', '')
                    metadata['producer'] = reader.metadata.get('/Producer', '')
                    metadata['creation_date'] = str(reader.metadata.get('/CreationDate', ''))
                    metadata['modification_date'] = str(reader.metadata.get('/ModDate', ''))
        except Exception as e:
            logger.error(f"Metadata extraction failed: {str(e)}")
        
        return metadata
    
    def _extract_images(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Extract images from PDF"""
        images = []
        
        try:
            doc = fitz.open(pdf_path)
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                image_list = page.get_images()
                
                for img_index, img in enumerate(image_list):
                    xref = img[0]
                    base_image = doc.extract_image(xref)
                    image_bytes = base_image["image"]
                    
                    images.append({
                        'page': page_num + 1,
                        'index': img_index,
                        'size': len(image_bytes),
                        'ext': base_image["ext"]
                    })
            
            doc.close()
        except Exception as e:
            logger.error(f"Image extraction failed: {str(e)}")
        
        return images
    
    def _extract_with_ocr(self, pdf_path: str) -> str:
        """Extract text using OCR (for scanned PDFs)"""
        if not OCR_AVAILABLE:
            logger.warning("OCR not available")
            return ""
        
        ocr_text = ""
        
        try:
            doc = fitz.open(pdf_path)
            
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                pix = page.get_pixmap()
                
                # Convert to PIL Image
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                
                # Run OCR
                text = pytesseract.image_to_string(img, lang=app.config['OCR_LANGUAGE'])
                ocr_text += f"\n[Page {page_num + 1}]\n{text}\n"
            
            doc.close()
            
        except Exception as e:
            logger.error(f"OCR extraction failed: {str(e)}")
        
        return ocr_text
    
    def _extract_page_info(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Extract page-level information"""
        pages = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    page_info = {
                        'page_number': page_num,
                        'width': page.width,
                        'height': page.height,
                        'text_length': len(page.extract_text() or ''),
                        'image_count': len(page.images),
                        'table_count': len(page.find_tables() or [])
                    }
                    pages.append(page_info)
        except Exception as e:
            logger.error(f"Page info extraction failed: {str(e)}")
        
        return pages

class WebExtractor(DataExtractor):
    """Extract data from websites and web pages"""
    
    def __init__(self):
        super().__init__()
        self.name = "WebExtractor"
        self.supported_formats = ['http://', 'https://']
    
    def can_extract(self, source: str) -> bool:
        return source.startswith('http://') or source.startswith('https://')
    
    def extract(self, source: str, extract_links: bool = True, 
                extract_images: bool = False, use_selenium: bool = False,
                wait_time: int = 3) -> Dict[str, Any]:
        """Extract data from web source"""
        
        results = {
            'url': source,
            'title': '',
            'text': '',
            'links': [],
            'images': [],
            'metadata': {},
            'structured_data': {},
            'extracted_at': datetime.utcnow().isoformat()
        }
        
        try:
            if use_selenium:
                # Use Selenium for JavaScript-heavy sites
                results.update(self._extract_with_selenium(source, wait_time))
            else:
                # Use requests/BeautifulSoup for static sites
                results.update(self._extract_with_requests(source))
            
            # Extract additional data if requested
            if extract_links:
                results['links'] = self._extract_links(results['text'], source)
            
            if extract_images:
                results['images'] = self._extract_images(source)
            
            # Extract structured data (JSON-LD, microdata)
            results['structured_data'] = self._extract_structured_data(results['text'])
            
            logger.info(f"Web extraction completed: {source}")
            
        except Exception as e:
            logger.error(f"Web extraction failed: {str(e)}")
            raise Exception(f"Web extraction failed: {str(e)}")
        
        return results
    
    def _extract_with_requests(self, url: str) -> Dict[str, Any]:
        """Extract data using requests and BeautifulSoup"""
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=app.config['WEB_SCRAPING_TIMEOUT'])
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Extract title
        title = soup.find('title')
        title_text = title.get_text().strip() if title else ""
        
        # Extract main text
        text = soup.get_text()
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        return {
            'title': title_text,
            'text': text,
            'metadata': {
                'status_code': response.status_code,
                'content_type': response.headers.get('content-type', ''),
                'content_length': len(response.content)
            }
        }
    
    def _extract_with_selenium(self, url: str, wait_time: int) -> Dict[str, Any]:
        """Extract data using Selenium for JavaScript sites"""
        
        # Setup Chrome options
        options = Options()
        options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        
        driver = webdriver.Chrome(options=options)
        
        try:
            driver.get(url)
            
            # Wait for page to load
            WebDriverWait(driver, wait_time).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Additional wait for dynamic content
            driver.implicitly_wait(wait_time)
            
            # Extract data
            title = driver.title
            text = driver.find_element(By.TAG_NAME, "body").text
            
            return {
                'title': title,
                'text': text,
                'metadata': {
                    'selenium_used': True,
                    'wait_time': wait_time
                }
            }
            
        finally:
            driver.quit()
    
    def _extract_links(self, html_content: str, base_url: str) -> List[str]:
        """Extract links from HTML content"""
        soup = BeautifulSoup(html_content, 'html.parser')
        links = []
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            if href.startswith('http'):
                links.append(href)
            elif href.startswith('/'):
                from urllib.parse import urljoin
                links.append(urljoin(base_url, href))
        
        return links[:100]  # Limit to prevent abuse
    
    def _extract_images(self, url: str) -> List[str]:
        """Extract image URLs from web page"""
        try:
            response = requests.get(url, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            images = []
            for img in soup.find_all('img'):
                src = img.get('src')
                if src:
                    from urllib.parse import urljoin
                    absolute_url = urljoin(url, src)
                    images.append(absolute_url)
            
            return images[:50]  # Limit to prevent abuse
        except:
            return []
    
    def _extract_structured_data(self, html_content: str) -> Dict[str, Any]:
        """Extract structured data (JSON-LD, microdata)"""
        soup = BeautifulSoup(html_content, 'html.parser')
        structured_data = {}
        
        # Look for JSON-LD scripts
        json_scripts = soup.find_all('script', type='application/ld+json')
        for script in json_scripts:
            try:
                data = json.loads(script.string)
                structured_data['json_ld'] = data
            except:
                pass
        
        return structured_data

class EmailExtractor(DataExtractor):
    """Extract data from emails and attachments"""
    
    def __init__(self):
        super().__init__()
        self.name = "EmailExtractor"
    
    def can_extract(self, source: str) -> bool:
        return source.lower().endswith('.eml')
    
    def extract(self, source: str, extract_attachments: bool = True) -> Dict[str, Any]:
        """Extract data from email file"""
        
        results = {
            'emails': [],
            'attachments': [],
            'metadata': {
                'total_emails': 0,
                'processed_emails': 0,
                'extracted_attachments': 0
            },
            'extracted_at': datetime.utcnow().isoformat()
        }
        
        try:
            with open(source, 'rb') as f:
                msg = email.message_from_bytes(f.read())
                email_data = self._parse_email(msg)
                results['emails'] = [email_data]
            
            results['metadata']['total_emails'] = len(results['emails'])
            results['metadata']['processed_emails'] = len(results['emails'])
            
            # Process attachments if requested
            if extract_attachments:
                for email_data in results['emails']:
                    attachments = email_data.get('attachments', [])
                    results['attachments'].extend(attachments)
                    results['metadata']['extracted_attachments'] += len(attachments)
            
            logger.info(f"Email extraction completed: {len(results['emails'])} emails, {len(results['attachments'])} attachments")
            
        except Exception as e:
            logger.error(f"Email extraction failed: {str(e)}")
            raise Exception(f"Email extraction failed: {str(e)}")
        
        return results
    
    def _parse_email(self, msg: email.message.Message) -> Dict[str, Any]:
        """Parse email message and extract data"""
        
        email_data = {
            'message_id': msg.get('Message-ID', ''),
            'from': msg.get('From', ''),
            'to': msg.get('To', ''),
            'subject': msg.get('Subject', ''),
            'date': msg.get('Date', ''),
            'body': '',
            'attachments': [],
            'headers': dict(msg.items())
        }
        
        # Extract body and attachments
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get('Content-Disposition', ''))
                
                if content_type == 'text/plain' and 'attachment' not in content_disposition:
                    email_data['body'] = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                
                elif 'attachment' in content_disposition:
                    filename = part.get_filename()
                    if filename:
                        attachment = {
                            'filename': filename,
                            'content_type': content_type,
                            'size': len(part.get_payload(decode=True))
                        }
                        email_data['attachments'].append(attachment)
        else:
            email_data['body'] = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
        
        return email_data

class DataTransformationEngine:
    """Transform extracted data into various formats"""
    
    def __init__(self):
        self.transformers = {
            'csv': self._to_csv,
            'json': self._to_json,
            'excel': self._to_excel,
            'sql': self._to_sql,
            'xml': self._to_xml,
            'parquet': self._to_parquet
        }
    
    def transform(self, data: Dict[str, Any], format: str, **kwargs) -> str:
        """Transform data to specified format"""
        
        if format not in self.transformers:
            raise ValueError(f"Unsupported format: {format}")
        
        return self.transformers[format](data, **kwargs)
    
    def _to_csv(self, data: Dict[str, Any], **kwargs) -> str:
        """Convert data to CSV format"""
        output_file = kwargs.get('output_file', 'output.csv')
        
        # Handle tables data
        if 'tables' in data and data['tables']:
            all_data = []
            for table in data['tables']:
                table_data = table.get('data', [])
                all_data.extend(table_data)
            
            if all_data:
                df = pd.DataFrame(all_data)
                df.to_csv(output_file, index=False)
                return output_file
        
        # Handle text data
        if 'text' in data:
            lines = data['text'].split('\n')
            df = pd.DataFrame({'content': lines})
            df.to_csv(output_file, index=False)
            return output_file
        
        return ""
    
    def _to_json(self, data: Dict[str, Any], **kwargs) -> str:
        """Convert data to JSON format"""
        output_file = kwargs.get('output_file', 'output.json')
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
        
        return output_file
    
    def _to_excel(self, data: Dict[str, Any], **kwargs) -> str:
        """Convert data to Excel format"""
        output_file = kwargs.get('output_file', 'output.xlsx')
        
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            # Text content
            if 'text' in data:
                lines = data['text'].split('\n')
                df_text = pd.DataFrame({'content': lines})
                df_text.to_excel(writer, sheet_name='Text', index=False)
            
            # Tables
            if 'tables' in data:
                for i, table in enumerate(data['tables']):
                    table_data = table.get('data', [])
                    if table_data:
                        df_table = pd.DataFrame(table_data)
                        df_table.to_excel(writer, sheet_name=f'Table_{i+1}', index=False)
            
            # Metadata
            if 'metadata' in data:
                df_meta = pd.DataFrame([data['metadata']])
                df_meta.to_excel(writer, sheet_name='Metadata', index=False)
        
        return output_file
    
    def _to_sql(self, data: Dict[str, Any], **kwargs) -> str:
        """Convert data to SQL insert statements"""
        output_file = kwargs.get('output_file', 'output.sql')
        table_name = kwargs.get('table_name', 'extracted_data')
        
        sql_statements = []
        
        # Create table statement
        sql_statements.append(f"CREATE TABLE IF NOT EXISTS {table_name} (")
        sql_statements.append("  id INTEGER PRIMARY KEY AUTOINCREMENT,")
        sql_statements.append("  source_type TEXT,")
        sql_statements.append("  source_path TEXT,")
        sql_statements.append("  extracted_text TEXT,")
        sql_statements.append("  metadata TEXT,")
        sql_statements.append("  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
        sql_statements.append(");\n")
        
        # Insert statement
        text_content = data.get('text', '')[:500] + "..." if len(data.get('text', '')) > 500 else data.get('text', '')
        sql_statements.append(f"INSERT INTO {table_name} (source_type, source_path, extracted_text, metadata) VALUES (")
        sql_statements.append(f"  '{data.get('source_type', 'unknown')}',")
        sql_statements.append(f"  '{data.get('source_path', 'unknown')}',")
        sql_statements.append(f"  '{text_content}',")
        sql_statements.append(f"  '{json.dumps(data.get('metadata', {}))}'")
        sql_statements.append(");\n")
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(sql_statements))
        
        return output_file
    
    def _to_xml(self, data: Dict[str, Any], **kwargs) -> str:
        """Convert data to XML format"""
        output_file = kwargs.get('output_file', 'output.xml')
        
        xml_content = ['<?xml version="1.0" encoding="UTF-8"?>']
        xml_content.append('<extraction_result>')
        
        def dict_to_xml(element_name: str, data: Any, indent: int = 1):
            spacing = '  ' * indent
            
            if isinstance(data, dict):
                xml_content.append(f'{spacing}<{element_name}>')
                for key, value in data.items():
                    dict_to_xml(key, value, indent + 1)
                xml_content.append(f'{spacing}</{element_name}>')
            elif isinstance(data, list):
                xml_content.append(f'{spacing}<{element_name}>')
                for i, item in enumerate(data):
                    dict_to_xml(f'item_{i}', item, indent + 1)
                xml_content.append(f'{spacing}</{element_name}>')
            else:
                # Escape XML special characters
                escaped_value = str(data).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                xml_content.append(f'{spacing}<{element_name}>{escaped_value}</{element_name}>')
        
        dict_to_xml('data', data)
        xml_content.append('</extraction_result>')
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(xml_content))
        
        return output_file
    
    def _to_parquet(self, data: Dict[str, Any], **kwargs) -> str:
        """Convert data to Parquet format"""
        output_file = kwargs.get('output_file', 'output.parquet')
        
        # Flatten the data for DataFrame creation
        flattened_data = []
        
        if 'tables' in data and data['tables']:
            for table in data['tables']:
                table_data = table.get('data', [])
                for row in table_data:
                    flattened_data.append({
                        'source_type': data.get('source_type', 'unknown'),
                        'source_path': data.get('source_path', 'unknown'),
                        'table_page': table.get('page', 0),
                        'row_data': str(row)
                    })
        
        if not flattened_data and 'text' in data:
            # Create DataFrame from text content
            lines = data['text'].split('\n')
            flattened_data = [
                {
                    'source_type': data.get('source_type', 'unknown'),
                    'source_path': data.get('source_path', 'unknown'),
                    'line_number': i + 1,
                    'content': line
                }
                for i, line in enumerate(lines) if line.strip()
            ]
        
        if flattened_data:
            df = pd.DataFrame(flattened_data)
            df.to_parquet(output_file, index=False)
            return output_file
        
        return ""

# Background task processing
@celery.task(bind=True)
def process_extraction_task(self, job_id, source, source_type, user_id, **kwargs):
    """Background task for data extraction"""
    
    try:
        # Update job status to processing
        job = ExtractionJob.query.get(job_id)
        if job:
            job.status = 'processing'
            job.started_at = datetime.utcnow()
            db.session.commit()
        
        # Get appropriate extractor
        extractors = {
            'pdf': PDFExtractor(),
            'email': EmailExtractor(),
            'web': WebExtractor()
        }
        
        extractor = extractors.get(source_type)
        if not extractor:
            raise ValueError(f"No extractor found for source type: {source_type}")
        
        # Perform extraction
        start_time = datetime.utcnow()
        extracted_data = extractor.extract(source, **kwargs)
        end_time = datetime.utcnow()
        
        # Calculate processing time
        processing_time = (end_time - start_time).total_seconds()
        
        # Update job with results
        if job:
            job.status = 'completed'
            job.completed_at = datetime.utcnow()
            job.processing_time = processing_time
            job.extracted_data = extracted_data
            
            # Calculate result metrics
            job.text_length = len(extracted_data.get('text', ''))
            job.table_count = len(extracted_data.get('tables', []))
            job.page_count = len(extracted_data.get('pages', []))
            job.image_count = len(extracted_data.get('images', []))
            
            db.session.commit()
        
        return {'status': 'completed', 'job_id': job_id}
        
    except Exception as e:
        logger.error(f"Background extraction failed for job {job_id}: {str(e)}")
        
        # Update job with error
        job = ExtractionJob.query.get(job_id)
        if job:
            job.status = 'failed'
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            db.session.commit()
        
        return {'status': 'failed', 'error': str(e), 'job_id': job_id}

# API Routes
@app.route('/api/register', methods=['POST'])
def register():
    """Register new user"""
    try:
        data = request.get_json()
        
        # Validate input
        if not data.get('username') or not data.get('email') or not data.get('password'):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Check if user exists
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'error': 'Username already taken'}), 400
        
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Email already registered'}), 400
        
        # Create new user
        user = User(
            username=data['username'],
            email=data['email']
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.commit()
        
        # Generate API key
        api_key = APIKey(
            key=str(uuid.uuid4()),
            name='Default API Key',
            user_id=user.id
        )
        db.session.add(api_key)
        db.session.commit()
        
        return jsonify({
            'message': 'User registered successfully',
            'user_id': user.id,
            'api_key': api_key.key
        }), 201
        
    except Exception as e:
        logger.error(f"Registration failed: {str(e)}")
        return jsonify({'error': 'Registration failed'}), 500

@app.route('/api/login', methods=['POST'])
def login():
    """User login"""
    try:
        data = request.get_json()
        
        user = User.query.filter_by(username=data.get('username')).first()
        
        if user and user.check_password(data.get('password')):
            # Generate JWT token
            token = jwt.encode({
                'user_id': user.id,
                'exp': datetime.utcnow() + app.config['JWT_ACCESS_TOKEN_EXPIRES']
            }, app.config['JWT_SECRET_KEY'], algorithm='HS256')
            
            return jsonify({
                'token': token,
                'user_id': user.id,
                'username': user.username
            })
        else:
            return jsonify({'error': 'Invalid credentials'}), 401
            
    except Exception as e:
        logger.error(f"Login failed: {str(e)}")
        return jsonify({'error': 'Login failed'}), 500

@app.route('/api/extract', methods=['POST'])
@token_required
def extract_data(current_user):
    """Extract data from various sources"""
    try:
        data = request.get_json()
        
        source = data.get('source')
        source_type = data.get('source_type', 'pdf')
        
        if not source:
            return jsonify({'error': 'Source is required'}), 400
        
        # Create job record
        job = ExtractionJob(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            source_type=source_type,
            source_path=source,
            extract_tables=data.get('extract_tables', True),
            extract_images=data.get('extract_images', False),
            use_ocr=data.get('use_ocr', False)
        )
        
        db.session.add(job)
        db.session.commit()
        
        # Start background task
        task = process_extraction_task.delay(
            job_id=job.id,
            source=source,
            source_type=source_type,
            user_id=current_user.id,
            extract_tables=data.get('extract_tables', True),
            extract_images=data.get('extract_images', False),
            use_ocr=data.get('use_ocr', False)
        )
        
        return jsonify({
            'job_id': job.id,
            'task_id': task.id,
            'status': 'queued',
            'message': 'Extraction job started'
        }), 202
        
    except Exception as e:
        logger.error(f"API extraction failed: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/upload', methods=['POST'])
@token_required
def upload_file(current_user):
    """Upload file for extraction"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Validate file extension
        filename = secure_filename(file.filename)
        file_ext = os.path.splitext(filename)[1].lower()
        
        if file_ext not in app.config['ALLOWED_EXTENSIONS']:
            return jsonify({'error': f'File type not allowed. Allowed: {", ".join(app.config["ALLOWED_EXTENSIONS"])}'}), 400
        
        # Save uploaded file
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        # Determine source type
        source_type = 'pdf' if file_ext == '.pdf' else 'email' if file_ext == '.eml' else 'file'
        
        # Create job record
        job = ExtractionJob(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            source_type=source_type,
            source_path=file_path,
            extract_tables=request.form.get('extract_tables', 'true').lower() == 'true',
            extract_images=request.form.get('extract_images', 'false').lower() == 'true',
            use_ocr=request.form.get('use_ocr', 'false').lower() == 'true'
        )
        
        db.session.add(job)
        db.session.commit()
        
        # Start background task
        task = process_extraction_task.delay(
            job_id=job.id,
            source=file_path,
            source_type=source_type,
            user_id=current_user.id,
            extract_tables=job.extract_tables,
            extract_images=job.extract_images,
            use_ocr=job.use_ocr
        )
        
        return jsonify({
            'job_id': job.id,
            'task_id': task.id,
            'filename': filename,
            'status': 'queued',
            'message': 'File uploaded and extraction started'
        }), 202
        
    except Exception as e:
        logger.error(f"File upload failed: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/jobs/<job_id>', methods=['GET'])
@token_required
def get_job_status(current_user, job_id):
    """Get job status"""
    try:
        job = ExtractionJob.query.filter_by(id=job_id, user_id=current_user.id).first()
        
        if not job:
            return jsonify({'error': 'Job not found'}), 404
        
        return jsonify({
            'id': job.id,
            'source_type': job.source_type,
            'source_path': job.source_path,
            'status': job.status,
            'created_at': job.created_at.isoformat(),
            'started_at': job.started_at.isoformat() if job.started_at else None,
            'completed_at': job.completed_at.isoformat() if job.completed_at else None,
            'processing_time': job.processing_time,
            'error_message': job.error_message,
            'text_length': job.text_length,
            'table_count': job.table_count,
            'page_count': job.page_count,
            'image_count': job.image_count,
            'extract_tables': job.extract_tables,
            'extract_images': job.extract_images,
            'use_ocr': job.use_ocr
        })
        
    except Exception as e:
        logger.error(f"Get job status failed: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/jobs/<job_id>/results', methods=['GET'])
@token_required
def get_job_results(current_user, job_id):
    """Get job results"""
    try:
        job = ExtractionJob.query.filter_by(id=job_id, user_id=current_user.id).first()
        
        if not job:
            return jsonify({'error': 'Job not found'}), 404
        
        if job.status != 'completed':
            return jsonify({'error': 'Job not completed'}), 400
        
        return jsonify({
            'job_id': job.id,
            'status': job.status,
            'extracted_data': job.extracted_data,
            'processing_time': job.processing_time,
            'metrics': {
                'text_length': job.text_length,
                'table_count': job.table_count,
                'page_count': job.page_count,
                'image_count': job.image_count
            }
        })
        
    except Exception as e:
        logger.error(f"Get job results failed: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/jobs', methods=['GET'])
@token_required
def list_jobs(current_user):
    """List user's jobs"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        status = request.args.get('status')
        
        query = ExtractionJob.query.filter_by(user_id=current_user.id)
        
        if status:
            query = query.filter_by(status=status)
        
        jobs = query.order_by(ExtractionJob.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'jobs': [{
                'id': job.id,
                'source_type': job.source_type,
                'source_path': job.source_path,
                'status': job.status,
                'created_at': job.created_at.isoformat(),
                'completed_at': job.completed_at.isoformat() if job.completed_at else None,
                'processing_time': job.processing_time,
                'text_length': job.text_length,
                'table_count': job.table_count,
                'page_count': job.page_count,
                'image_count': job.image_count
            } for job in jobs.items],
            'pagination': {
                'page': jobs.page,
                'per_page': jobs.per_page,
                'total': jobs.total,
                'pages': jobs.pages
            }
        })
        
    except Exception as e:
        logger.error(f"List jobs failed: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/export/<job_id>', methods=['POST'])
@token_required
def export_data(current_user, job_id):
    """Export job data in specified format"""
    try:
        job = ExtractionJob.query.filter_by(id=job_id, user_id=current_user.id).first()
        
        if not job:
            return jsonify({'error': 'Job not found'}), 404
        
        if job.status != 'completed':
            return jsonify({'error': 'Job not completed'}), 400
        
        data = request.get_json()
        output_format = data.get('format', 'json')
        
        transformer = DataTransformationEngine()
        
        output_file = os.path.join('exports', f"{job_id}_export.{output_format}")
        
        # Prepare data for export
        export_data = {
            'source_type': job.source_type,
            'source_path': job.source_path,
            'extracted_at': job.completed_at.isoformat() if job.completed_at else '',
            'processing_time': job.processing_time,
            **job.extracted_data
        }
        
        # Transform and export
        result_file = transformer.transform(
            export_data,
            output_format,
            output_file=output_file
        )
        
        if result_file:
            return send_file(result_file, as_attachment=True)
        else:
            return jsonify({'error': 'Export failed'}), 500
        
    except Exception as e:
        logger.error(f"Export failed: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'version': '1.0.0',
        'features': {
            'database': DB_AVAILABLE,
            'ocr': OCR_AVAILABLE,
            'celery': True
        }
    })

# Web Interface Routes
@app.route('/')
def index():
    """Main web interface"""
    if current_user.is_authenticated:
        return render_template('dashboard.html')
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password')
    
    return render_template('login.html', form=form)

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Registration page"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data
        )
        user.set_password(form.password.data)
        
        db.session.add(user)
        db.session.commit()
        
        # Generate API key
        api_key = APIKey(
            key=str(uuid.uuid4()),
            name='Default API Key',
            user_id=user.id
        )
        db.session.add(api_key)
        db.session.commit()
        
        flash('Registration successful! Please log in.')
        return redirect(url_for('login'))
    
    return render_template('register.html', form=form)

@app.route('/logout')
@login_required
def logout():
    """Logout"""
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    """User dashboard"""
    return render_template('dashboard.html')

@app.route('/extract')
@login_required
def extract_page():
    """Extraction page"""
    form = ExtractionForm()
    return render_template('extract.html', form=form)

@app.route('/jobs')
@login_required
def jobs_page():
    """Jobs page"""
    return render_template('jobs.html')

if __name__ == '__main__':
    # Create database tables
    with app.app_context():
        if db:
            db.create_all()
            print("✅ Database tables created")
    
    # Run the application
    app.run(host='0.0.0.0', port=5000, debug=True)