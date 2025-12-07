
import sys
import importlib

def test_imports():
    core_modules = [
        'tkinter',
        'csv',
        'datetime',
        'os',
        'threading',
        'logging',
        'pathlib',
        'sys',
        'tempfile',
        'zipfile',
        'ssl',
        'base64'
    ]
    
    third_party_modules = [
        'pyodbc',
        'pandas',
        'sendgrid',
        'urllib3',
        'certifi',
        'requests'
    ]
    
    print(f"Python version: {sys.version}")
    print()
    
    print("Testing core Python modules...")
    failed_core = []
    
    for module in core_modules:
        try:
            importlib.import_module(module)
            print(f" {module}")
        except ImportError as e:
            print(f" {module}: {e}")
            failed_core.append(module)
    
    print("\nTesting third-party packages...")
    failed_third_party = []
    
    for module in third_party_modules:
        try:
            importlib.import_module(module)
            print(f" {module}")
        except ImportError as e:
            print(f" {module}: {e}")
            failed_third_party.append(module)
    
    print("\nTesting SendGrid email components...")
    try:
        from sendgrid.helpers.mail import Mail, Attachment, FileContent, FileName, FileType, Disposition
        print(" SendGrid email components")
    except ImportError as e:
        print(f" SendGrid email components: {e}")
        failed_third_party.append('sendgrid.helpers.mail')
    
    print("\nTesting SSL and HTTP components...")
    try:
        import ssl
        import urllib3
        import requests
        print("SSL and HTTP components")
    except ImportError as e:
        print(f" SSL and HTTP components: {e}")
        failed_third_party.append('ssl_http_components')
    
    return failed_core, failed_third_party

def main():
    failed_core, failed_third_party = test_imports()
    
    # Summary

    print("INSTALLATION TEST SUMMARY")
 
    
    if failed_core:
        print(f" Failed core modules: {', '.join(failed_core)}")
        print("   These are built-in Python modules and should not fail.")
    else:
        print(" All core Python modules available")
    
    if failed_third_party:
        print(f" Failed third-party packages: {', '.join(failed_third_party)}")
        print("   Run 'install_packages_fast.bat' to install missing packages.")
    else:
        print("All third-party packages installed")
  
    if not failed_core and not failed_third_party:
        print(" INSTALLATION TEST PASSED!")
    else:
        print(" INSTALLATION TEST FAILED!")
  

if __name__ == "__main__":
    main()
