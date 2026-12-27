import sys

path = 'frontend/script.js'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

is_crlf = '\r\n' in text
nl = '\r\n' if is_crlf else '\n'

old_target = f"""function clearAmcuForm() {{
  $("amcuUserId").value = "";
  $("amcuUserName").value = "";
  const dispRate = document.getElementById("displayAmcuRate");
  const dispTotal = document.getElementById("displayAmcuTotal");
  if (dispRate) dispRate.innerText = "₹ 0.00 / L";
  if (dispTotal) dispTotal.innerText = "₹ 0.00";
  if ($("amcuMilkCenter")) $("amcuMilkCenter").value = localStorage.getItem("milk_center_name") || "Milk Centre";
  $("amcuQuantity").value = "";
  if ($("amcuClr")) $("amcuClr").value = "";
  $("amcuFat").value = "";
  $("amcuSnf").value = "";
  if ($("amcuUrea")) $("amcuUrea").value = "Negative";
  if ($("amcuStarch")) $("amcuStarch").value = "Negative";
  if ($("amcuDetergent")) $("amcuDetergent").value = "Negative";
  if ($("amcuWater")) $("amcuWater").value = "0.0";
  if ($("amcuPercent")) $("amcuPercent").value = "0";
  $("amcuRate").value = "0.00";
  $("amcuTotal").value = "0.00";
  const uInput = $("amcuUserId");
  if (uInput) {{
    setTimeout(() => uInput.focus(), 50);
  }}
}}


async function saveAmcuRecord() {{
  // Run validation — blocks on errors, confirms on warnings
  const canSave = await validateAmcuEntry();
  if (!canSave) {{
    alert("Please fix the errors shown below before saving.");
    return;
  }}

  const author_id = localStorage.getItem("author_id");
  const date = $("amcuDate").value;
  const user_id = $("amcuUserId").value.trim();
  const shift = $("amcuShift").value;

  const clrElem = $("amcuClr");
  const clr = clrElem ? parseFloat(clrElem.value) : null;

  const quantity = parseFloat($("amcuQuantity").value);
  const fat = parseFloat($("amcuFat").value);
  const snf = parseFloat($("amcuSnf").value);
  const per_litre = parseFloat($("amcuRate").value);
  const total_amount = parseFloat($("amcuTotal").value);
  const milk_type = $("amcuMilkType") ? $("amcuMilkType").value : "Cow";

  const urea = $("amcuUrea") ? $("amcuUrea").value : "Negative";
  const starch = $("amcuStarch") ? $("amcuStarch").value : "Negative";
  const detergent = $("amcuDetergent") ? $("amcuDetergent").value : "Negative";
  const water = $("amcuWater") ? parseFloat($("amcuWater").value) || 0.0 : 0.0;

  if (!author_id || !user_id || !quantity || !date) {{
    alert("Please fill Date, User ID, and Quantity.");
    return;
  }}

  const payload = {{
    author_id,
    date,
    user_id,
    shift,
    milk_type,
    quantity,
    clr: clr || null,
    fat: fat || null,
    snf: snf || null,
    per_litre,
    total_amount,
    adulteration_urea: urea,
    adulteration_starch: starch,
    adulteration_detergent: detergent,
    adulteration_water: water
  }};

  fetch(`${{API}}/amcu_upload`, {{
    method: "POST",
    headers: {{ "Content-Type": "application/json" }},
    body: JSON.stringify(payload)
  }})
    .then(res => res.json())
    .then(d => {{
      if (d.success) {{
        if (d.record_id || d.id) {{
          window.lastAmcuRecordId = d.record_id || d.id;
        }}
        alert(d.message);

        // Fetch and reload the history table from the database
        loadRecentAmcu();

        const chkSlip = document.getElementById("chkSlip");
        if (chkSlip && chkSlip.checked && (d.record_id || d.id)) {{
          downloadReceipt(d.record_id || d.id);
        }}

        clearAmcuForm();
        const uInput = document.getElementById("amcuUserId");
        if (uInput) {{
          setTimeout(() => uInput.focus(), 80);
        }}
      }} else {{
        alert(d.message || "Failed to save AMCU record.");
      }}
    }})
    .catch(() => alert("Error saving AMCU record."));
}}""".replace('\r\n', '\n').replace('\n', nl)

