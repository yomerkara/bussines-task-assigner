"""
main.py
Main application entry point and configuration
"""

import sys
import os
import logging
from pathlib import Path

# Add the current directory to the Python path so we can import our modules
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))


def setup_application():
    """Setup application environment and dependencies"""

    # Create necessary directories
    directories = ['logs', 'data', 'temp']
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)

    # Setup logging
    log_file = Path('logs') / 'workday_app.log'
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )

    logger = logging.getLogger(__name__)
    logger.info("Application starting...")

    return logger


def check_dependencies():
    """Check if required dependencies are available"""
    required_packages = [
        'streamlit',
        'pandas',  # Often used with JSON processing
    ]

    missing_packages = []

    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)

    if missing_packages:
        print(f"Missing required packages: {', '.join(missing_packages)}")
        print("Please install them using: pip install " + " ".join(missing_packages))
        return False

    return True


def check_data_files():
    """Check if required data files exist"""
    required_files = ['employees.json']
    missing_files = []

    for file in required_files:
        if not Path(file).exists():
            missing_files.append(file)

    if missing_files:
        print(f"\nWarning: Missing data files: {', '.join(missing_files)}")
        print("The application will show an error until these files are provided.")
        print("\nExample employees.json structure:")
        print("""
{
  "users": [
    {
      "objectGUID": "unique-id-1",
      "displayName": "John Doe",
      "sAMAccountName": "john.doe",
      "mail": "john.doe@company.com",
      "givenName": "John",
      "sn": "Doe",
      "department": "IT",
      "title": "Software Engineer",
      "manager_sAMAccountName": "jane.smith",
      "enabled": true,
      "otherAttributes": {
        "employeeID": "EMP001",
        "telephoneNumber": "+1-555-0123"
      }
    }
  ]
}
        """)
        return False

    return True


if __name__ == "__main__":
    # Setup application
    logger = setup_application()

    # Check dependencies
    if not check_dependencies():
        sys.exit(1)

    # Check data files (non-blocking)
    check_data_files()

    try:
        # Import and run Streamlit app
        from ui.streamlit_app import main as run_streamlit_app

        logger.info("Starting Streamlit application...")
        run_streamlit_app()

    except ImportError as e:
        logger.error(f"Failed to import application modules: {e}")
        print(f"Import error: {e}")
        print("Make sure all modules are in the correct directories:")
        print("- data_loader.py")
        print("- models/employee.py")
        print("- processors/message_processor.py")
        print("- utils/logging.py")
        print("- ui/streamlit_app.py")
        sys.exit(1)

    except Exception as e:
        logger.error(f"Application failed to start: {e}")
        print(f"Error: {e}")
        sys.exit(1)