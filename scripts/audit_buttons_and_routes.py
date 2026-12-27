import os
import re
import sys
from html.parser import HTMLParser

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


class ComprehensiveButtonParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.buttons = []
        self.current_btn = None
        self.text_parts = []

    def handle_starttag(self, tag, attrs):
        attr_dict = dict(attrs)
        is_btn = False
        if tag in ['button', 'input']:
            if tag == 'button' or attr_dict.get('type') in ['button', 'submit', 'reset']:
                is_btn = True
        elif tag == 'a':
            classes = attr_dict.get('class', '').split()
            if any('btn' in c.lower() for c in classes) or 'onclick' in attr_dict or attr_dict.get('role') == 'button':
                is_btn = True
        elif 'onclick' in attr_dict and tag not in ['body', 'html', 'head', 'script', 'style']:
            # Non-button element with onclick
            is_btn = True

        if is_btn:
            self.current_btn = {
                'tag': tag,
                'attrs': attr_dict,
                'line': self.getpos()[0]
            }
            self.text_parts = []

    def handle_data(self, data):
        if self.current_btn:
            self.text_parts.append(data)

    def handle_endtag(self, tag):
        if self.current_btn and self.current_btn['tag'] == tag:
            self.current_btn['text'] = ' '.join(''.join(self.text_parts).split())
            self.buttons.append(self.current_btn)
            self.current_btn = None
            self.text_parts = []

