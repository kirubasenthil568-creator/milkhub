import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/user.html', 'r', encoding='utf-8') as f:
    text = f.read()

home_idx = text.find('id="homeSection"')
end_home = text.find('id="milkSection"', home_idx)

home_content = text[home_idx:end_home]
print("userRateSection in homeSection:", "userRateSection" in home_content)
print("Rate Chart in homeSection:", "Rate Chart" in home_content or "rate chart" in home_content.lower())
