# 🚀 PipeKeeper

PipeKeeper is an automation utility that helps manage Jenkins pipelines without manual creation, updation, or deletion. It ensures pipeline configurations are version-controlled, reproducible, and easy to recover.

With PipeKeeper, your pipelines become:

- Version controlled
- Easily recoverable
- Automatically synchronized
- Consistent across environments

---

## ❗ Problem Statement

- **Manual Effort:** Updating each pipeline individually is time-consuming, repetitive, and prone to human error.
- **Lack of Version Control:** Pipeline configurations created through the Jenkins UI are not properly tracked in Git, making it difficult to audit or roll back changes.
- **Difficult Recovery:** Recreating pipelines after failures, migrations, or accidental deletions requires significant manual effort.
- **Scalability Issues:** As the number of services and pipelines grow, maintaining them manually becomes increasingly complex and inefficient.

---

## 💡 Solution

### PipeKeeper automates:
- Pipeline creation
- Pipeline updates
- Pipeline deletion
- Syncing pipelines from local repository to Jenkins
- Version tracking using Git
- All pipelines are stored as code and managed centrally.

---

## Installation

Step-by-step setup instructions.

```bash
git clone https://github.com/varun1526/pipeKeeper.git
cd pipeKeeper
```

---

## Import existing pipelines

```bash
python build.py <username:password> <jenkins_url>
```

---

## Export pipelines

```bash
python config.py <username:password> <jenkins_url>
```

---

## Export only specific pipeline

```bash
python update.py <username:password> <jenkins_url> <job.xml>
```