with open('frontend/style.css', 'r', encoding='utf-8') as f:
    text = f.read()

target = """.auto-style-fad61f { width: 96px; min-width: 96px; height: 26px; padding: 2px 6px; }
.auto-style-181462 { width: 60px; height: 26px; padding: 2px 6px; }"""

replacement = """/* Adulteration test selects: remove arrow mark & display clean shortform N / P */
.adulteration-select,
.auto-style-fad61f {
  appearance: none !important;
  -webkit-appearance: none !important;
  -moz-appearance: none !important;
  background-image: none !important;
  text-align: center !important;
  text-align-last: center !important;
  width: 38px !important;
  min-width: 38px !important;
  max-width: 38px !important;
  height: 26px !important;
  line-height: 24px !important;
  padding: 0 !important;
  font-weight: 800 !important;
  font-size: 0.95rem !important;
  border-radius: 6px !important;
  border: 1.5px solid #cbd5e1 !important;
  background-color: #ffffff !important;
  color: #0f172a !important;
  cursor: pointer !important;
  box-shadow: 0 1px 2px rgba(0,0,0,0.04) !important;
}

.adulteration-select:focus,
.auto-style-fad61f:focus {
  border-color: var(--primary, #0284c7) !important;
  outline: none !important;
}

.adulteration-select:disabled,
.auto-style-fad61f:disabled {
  background-color: #f8fafc !important;
  color: #334155 !important;
  opacity: 1 !important;
  cursor: default !important;
}

/* Added Water (%): remove spin button arrows & center value */
.auto-style-181462,
#amcuWater {
  width: 54px !important;
  min-width: 54px !important;
  height: 26px !important;
  padding: 0 4px !important;
  text-align: center !important;
  font-weight: 700 !important;
  font-size: 0.92rem !important;
  border-radius: 6px !important;
  border: 1.5px solid #cbd5e1 !important;
  background-color: #ffffff !important;
  color: #0f172a !important;
}

.auto-style-181462:disabled,
#amcuWater:disabled {
  background-color: #f8fafc !important;
  color: #334155 !important;
  opacity: 1 !important;
}

.auto-style-181462::-webkit-outer-spin-button,
.auto-style-181462::-webkit-inner-spin-button,
#amcuWater::-webkit-outer-spin-button,
#amcuWater::-webkit-inner-spin-button {
  -webkit-appearance: none !important;
  margin: 0 !important;
  display: none !important;
}"""

if target in text:
    text = text.replace(target, replacement, 1)
    with open('frontend/style.css', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Patched adulteration styles in style.css (LF)!")
elif target.replace('\n', '\r\n') in text:
    text = text.replace(target.replace('\n', '\r\n'), replacement.replace('\n', '\r\n'), 1)
    with open('frontend/style.css', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Patched adulteration styles in style.css (CRLF)!")
else:
    print("Target not found in style.css")
