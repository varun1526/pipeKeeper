#!/usr/bin/env python3

import os
import sys
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
if len(sys.argv) != 3:
    print("Usage: python build.py <username:password> <jenkins_url>")
    sys.exit(1)

AUTH = sys.argv[1]
# Configuration
JENKINS_URL = sys.argv[2]
CLI_JAR = "jenkins-cli.jar"
OUTPUT_DIR="./exported-jobs"
MAX_THREADS = 10  # Adjust based on your system and Jenkins server capacity

def run_jenkins_cli(command, *args):
    """Run Jenkins CLI command and return output"""
    cmd = [
        "java", "-jar", CLI_JAR,
        "-s", JENKINS_URL,
        "-auth", AUTH,
        command
    ] + list(args)
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return result.stdout.strip(), True
    except subprocess.CalledProcessError as e:
        print(f"⚠️ Command failed: {' '.join(cmd)}")
        print(f"Error: {e.stderr}")
        return e.stderr, False

def is_folder(job_config):
    """Check if job config represents a folder"""
    try:
        root = ET.fromstring(job_config)
        return root.tag == "com.cloudbees.hudson.plugins.folder.Folder"
    except ET.ParseError:
        return False

def export_jobs(jenkins_path=""):
    """Recursively export all Jenkins jobs and folders using threads."""
    path_display = jenkins_path if jenkins_path else "root"
    print(f"📂 Listing jobs in: {path_display}")

    # Get job list
    if jenkins_path:
        job_list_output, success = run_jenkins_cli("list-jobs", jenkins_path)
    else:
        job_list_output, success = run_jenkins_cli("list-jobs")

    if not success:
        print(f"⚠️ Failed to list jobs for path: {path_display}")
        return

    jobs = [job.strip() for job in job_list_output.split('\n') if job.strip()]

    if not jobs:
        print(f"No jobs found in {path_display}")
        return

    print(f"Jobs found: {jobs}")

    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        futures = [
            executor.submit(process_job, job, jenkins_path)
            for job in jobs
        ]

        for future in as_completed(futures):
            future.result()  # to raise any exceptions that occurred

def process_job(job, jenkins_path):
    """Process a single job: export or recurse into folder."""
    full_jenkins_path = f"{jenkins_path}/{job}" if jenkins_path else job
    local_fs_path = Path(OUTPUT_DIR) / full_jenkins_path

    print(f"🔍 Processing: {full_jenkins_path}")

    job_config, success = run_jenkins_cli("get-job", full_jenkins_path)

    if success:
        # Ensure parent directory exists
        local_fs_path.parent.mkdir(parents=True, exist_ok=True)

        if is_folder(job_config):
            print(f"📁 Folder detected → {full_jenkins_path}")
            local_fs_path.mkdir(parents=True, exist_ok=True)
            # Recurse into folder (in same thread to keep nesting simple)
            export_jobs(full_jenkins_path)
        else:
            print(f"✅ Exporting job → {local_fs_path}.xml")
            with open(f"{local_fs_path}.xml", "w", encoding="utf-8") as f:
                f.write(job_config)
    else:
        print(f"⚠️ Could not export: {full_jenkins_path}")


def main():
    """Main function"""
    # Create output directory
    Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
    
    # Check if Jenkins CLI jar exists
    if not os.path.exists(CLI_JAR):
        print(f"❌ Jenkins CLI jar not found: {CLI_JAR}")
        print(f"Please download it from: {JENKINS_URL}/jnlpJars/jenkins-cli.jar")
        sys.exit(1)
    
    # Test connection to Jenkins
    print("🔗 Testing connection to Jenkins...")
    version_output, success = run_jenkins_cli("version")
    
    if not success:
        print("❌ Failed to connect to Jenkins. Please check your URL and authentication.")
        sys.exit(1)
    
    print("✅ Connected to Jenkins successfully")
    print(f"Jenkins version: {version_output}")
    
    # Start export from root
    print("🚀 Starting export from root directory...")
    export_jobs()
    
    print(f"🎉 Export completed! Check the {OUTPUT_DIR} directory for your exported jobs.")

if __name__ == "__main__":
    main()