with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

target = """const PRODUCTION_FALLBACK_URL = "https://milkhub-api.onrender.com";
const isFile = window.location.protocol === "file:" || !window.location.hostname;
const isLocal = isFile || window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1";
const isStaticHost = window.location.hostname.endsWith(".github.io") || 
                     window.location.hostname.endsWith(".vercel.app") || 
                     window.location.hostname.endsWith(".netlify.app");

const API = window.MILK_HUB_API_URL"""

replacement = """var PRODUCTION_FALLBACK_URL = window.PRODUCTION_FALLBACK_URL || "https://milkhub-api.onrender.com";
var isFile = window.location.protocol === "file:" || !window.location.hostname;
var isLocal = isFile || window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1";
var isStaticHost = window.location.hostname.endsWith(".github.io") || 
                   window.location.hostname.endsWith(".vercel.app") || 
                   window.location.hostname.endsWith(".netlify.app");

var API = window.MILK_HUB_API_URL"""

if target in text:
    text = text.replace(target, replacement, 1)
    with open('frontend/script.js', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Patched script.js config variables to var!")
elif target.replace('\n', '\r\n') in text:
    text = text.replace(target.replace('\n', '\r\n'), replacement.replace('\n', '\r\n'), 1)
    with open('frontend/script.js', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Patched script.js config variables to var (CRLF)!")
else:
    print("Target not found in script.js")
