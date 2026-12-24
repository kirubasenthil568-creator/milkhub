import os
import glob
import re

backend_dir = os.path.dirname(os.path.abspath(__file__))

# Find all python files
py_files = glob.glob(os.path.join(backend_dir, "*.py"))

conn_pattern = re.compile(r'con\s*=\s*mysql\.connector\.connect\(\s*host="localhost",\s*user="root",\s*password="12345",\s*database="milk_hub"\s*\)')
conn_pattern2 = re.compile(r'return\s+mysql\.connector\.connect\(\s*host="localhost",\s*user="root",\s*password="12345",\s*database="milk_hub"\s*\)')

replacement = """con = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "milk_hub")
        )"""

replacement2 = """return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME", "milk_hub")
    )"""

import_stmt = "from dotenv import load_dotenv\nload_dotenv()\n"

for f in py_files:
    if f.endswith('update_db_conn.py'): continue
    with open(f, 'r', encoding='utf-8') as file:
        content = file.read()
    
    modified = False
    
    # Try replacing first pattern
    new_content, count = conn_pattern.subn(replacement, content)
    if count > 0:
        modified = True
    
    # Try replacing second pattern (for app.py get_db)
    new_content, count2 = conn_pattern2.subn(replacement2, new_content)
    if count2 > 0:
        modified = True
        
    if modified:
        # Add imports if they don't exist
        if 'load_dotenv()' not in new_content:
            # Insert after import os or at top
            if 'import os' not in new_content:
                new_content = 'import os\n' + import_stmt + new_content
            else:
                new_content = new_content.replace('import os', 'import os\n' + import_stmt, 1)
        
        with open(f, 'w', encoding='utf-8') as file:
            file.write(new_content)
        print(f"Updated {os.path.basename(f)}")
