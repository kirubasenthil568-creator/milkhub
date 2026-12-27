with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

target = """  // show selected section
  const el = document.getElementById(id);
  if (el) {
    el.style.display = "block";
  }"""

replacement = """  // show selected section
  const el = document.getElementById(id);
  if (el) {
    el.style.display = "block";
  }

  // Update top horizontal nav active styling
  document.querySelectorAll(".top-nav-tab").forEach(tab => {
    if (tab.getAttribute("data-section") === id) {
      tab.classList.add("active");
    } else {
      tab.classList.remove("active");
    }
  });"""

if target in text:
    text = text.replace(target, replacement, 1)
    with open('frontend/script.js', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Patched showSection.")
else:
    print("Target not found.")
