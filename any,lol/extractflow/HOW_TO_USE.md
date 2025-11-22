# 🚀 ExtractFlow - Complete Usage Guide

## Quick Start (5 minutes to running system)

### 1. Start the Application
```bash
cd /mnt/okcomputer/output/extractflow
python app.py
```

### 2. Access the System
- **Web Interface**: http://localhost:5000
- **API Endpoint**: http://localhost:5000/api
- **Health Check**: http://localhost:5000/api/health

### 3. First Steps
1. **Register an account** (click "Register")
2. **Login** with your credentials
3. **Upload a file** or **extract from URL**
4. **Monitor the job** in the Jobs section
5. **Download results** when complete

## Detailed Usage Instructions

### 📁 File Upload Extraction

1. **Navigate to Extract Page**
   - Click "Extract" in the navigation
   - Choose "File Upload" tab

2. **Upload Your File**
   - **Drag & drop** files into the upload area
   - **Or click** to browse and select files
   - Supports: PDF, EML, TXT, DOCX, PNG, JPG, JPEG (up to 50MB)

3. **Configure Extraction Options**
   - ✅ **Extract Tables**: Extract tabular data
   - ✅ **Extract Images**: Extract embedded images
   - ✅ **Use OCR**: For scanned documents
   - ✅ **Extract Metadata**: Document properties
   - ✅ **Extract Links**: Hyperlinks and references

4. **Start Extraction**
   - Click "Start Extraction" button
   - Monitor progress in real-time

### 🔗 URL/Web Extraction

1. **Navigate to Extract Page**
   - Click "Extract" in the navigation
   - Choose "Web URL" tab

2. **Enter URL**
   - Input full URL (including http:// or https://)
   - Example: `https://example.com`

3. **Configure Options**
   - ✅ **Extract Links**: All hyperlinks
   - ✅ **Extract Images**: All images
   - ✅ **Use Selenium**: For JavaScript sites
   - ✅ **Structured Data**: JSON-LD and microdata

4. **Start Extraction**
   - Click "Extract from URL" button

### 📊 Monitoring Jobs

1. **View Jobs Dashboard**
   - Click "Jobs" in navigation
   - See all extraction jobs with status

2. **Filter and Search**
   - Filter by status (Pending, Processing, Completed, Failed)
   - Filter by type (PDF, Web, Email)
   - Search by filename or source

3. **Job Details**
   - Click "View Details" on any job
   - See processing time, results, options used
   - Download exported data

### 📥 Exporting Results

1. **From Job Details**
   - Click "View Details" on completed job
   - Click "Export" button
   - Choose format: JSON, CSV, Excel, etc.

2. **Multiple Formats Available**
   - JSON: Structured data format
   - CSV: Spreadsheet compatible
   - Excel: Full Excel workbook
   - SQL: Database import ready
   - XML: Structured markup
   - Parquet: Big data optimized

## API Usage (For Developers)

### Authentication
```bash
# Register user
curl -X POST http://localhost:5000/api/register \
  -H "Content-Type: application/json" \
  -d '{"username": "testuser", "email": "test@example.com", "password": "password123"}'

# Login
curl -X POST http://localhost:5000/api/login \
  -H "Content-Type: application/json" \
  -d '{"username": "testuser", "password": "password123"}'
```

### Upload File
```bash
# Upload PDF for extraction
curl -X POST http://localhost:5000/api/upload \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@document.pdf" \
  -F "extract_tables=true" \
  -F "use_ocr=false"
```

### Extract from URL
```bash
# Extract from website
curl -X POST http://localhost:5000/api/extract \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "source": "https://example.com",
    "source_type": "web",
    "extract_links": true,
    "use_selenium": false
  }'
```

### Monitor Job
```bash
# Check job status
curl -X GET http://localhost:5000/api/jobs/JOB_ID \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Export Results
```bash
# Export job results
curl -X POST http://localhost:5000/api/export/JOB_ID \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"format": "json"}' > results.json
```

## Testing the System

### Test Files to Try
1. **PDF Test**: Any PDF document (contract, report, invoice)
2. **Web Test**: `https://httpbin.org/html` (simple HTML page)
3. **Complex Web**: `https://quotes.toscrape.com/` (practice scraping site)

### Expected Results
- **PDF**: Extracted text, tables, metadata
- **Web**: Page content, links, images, structured data
- **Processing Time**: 2-30 seconds depending on content size

### Troubleshooting
- **File too large**: Reduce file size or use URL extraction
- **OCR not working**: Install Tesseract OCR system-wide
- **Selenium issues**: Install Chrome/Chromium browser
- **Redis errors**: Start Redis server for background processing

## Production Deployment

### Using Docker (Recommended)
```bash
# Build and run with Docker Compose
docker-compose up -d

# Access at http://localhost:5000
```

### Direct Deployment
```bash
# Install system dependencies
sudo apt-get install tesseract-ocr redis-server chromium-browser

# Start Redis
redis-server &

# Start Celery worker (in another terminal)
celery -A app.celery worker --loglevel=info

# Start Flask app
python run.py
```

### Environment Variables
Create `.env` file:
```
SECRET_KEY=your-secret-key
DATABASE_URL=postgresql://user:pass@localhost/extractflow
REDIS_URL=redis://localhost:6379/0
```

## Advanced Features

### Batch Processing
- Upload multiple files in sequence
- Monitor multiple jobs simultaneously
- Export results in bulk

### Custom Extractors
The system is modular - you can add new extractors for specific file types or data sources by extending the base `DataExtractor` class.

### Integration Options
- **Webhook notifications** when jobs complete
- **API integration** into existing workflows
- **White-label** deployment for clients

## Business Use Cases

### For Legal Firms
- Extract clauses from contracts
- Process discovery documents
- Analyze legal briefs

### For Healthcare
- Extract patient data from forms
- Process medical records
- Digitize paper documents

### For Finance
- Extract data from financial statements
- Process invoices and receipts
- Analyze market reports

### For E-commerce
- Extract product information
- Monitor competitor pricing
- Process customer feedback

## Getting Help

### Common Issues
1. **File upload fails**: Check file size and type
2. **Extraction slow**: Large files take longer, use OCR sparingly
3. **Memory errors**: Process large files one at a time
4. **Redis connection**: Ensure Redis is running for background jobs

### Performance Tips
- Use OCR only for scanned documents
- Process large files during off-peak hours
- Enable caching for repeated extractions
- Use Selenium only for JavaScript-heavy sites

## Next Steps

1. **Test with your own files** - Upload PDFs from your business
2. **Try web extraction** - Scrape competitor websites
3. **Explore API integration** - Connect to your existing systems
4. **Customize for your industry** - Add specific extractors
5. **Deploy to production** - Use Docker for scalable deployment

**ExtractFlow is ready to handle your data extraction needs! Start extracting valuable data from your documents and websites today. 🚀**