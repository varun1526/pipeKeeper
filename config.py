#!/usr/bin/env python3

import os
import sys
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock, Event
from collections import defaultdict
if len(sys.argv) != 3:
    print("Usage: python script.py <username:password> <jenkins_url>")
    sys.exit(1)

AUTH = sys.argv[1]
# Configuration
JENKINS_URL = sys.argv[2]
CLI_JAR = "jenkins-cli.jar"
INPUT_DIR = "./exported-jobs"
FOLDER_TEMPLATE = "./folder.xml"  
MAX_WORKERS = 10
folder_lock = Lock()
created_folders = set()
folder_events = {}

def run_jenkins_cli(command, *args, input_data=None):
    """Run Jenkins CLI command with optional input"""
    cmd = [
        "java", "-jar", CLI_JAR,
        "-s", JENKINS_URL,
        "-auth", AUTH,
        command
    ] + list(args)
    try:
        result = subprocess.run(
            cmd,
            input=input_data,
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout.strip(), True
    except subprocess.CalledProcessError as e:
        print(f"⚠️ Command failed: {' '.join(cmd)}")
        print(f"Error: {e.stderr.strip()}")
        return e.stderr.strip(), False

def job_exists(job_path):
    """Check if a job exists on Jenkins"""
    _, success = run_jenkins_cli("get-job", job_path)
    return success

def create_folder_if_not_exists(folder_path):
    """Create a folder if it doesn't exist"""
    global created_folders
    print(f"Folder path {folder_path}")
    with folder_lock:
        if folder_path in created_folders:
            return True
        
        if job_exists(folder_path):
            print(f"📁 Folder already exists: {folder_path}")
            created_folders.add(folder_path)
            return True
        
        print(f"📁 Creating folder: {folder_path}")
        with open(FOLDER_TEMPLATE, "r", encoding="utf-8") as f:
            folder_xml = f.read()
        
        _, success = run_jenkins_cli("create-job", folder_path, input_data=folder_xml)
        
        if success:
            created_folders.add(folder_path)
            print(f"✅ Created folder: {folder_path}")
            return True
        else:
            print(f"❌ Failed to create folder: {folder_path}")
            return False

def process_job_file(job_path, xml_file):
    """Process a single job XML file"""
    print(f"🔧 Processing job: {job_path}")
    
    try:
        with open(xml_file, "r", encoding="utf-8") as f:
            config_xml = f.read()
        
        if job_exists(job_path):
            print(f"🔁 Updating job: {job_path}")
            _, success = run_jenkins_cli("update-job", job_path, input_data=config_xml)
        else:
            print(f"🆕 Creating job: {job_path}")
            _, success = run_jenkins_cli("create-job", job_path, input_data=config_xml)
        
        if success:
            print(f"✅ Job processed: {job_path}")
        else:
            print(f"❌ Failed to process job: {job_path}")
            
    except Exception as e:
        print(f"❌ Error processing job {job_path}: {e}")

def process_folder_recursively(folder_path, local_folder_path):
    """Process a folder and all its contents recursively"""
    print(f"📁 Processing folder: {folder_path}")
    # Create the folder if it doesn't exist
    if folder_path and not create_folder_if_not_exists(folder_path):
        print(f"⚠️ Skipping folder contents due to creation failure: {folder_path}")
        return
    
    # Get all items in this folder
    local_path = Path(local_folder_path)
    if not local_path.exists():
        print(f"⚠️ Local folder not found: {local_folder_path}")
        return
    
    items = list(local_path.iterdir())
    if not items:
        print(f"📁 Empty folder: {folder_path}")
        return
    print(f"Items: {items}")
    # Process each item in the folder in separate threads
    with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(items))) as executor:
        futures = []
        
        for item in items:
            item_name = item.name
            
            if item.is_dir():
                # It's a subfolder - process recursively
                subfolder_path = f"{folder_path}/{item_name}" if folder_path else item_name
                future = executor.submit(process_folder_recursively, subfolder_path, str(item))
                futures.append((future, f"folder: {subfolder_path}"))
                
            elif item.is_file() and item.suffix == ".xml":
                # It's a job XML file
                job_name = item.stem  # filename without extension
                job_path = f"{folder_path}/{job_name}" if folder_path else job_name
                future = executor.submit(process_job_file, job_path, str(item))
                futures.append((future, f"job: {job_path}"))
        
        # Wait for all items in this folder to complete
        for future, description in futures:
            try:
                future.result()
                print(f"✅ Completed: {description}")
            except Exception as e:
                print(f"❌ Failed: {description} - {e}")

def import_jobs():
    """Import jobs starting from root directory"""
    print("🚀 Starting Jenkins import process...")
    
    base_path = Path(INPUT_DIR)
    if not base_path.exists():
        print(f"❌ Input directory not found: {INPUT_DIR}")
        return
    
    # Start processing from root directory
    # Pass empty string as folder_path for root level
    process_folder_recursively("", INPUT_DIR)
    
    print("🎉 Import process completed!")

def main():
    """Main function"""
    if not os.path.exists(CLI_JAR):
        print(f"❌ Jenkins CLI jar not found: {CLI_JAR}")
        print(f"Please download it from: {JENKINS_URL}/jnlpJars/jenkins-cli.jar")
        sys.exit(1)

    if not os.path.exists(FOLDER_TEMPLATE):
        print(f"❌ Folder template not found: {FOLDER_TEMPLATE}")
        sys.exit(1)

    print("🔗 Testing connection to Jenkins...")
    version_output, success = run_jenkins_cli("version")
    
    if not success:
        print("❌ Failed to connect to Jenkins. Please check your URL and authentication.")
        sys.exit(1)
    
    print(f"✅ Connected to Jenkins - Version: {version_output}")
    
    print("🚀 Starting import from exported job directory...")
    import_jobs()
    print("🎉 Import completed successfully!")

if __name__ == "__main__":
    main()
