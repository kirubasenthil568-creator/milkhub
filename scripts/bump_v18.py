for fn in ["frontend/author.html", "frontend/user.html", "frontend/index.html"]:
    with open(fn, "r", encoding="utf-8") as f:
        c = f.read()
    c = c.replace("style.css?v=20261102_17", "style.css?v=20261104_01")
    c = c.replace("script.js?v=20261102_17", "script.js?v=20261104_01")
    with open(fn, "w", encoding="utf-8") as f:
        f.write(c)
print("Bumped cache busters to v=20261104_01")
