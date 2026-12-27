with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Update amcuShift
target_shift = """                  <label><i class="fa-solid fa-clock"></i> Shift
                    <select id="amcuShift" class="toolbar-input" title="Amcushift" onchange="loadRecentAmcu()">
                      <option value="AM">Morning</option>
                      <option value="PM" selected>Evening</option>
                    </select>
                  </label>"""

replacement_shift = """                  <label><i class="fa-solid fa-clock"></i> Shift
                    <select id="amcuShift" class="toolbar-input" title="Shift (AM: Morning, PM: Evening)" onchange="loadRecentAmcu()">
                      <option value="AM">AM</option>
                      <option value="PM" selected>PM</option>
                    </select>
                  </label>"""

# 2. Update adulteration test selects
target_adulteration = """                        <span class="auto-style-e930ac"><i class="fa-solid fa-flask"></i> Adulteration Tests:</span>
                        <label class="auto-style-37e43d">Urea:
                          <select id="amcuUrea" class="cell-input auto-style-fad61f" disabled title="Amcuurea">
                            <option value="Negative">Negative</option>
                            <option value="Positive">Positive</option>
                          </select>
                        </label>
                        <label class="auto-style-37e43d">Starch:
                          <select id="amcuStarch" class="cell-input auto-style-fad61f" disabled title="Amcustarch">
                            <option value="Negative">Negative</option>
                            <option value="Positive">Positive</option>
                          </select>
                        </label>
                        <label class="auto-style-37e43d">Detergent:
                          <select id="amcuDetergent" class="cell-input auto-style-fad61f" disabled
                            title="Amcudetergent">
                            <option value="Negative">Negative</option>
                            <option value="Positive">Positive</option>
                          </select>
                        </label>
                        <label class="auto-style-37e43d">Added Water (%):
                          <input id="amcuWater" type="number" min="0" max="100" step="0.1"
                            class="cell-input auto-style-181462" value="0.0" disabled title="Amcuwater">
                        </label>"""

replacement_adulteration = """                        <span class="auto-style-e930ac"><i class="fa-solid fa-flask"></i> Adulteration Tests:</span>
                        <label class="auto-style-37e43d">Urea:
                          <select id="amcuUrea" class="cell-input auto-style-fad61f adulteration-select" disabled title="Urea Test: N (Negative) / P (Positive)">
                            <option value="Negative" selected>N</option>
                            <option value="Positive">P</option>
                          </select>
                        </label>
                        <label class="auto-style-37e43d">Starch:
                          <select id="amcuStarch" class="cell-input auto-style-fad61f adulteration-select" disabled title="Starch Test: N (Negative) / P (Positive)">
                            <option value="Negative" selected>N</option>
                            <option value="Positive">P</option>
                          </select>
                        </label>
                        <label class="auto-style-37e43d">Detergent:
                          <select id="amcuDetergent" class="cell-input auto-style-fad61f adulteration-select" disabled title="Detergent Test: N (Negative) / P (Positive)">
                            <option value="Negative" selected>N</option>
                            <option value="Positive">P</option>
                          </select>
                        </label>
                        <label class="auto-style-37e43d">Added Water (%):
                          <input id="amcuWater" type="number" min="0" max="100" step="0.1"
                            class="cell-input auto-style-181462 no-spinner" value="0.0" disabled title="Added Water Percentage">
                        </label>"""

# 3. Update edit modal
target_edit = """                    <label class="auto-style-8f3a50">Urea Test</label>
                    <select id="editUrea" class="auto-style-991c53" title="Editurea">
                      <option value="Negative">Negative</option>
                      <option value="Positive">Positive</option>
                    </select>
                  </div>
                  <div>
                    <label class="auto-style-8f3a50">Starch Test</label>
                    <select id="editStarch" class="auto-style-991c53" title="Editstarch">
                      <option value="Negative">Negative</option>
                      <option value="Positive">Positive</option>
                    </select>
                  </div>
                  <div>
                    <label class="auto-style-8f3a50">Detergent Test</label>
                    <select id="editDetergent" class="auto-style-991c53" title="Editdetergent">
                      <option value="Negative">Negative</option>
                      <option value="Positive">Positive</option>
                    </select>"""

replacement_edit = """                    <label class="auto-style-8f3a50">Urea Test</label>
                    <select id="editUrea" class="auto-style-991c53" title="Urea Test: N (Negative) / P (Positive)">
                      <option value="Negative">N (Negative)</option>
                      <option value="Positive">P (Positive)</option>
                    </select>
                  </div>
                  <div>
                    <label class="auto-style-8f3a50">Starch Test</label>
                    <select id="editStarch" class="auto-style-991c53" title="Starch Test: N (Negative) / P (Positive)">
                      <option value="Negative">N (Negative)</option>
                      <option value="Positive">P (Positive)</option>
                    </select>
                  </div>
                  <div>
                    <label class="auto-style-8f3a50">Detergent Test</label>
                    <select id="editDetergent" class="auto-style-991c53" title="Detergent Test: N (Negative) / P (Positive)">
                      <option value="Negative">N (Negative)</option>
                      <option value="Positive">P (Positive)</option>
                    </select>"""

all_found = True
for t, r, name in [(target_shift, replacement_shift, "shift"), (target_adulteration, replacement_adulteration, "adulteration"), (target_edit, replacement_edit, "edit modal")]:
    if t in text:
        text = text.replace(t, r, 1)
        print(f"[OK] Replaced {name} (LF)")
    elif t.replace('\n', '\r\n') in text:
        text = text.replace(t.replace('\n', '\r\n'), r.replace('\n', '\r\n'), 1)
        print(f"[OK] Replaced {name} (CRLF)")
    else:
        print(f"[FAIL] Could not find {name}")
        all_found = False

if all_found:
    with open('frontend/author.html', 'w', encoding='utf-8') as f:
        f.write(text)
    print("author.html updated successfully!")
else:
    print("Aborting author.html update.")
