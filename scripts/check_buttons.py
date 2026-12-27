import os
import re
from html.parser import HTMLParser

class ButtonParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = []
        self.current_tag = None
        self.current_attrs = {}
        self.current_text = []

    def handle_starttag(self, tag, attrs):
        attr_dict = dict(attrs)
        if tag in ['button', 'input']:
            if tag == 'input' and attr_dict.get('type') not in ['button', 'submit', 'reset']:
                return
            self.current_tag = tag
            self.current_attrs = attr_dict
            self.current_text = []
        elif tag == 'a':
            classes = attr_dict.get('class', '').split()
            has_btn = any('btn' in c.lower() for c in classes)
            has_onclick = 'onclick' in attr_dict
            has_role = attr_dict.get('role') == 'button'
            if has_btn or has_onclick or has_role:
                self.current_tag = tag
                self.current_attrs = attr_dict
                self.current_text = []

    def handle_data(self, data):
        if self.current_tag:
            self.current_text.append(data)

    def handle_endtag(self, tag):
        if self.current_tag == tag:
            text = ''.join(self.current_text).strip()
            self.elements.append({
                'tag': self.current_tag,
                'attrs': self.current_attrs,
                'text': text
            })
            self.current_tag = None
            self.current_attrs = {}
            self.current_text = []

def analyze():
    html_files = {
        'index.html': 'frontend/index.html',
        'author_signup.html': 'frontend/author_signup.html',
        'author.html': 'frontend/author.html',
        'user.html': 'frontend/user.html'
    }

    with open('frontend/script.js', encoding='utf-8') as f:
        script_js = f.read()

    with open('backend/app.py', encoding='utf-8') as f:
        app_py = f.read()

    routes = set(re.findall(r'@app\.route\([\'\"]([^\'\"]+)[\'\"]', app_py))
    print(f"Total backend routes found in app.py: {len(routes)}")

    for fname, fpath in html_files.items():
        with open(fpath, encoding='utf-8') as f:
            html = f.read()
        
        # Extract inline scripts
        inline_scripts = '\n'.join(re.findall(r'<script(?![^>]*src=)[^>]*>(.*?)</script>', html, re.DOTALL))
        combined_js = script_js + '\n' + inline_scripts

        parser = ButtonParser()
        parser.feed(html)

        print(f"\n==========================================")
        print(f"FILE: {fname} (Total buttons/interactive: {len(parser.elements)})")
        print(f"==========================================")

        for item in parser.elements:
            tag = item['tag']
            attrs = item['attrs']
            text = (item['text'] or attrs.get('value', '') or attrs.get('title', '') or attrs.get('aria-label', '') or '')[:40]
            el_id = attrs.get('id', '')
            el_onclick = attrs.get('onclick', '').strip()
            el_type = attrs.get('type', '')

            status = "UNKNOWN"
            detail = ""

            if el_onclick:
                # check functions called in onclick
                func_calls = re.findall(r'([a-zA-Z0-9_$]+)\s*\(', el_onclick)
                missing = []
                for fn in func_calls:
                    if fn in ['alert', 'confirm', 'prompt', 'openTab', 'closeModal', 'print', 'history', 'location', 'console']:
                        continue
                    fn_pattern = r'\b(function\s+' + re.escape(fn) + r'\b|' + re.escape(fn) + r'\s*=\s*(async\s*)?function|' + re.escape(fn) + r'\s*=\s*(async\s*)?\(|window\.' + re.escape(fn) + r'\s*=)'
                    if not re.search(fn_pattern, combined_js):
                        missing.append(fn)
                if missing:
                    status = "MISSING_FUNCTION"
                    detail = f"Missing: {', '.join(missing)} in onclick='{el_onclick}'"
                else:
                    status = "OK_ONCLICK"
                    detail = f"Calls: {', '.join(func_calls)}"
            elif el_id:
                id_match = re.search(r'[\'\"#]' + re.escape(el_id) + r'[\'\"]', combined_js)
                if id_match:
                    status = "OK_ID_LISTENER"
                    detail = "ID referenced in JS"
                elif el_type == 'submit':
                    status = "FORM_SUBMIT"
                    detail = "Submit button for form"
                elif 'data-bs-dismiss' in attrs or 'data-dismiss' in attrs:
                    status = "MODAL_DISMISS"
                    detail = "Bootstrap dismiss"
                else:
                    status = "POTENTIAL_DEAD_BUTTON"
                    detail = "Has ID but not referenced in JS"
            else:
                if el_type == 'submit':
                    status = "FORM_SUBMIT"
                    detail = "Submit button without ID"
                elif 'data-bs-dismiss' in attrs or 'data-dismiss' in attrs:
                    status = "MODAL_DISMISS"
                    detail = "Bootstrap dismiss"
                elif 'data-tab' in attrs:
                    status = "TAB_DATA_ATTR"
                    detail = f"Tab data: {attrs.get('data-tab')}"
                else:
                    status = "NO_ID_NO_ONCLICK"
                    detail = "No handler, no ID, no onclick"

            if status in ["MISSING_FUNCTION", "POTENTIAL_DEAD_BUTTON", "NO_ID_NO_ONCLICK"]:
                print(f"[{status}] <{tag} id='{el_id}'> text='{text}' : {detail}")

if __name__ == '__main__':
    analyze()
