import re
import subprocess

patterns = [
    ('Twilio SID', re.compile(r'AC[a-zA-Z0-9]{32}')),
    ('Twilio Auth', re.compile(r'(?i)twilio.*auth.*[a-f0-9]{32}')),
    ('Gemini Key', re.compile(r'AIza[0-9A-Za-z\-_]{35}')),
    ('Hardcoded Secret', re.compile(r'(?i)secret_key\s*=\s*[\'"][^\'"]+[\'"]')),
]

files = subprocess.check_output(["git", "ls-files"], text=True).splitlines()

found = 0
for path in files:
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            for line_no, line in enumerate(f, 1):
                for name, pat in patterns:
                    if pat.search(line):
                        print(f"{path}:{line_no} [{name}] -> {line.strip()[:80]}")
                        found += 1
    except Exception:
        pass

print(f"Total potential secrets in tracked git files: {found}")
