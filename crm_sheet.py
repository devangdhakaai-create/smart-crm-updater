# Google Sheets CRM operations — lookup, create, update
import os
import gspread
from datetime import datetime
from google.oauth2.service_account import Credentials
from dotenv import load_dotenv

load_dotenv()

# Google APIs ke liye required permissions/scopes
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",  # Sheet read/write
    "https://www.googleapis.com/auth/drive"           # Drive access
]

def get_sheet():
    """Authenticated Google Sheet object return karta hai"""

    # credentials.json se service account authenticate karo
    creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)

    # gspread client banao
    client = gspread.authorize(creds)

    # URL se sheet open karo — naam se nahi (reliable nahi hota)
    return client.open_by_url(os.getenv("GOOGLE_SHEET_URL")).sheet1

def lookup_contact(sheet, email):
    """
    Email address se contact dhundhta hai sheet mein.
    Returns: (row_number, row_data) ya (None, None) agar nahi mila
    """

    # Saari records fetch karo — list of dicts (header = keys)
    all_records = sheet.get_all_records()

    # Har row mein Email column check karo
    for i, record in enumerate(all_records):
        if record.get("Email", "").lower() == email.lower():
            # Row number = index + 2 (1 for header, 1 for 0-indexing)
            return i + 2, record

    # Contact nahi mila
    return None, None

def create_contact(sheet, email, name):
    """
    Naya contact row create karta hai sheet mein.
    Returns: naye row ka row number
    """

    # Naya empty row banao with basic info
    new_row = [
        email,                                          # Column 1: Email
        name,                                           # Column 2: Name
        "New",                                          # Column 3: Status
        "neutral",                                      # Column 4: Sentiment
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),  # Column 5: Last Contact
        "",                                             # Column 6: Notes
        ""                                              # Column 7: Next Action
    ]

    sheet.append_row(new_row)  # Sheet ke end mein add karo
    print(f"[CRM] New contact created: {email}")

    # Naye row ka number return karo
    all_records = sheet.get_all_records()
    return len(all_records) + 1  # +1 for header row

def update_contact(sheet, row_number, extracted_info, next_action):
    """
    Existing contact ka CRM record update karta hai.
    Sirf relevant columns update hote hain.
    """

    # Notes mein naya note append karo (overwrite nahi)
    # Pehle existing notes fetch karo
    existing_notes = sheet.cell(row_number, 6).value or ""
    timestamp = datetime.now().strftime("%m/%d %H:%M")
    new_notes = f"{existing_notes} | [{timestamp}] {extracted_info.get('notes', '')}"

    # Batch update — ek baar mein saare cells update karo (efficient)
    sheet.update_cell(row_number, 3, extracted_info.get("intent", ""))      # Status
    sheet.update_cell(row_number, 4, extracted_info.get("sentiment", ""))   # Sentiment
    sheet.update_cell(row_number, 5, datetime.now().strftime("%Y-%m-%d"))   # Last Contact
    sheet.update_cell(row_number, 6, new_notes[:500])                       # Notes (500 char limit)
    sheet.update_cell(row_number, 7, next_action)                           # Next Action

    print(f"[CRM] Contact updated at row {row_number}")