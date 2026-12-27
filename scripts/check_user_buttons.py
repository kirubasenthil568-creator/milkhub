import os
import re
import sys
from html.parser import HTMLParser

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from list_all_buttons import DetailedButtonExtractor

with open('frontend/script.js', encoding='utf-8') as f:
    script_js = f.read()

with open('frontend/user.html', encoding='utf-8') as f:
    html = f.read()

p = DetailedButtonExtractor('user.html')
p.feed(html)

print(f"Total buttons in user.html: {len(p.elements)}")
for i, b in enumerate(p.elements, 1):
    txt = b['text'] or b['attrs'].get('value', '') or b['attrs'].get('title', '')
    b_id = b['attrs'].get('id', '')
    onclick = b['attrs'].get('onclick', '')
    b_type = b['attrs'].get('type', '')
    tag = b['tag']

    warning = ""
    if onclick:
        func_calls = re.findall(r'([a-zA-Z0-9_$]+)\s*\(', onclick)
        for fn in func_calls:
            if fn in ['alert', 'confirm', 'prompt', 'openTab', 'closeModal', 'print', 'history', 'location', 
                      'console', 'getElementById', 'querySelector', 'querySelectorAll', 'preventDefault', 'stopPropagation', 'focus', 'click', 'close']:
                continue
            if f"function {fn}" not in script_js and f"{fn} =" not in script_js and f"window.{fn}" not in script_js:
                warning = f" [MISSING FUNCTION: {fn}]"
    elif not b_id and b_type != 'submit' and 'data-bs-dismiss' not in b['attrs']:
        warning = " [NO ID AND NO ONCLICK]"

    print(f"{i:2d}. [L{b['line']:4d}] <{tag} id='{b_id}' type='{b_type}'> text='{txt[:25]}' onclick='{onclick[:40]}' {warning}")
