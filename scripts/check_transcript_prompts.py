import json

with open(r'C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79\.system_generated\logs\transcript.jsonl', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    data = json.loads(line)
    if data.get('type') == 'USER_INPUT':
        print(f"Step {data.get('step_index')}: {data.get('content')}")
        media = data.get('media')
        if media:
            print(f"   Media: {media}")
