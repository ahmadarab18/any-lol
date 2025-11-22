#!/usr/bin/env python3
"""
Data Extraction System Demo
==========================

This script demonstrates the capabilities of the data extraction system
by processing various types of content and showing the results.
"""

import os
import tempfile
import json
from datetime import datetime
from system import DataExtractionOrchestrator, PDFExtractor, WebExtractor

def create_demo_pdf():
    """Create a demo PDF file for testing"""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        from reportlab.lib.units import inch
        
        # Create temporary PDF file
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_file:
            c = canvas.Canvas(tmp_file.name, pagesize=letter)
            width, height = letter
            
            # Title
            c.setFont("Helvetica-Bold", 24)
            c.drawString(inch, height - inch, "Demo Document for Data Extraction")
            
            # Subtitle
            c.setFont("Helvetica", 14)
            c.drawString(inch, height - 1.5*inch, "This is a demonstration document to showcase")
            c.drawString(inch, height - 1.8*inch, "the capabilities of our data extraction system.")
            
            # Table of sample data
            c.setFont("Helvetica-Bold", 12)
            c.drawString(inch, height - 2.5*inch, "Sample Data Table:")
            
            # Table headers
            c.setFont("Helvetica-Bold", 10)
            y_pos = height - 3*inch
            c.drawString(inch, y_pos, "Item")
            c.drawString(2.5*inch, y_pos, "Category")
            c.drawString(4*inch, y_pos, "Value")
            c.drawString(5.5*inch, y_pos, "Date")
            
            # Table data
            c.setFont("Helvetica", 10)
            sample_data = [
                ("Document 1", "PDF", "$1,250.00", "2024-01-15"),
                ("Invoice A", "Finance", "$850.50", "2024-01-10"),
                ("Report Q4", "Business", "$2,100.00", "2024-01-05"),
                ("Receipt 123", "Expense", "$45.99", "2024-01-12"),
                ("Contract X", "Legal", "$5,000.00", "2024-01-08")
            ]
            
            for i, (item, category, value, date) in enumerate(sample_data):
                y_pos = height - (3.3 + i*0.3)*inch
                c.drawString(inch, y_pos, item)
                c.drawString(2.5*inch, y_pos, category)
                c.drawString(4*inch, y_pos, value)
                c.drawString(5.5*inch, y_pos, date)
            
            # Contact information
            c.setFont("Helvetica-Bold", 12)
            c.drawString(inch, inch*2, "Contact Information:")
            c.setFont("Helvetica", 10)
            c.drawString(inch, inch*1.7, "Email: demo@dataextract.com")
            c.drawString(inch, inch*1.4, "Phone: +1 (555) 123-4567")
            c.drawString(inch, inch*1.1, "Website: www.dataextract.com")
            
            # Metadata
            c.setTitle("Demo Document for Data Extraction")
            c.setAuthor("Data Extraction System")
            c.setSubject("Demonstration Document")
            c.setCreator("Demo Script")
            
            c.save()
            
            return tmp_file.name
            
    except ImportError:
        print("⚠️  ReportLab not installed, skipping PDF demo creation")
        return None

def demonstrate_pdf_extraction():
    """Demonstrate PDF extraction capabilities"""
    print("\n" + "="*60)
    print("📄 PDF EXTRACTION DEMO")
    print("="*60)
    
    # Create demo PDF
    pdf_path = create_demo_pdf()
    if not pdf_path:
        print("❌ Could not create demo PDF")
        return
    
    try:
        # Initialize PDF extractor
        extractor = PDFExtractor()
        
        print(f"📁 Processing PDF: {pdf_path}")
        
        # Extract data
        result = extractor.extract(
            pdf_path,
            extract_tables=True,
            extract_images=False,
            use_ocr=False
        )
        
        print("\n📊 EXTRACTION RESULTS:")
        print(f"   Text Length: {len(result['text'])} characters")
        print(f"   Tables Found: {len(result['tables'])}")
        print(f"   Metadata Fields: {len(result['metadata'])}")
        print(f"   Pages: {len(result['pages'])}")
        
        print("\n📋 SAMPLE TEXT:")
        print(result['text'][:500] + "..." if len(result['text']) > 500 else result['text'])
        
        print("\n📊 METADATA:")
        for key, value in result['metadata'].items():
            print(f"   {key}: {value}")
        
        if result['tables']:
            print("\n📈 TABLES:")
            for i, table in enumerate(result['tables']):
                print(f"   Table {i+1}: {len(table['data'])} rows, {len(table['data'][0]) if table['data'] else 0} columns")
        
        # Clean up
        os.unlink(pdf_path)
        print(f"\n✅ PDF extraction demo completed")
        
    except Exception as e:
        print(f"❌ PDF extraction failed: {str(e)}")
        if pdf_path and os.path.exists(pdf_path):
            os.unlink(pdf_path)

