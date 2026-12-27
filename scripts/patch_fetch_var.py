with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

target = """// Global fetch interceptor: handles Session Expiration (401) and Rate Limiting (429)
const _originalFetch = window.fetch;
window.fetch = async function(...args) {"""

replacement = """// Global fetch interceptor: handles Session Expiration (401) and Rate Limiting (429)
var _originalFetch = window._originalFetch || window.fetch;
window._originalFetch = _originalFetch;
window.fetch = async function(...args) {"""

if target in text:
    text = text.replace(target, replacement, 1)
    with open('frontend/script.js', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Patched _originalFetch to var in script.js (LF)!")
elif target.replace('\n', '\r\n') in text:
    text = text.replace(target.replace('\n', '\r\n'), replacement.replace('\n', '\r\n'), 1)
    with open('frontend/script.js', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Patched _originalFetch to var in script.js (CRLF)!")
else:
    print("Target not found in script.js")
