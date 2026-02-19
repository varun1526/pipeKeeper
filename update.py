#!/usr/bin/env python3

import os
import sys
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock, Event
from collections import defaultdict
from pathlib import Path

if len(sys.argv) != 3:
    print("Usage: python script.py <username:password> <jenkins_url>")
    sys.exit(1)


JENKINS_URL = sys.argv[2]
CLI_JAR = "jenkins-cli.jar"
INPUT_DIR = "./exported-jobs"
FOLDER_TEMPLATE = "./folder.xml"  
MAX_WORKERS = 10
folder_lock = Lock()
created_folders = set()
folder_events = {}
AUTH = sys.argv[1]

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

def create_folder_if_not_exists(folder_path):
    """Create a folder if it doesn't exist"""
    global created_folders
    
    with folder_lock:
        if folder_path in created_folders:
            return True
        
        if job_exists(folder_path):
            print(f"📁 Folder already exists: {folder_path}")
            created_folders.add(folder_path)
            return True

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

def get_job_config(xml_file_path):
    """Reads the job config XML file and returns its contents as a string"""
    xml_path = Path(xml_file_path)
    
    if not xml_path.exists() or not xml_path.suffix == ".xml":
        raise ValueError(f"❌ Invalid XML file: {xml_file_path}")
    
    with open(xml_path, "r", encoding="utf-8") as f:
        job_config = f.read()
    
    return job_config

def is_folder(job_config):
    """Check if job config represents a folder"""
    try:
        root = ET.fromstring(job_config)
        return root.tag == "com.cloudbees.hudson.plugins.folder.Folder"
    except ET.ParseError:
        return False

def job_exists(job_path):
    """Check if a job exists on Jenkins"""
    _, success = run_jenkins_cli("get-job", job_path)
    return success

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

def main():
    """Main function"""
    if not os.path.exists(CLI_JAR):
        print(f"❌ Jenkins CLI jar not found: {CLI_JAR}")
        print(f"Please download it from: {JENKINS_URL}/jnlpJars/jenkins-cli.jar")
        sys.exit(1)

    if not os.path.exists(FOLDER_TEMPLATE):
        print(f"❌ Folder template not found: {FOLDER_TEMPLATE}")
        sys.exit(1)

    if len(sys.argv) not in [2, 3]:
        print("Usage:")
        print("  python script.py <username:password> <jenkins_url>                # Import all")
        print("  python script.py <username:password> <jenkins_url> <job.xml>     # Import one job file")
        sys.exit(1)

    global AUTH
    AUTH = sys.argv[1]

    print("🔗 Testing connection to Jenkins...")
    version_output, success = run_jenkins_cli("version")

    if not success:
        print("❌ Failed to connect to Jenkins. Please check your URL and authentication.")
        sys.exit(1)

    print(f"✅ Connected to Jenkins - Version: {version_output}")

    if len(sys.argv) == 3:
        job_file = sys.argv[2]
        if not os.path.isfile(job_file) or not job_file.endswith(".xml"):
            print(f"❌ Invalid job file: {job_file}")
            sys.exit(1)
        job_config = get_job_config(job_file)
        print(f"Job Config {job_config}")
        if not is_folder(job_config):
            relative_path = Path(job_file).relative_to(INPUT_DIR)
            job_path = str(relative_path.with_suffix("")).replace(os.sep, "/")
            
            print(f"Job Path {job_path} relative path {relative_path}")

            # Create folders recursively
            folders = job_path.split("/")[:-1]
            current = ""
            for folder in folders:
                current = f"{current}/{folder}" if current else folder
                if not create_folder_if_not_exists(current):
                    print(f"❌ Failed to create folder: {current}")
                    sys.exit(1)

            # Now process the job
            process_job_file(job_path, job_file)

        print("🎉 Single job import completed!")

if __name__ == "__main__":
    main()