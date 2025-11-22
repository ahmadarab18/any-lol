/**
 * ExtractFlow - Main JavaScript File
 * Production Data Extraction Platform
 */

// Global configuration
const CONFIG = {
    API_BASE_URL: '/api',
    REFRESH_INTERVAL: 30000, // 30 seconds
    MAX_FILE_SIZE: 50 * 1024 * 1024, // 50MB
    ALLOWED_EXTENSIONS: ['.pdf', '.eml', '.txt', '.docx', '.png', '.jpg', '.jpeg']
};

// Utility functions
const Utils = {
    /**
     * Format file size in human-readable format
     */
    formatFileSize: (bytes) => {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    },

    /**
     * Format date in human-readable format
     */
    formatDate: (dateString) => {
        const date = new Date(dateString);
        return date.toLocaleString();
    },

    /**
     * Get status color class
     */
    getStatusColor: (status) => {
        switch(status) {
            case 'completed': return 'success';
            case 'processing': return 'warning';
            case 'failed': return 'danger';
            case 'pending': return 'secondary';
            default: return 'secondary';
        }
    },

    /**
     * Show notification
     */
    showNotification: (message, type = 'info') => {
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
    },

    /**
     * Validate file
     */
    validateFile: (file) => {
        if (!file) return { valid: false, message: 'No file selected' };
        
        // Check file size
        if (file.size > CONFIG.MAX_FILE_SIZE) {
            return { 
                valid: false, 
                message: `File size exceeds limit of ${Utils.formatFileSize(CONFIG.MAX_FILE_SIZE)}` 
            };
        }
        
        // Check file extension
        const fileExt = file.name.toLowerCase().substring(file.name.lastIndexOf('.'));
        if (!CONFIG.ALLOWED_EXTENSIONS.includes(fileExt)) {
            return { 
                valid: false, 
                message: `File type not allowed. Allowed: ${CONFIG.ALLOWED_EXTENSIONS.join(', ')}` 
            };
        }
        
        return { valid: true, message: 'File is valid' };
    },

    /**
     * Copy text to clipboard
     */
    copyToClipboard: async (text) => {
        try {
            await navigator.clipboard.writeText(text);
            Utils.showNotification('Copied to clipboard!', 'success');
            return true;
        } catch (err) {
            console.error('Failed to copy text: ', err);
            Utils.showNotification('Failed to copy to clipboard', 'danger');
            return false;
        }
    }
};

