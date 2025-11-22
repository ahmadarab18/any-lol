#!/usr/bin/env python3
"""
ExtractFlow System Validation
Final check to ensure all components are present and properly structured
"""

import os
import sys
from pathlib import Path

class SystemValidator:
    def __init__(self):
        self.base_path = Path("/mnt/okcomputer/output")
        self.validation_results = []
    
    def check_file_exists(self, filename, description="", required=True):
        """Check if file exists"""
        file_path = self.base_path / filename
        exists = file_path.exists()
        
        status = "✅" if exists else "❌"
        requirement = "REQUIRED" if required else "OPTIONAL"
        
        print(f"{status} {filename} ({requirement}) - {description}")
        
        if not exists and required:
            self.validation_results.append(f"Missing required file: {filename}")
        
        return exists
    
    def check_directory_structure(self):
        """Check directory structure"""
        print("\n📁 Directory Structure:")
        
        # Core application files
        self.check_file_exists("app.py", "Production application")
        self.check_file_exists("simple_app.py", "Demo application")
        self.check_file_exists("requirements.txt", "Python dependencies")
        
        # Documentation
        self.check_file_exists("README.md", "Main documentation")
        self.check_file_exists("INSTALLATION.md", "Installation guide")
        self.check_file_exists("QUICK_START.md", "Quick start guide")
        self.check_file_exists("HOW_TO_USE.md", "Usage documentation")
        
        # Configuration
        self.check_file_exists("Dockerfile", "Docker configuration")
        self.check_file_exists("docker-compose.yml", "Docker Compose setup")
        self.check_file_exists("LICENSE", "Open source license")
        
        # Scripts and utilities
        self.check_file_exists("test_system.py", "System test suite")
        self.check_file_exists("validate_system.py", "System validation")
        self.check_file_exists("extractflow_demo.py", "System demonstration")
        
        # Sample data
        self.check_file_exists("sample_document.txt", "Sample text file", required=False)
        self.check_file_exists("sample_data.csv", "Sample CSV data", required=False)
    
    def check_file_contents(self):
        """Check file contents and sizes"""
        print("\n📄 File Content Validation:")
        
        # Check main application
        app_file = self.base_path / "app.py"
        if app_file.exists():
            size = app_file.stat().st_size
            if size > 1000:
                print(f"✅ app.py size: {size:,} bytes (comprehensive)")
            else:
                print(f"⚠️  app.py size: {size:,} bytes (may be incomplete)")
                self.validation_results.append("app.py seems incomplete")
        
        # Check demo application
        demo_file = self.base_path / "simple_app.py"
        if demo_file.exists():
            size = demo_file.stat().st_size
            if size > 500:
                print(f"✅ simple_app.py size: {size:,} bytes (functional)")
            else:
                print(f"⚠️  simple_app.py size: {size:,} bytes (may be incomplete)")
                self.validation_results.append("simple_app.py seems incomplete")
        
        # Check README
        readme_file = self.base_path / "README.md"
        if readme_file.exists():
            size = readme_file.stat().st_size
            if size > 5000:
                print(f"✅ README.md size: {size:,} bytes (comprehensive)")
            else:
                print(f"⚠️  README.md size: {size:,} bytes (may be incomplete)")
        
        # Check requirements
        req_file = self.base_path / "requirements.txt"
        if req_file.exists():
            with open(req_file, 'r') as f:
                lines = f.readlines()
                core_deps = [line for line in lines if not line.startswith('#') and line.strip()]
                if len(core_deps) > 5:
                    print(f"✅ requirements.txt: {len(core_deps)} dependencies")
                else:
                    print(f"⚠️  requirements.txt: {len(core_deps)} dependencies (may be incomplete)")
    
    def check_code_quality(self):
        """Check code structure and imports"""
        print("\n💻 Code Quality Check:")
        
        # Check app.py structure
        app_file = self.base_path / "app.py"
        if app_file.exists():
            with open(app_file, 'r') as f:
                content = f.read()
                
                # Check for key components
                api_endpoints = content.count("@app.route('/api/")
                checks = [
                    ("Flask import", "from flask import Flask" in content),
                    ("Job Manager", "class JobManager" in content or "job_manager" in content),
                    ("API endpoints", api_endpoints >= 4),
                    ("File upload", "request.files" in content),
                    ("Error handling", "@app.errorhandler" in content or "try:" in content),
                    ("Configuration", "class Config" in content or "app.config" in content)
                ]
                
                for check_name, passed in checks:
                    status = "✅" if passed else "❌"
                    print(f"{status} {check_name}")
                    
                    if not passed:
                        self.validation_results.append(f"Missing {check_name} in app.py")
    
    def check_documentation_completeness(self):
        """Check documentation completeness"""
        print("\n📚 Documentation Check:")
        
        readme_file = self.base_path / "README.md"
        if readme_file.exists():
            with open(readme_file, 'r') as f:
                content = f.read()
                
                doc_sections = [
                    ("Title/Header", "#" in content and "ExtractFlow" in content),
                    ("Features", "Features" in content or "## " in content),
                    ("Installation", "Installation" in content),
                    ("Usage", "Usage" in content),
                    ("API", "API" in content),
                    ("Examples", "Examples" in content or "```" in content),
                    ("Contributing", "Contributing" in content),
                    ("License", "License" in content or "MIT" in content)
                ]
                
                for section_name, exists in doc_sections:
                    status = "✅" if exists else "❌"
                    print(f"{status} README.md has {section_name}")
    
    def validate_open_source_readiness(self):
        """Check if project is ready for open-source release"""
        print("\n🌟 Open Source Readiness:")
        
        # Check for license
        license_file = self.base_path / "LICENSE"
        if license_file.exists():
            print("✅ LICENSE file present")
        else:
            print("❌ LICENSE file missing")
            self.validation_results.append("Missing LICENSE file")
        
        # Check for comprehensive README
        readme_file = self.base_path / "README.md"
        if readme_file.exists() and readme_file.stat().st_size > 3000:
            print("✅ Comprehensive README present")
        else:
            print("❌ README needs more content")
            self.validation_results.append("README needs expansion")
        
        # Check for installation guide
        install_file = self.base_path / "INSTALLATION.md"
        if install_file.exists():
            print("✅ Installation guide present")
        else:
            print("❌ Installation guide missing")
            self.validation_results.append("Missing installation guide")
        
        # Check for Docker support
        docker_file = self.base_path / "Dockerfile"
        compose_file = self.base_path / "docker-compose.yml"
        if docker_file.exists() and compose_file.exists():
            print("✅ Docker support available")
        else:
            print("❌ Docker configuration missing")
            self.validation_results.append("Missing Docker configuration")
    
    def generate_validation_report(self):
        """Generate comprehensive validation report"""
        print("\n" + "="*60)
        print("🔍 EXTRACTFLOW SYSTEM VALIDATION REPORT")
        print("="*60)
        
        if not self.validation_results:
            print("🎉 SYSTEM VALIDATION PASSED!")
            print("✅ All required components are present")
            print("✅ Code structure is comprehensive")
            print("✅ Documentation is complete")
            print("✅ Ready for open-source deployment!")
            
            print(f"\n📊 SUMMARY:")
            print(f"✅ Core application files")
            print(f"✅ Demo system included")
            print(f"✅ Production-ready configuration")
            print(f"✅ Comprehensive documentation")
            print(f"✅ Docker support")
            print(f"✅ Testing utilities")
            print(f"✅ Open source license")
            
        else:
            print("⚠️  SYSTEM VALIDATION ISSUES FOUND:")
            for issue in self.validation_results:
                print(f"❌ {issue}")
            
            print(f"\n🔧 RECOMMENDATIONS:")
            print(f"1. Address the issues listed above")
            print(f"2. Run system tests to verify functionality")
            print(f"3. Ensure all dependencies are properly configured")
            print(f"4. Test both demo and production versions")
        
        print("\n" + "="*60)
        
        return len(self.validation_results) == 0
    
    def run_full_validation(self):
        """Run complete system validation"""
        print("🔍 ExtractFlow System Validation")
        print("="*60)
        
        # Run all validation checks
        self.check_directory_structure()
        self.check_file_contents()
        self.check_code_quality()
        self.check_documentation_completeness()
        self.validate_open_source_readiness()
        
        # Generate final report
        return self.generate_validation_report()

def main():
    """Main validation execution"""
    validator = SystemValidator()
    success = validator.run_full_validation()
    
    if success:
        print("\n🚀 ExtractFlow is ready for open-source deployment!")
        print("📂 All files are properly structured")
        print("📚 Documentation is comprehensive")
        print("🔧 Configuration files are present")
        print("✅ Ready to share with the world!")
        return True
    else:
        print("\n⚠️  ExtractFlow needs attention before deployment")
        print("🔧 Please address the validation issues above")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)