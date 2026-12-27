import re
import os

app_path = os.path.join(os.path.dirname(__file__), "..", "backend", "app.py")
with open(app_path, "r", encoding="utf-8") as f:
    content = f.read()

# Replace patterns that leak raw exception strings to users
# Pattern 1: return jsonify(success=False, message=f"Database error: {str(e)}"), 500
content = re.sub(
    r'return jsonify\(success=False, message=f"Database error: \{str\(e\)\}"\),\s*500',
    'app.logger.error("Database error: %s", str(e))\n        return jsonify(success=False, message="Something went wrong"), 500',
    content
)

# Pattern 2: return jsonify(success=False, error=f"Approval failed and rolled back: {str(e)}"), 500
content = re.sub(
    r'return jsonify\(success=False, error=f"Approval failed and rolled back: \{str\(e\)\}"\),\s*500',
    'app.logger.error("Approval error: %s", str(e))\n        return jsonify(success=False, error="Something went wrong"), 500',
    content
)

# Pattern 3: return jsonify(success=False, message=str(e)), 500
content = re.sub(
    r'return jsonify\(success=False, message=str\(e\)\),\s*500',
    'app.logger.error("Internal error: %s", str(e))\n        return jsonify(success=False, message="Something went wrong"), 500',
    content
)

# Pattern 4: return jsonify(success=False, error=str(e)), 500
content = re.sub(
    r'return jsonify\(success=False, error=str\(e\)\),\s*500',
    'app.logger.error("Internal error: %s", str(e))\n        return jsonify(success=False, error="Something went wrong"), 500',
    content
)

with open(app_path, "w", encoding="utf-8") as f:
    f.write(content)

print("Error leaks sanitized successfully.")