// API Client
const API = {
    /**
     * Make API request with error handling
     */
    request: async (endpoint, options = {}) => {
        const url = `${CONFIG.API_BASE_URL}${endpoint}`;
        
        // Add authentication header if token exists
        const token = localStorage.getItem('auth_token');
        if (token) {
            options.headers = {
                ...options.headers,
                'Authorization': `Bearer ${token}`
            };
        }
        
        try {
            const response = await fetch(url, options);
            
            // Handle unauthorized access
            if (response.status === 401) {
                localStorage.removeItem('auth_token');
                window.location.href = '/login';
                return null;
            }
            
            const data = await response.json();
            
            if (!response.ok) {
                throw new Error(data.error || 'Request failed');
            }
            
            return data;
        } catch (error) {
            console.error('API request failed:', error);
            Utils.showNotification(error.message, 'danger');
            throw error;
        }
    },

    /**
     * Upload file for extraction
     */
    uploadFile: async (file, options = {}) => {
        const formData = new FormData();
        formData.append('file', file);
        
        // Add options
        Object.keys(options).forEach(key => {
            formData.append(key, options[key]);
        });
        
        return API.request('/upload', {
            method: 'POST',
            body: formData
        });
    },

    /**
     * Extract from URL
     */
    extractFromURL: async (url, options = {}) => {
        return API.request('/extract', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                source: url,
                source_type: 'web',
                ...options
            })
        });
    },

    /**
     * Get job status
     */
    getJobStatus: async (jobId) => {
        return API.request(`/jobs/${jobId}`);
    },

    /**
     * Get job results
     */
    getJobResults: async (jobId) => {
        return API.request(`/jobs/${jobId}/results`);
    },

    /**
     * List jobs
     */
    listJobs: async (page = 1, per_page = 20) => {
        return API.request(`/jobs?page=${page}&per_page=${per_page}`);
    },

    /**
     * Export job data
     */
    exportJob: async (jobId, format = 'json') => {
        return API.request(`/export/${jobId}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ format })
        });
    }
};

// File Upload Handler
const FileUpload = {
    /**
     * Initialize file upload functionality
     */
    init: () => {
        const fileInput = document.getElementById('fileInput');
        const uploadArea = document.getElementById('uploadArea');
        
        if (!fileInput || !uploadArea) return;
        
        // File input change
        fileInput.addEventListener('change', FileUpload.handleFileSelect);
        
        // Drag and drop
        uploadArea.addEventListener('dragover', FileUpload.handleDragOver);
        uploadArea.addEventListener('dragleave', FileUpload.handleDragLeave);
        uploadArea.addEventListener('drop', FileUpload.handleDrop);
        
        // Click to select file
        uploadArea.addEventListener('click', () => fileInput.click());
    },

    /**
     * Handle file selection
     */
    handleFileSelect: (event) => {
        const file = event.target.files[0];
        if (file) {
            FileUpload.displayFileInfo(file);
            FileUpload.enableExtraction();
        }
    },

    /**
     * Handle drag over
     */
    handleDragOver: (event) => {
        event.preventDefault();
        event.currentTarget.classList.add('dragover');
    },

    /**
     * Handle drag leave
     */
    handleDragLeave: (event) => {
        event.currentTarget.classList.remove('dragover');
    },

    /**
     * Handle file drop
     */
    handleDrop: (event) => {
        event.preventDefault();
        event.currentTarget.classList.remove('dragover');
        
        const files = event.dataTransfer.files;
        if (files.length > 0) {
            const fileInput = document.getElementById('fileInput');
            fileInput.files = files;
            FileUpload.handleFileSelect({ target: { files } });
        }
    },

    /**
     * Display file information
     */
    displayFileInfo: (file) => {
        const fileInfo = document.getElementById('fileInfo');
        const fileName = document.getElementById('fileName');
        const fileSize = document.getElementById('fileSize');
        const fileType = document.getElementById('fileType');
        
        if (fileInfo && fileName && fileSize && fileType) {
            fileName.textContent = file.name;
            fileSize.textContent = Utils.formatFileSize(file.size);
            fileType.textContent = file.type || 'Unknown';
            fileInfo.style.display = 'block';
        }
    },

    /**
     * Enable extraction button
     */
    enableExtraction: () => {
        const extractBtn = document.getElementById('extractBtn');
        if (extractBtn) {
            extractBtn.disabled = false;
        }
    }
};

// Job Monitor
const JobMonitor = {
    /**
     * Start monitoring job status
     */
    startMonitoring: (jobId, onUpdate, onComplete, onError) => {
        const checkStatus = async () => {
            try {
                const job = await API.getJobStatus(jobId);
                
                if (onUpdate) {
                    onUpdate(job);
                }
                
                if (job.status === 'completed') {
                    if (onComplete) {
                        onComplete(job);
                    }
                    return; // Stop monitoring
                } else if (job.status === 'failed') {
                    if (onError) {
                        onError(job);
                    }
                    return; // Stop monitoring
                }
                
                // Continue monitoring
                setTimeout(checkStatus, 2000);
                
            } catch (error) {
                console.error('Job monitoring error:', error);
                if (onError) {
                    onError({ error: error.message });
                }
            }
        };
        
        checkStatus();
    }
};

// Dashboard Handler
const Dashboard = {
    /**
     * Load dashboard statistics
     */
    loadStats: async () => {
        try {
            const data = await API.listJobs(1, 100);
            const jobs = data.jobs;
            
            // Calculate statistics
            const totalJobs = jobs.length;
            const completedJobs = jobs.filter(job => job.status === 'completed').length;
            const processingJobs = jobs.filter(job => job.status === 'processing').length;
            const failedJobs = jobs.filter(job => job.status === 'failed').length;
            
            // Update UI
            const elements = {
                totalJobs: document.getElementById('totalJobs'),
                completedJobs: document.getElementById('completedJobs'),
                processingJobs: document.getElementById('processingJobs'),
                failedJobs: document.getElementById('failedJobs')
            };
            
            Object.keys(elements).forEach(key => {
                if (elements[key]) {
                    elements[key].textContent = eval(key);
                }
            });
            
        } catch (error) {
            console.error('Failed to load dashboard stats:', error);
        }
    },

    /**
     * Load recent jobs
     */
    loadRecentJobs: async () => {
        try {
            const data = await API.listJobs(1, 5);
            const jobs = data.jobs;
            const container = document.getElementById('recentJobs');
            
            if (!container) return;
            
            if (jobs.length === 0) {
                container.innerHTML = `
                    <div class="text-center py-4">
                        <i class="fas fa-inbox fa-3x text-muted mb-3"></i>
                        <p>No jobs yet. Start your first extraction!</p>
                        <a href="/extract" class="btn btn-primary">
                            <i class="fas fa-plus"></i> New Extraction
                        </a>
                    </div>
                `;
                return;
            }
            
            const jobsHTML = jobs.map(job => Dashboard.renderJobItem(job)).join('');
            container.innerHTML = jobsHTML;
            
        } catch (error) {
            console.error('Failed to load recent jobs:', error);
        }
    },

    /**
     * Render job item HTML
     */
    renderJobItem: (job) => {
        const statusColor = Utils.getStatusColor(job.status);
        const createdAt = Utils.formatDate(job.created_at);
        
        return `
            <div class="job-item d-flex align-items-center justify-content-between py-3 border-bottom">
                <div class="job-info">
                    <div class="d-flex align-items-center mb-2">
                        <span class="job-status badge bg-${statusColor} me-2">
                            ${job.status.toUpperCase()}
                        </span>
                        <small class="text-muted">${createdAt}</small>
                    </div>
                    <div class="job-details">
                        <strong>${job.source_type.toUpperCase()}</strong> - 
                        ${job.source_path.split('/').pop() || job.source_path}
                    </div>
                    <div class="job-metrics">
                        <small class="text-muted">
                            ${job.text_length || 0} chars, 
                            ${job.table_count || 0} tables, 
                            ${job.page_count || 0} pages
                        </small>
                    </div>
                </div>
                <div class="job-actions">
                    <a href="/api/jobs/${job.id}/results" class="btn btn-sm btn-outline-primary me-1" target="_blank">
                        <i class="fas fa-eye"></i>
                    </a>
                    ${job.status === 'completed' ? `
                        <button class="btn btn-sm btn-outline-success" onclick="Dashboard.exportJob('${job.id}')">
                            <i class="fas fa-download"></i>
                        </button>
                    ` : ''}
                </div>
            </div>
        `;
    },

    /**
     * Export job data
     */
    exportJob: async (jobId) => {
        try {
            const data = await API.exportJob(jobId, 'json');
            
            // Handle file download
            if (data.blob) {
                const url = window.URL.createObjectURL(data.blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `extractflow_${jobId}_export.json`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                window.URL.revokeObjectURL(url);
                
                Utils.showNotification('Export downloaded successfully!', 'success');
            } else {
                Utils.showNotification('Export failed', 'danger');
            }
        } catch (error) {
            console.error('Export failed:', error);
            Utils.showNotification('Export failed', 'danger');
        }
    }
};

// Extraction Handler
const Extraction = {
    /**
     * Start file extraction
     */
    startFileExtraction: async () => {
        const fileInput = document.getElementById('fileInput');
        const extractBtn = document.getElementById('extractBtn');
        
        if (!fileInput || !fileInput.files[0]) {
            Utils.showNotification('Please select a file', 'warning');
            return;
        }
        
        const file = fileInput.files[0];
        const validation = Utils.validateFile(file);
        
        if (!validation.valid) {
            Utils.showNotification(validation.message, 'danger');
            return;
        }
        
        // Get extraction options
        const options = {
            extract_tables: document.getElementById('extractTables')?.checked || true,
            extract_images: document.getElementById('extractImages')?.checked || false,
            use_ocr: document.getElementById('useOCR')?.checked || false
        };
        
        // Disable button and show loading
        extractBtn.disabled = true;
        extractBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Extracting...';
        
        try {
            const data = await API.uploadFile(file, options);
            
            Utils.showNotification('Extraction started successfully!', 'success');
            
            // Redirect to jobs page or start monitoring
            setTimeout(() => {
                window.location.href = '/jobs';
            }, 2000);
            
        } catch (error) {
            Utils.showNotification('Extraction failed: ' + error.message, 'danger');
        } finally {
            extractBtn.disabled = false;
            extractBtn.innerHTML = '<i class="fas fa-rocket"></i> Start Extraction';
        }
    },

    /**
     * Start URL extraction
     */
    startURLExtraction: async () => {
        const urlInput = document.getElementById('urlInput');
        
        if (!urlInput || !urlInput.value) {
            Utils.showNotification('Please enter a URL', 'warning');
            return;
        }
        
        const url = urlInput.value;
        
        // Validate URL
        try {
            new URL(url);
        } catch {
            Utils.showNotification('Please enter a valid URL', 'danger');
            return;
        }
        
        const options = {
            extract_links: document.getElementById('extractLinks')?.checked || true,
            extract_images: document.getElementById('extractWebImages')?.checked || false,
            use_selenium: document.getElementById('useSelenium')?.checked || false
        };
        
        try {
            const data = await API.extractFromURL(url, options);
            
            Utils.showNotification('Extraction started successfully!', 'success');
            
            // Redirect to jobs page
            setTimeout(() => {
                window.location.href = '/jobs';
            }, 2000);
            
        } catch (error) {
            Utils.showNotification('Extraction failed: ' + error.message, 'danger');
        }
    }
};

// Initialize application
document.addEventListener('DOMContentLoaded', function() {
    // Initialize file upload
    FileUpload.init();
    
    // Load dashboard data if on dashboard
    if (document.getElementById('totalJobs')) {
        Dashboard.loadStats();
        Dashboard.loadRecentJobs();
        
        // Refresh dashboard every 30 seconds
        setInterval(() => {
            Dashboard.loadStats();
            Dashboard.loadRecentJobs();
        }, CONFIG.REFRESH_INTERVAL);
    }
    
    // Add global event listeners
    document.addEventListener('click', function(e) {
        // Handle extract button clicks
        if (e.target.id === 'extractBtn') {
            e.preventDefault();
            Extraction.startFileExtraction();
        }
        
        // Handle URL extraction
        if (e.target.onclick && e.target.onclick.toString().includes('extractFromURL')) {
            e.preventDefault();
            Extraction.startURLExtraction();
        }
        
        // Handle copy to clipboard
        if (e.target.classList.contains('copy-btn')) {
            e.preventDefault();
            const text = e.target.getAttribute('data-text');
            if (text) {
                Utils.copyToClipboard(text);
            }
        }
    });
});

// Export for global access
window.ExtractFlow = {
    Utils,
    API,
    FileUpload,
    JobMonitor,
    Dashboard,
    Extraction,
    CONFIG
};