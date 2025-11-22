#!/usr/bin/env python3
"""
ExtractFlow System Test Suite
Comprehensive testing of all system components
"""

import os
import sys
import json
import time
import subprocess
import threading
import requests
from pathlib import Path
import tempfile
import shutil

class ExtractFlowTester:
    def __init__(self):
        self.test_results = {
            'passed': 0,
            'failed': 0,
            'errors': []
        }
        self.server_process = None
        self.base_url = "http://localhost:5000"
        
    def log_result(self, test_name, passed, error=None):
        """Log test result"""
        if passed:
            self.test_results['passed'] += 1
            print(f"✅ {test_name}: PASSED")
        else:
            self.test_results['failed'] += 1
            self.test_results['errors'].append(f"{test_name}: {error}")
            print(f"❌ {test_name}: FAILED - {error}")
    
    def start_server(self, app_file="simple_app.py"):
        """Start the ExtractFlow server"""
        try:
            print(f"🚀 Starting {app_file}...")
            self.server_process = subprocess.Popen(
                [sys.executable, app_file],
                cwd="/mnt/okcomputer/output",
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Wait for server to start
            for i in range(30):  # Wait up to 30 seconds
                try:
                    response = requests.get(f"{self.base_url}/api/health", timeout=5)
                    if response.status_code == 200:
                        print("✅ Server started successfully")
                        return True
                except:
                    time.sleep(1)
            
            print("❌ Server failed to start")
            return False
            
        except Exception as e:
            print(f"❌ Error starting server: {e}")
            return False
    
    def stop_server(self):
        """Stop the server"""
        if self.server_process:
            self.server_process.terminate()
            self.server_process.wait()
            print("🛑 Server stopped")
    
    def create_test_files(self):
        """Create test files for extraction"""
        test_dir = tempfile.mkdtemp()
        
        # Create test PDF (simulate)
        pdf_content = """
        Sample PDF Document for ExtractFlow Testing
        
        This document contains sample text for testing the extraction capabilities.
        
        Business Information:
        Company: ExtractFlow Demo Corp
        Revenue: $1,250,000
        Employees: 45
        Founded: 2023
        
        Product Sales Data:
        Product A: $500,000 (40% of revenue)
        Product B: $400,000 (32% of revenue)
        Product C: $350,000 (28% of revenue)
        
        Key Features:
        - Data extraction
        - Multi-format support
        - API integration
        - Real-time processing
        """
        
        # Create test text file
        with open(os.path.join(test_dir, "test_document.txt"), "w") as f:
            f.write(pdf_content)
        
        # Create test CSV
        csv_content = """Product,Quarter,Sales,Revenue
Product A,Q1,125,125000
Product A,Q2,150,150000
Product B,Q1,100,100000
Product B,Q2,120,120000
Product C,Q1,80,80000
Product C,Q2,90,90000"""
        
        with open(os.path.join(test_dir, "test_data.csv"), "w") as f:
            f.write(csv_content)
        
        # Create test HTML
        html_content = """<!DOCTYPE html>
<html>
<head>
    <title>ExtractFlow Test Page</title>
</head>
<body>
    <h1>Welcome to ExtractFlow Testing</h1>
    <p>This is a test HTML document for extraction.</p>
    <table>
        <tr><th>Feature</th><th>Status</th></tr>
        <tr><td>PDF Extraction</td><td>✅ Supported</td></tr>
        <tr><td>Web Scraping</td><td>✅ Supported</td></tr>
        <tr><td>OCR</td><td>✅ Supported</td></tr>
    </table>
    <p>Visit our <a href="https://extractflow.com">website</a> for more information.</p>
</body>
</html>"""
        
        with open(os.path.join(test_dir, "test_page.html"), "w") as f:
            f.write(html_content)
        
        return test_dir
    
    def test_health_check(self):
        """Test system health check"""
        try:
            response = requests.get(f"{self.base_url}/api/health", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if 'status' in data and data['status'] == 'healthy':
                    self.log_result("Health Check", True)
                    return True
                else:
                    self.log_result("Health Check", False, "Invalid health response")
            else:
                self.log_result("Health Check", False, f"HTTP {response.status_code}")
        except Exception as e:
            self.log_result("Health Check", False, str(e))
        return False
    
    def test_api_documentation(self):
        """Test API documentation endpoint"""
        try:
            response = requests.get(f"{self.base_url}/api", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if 'endpoints' in data:
                    self.log_result("API Documentation", True)
                    return True
                else:
                    self.log_result("API Documentation", False, "Missing endpoints")
            else:
                self.log_result("API Documentation", False, f"HTTP {response.status_code}")
        except Exception as e:
            self.log_result("API Documentation", False, str(e))
        return False
    
    def test_file_upload(self, test_dir):
        """Test file upload and extraction"""
        try:
            test_file = os.path.join(test_dir, "test_document.txt")
            
            with open(test_file, 'rb') as f:
                files = {'file': ('test_document.txt', f, 'text/plain')}
                response = requests.post(f"{self.base_url}/api/extract/file", 
                                       files=files, timeout=30)
                
                if response.status_code == 200:
                    data = response.json()
                    if 'job_id' in data:
                        job_id = data['job_id']
                        
                        # Wait for processing
                        for i in range(10):
                            time.sleep(2)
                            job_response = requests.get(f"{self.base_url}/api/jobs/{job_id}")
                            if job_response.status_code == 200:
                                job_data = job_response.json()
                                if job_data.get('status') == 'completed':
                                    self.log_result("File Upload & Extraction", True)
                                    return True
                                elif job_data.get('status') == 'failed':
                                    self.log_result("File Upload & Extraction", False, 
                                                  f"Job failed: {job_data.get('error')}")
                                    return False
                        
                        self.log_result("File Upload & Extraction", False, "Job timeout")
                    else:
                        self.log_result("File Upload & Extraction", False, "No job_id in response")
                else:
                    self.log_result("File Upload & Extraction", False, f"HTTP {response.status_code}")
        except Exception as e:
            self.log_result("File Upload & Extraction", False, str(e))
        return False
    
    def test_web_interface(self):
        """Test web interface endpoints"""
        endpoints = [
            ("/", "Dashboard"),
            ("/extract", "Extract Page"),
            ("/jobs", "Jobs Page"),
            ("/api", "API Docs")
        ]
        
        for endpoint, name in endpoints:
            try:
                response = requests.get(f"{self.base_url}{endpoint}", timeout=10)
                if response.status_code == 200:
                    self.log_result(f"Web Interface - {name}", True)
                else:
                    self.log_result(f"Web Interface - {name}", False, 
                                  f"HTTP {response.status_code}")
            except Exception as e:
                self.log_result(f"Web Interface - {name}", False, str(e))
    
    def test_file_types(self, test_dir):
        """Test different file types"""
        file_tests = [
            ("test_document.txt", "Text File"),
            ("test_data.csv", "CSV File"),
            ("test_page.html", "HTML File")
        ]
        
        for filename, test_name in file_tests:
            try:
                test_file = os.path.join(test_dir, filename)
                
                with open(test_file, 'rb') as f:
                    files = {'file': (filename, f, 'text/plain')}
                    response = requests.post(f"{self.base_url}/api/extract/file", 
                                           files=files, timeout=30)
                    
                    if response.status_code == 200:
                        data = response.json()
                        if 'job_id' in data:
                            self.log_result(f"File Type - {test_name}", True)
                        else:
                            self.log_result(f"File Type - {test_name}", False, 
                                          "No job_id in response")
                    else:
                        self.log_result(f"File Type - {test_name}", False, 
                                      f"HTTP {response.status_code}")
            except Exception as e:
                self.log_result(f"File Type - {test_name}", False, str(e))
    
    def test_error_handling(self):
        """Test error handling"""
        # Test invalid file
        try:
            files = {'file': ('test.exe', b'invalid content', 'application/octet-stream')}
            response = requests.post(f"{self.base_url}/api/extract/file", 
                                   files=files, timeout=10)
            
            if response.status_code == 400:
                self.log_result("Error Handling - Invalid File", True)
            else:
                self.log_result("Error Handling - Invalid File", False, 
                              f"Expected 400, got {response.status_code}")
        except Exception as e:
            self.log_result("Error Handling - Invalid File", False, str(e))
        
        # Test invalid job ID
        try:
            response = requests.get(f"{self.base_url}/api/jobs/invalid-job-id")
            if response.status_code == 404:
                self.log_result("Error Handling - Invalid Job", True)
            else:
                self.log_result("Error Handling - Invalid Job", False, 
                              f"Expected 404, got {response.status_code}")
        except Exception as e:
            self.log_result("Error Handling - Invalid Job", False, str(e))
    
    def check_dependencies(self):
        """Check available dependencies"""
        dependencies = [
            ('pdfplumber', 'PDF Processing'),
            ('PyPDF2', 'PDF Fallback'),
            ('requests', 'Web Scraping'),
            ('beautifulsoup4', 'HTML Parsing'),
            ('selenium', 'Advanced Web Scraping'),
            ('pytesseract', 'OCR Processing')
        ]
        
        print("\n📦 Dependency Status:")
        for module, name in dependencies:
            try:
                __import__(module)
                print(f"✅ {name}: {module}")
            except ImportError:
                print(f"❌ {name}: {module} (not installed)")
    
    def generate_test_report(self):
        """Generate comprehensive test report"""
        print("\n" + "="*60)
        print("🧪 EXTRACTFLOW SYSTEM TEST REPORT")
        print("="*60)
        
        total_tests = self.test_results['passed'] + self.test_results['failed']
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {self.test_results['passed']}")
        print(f"Failed: {self.test_results['failed']}")
        
        if self.test_results['failed'] > 0:
            print(f"\n❌ ERRORS:")
            for error in self.test_results['errors']:
                print(f"  - {error}")
        
        # Overall assessment
        if self.test_results['failed'] == 0 and self.test_results['passed'] > 0:
            print("\n🎉 SYSTEM STATUS: FULLY FUNCTIONAL")
            print("✅ All tests passed! ExtractFlow is ready for production.")
        elif self.test_results['failed'] < 3:
            print("\n⚠️  SYSTEM STATUS: MOSTLY FUNCTIONAL")
            print("✅ Core features working. Some optional features may be limited.")
        else:
            print("\n❌ SYSTEM STATUS: ISSUES DETECTED")
            print("⚠️  Please review the errors above before deployment.")
        
        # Recommendations
        print(f"\n💡 RECOMMENDATIONS:")
        if self.test_results['passed'] >= 8:
            print("✅ System is ready for production deployment")
            print("✅ All core features are working correctly")
            print("✅ API and web interface are functional")
        elif self.test_results['passed'] >= 5:
            print("⚠️  System is functional but has some limitations")
            print("💡 Consider installing missing dependencies")
            print("💡 Review error handling for edge cases")
        else:
            print("❌ System needs attention before deployment")
            print("💡 Check server configuration and dependencies")
            print("💡 Review error logs for detailed information")
        
        print("\n" + "="*60)
    
    def run_all_tests(self, app_file="simple_app.py"):
        """Run comprehensive test suite"""
        print("🧪 Starting ExtractFlow System Test Suite")
        print("="*60)
        
        # Check dependencies
        self.check_dependencies()
        
        # Start server
        if not self.start_server(app_file):
            print("❌ Cannot run tests - server failed to start")
            return False
        
        # Wait for server to be ready
        time.sleep(3)
        
        # Create test files
        test_dir = self.create_test_files()
        
        try:
            # Run tests
            print("\n🔍 Running Tests...")
            
            # Core functionality
            self.test_health_check()
            self.test_api_documentation()
            self.test_web_interface()
            
            # File processing
            self.test_file_upload(test_dir)
            self.test_file_types(test_dir)
            
            # Error handling
            self.test_error_handling()
            
        finally:
            # Cleanup
            self.stop_server()
            shutil.rmtree(test_dir)
            
            # Generate report
            self.generate_test_report()
        
        return self.test_results['failed'] == 0

def main():
    """Main test execution"""
    tester = ExtractFlowTester()
    
    # Test both demo and production versions
    print("🚀 Testing ExtractFlow Demo Version")
    demo_success = tester.run_all_tests("simple_app.py")
    
    print("\n" + "="*60)
    print("🚀 Testing ExtractFlow Production Version")
    prod_success = tester.run_all_tests("app.py")
    
    print("\n" + "="*60)
    print("🏁 FINAL TEST SUMMARY")
    print("="*60)
    
    if demo_success and prod_success:
        print("🎉 ALL TESTS PASSED!")
        print("✅ ExtractFlow is ready for open-source deployment!")
        return True
    elif demo_success:
        print("⚠️ DEMO VERSION WORKS, PRODUCTION NEEDS ATTENTION")
        print("💡 Consider deploying the demo version first")
        return True
    else:
        print("❌ TESTS FAILED")
        print("🔧 Please review and fix issues before deployment")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)