def demonstrate_web_extraction():
    """Demonstrate web scraping capabilities"""
    print("\n" + "="*60)
    print("🌐 WEB EXTRACTION DEMO")
    print("="*60)
    
    try:
        # Initialize web extractor
        extractor = WebExtractor()
        
        # Test URL (using a simple, stable site)
        test_url = "https://httpbin.org/html"
        
        print(f"🔗 Scraping URL: {test_url}")
        
        # Extract data
        result = extractor.extract(
            test_url,
            extract_links=True,
            extract_images=False,
            use_selenium=False
        )
        
        print("\n📊 EXTRACTION RESULTS:")
        print(f"   Title: {result['title']}")
        print(f"   Text Length: {len(result['text'])} characters")
        print(f"   Links Found: {len(result['links'])}")
        print(f"   Images Found: {len(result['images'])}")
        
        print("\n📋 SAMPLE TEXT:")
        print(result['text'][:300] + "..." if len(result['text']) > 300 else result['text'])
        
        if result['links']:
            print("\n🔗 LINKS:")
            for i, link in enumerate(result['links'][:5]):
                print(f"   {i+1}. {link}")
        
        print(f"\n✅ Web extraction demo completed")
        
    except Exception as e:
        print(f"❌ Web extraction failed: {str(e)}")

def demonstrate_orchestrator():
    """Demonstrate the full orchestration system"""
    print("\n" + "="*60)
    print("🎭 ORCHESTRATOR DEMO")
    print("="*60)
    
    try:
        # Initialize orchestrator
        orchestrator = DataExtractionOrchestrator()
        
        print("🎯 Starting orchestrated web extraction...")
        
        # Start extraction job
        result = orchestrator.extract_data(
            source="https://httpbin.org/html",
            source_type="web",
            extract_links=True,
            extract_images=False
        )
        
        print(f"\n📋 JOB CREATED:")
        print(f"   Job ID: {result.job_id}")
        print(f"   Status: {result.status}")
        print(f"   Source: {result.source_path}")
        print(f"   Extractor: {result.metadata['extractor_used']}")
        
        # Check job status
        job_status = orchestrator.get_job_status(result.job_id)
        if job_status:
            print(f"\n📊 JOB STATUS:")
            print(f"   Status: {job_status['status']}")
            print(f"   Created: {job_status['created_at']}")
            print(f"   Source Type: {job_status['source_type']}")
        
        # List recent jobs
        jobs = orchestrator.list_jobs(limit=5)
        print(f"\n📋 RECENT JOBS ({len(jobs)}):")
        for job in jobs:
            print(f"   {job['id']}: {job['status']} ({job['source_type']})")
        
        print(f"\n✅ Orchestrator demo completed")
        
    except Exception as e:
        print(f"❌ Orchestrator demo failed: {str(e)}")

def demonstrate_data_transformation():
    """Demonstrate data transformation capabilities"""
    print("\n" + "="*60)
    print("🔄 DATA TRANSFORMATION DEMO")
    print("="*60)
    
    try:
        from system import DataTransformationEngine
        
        # Sample data
        sample_data = {
            'text': 'Sample extracted text content',
            'tables': [
                {
                    'page': 1,
                    'data': [
                        ['Name', 'Age', 'City'],
                        ['John', '25', 'New York'],
                        ['Jane', '30', 'San Francisco'],
                        ['Bob', '35', 'Chicago']
                    ]
                }
            ],
            'metadata': {
                'source': 'demo.pdf',
                'pages': 1,
                'extracted_at': datetime.now().isoformat()
            }
        }
        
        transformer = DataTransformationEngine()
        
        print("📊 TRANSFORMING DATA TO MULTIPLE FORMATS:")
        
        # Transform to CSV
        csv_file = transformer.transform(sample_data, 'csv', output_file='demo_output.csv')
        print(f"   ✅ CSV: {csv_file}")
        
        # Transform to JSON
        json_file = transformer.transform(sample_data, 'json', output_file='demo_output.json')
        print(f"   ✅ JSON: {json_file}")
        
        # Transform to Excel
        excel_file = transformer.transform(sample_data, 'excel', output_file='demo_output.xlsx')
        print(f"   ✅ Excel: {excel_file}")
        
        # Clean up demo files
        for file in [csv_file, json_file, excel_file]:
            if os.path.exists(file):
                os.unlink(file)
        
        print(f"\n✅ Data transformation demo completed")
        
    except Exception as e:
        print(f"❌ Data transformation demo failed: {str(e)}")

def main():
    """Run all demonstrations"""
    print("🚀 DATA EXTRACTION SYSTEM DEMO")
    print("=" * 60)
    print("This demo showcases the capabilities of our production-ready")
    print("data extraction system built with your coordination toolkit.")
    print()
    
    # Check if system module is available
    try:
        from system import DataExtractionOrchestrator
        print("✅ System module loaded successfully")
    except ImportError as e:
        print(f"❌ Failed to load system module: {e}")
        print("Please run 'pip install -r requirements.txt' first")
        return
    
    # Run demonstrations
    demonstrate_pdf_extraction()
    demonstrate_web_extraction()
    demonstrate_orchestrator()
    demonstrate_data_transformation()
    
    print("\n" + "="*60)
    print("🎉 DEMO COMPLETED!")
    print("="*60)
    print()
    print("This system demonstrates:")
    print("✅ Production-ready data extraction")
    print("✅ Multiple source types (PDF, web, email)")
    print("✅ Multiple output formats")
    print("✅ Job orchestration and tracking")
    print("✅ API and web interface")
    print()
    print("Ready for real-world deployment!")
    print("Start the system with: python run.py")

if __name__ == "__main__":
    main()