def main():
    with open('frontend/script.js', encoding='utf-8') as f:
        script_js = f.read()
    with open('backend/app.py', encoding='utf-8') as f:
        app_py = f.read()

    # Find all routes in app.py
    # e.g. @app.route('/path', methods=['POST'])
    route_matches = re.findall(r'@app\.route\(\s*[\'\"]([^\'\"]+)[\'\"](?:.*?methods=\[([^\]]+)\])?', app_py, re.DOTALL)
    backend_routes = {}
    for r_path, r_methods in route_matches:
        if r_methods:
            methods = [m.strip(' \'"') for m in r_methods.split(',')]
        else:
            methods = ['GET']
        backend_routes[r_path] = methods

    print(f"Loaded {len(backend_routes)} backend routes.")

    # Find all function definitions in script.js
    defined_functions = set(re.findall(r'(?:function\s+([a-zA-Z0-9_$]+)|(?:const|let|var)\s+([a-zA-Z0-9_$]+)\s*=\s*(?:async\s*)?(?:function|\()|window\.([a-zA-Z0-9_$]+)\s*=)', script_js))
    clean_funcs = set()
    for t in defined_functions:
        for name in t:
            if name: clean_funcs.add(name)
    print(f"Loaded {len(clean_funcs)} JS functions defined in script.js.")

    html_files = {
        'index.html': 'frontend/index.html',
        'author_signup.html': 'frontend/author_signup.html',
        'author.html': 'frontend/author.html',
        'user.html': 'frontend/user.html'
    }

    issues = []

    for fname, fpath in html_files.items():
        with open(fpath, encoding='utf-8') as f:
            html = f.read()

        inline_scripts = '\n'.join(re.findall(r'<script(?![^>]*src=)[^>]*>(.*?)</script>', html, re.DOTALL))
        inline_funcs = set(re.findall(r'(?:function\s+([a-zA-Z0-9_$]+)|(?:const|let|var)\s+([a-zA-Z0-9_$]+)\s*=\s*(?:async\s*)?(?:function|\()|window\.([a-zA-Z0-9_$]+)\s*=)', inline_scripts))
        clean_inline_funcs = set()
        for t in inline_funcs:
            for name in t:
                if name: clean_inline_funcs.add(name)
        all_funcs = clean_funcs.union(clean_inline_funcs)

        parser = ComprehensiveButtonParser()
        parser.feed(html)

        print(f"\n--- Checking {fname}: {len(parser.buttons)} buttons/interactive elements ---")
        for b in parser.buttons:
            attrs = b['attrs']
            tag = b['tag']
            line = b['line']
            text = b.get('text', '') or attrs.get('value', '') or attrs.get('title', '')
            b_id = attrs.get('id', '')
            b_onclick = attrs.get('onclick', '')
            b_type = attrs.get('type', '')

            # 1. If it has onclick
            if b_onclick:
                # Find direct function calls in onclick
                calls = re.findall(r'([a-zA-Z0-9_$]+)\s*\(', b_onclick)
                for fn in calls:
                    # Ignore standard/DOM builtins
                    if fn in ['alert', 'confirm', 'prompt', 'openTab', 'closeModal', 'print', 'history', 'location', 
                              'console', 'getElementById', 'querySelector', 'querySelectorAll', 'preventDefault', 'stopPropagation', 'focus', 'click']:
                        continue
                    if fn not in all_funcs:
                        issues.append({
                            'file': fname,
                            'line': line,
                            'id': b_id,
                            'text': text,
                            'type': 'UNDEFINED_ONCLICK_FUNCTION',
                            'detail': f"Function '{fn}' called in onclick='{b_onclick}' is NOT defined in JS."
                        })
            elif b_id:
                # Check if this ID is targeted by addEventListener, onclick, or jQuery in script.js or inline
                combined_js = script_js + '\n' + inline_scripts
                # ID usage patterns
                pattern1 = r'getElementById\(\s*[\'\"]' + re.escape(b_id) + r'[\'\"]\s*\)\s*\.\s*(?:addEventListener|onclick)'
                pattern2 = r'querySelector(?:All)?\(\s*[\'\"].*?#' + re.escape(b_id) + r'.*?[\'\"]\s*\)\s*\.\s*(?:addEventListener|onclick)'
                pattern3 = r'\$\(\s*[\'\"]#' + re.escape(b_id) + r'[\'\"]\s*\)\s*\.\s*(?:on|click)'
                # General reference in JS
                pattern_any = r'[\'\"#]' + re.escape(b_id) + r'[\'\"]'

                has_listener = re.search(pattern1, combined_js) or re.search(pattern2, combined_js) or re.search(pattern3, combined_js)
                has_any_ref = re.search(pattern_any, combined_js)

                if b_type == 'submit':
                    pass # Handled by form submission
                elif 'data-bs-dismiss' in attrs or 'data-dismiss' in attrs or 'data-tab' in attrs:
                    pass
                elif not has_listener and not has_any_ref:
                    issues.append({
                        'file': fname,
                        'line': line,
                        'id': b_id,
                        'text': text,
                        'type': 'DEAD_BUTTON_WITH_ID',
                        'detail': f"Button has id='{b_id}' but it is never referenced or given an event listener anywhere in JS."
                    })
            else:
                # No id, no onclick
                if b_type == 'submit':
                    pass
                elif 'data-bs-dismiss' in attrs or 'data-dismiss' in attrs or 'data-tab' in attrs:
                    pass
                else:
                    issues.append({
                        'file': fname,
                        'line': line,
                        'id': b_id,
                        'text': text,
                        'type': 'UNWIRED_BUTTON',
                        'detail': f"Button has no id and no onclick and is not a submit button."
                    })

    # Also check dynamically rendered buttons in script.js!
    print("\n--- Checking dynamically generated buttons in script.js ---")
    dynamic_btns = re.findall(r'<button[^>]*onclick=[\'\"]([^\'\"]+)[\'\"][^>]*>(.*?)</button>', script_js, re.DOTALL)
    print(f"Found {len(dynamic_btns)} dynamic buttons with onclick in script.js")
    for dyn_onclick, dyn_content in dynamic_btns:
        calls = re.findall(r'([a-zA-Z0-9_$]+)\s*\(', dyn_onclick)
        for fn in calls:
            if fn in ['alert', 'confirm', 'prompt', 'openTab', 'closeModal', 'print', 'history', 'location', 
                      'console', 'getElementById', 'querySelector', 'querySelectorAll', 'preventDefault', 'stopPropagation', 'focus', 'click']:
                continue
            if fn not in clean_funcs:
                issues.append({
                    'file': 'script.js (dynamic)',
                    'line': 0,
                    'id': '',
                    'text': dyn_content[:30],
                    'type': 'UNDEFINED_DYNAMIC_ONCLICK_FUNCTION',
                    'detail': f"Dynamic button onclick='{dyn_onclick}' calls '{fn}' which is NOT defined in script.js."
                })

    print(f"\n==========================================")
    print(f"TOTAL ISSUES FOUND: {len(issues)}")
    print(f"==========================================")
    for issue in issues:
        print(f"[{issue['type']}] {issue['file']}:{issue['line']} (id='{issue['id']}', text='{issue['text']}')")
        print(f"   --> {issue['detail']}")

if __name__ == '__main__':
    main()
