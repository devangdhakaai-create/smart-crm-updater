# Main LangGraph orchestration pipeline
from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END
from gmail_reader import fetch_unread_emails
from ai_engine import extract_info, suggest_next_action
from crm_sheet import get_sheet, lookup_contact, create_contact, update_contact

# ── Shared State Schema ──────────────────────────────────
class CRMState(TypedDict):
    """
    Pipeline ka shared notepad — har node isko padhta aur likhta hai.
    State ek direction mein flow karta hai: ingest → extract → lookup → update → suggest_next
    """
    emails: List[dict]          # Raw emails Gmail se
    current_index: int          # Abhi kaun sa email process ho raha hai
    current_email: dict         # Current email ka data
    extracted_info: dict        # AI extracted information
    row_number: Optional[int]   # Sheet mein contact ka row number
    next_action: str            # Suggested next action
    done: bool                  # Sab process ho gaya?
    processed_count: int        # Kitne emails process hue

# ── Node 1: INGEST — Gmail se emails fetch karo ─────────
def ingest_node(state: CRMState) -> CRMState:
    """
    Pehla node — Gmail se unread emails laata hai.
    Agar emails hain to pehla email current_email mein set karta hai.
    """
    print("\n[NODE 1: INGEST] Fetching emails from Gmail...")

    emails = fetch_unread_emails(limit=10)  # Max 10 emails ek baar

    if not emails:
        print("[INGEST] No unread emails found.")
        return {
            **state,
            "emails": [],
            "done": True  # Kuch nahi karna — end karo
        }

    print(f"[INGEST] Found {len(emails)} unread email(s)")

    return {
        **state,
        "emails": emails,
        "current_index": 0,
        "current_email": emails[0],  # Pehla email set karo
        "done": False,
        "processed_count": 0
    }

# ── Node 2: EXTRACT — AI se information extract karo ────
def extract_node(state: CRMState) -> CRMState:
    """
    Doosra node — current email ko Groq LLM se analyze karta hai.
    Intent, sentiment, budget, timeline, notes extract karta hai.
    """
    em = state["current_email"]
    print(f"\n[NODE 2: EXTRACT] Analyzing: {em['subject']}")

    # Groq se email analyze karwao
    extracted = extract_info(em["sender"], em["subject"], em["body"])

    print(f"  Intent    : {extracted.get('intent')}")
    print(f"  Sentiment : {extracted.get('sentiment')}")
    print(f"  Notes     : {extracted.get('notes')}")

    return {
        **state,
        "extracted_info": extracted  # Extracted info state mein save karo
    }

# ── Node 3: LOOKUP — CRM mein contact dhundho ───────────
def lookup_node(state: CRMState) -> CRMState:
    """
    Teesra node — Google Sheet mein sender ka record dhundhta hai.
    Agar nahi milta to naya record create karta hai.
    """
    em = state["current_email"]
    extracted = state["extracted_info"]

    # Sender email clean karo — "Name <email@gmail.com>" format se email nikalo
    sender_raw = em["sender"]
    if "<" in sender_raw:
        # "John Doe <john@gmail.com>" → "john@gmail.com"
        email_addr = sender_raw.split("<")[1].replace(">", "").strip()
    else:
        email_addr = sender_raw.strip()

    print(f"\n[NODE 3: LOOKUP] Searching CRM for: {email_addr}")

    sheet = get_sheet()  # Sheet connection lo

    # Email se contact dhundho
    row_number, existing_record = lookup_contact(sheet, email_addr)

    if row_number:
        # Contact mila — existing record update hoga
        print(f"  Found existing contact at row {row_number}")
    else:
        # Naya contact — create karo
        print(f"  New contact — creating record...")
        name = extracted.get("name", "Unknown")
        row_number = create_contact(sheet, email_addr, name)

    return {
        **state,
        "row_number": row_number  # Row number agle nodes ke liye save karo
    }

