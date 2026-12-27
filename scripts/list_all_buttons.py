import os
import re
import sys
from html.parser import HTMLParser

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

class DetailedButtonExtractor(HTMLParser):
    def __init__(self, filename):
        super().__init__()
        self.filename = filename
        self.elements = []
        self.curr = None
        self.text_buf = []

    def handle_starttag(self, tag, attrs):
        attr_dict = dict(attrs)
        classes = attr_dict.get('class', '').split()
        is_btn = False
        if tag in ['button', 'input']:
            if tag == 'button' or attr_dict.get('type') in ['button', 'submit', 'reset']:
                is_btn = True
        elif tag == 'a':
            if any('btn' in c.lower() for c in classes) or 'onclick' in attr_dict:
                is_btn = True
        elif 'onclick' in attr_dict and tag not in ['body', 'html', 'head', 'script', 'style', 'input', 'select']:
            is_btn = True

        if is_btn:
            self.curr = {
                'file': self.filename,
                'tag': tag,
                'attrs': attr_dict,
                'line': self.getpos()[0]
            }
            self.text_buf = []

    def handle_data(self, data):
        if self.curr:
            self.text_buf.append(data)

    def handle_endtag(self, tag):
        if self.curr and self.curr['tag'] == tag:
            self.curr['text'] = ' '.join(''.join(self.text_buf).split())
            self.elements.append(self.curr)
            self.curr = None
            self.text_buf = []

def list_all():
    with open('frontend/script.js', encoding='utf-8') as f:
        script_js = f.read()

    files = ['frontend/index.html', 'frontend/author_signup.html', 'frontend/user.html', 'frontend/author.html']
    for fpath in files:
        with open(fpath, encoding='utf-8') as f:
            content = f.read()
        p = DetailedButtonExtractor(os.path.basename(fpath))
        p.feed(content)
        print(f"\n==================== {os.path.basename(fpath)} ({len(p.elements)} buttons) ====================")
        for i, b in enumerate(p.elements, 1):
            txt = b['text'] or b['attrs'].get('value', '') or b['attrs'].get('title', '')
            b_id = b['attrs'].get('id', '')
            onclick = b['attrs'].get('onclick', '')
            b_type = b['attrs'].get('type', '')
            tag = b['tag']

            # Quick verification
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

    # Check dynamic buttons in script.js
    print(f"\n==================== Dynamic Buttons in script.js ====================")
    dyn_buttons = re.findall(r'<button[^>]*>.*?</button>', script_js, re.DOTALL)
    print(f"Total dynamic buttons in script.js: {len(dyn_buttons)}")
    for i, b in enumerate(dyn_buttons, 1):
        cleaned = ' '.join(b.split())
        m = re.search(r'onclick=[\'\"]([^\'\"]*)[\'\"]', cleaned)
        onc = m.group(1) if m else 'NO_ONCLICK'
        txt = re.sub(r'<[^>]+>', '', cleaned).strip()
        warning = ""
        if onc != 'NO_ONCLICK':
            func_calls = re.findall(r'([a-zA-Z0-9_$]+)\s*\(', onc)
            for fn in func_calls:
                if fn in ['alert', 'confirm', 'prompt', 'openTab', 'closeModal', 'print', 'history', 'location', 
                          'console', 'getElementById', 'querySelector', 'querySelectorAll', 'preventDefault', 'stopPropagation', 'focus', 'click', 'close', 'closest', 'remove']:
                    continue
                if f"function {fn}" not in script_js and f"{fn} =" not in script_js and f"window.{fn}" not in script_js:
                    warning = f" [MISSING DYNAMIC FUNCTION: {fn}]"
        print(f"{i:2d}. text='{txt[:25]}' onclick='{onc[:60]}' {warning}")

if __name__ == '__main__':
    list_all()

