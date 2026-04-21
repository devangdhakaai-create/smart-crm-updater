import gspread
from google.oauth2.service_account import Credentials

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
client = gspread.authorize(creds)
sheet = client.open_by_url("https://docs.google.com/spreadsheets/d/1imuRL1FYwbGSyicvhPACl0ivUsCyQIyjGZIxe2bk-W4/edit?gid=0#gid=0").sheet1
print("SUCCESS")
print(sheet.get_all_records())