# ── Node 4: UPDATE — CRM record update karo ─────────────
def update_node(state: CRMState) -> CRMState:
    """
    Chautha node — contact ka CRM record update karta hai.
    Status, sentiment, last contact date, aur notes update hote hain.
    """
    print(f"\n[NODE 4: UPDATE] Updating CRM record at row {state['row_number']}...")

    sheet = get_sheet()

    # Sheet mein contact update karo (next_action abhi empty hai — agle node mein aayega)
    update_contact(
        sheet,
        state["row_number"],
        state["extracted_info"],
        "Pending..."  # Placeholder — suggest_next node update karega
    )

    return state  # State unchanged — sirf side effect (sheet write)

# ── Node 5: SUGGEST NEXT — Next action suggest karo ─────
def suggest_next_node(state: CRMState) -> CRMState:
    """
    Paanchwa node — AI se next best action suggest karwata hai.
    Sheet mein Next Action column update karta hai.
    """
    extracted = state["extracted_info"]

    print(f"\n[NODE 5: SUGGEST NEXT] Generating next action...")

    # Groq se next action suggest karwao
    next_action = suggest_next_action(
        extracted.get("intent", ""),
        extracted.get("sentiment", ""),
        extracted.get("notes", "")
    )

    print(f"  Next Action: {next_action}")

    # Sheet mein Next Action column (column 7) update karo
    sheet = get_sheet()
    sheet.update_cell(state["row_number"], 7, next_action)

    # Next email ke liye prepare karo
    next_index = state["current_index"] + 1
    emails = state["emails"]
    done = next_index >= len(emails)

    return {
        **state,
        "next_action": next_action,
        "current_index": next_index,
        # Agar aur emails hain to next email set karo
        "current_email": emails[next_index] if not done else {},
        "done": done,
        "processed_count": state["processed_count"] + 1
    }

# ── Router: Loop ya END ──────────────────────────────────
def should_continue(state: CRMState) -> str:
    """
    Decide karta hai ki aur emails process karni hain ya pipeline end karna hai.
    LangGraph conditional edge ke liye yahi function use hota hai.
    """
    if state["done"]:
        return "end"      # Sab emails process ho gaye — END
    return "extract"      # Aur emails hain — wapas extract node pe jao

# ── Graph Build karo ────────────────────────────────────
def build_graph():
    """
    LangGraph pipeline define karta hai:
    ingest → extract → lookup → update → suggest_next → (loop/end)
    """

    graph = StateGraph(CRMState)

    # Saare nodes register karo
    graph.add_node("ingest", ingest_node)
    graph.add_node("extract", extract_node)
    graph.add_node("lookup", lookup_node)
    graph.add_node("update", update_node)
    graph.add_node("suggest_next", suggest_next_node)

    # Entry point — pehla node
    graph.set_entry_point("ingest")

    # Fixed edges — ye hamesha same direction
    graph.add_edge("ingest", "extract")
    graph.add_edge("extract", "lookup")
    graph.add_edge("lookup", "update")
    graph.add_edge("update", "suggest_next")

    # Conditional edge — suggest_next ke baad loop ya end
    graph.add_conditional_edges(
        "suggest_next",    # Is node ke baad check karo
        should_continue,   # Ye function decide karega
        {
            "extract": "extract",  # Loop — next email process karo
            "end": END             # Pipeline khatam
        }
    )

    return graph.compile()  # Runnable graph return karo

# ── Run ──────────────────────────────────────────────────
if __name__ == "__main__":
    print("=== Smart CRM Updater — LangGraph Pipeline ===")
    print("==============================================\n")

    app = build_graph()

    # Initial empty state
    initial_state: CRMState = {
        "emails": [],
        "current_index": 0,
        "current_email": {},
        "extracted_info": {},
        "row_number": None,
        "next_action": "",
        "done": False,
        "processed_count": 0
    }

    # Pipeline run karo
    final_state = app.invoke(initial_state)

    print(f"\n==============================================")
    print(f"=== Done. {final_state['processed_count']} email(s) processed. ===")
    print(f"Check your Google Sheet for updated CRM records.")