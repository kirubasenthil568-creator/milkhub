with open('frontend/script.js', 'r', encoding='utf-8') as f:
    js = f.read()

target1 = 'fetch(`${API}/get_disputes?author_id=${authorId}`)'
rep1 = 'fetch(`${API}/get_disputes?author_id=${authorId}`, { credentials: "include" })'

target2 = """  fetch(`${API}/resolve_dispute`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ dispute_id: disputeId, resolution_note })
  })"""

rep2 = """  fetch(`${API}/resolve_dispute`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ dispute_id: disputeId, resolution_note })
  })"""

js_norm = js.replace('\r\n', '\n')
if target1 in js_norm and target2 in js_norm:
    js_norm = js_norm.replace(target1, rep1, 1)
    js_norm = js_norm.replace(target2, rep2, 1)
    with open('frontend/script.js', 'w', encoding='utf-8') as f:
        f.write(js_norm)
    print("SUCCESS: Added credentials to dispute fetches in script.js")
else:
    print("ERROR: targets not found in script.js")
