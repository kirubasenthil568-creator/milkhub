import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

# Locate the functions inside loadAuthorPassbook
start_marker = "/* ============================================================\n   MEMBER PAYOUT SETTLEMENT (SETTLED / NOT SETTLED)\n============================================================ */"
end_marker = "      // Populate member profile, bank details & payout cycle in modal"

if start_marker not in text:
    start_marker = start_marker.replace("\n", "\r\n")
if end_marker not in text:
    end_marker = end_marker.replace("\n", "\r\n")

start_idx = text.find(start_marker)
end_idx = text.find(end_marker)

print(f"start_idx: {start_idx}, end_idx: {end_idx}")

if start_idx != -1 and end_idx != -1:
    extracted_code = text[start_idx:end_idx].strip()
    
    # Remove from inside loadAuthorPassbook
    text = text[:start_idx] + "\n\n" + text[end_idx:]
    
    # Now find the end of loadAuthorPassbook
    pb_end_marker = "function downloadAuthorPassbookPDF(overrideUserId) {"
    if pb_end_marker not in text:
        pb_end_marker = pb_end_marker.replace("\n", "\r\n")
    
    pb_end_idx = text.find(pb_end_marker)
    print(f"pb_end_idx: {pb_end_idx}")
    
    if pb_end_idx != -1:
        # Append window exports to extracted_code
        window_exports = """
window.toggleCurrentMemberSettlement = toggleCurrentMemberSettlement;
window.onPayoutStatusSelectChange = onPayoutStatusSelectChange;
window.quickToggleSettlement = quickToggleSettlement;
window.setMemberSettlementStatus = setMemberSettlementStatus;
"""
        code_to_insert = "\n\n" + extracted_code + "\n" + window_exports + "\n\n"
        text = text[:pb_end_idx] + code_to_insert + text[pb_end_idx:]
        
        with open('frontend/script.js', 'w', encoding='utf-8') as f:
            f.write(text)
        print("Successfully relocated settlement functions to global root module scope!")
    else:
        print("Could not find pb_end_marker!")
else:
    print("Could not find start_idx or end_idx!")
