"""Send a support escalation payload and check the workflow response."""
import os, sys, json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, ".."))
from utils.n8n_kit import post_to_n8n, N8N_URL, USING


# What you send
def escalation_payload(order_id, reason, question):
    return {"order_id": order_id, "reason": reason, "question": question}


# The tool the agent will call
def escalate(order_id, reason, question):
    """Hand this case to a human through the n8n workflow. Returns one sentence."""
    answer = post_to_n8n(escalation_payload(order_id, reason, question))
    if not answer.get("ok"):
        return f"ESCALATION FAILED: {answer.get('error', 'unknown error')}"
    message = answer.get("message", "")
    if answer.get("via") == "stand-in":
        message = "This was a simulation. No human was notified."
    return f"Escalated as {answer.get('ticket')} to {answer.get('queue')}. {message}".rstrip()


# What the agent is told when it fails
FAILURE_RULE = (
    "When the tool reports ESCALATION FAILED, say that support could not be reached "
    "and give the customer their order ID to quote. Only promise a response on confirmed success."
)


# Run it
print("Sending to:", USING)
print()

CASES = [
    ("LM-1003", "item arrived damaged", "My Orion X2 arrived with a cracked case."),
    ("LM-1004", "address could not be verified", "Why has my order not shipped?"),
]
sent = 0
for order_id, reason, question in CASES:
    payload = escalation_payload(order_id, reason, question)
    line = escalate(order_id, reason, question)
    ok = line.startswith("Escalated as")
    sent += ok
    print("Case:", question)
    print("   payload :", json.dumps(payload))
    print("   result  :", line)
    print()

print("RESULT CHECK 1: %d of %d cases were escalated." % (sent, len(CASES)))
print("RESULT CHECK 2: the payload carries %d field(s) (3 is right: order_id, reason, question)."
      % len(escalation_payload("LM-1", "r", "q")))
print("RESULT CHECK 3: the failure rule is %s." % ("written" if len(FAILURE_RULE) > 40 else "missing"))
print()

# Deliberately break it, and see that the agent is told the truth.
print("Now the same call to a url that does not exist - this is the case that matters:")
broken = post_to_n8n(escalation_payload("LM-1003", "damaged", "test"),
                     url="https://example.invalid/webhook/escalate", timeout=3)
print("   ", broken.get("error", broken))
print("RESULT CHECK 4: a broken escalation returns a message, not a crash: %s"
      % ("YES" if broken.get("ok") is False else "NO"))
if not N8N_URL:
    print()
    print("NOTE: N8N_WEBHOOK_URL is not set, so a local stand-in answered. Your Python is right, but your")
    print("      WORKFLOW is not proven. Put the production url in .env and run this again.")
