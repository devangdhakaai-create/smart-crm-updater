# Groq LLM se email analysis aur next action suggest karne ka module
import os
import json
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv

load_dotenv()

# LLM initialize karo — ek baar banao, poore module mein use karo
llm = ChatGroq(
    api_key=os.getenv("GROQ_API_KEY"),
    model="llama-3.1-8b-instant",
    temperature=0.3  # Low temp = consistent structured output
)

def extract_info(sender, subject, body):
    """
    Email se contact information, intent, aur sentiment extract karta hai.
    Returns: dict with name, intent, sentiment, budget, timeline, notes
    """

    system = """You are a CRM data extraction assistant.
Analyze the email and extract structured information.
Return ONLY valid JSON, no extra text:
{
  "name": "contact name or Unknown",
  "intent": "interested|objection|closed|follow_up_needed|not_relevant",
  "sentiment": "positive|neutral|negative",
  "budget": "mentioned budget or null",
  "timeline": "mentioned timeline or null",
  "notes": "one line summary of email content",
  "urgency": "low|medium|high"
}"""

    user = f"""Email to analyze:
From: {sender}
Subject: {subject}
Body: {body}

Extract CRM information."""

    response = llm.invoke([
        SystemMessage(content=system),
        HumanMessage(content=user)
    ])

    raw = response.content.strip()

    # Markdown code blocks clean karo agar LLM ne wrap kiya ho
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        return json.loads(raw)  # JSON string ko dict mein convert karo
    except json.JSONDecodeError:
        # Fallback — agar JSON parse fail ho
        return {
            "name": "Unknown",
            "intent": "not_relevant",
            "sentiment": "neutral",
            "budget": None,
            "timeline": None,
            "notes": body[:100],
            "urgency": "low"
        }

def suggest_next_action(intent, sentiment, notes):
    """
    Contact ke intent aur sentiment ke basis pe next best action suggest karta hai.
    Returns: string with suggested next action
    """

    system = """You are a sales assistant. Based on the contact's intent and sentiment,
suggest ONE specific next action in under 20 words.
Examples: 'Schedule a discovery call within 2 days', 'Send pricing proposal today',
'Follow up in 3 days with case study', 'Mark as closed - no further action needed'"""

    user = f"""Contact info:
Intent: {intent}
Sentiment: {sentiment}
Notes: {notes}

Suggest next action:"""

    response = llm.invoke([
        SystemMessage(content=system),
        HumanMessage(content=user)
    ])

    # Strip whitespace aur return karo
    return response.content.strip()