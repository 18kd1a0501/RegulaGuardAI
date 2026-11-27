from pathlib import Path

base = Path(__file__).resolve().parent

folders = [ 
    "data/circulars", 
    "data/policies", 
    "data/controls" 
]

files = [ 
    "app/__init__.py", 
    "app/main.py", 
    "app/config.py", 
    "app/database.py", 
    "app/schemas.py", 
    "agents/__init__.py", 
    "agents/extraction_agent.py", 
    "agents/mapping_agent.py", 
    "agents/gap_agent.py", 
    "agents/remediation_agent.py", 
    "services/__init__.py", 
    "services/pdf_service.py", 
    "services/llm_service.py", 
    "services/retrieval_service.py", 
    "services/audit_service.py", 
    "frontend/dashboard.py", 
    "tests/__init__.py", 
    ".env", 
    ".gitignore",
    "requirements.txt", 
    "README.md" 
]

for folder in folders: (base / folder).mkdir(parents=True, exist_ok=True)

for file in files: 
    path = base / file 
    path.parent.mkdir(parents=True, exist_ok=True) 
    path.touch(exist_ok=True) 
    print(f"Verified: {file}")

print("Project setup completed successfully!")