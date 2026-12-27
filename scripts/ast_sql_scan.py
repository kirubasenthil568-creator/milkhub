import ast
import os

app_path = os.path.join(os.path.dirname(__file__), "..", "backend", "app.py")
with open(app_path, "r", encoding="utf-8") as f:
    source = f.read()

tree = ast.parse(source, filename="app.py")

class SqlVisitor(ast.NodeVisitor):
    def __init__(self):
        self.issues = []

    def visit_Call(self, node):
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("execute", "executemany"):
            if node.args:
                query_arg = node.args[0]
                # Check if query_arg is JoinedStr (f-string)
                if isinstance(query_arg, ast.JoinedStr):
                    self.issues.append((node.lineno, "JoinedStr (f-string)", ast.unparse(query_arg)))
                # Check if query_arg is a BinOp with Add (+) or Mod (%)
                elif isinstance(query_arg, ast.BinOp):
                    op_type = "+" if isinstance(query_arg.op, ast.Add) else ("%" if isinstance(query_arg.op, ast.Mod) else type(query_arg.op).__name__)
                    self.issues.append((node.lineno, f"BinOp ({op_type})", ast.unparse(query_arg)))
                # Check if query_arg is a Call to .format()
                elif isinstance(query_arg, ast.Call) and isinstance(query_arg.func, ast.Attribute) and query_arg.func.attr == "format":
                    self.issues.append((node.lineno, "Call (.format)", ast.unparse(query_arg)))
                # Check if query_arg is a Name (variable) that was constructed using formatting earlier
                elif isinstance(query_arg, ast.Name):
                    self.issues.append((node.lineno, f"Variable ({query_arg.id})", query_arg.id))
        self.generic_visit(node)

v = SqlVisitor()
v.visit(tree)
print(f"Total execute calls with non-literal first arg: {len(v.issues)}")
for line, kind, code in v.issues:
    print(f"Line {line}: {kind} -> {code[:100]}")
