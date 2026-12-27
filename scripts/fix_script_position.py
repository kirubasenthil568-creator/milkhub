author_path = "frontend/author.html"
content = open(author_path, "r", encoding="utf-8").read()

script_tag = '<script src="script.js?v=20261105_01"></script>'
content = content.replace(script_tag, "")

# Place right before </body>
content = content.replace("</body>", f"{script_tag}\n</body>")

open(author_path, "w", encoding="utf-8").write(content)
print("Moved script tag to right before </body> in author.html!")