new_replacement = f"""function clearAmcuForm() {{
  $("amcuUserId").value = "";
  $("amcuUserName").value = "";
  const dispRate = document.getElementById("displayAmcuRate");
  const dispTotal = document.getElementById("displayAmcuTotal");
  if (dispRate) dispRate.innerText = "₹ 0.00 / L";
  if (dispTotal) dispTotal.innerText = "₹ 0.00";
  if ($("amcuMilkCenter")) $("amcuMilkCenter").value = localStorage.getItem("milk_center_name") || "Milk Centre";
  $("amcuQuantity").value = "";
  if ($("amcuClr")) $("amcuClr").value = "";
  $("amcuFat").value = "";
  $("amcuSnf").value = "";
  if ($("amcuUrea")) $("amcuUrea").value = "Negative";
  if ($("amcuStarch")) $("amcuStarch").value = "Negative";
  if ($("amcuDetergent")) $("amcuDetergent").value = "Negative";
  if ($("amcuWater")) $("amcuWater").value = "0.0";
  if ($("amcuPercent")) $("amcuPercent").value = "0";
  $("amcuRate").value = "0.00";
  $("amcuTotal").value = "0.00";
  const alertsRow = document.getElementById("amcuValidationRow");
  const alertsBox = document.getElementById("amcuValidationAlerts");
  if (alertsRow) alertsRow.style.display = "none";
  if (alertsBox) alertsBox.innerHTML = "";
  const uInput = $("amcuUserId");
  if (uInput) {{
    setTimeout(() => uInput.focus(), 50);
  }}
}}


async function saveAmcuRecord() {{
  // Run live validation asynchronously to show inline alerts without blocking or displaying modal popups
  if (typeof validateAmcuEntry === "function") {{
    validateAmcuEntry().catch(() => {{}});
  }}

  const author_id = localStorage.getItem("author_id");
  const date = $("amcuDate") ? $("amcuDate").value : "";
  const user_id = $("amcuUserId") ? $("amcuUserId").value.trim() : "";
  const shift = $("amcuShift") ? $("amcuShift").value : "AM";

  const clrElem = $("amcuClr");
  const clr = clrElem && clrElem.value !== "" ? parseFloat(clrElem.value) : null;

  const quantity = parseFloat($("amcuQuantity") ? $("amcuQuantity").value : "0");
  const fat = $("amcuFat") && $("amcuFat").value !== "" ? parseFloat($("amcuFat").value) : null;
  const snf = $("amcuSnf") && $("amcuSnf").value !== "" ? parseFloat($("amcuSnf").value) : null;
  const per_litre = parseFloat($("amcuRate") ? $("amcuRate").value : "0") || 0.0;
  const total_amount = parseFloat($("amcuTotal") ? $("amcuTotal").value : "0") || 0.0;
  const milk_type = $("amcuMilkType") ? $("amcuMilkType").value : "Cow";

  const urea = $("amcuUrea") ? $("amcuUrea").value : "Negative";
  const starch = $("amcuStarch") ? $("amcuStarch").value : "Negative";
  const detergent = $("amcuDetergent") ? $("amcuDetergent").value : "Negative";
  const water = $("amcuWater") ? parseFloat($("amcuWater").value) || 0.0 : 0.0;

  if (!author_id || !user_id || !date) {{
    showToast("Please fill Date and Farmer ID.", "warning");
    const uInput = $("amcuUserId");
    if (uInput && !user_id) uInput.focus();
    return;
  }}

  if (isNaN(quantity) || quantity <= 0) {{
    showToast("Please enter a valid Quantity (> 0).", "warning");
    const qInput = $("amcuQuantity");
    if (qInput) qInput.focus();
    return;
  }}

  const payload = {{
    author_id,
    date,
    user_id,
    shift,
    milk_type,
    quantity,
    clr: clr || null,
    fat: fat || null,
    snf: snf || null,
    per_litre,
    total_amount,
    adulteration_urea: urea,
    adulteration_starch: starch,
    adulteration_detergent: detergent,
    adulteration_water: water
  }};

  fetch(`${{API}}/amcu_upload`, {{
    method: "POST",
    headers: {{ "Content-Type": "application/json" }},
    body: JSON.stringify(payload)
  }})
    .then(res => res.json())
    .then(d => {{
      if (d.success) {{
        if (d.record_id || d.id) {{
          window.lastAmcuRecordId = d.record_id || d.id;
        }}
        showToast(d.message || "Milk record uploaded successfully!", "success");

        // Fetch and reload the history table from the database
        loadRecentAmcu();

        const chkSlip = document.getElementById("chkSlip");
        if (chkSlip && chkSlip.checked && (d.record_id || d.id)) {{
          downloadReceipt(d.record_id || d.id);
        }}

        clearAmcuForm();
        const uInput = document.getElementById("amcuUserId");
        if (uInput) {{
          setTimeout(() => uInput.focus(), 80);
        }}
      }} else {{
        showToast(d.message || "Failed to save AMCU record.", "error");
      }}
    }})
    .catch(() => showToast("Error saving AMCU record.", "error"));
}}""".replace('\r\n', '\n').replace('\n', nl)

if old_target in text:
    new_text = text.replace(old_target, new_replacement)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(new_text)
    print("SUCCESS: Replaced saveAmcuRecord and clearAmcuForm successfully!")
else:
    print("ERROR: old_target not found in frontend/script.js")
    sys.exit(1)
