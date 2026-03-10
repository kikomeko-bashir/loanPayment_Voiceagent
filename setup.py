#!/usr/bin/env python3
"""
Setup script for Loan Reminder Voice Agent

This script sets up the Python virtual environment and installs dependencies.
Run with: python setup.py
"""

import subprocess
import sys
import os
from pathlib import Path


def run_command(command, description):
    """Run a shell command and handle errors."""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        print(f"Error output: {e.stderr}")
        sys.exit(1)


def main():
    """Main setup function."""
    print("🚀 Setting up Loan Reminder Voice Agent project...")
    
    # Check if Python 3.8+ is available
    python_version = sys.version_info
    if python_version.major < 3 or (python_version.major == 3 and python_version.minor < 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    
    print(f"✅ Python {python_version.major}.{python_version.minor}.{python_version.micro} detected")
    
    # Create virtual environment
    venv_path = Path("venv")
    if not venv_path.exists():
        run_command(f"{sys.executable} -m venv venv", "Creating virtual environment")
    else:
        print("✅ Virtual environment already exists")
    
    # Determine activation script path based on OS
    if os.name == 'nt':  # Windows
        activate_script = "venv\\Scripts\\activate"
        pip_path = "venv\\Scripts\\pip"
    else:  # Unix/Linux/macOS
        activate_script = "venv/bin/activate"
        pip_path = "venv/bin/pip"
    
    # Upgrade pip
    run_command(f"{pip_path} install --upgrade pip", "Upgrading pip")
    
    # Install dependencies
    run_command(f"{pip_path} install -r requirements.txt", "Installing dependencies")
    
    # Create .env file if it doesn't exist
    env_file = Path(".env")
    if not env_file.exists():
        print("🔄 Creating .env file from template...")
        with open(".env.template", "r") as template:
            with open(".env", "w") as env:
                env.write(template.read())
        print("✅ .env file created from template")
        print("⚠️  Please edit .env file with your actual API keys and configuration")
    else:
        print("✅ .env file already exists")
    
    print("\n🎉 Setup completed successfully!")
    print("\nNext steps:")
    print(f"1. Activate the virtual environment:")
    if os.name == 'nt':
        print(f"   {activate_script}")
    else:
        print(f"   source {activate_script}")
    print("2. Edit .env file with your API keys")
    print("3. Run the voice agent: python -m src.main")


if __name__ == "__main__":
    main()