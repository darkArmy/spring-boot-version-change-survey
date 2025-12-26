python3 -m venv ~/.venv
source ~/.venv/bin/activate
pip install -r requirements.txt

export GITHUB_TOKEN=YOUR_TOKEN

py fetch_issues.py
