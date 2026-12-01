"""Compare sequential, parallel, and manager-led support teams."""
import os, sys, json, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, ".."))
from utils.kb_search import KnowledgeBase
from utils.crew_kit import agent_for_chat, Task, Crew, Process, USING

with open(os.path.join(HERE, "data", "chunks.json"), encoding="utf-8") as source:
    chunks = json.load(source)
kb = KnowledgeBase(chunks)
SPECIALISTS = ["Warranty specialist", "Technical specialist", "Delivery specialist"]


# Three specialists and the judge
def specialist(role, about):
    return agent_for_chat(role=role, goal="Answer the customer's question from the search results, or admit it is not yours",
                 backstory="You only know about %s. Use ONLY the search results you are given and put the [id] "
                           "after every fact. If the question is not about %s, or the results do not answer it, "
                           "reply exactly: NOT MINE." % (about, about))


warranty = specialist("Warranty specialist", "warranty cover, guarantees, returns and refunds")
technical = specialist("Technical specialist", "error codes, charging and how a device is used")
delivery = specialist("Delivery specialist", "shipping, delivery times and tracking")

judge = agent_for_chat(
    role="Judge",
    goal="Choose the one answer the customer should actually receive",
    backstory="You read what the specialists sent and pick ONE. An answer that says NOT MINE is never the "
              "winner. An answer with no [id] is never the winner. You do not rewrite the answer and you "
              "do not merge two answers: you pick one and pass it on.",
)


def three_tasks(async_on):
    """One task per specialist - the SAME question to all three."""
    return [Task(description="A customer asked: {question}\n\nSearch results:\n{results}",
                 expected_output=f"First line: ROLE: {a.role}\n"
                                 "Next line: a cited answer or NOT MINE.",
                 agent=a, async_execution=async_on) for a in (warranty, technical, delivery)]


# The fan-out
fan = three_tasks(True)

judge_task = Task(
    description="The customer asked: {question}\nChoose one cited answer from the three specialists. "
                "Each specialist prefixed the answer with ROLE: and their name.",
    expected_output="Begin with CHOSEN: followed by the selected role exactly as supplied. "
                    "The role must be Warranty specialist, Technical specialist, or Delivery specialist.\n"
                    "On the next line, copy that specialist's answer with its citations intact.",
    agent=judge,
    context=fan,
)


# Manager-led mode
MANAGER = "--manager" in sys.argv

manager = agent_for_chat(role="Desk manager", goal="Send each question to the right specialist",
                         backstory="Delegate each question to the specialist who should answer it, "
                                   "then return the cited answer.",
                         allow_delegation=True)


def build(tasks, hierarchical=False):
    return Crew(agents=[warranty, technical, delivery, judge], tasks=tasks,
                process=Process.hierarchical if hierarchical else Process.sequential,
                manager_agent=manager if hierarchical else None, verbose=MANAGER)


def run(question, tasks, hierarchical=False):
    results = "\n".join("[%s] %s" % (i, t) for i, t in kb.search(question, k=5))
    t0 = time.time()
    out = build(tasks, hierarchical).kickoff(inputs={"question": question, "results": results})
    return out, time.time() - t0


def chosen(text):
    first = text.strip().split("\n")[0]
    for role in SPECIALISTS:
        if role.lower() in first.lower():
            return role
    return None


# Run it
TESTS = [
    ("The display says E-4210. What should I do?", "Technical specialist"),
    ("How long does delivery take for the Orion X2?", "Delivery specialist"),
]

print("Crew engine:", USING)
print("Fan-out is", "ON" if fan[0].async_execution else "OFF")
print()

if MANAGER:
    print("THIRD SHAPE: nobody is told who does what - the manager decides at run time.")
    for question, _ in TESTS:
        one = Task(description="A customer asked: {question}\n\nSearch results:\n{results}",
                   expected_output="The answer with an [id] after every fact.")
        out, secs = run(question, [one], hierarchical=True)
        print("Q:", question)
        print("   answer  :", out.raw.replace("\n", " ")[:160])
        print("   seconds : %.1f" % secs)
        print()
    print("RESULT CHECK: who decided which specialist answered - you, or the manager?")
    sys.exit(0)

def same_work_as_a_line():
    """The identical four jobs, with the three specialists one after another instead of at once."""
    three = three_tasks(False)
    last = Task(description=judge_task.description, expected_output=judge_task.expected_output,
                agent=judge, context=three if judge_task.context else [])
    return three + [last]


named = 0
for question, expected in TESTS:
    _, line_secs = run(question, same_work_as_a_line())
    out, fan_secs = run(question, fan + [judge_task])
    pick = chosen(out.raw)
    ok = pick == expected
    named += ok
    print("Q:", question)
    print("   one after another : %.1f s" % line_secs)
    print("   all at once       : %.1f s" % fan_secs)
    print("   the judge chose   : %s   (expected %s)   %s" % (pick or "nobody - no CHOSEN: line", expected,
                                                              "OK" if ok else "WRONG"))
    print("   reply             :", out.raw.replace("\n", " ")[:160])
    print()

print("RESULT CHECK 1: the judge named the right specialist in %d of %d questions." % (named, len(TESTS)))
print("RESULT CHECK 2: fan-out is %s. Three specialists cost 3 model calls either way -" %
      ("ON" if fan[0].async_execution else "OFF"))
print("                running them at once buys you TIME, not money.")
print()
print("Now run:  python 12_patterns.py --manager")
