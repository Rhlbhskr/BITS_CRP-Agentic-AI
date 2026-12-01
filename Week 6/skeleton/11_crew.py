"""Use CrewAI tasks to pass research notes to a support writer."""
import os, sys, json, re

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, ".."))
from utils.kb_search import KnowledgeBase
from utils.crew_kit import agent_for_chat, Task, Crew, Process, USING

with open(os.path.join(HERE, "data", "chunks.json"), encoding="utf-8") as source:
    chunks = json.load(source)
kb = KnowledgeBase(chunks)


# Researcher
researcher = agent_for_chat(
    role="Researcher",
    goal="Turn search results into short, honest notes a colleague can write a reply from",
    backstory="You have worked the Lumo support desk for years. You write one fact per line and you put "
              "the [id] of the result at the end of every line. If nothing in the results helps, you say "
              "exactly NOTHING FOUND rather than guessing.",
)


# The Writer
writer = agent_for_chat(
    role="Writer",
    goal="Give the customer a clear answer grounded in the Researcher's notes.",
    backstory="You can only use the notes passed to you. Cite the [id] after each fact, "
              "and reply with I don't know. when the notes say NOTHING FOUND.",
)


# Research job
research_task = Task(
    description="A customer asked: {question}\n\nThese are the search results:\n{results}",
    expected_output="One fact per line. Every line ends with the [id] it came from. "
                    "If no result helps, the single line: NOTHING FOUND",
    agent=researcher,
)


# The writing job
# The writer receives the research notes through the task context.
write_task = Task(
    description="Write the reply to the customer. Their question was: {question}",
    expected_output="At most two friendly sentences with a source [id] after each fact. "
                    "When the notes say NOTHING FOUND, write exactly: I don't know.",
    agent=writer,
    context=[research_task],
)


# Crew
crew = Crew(agents=[researcher, writer], tasks=[research_task, write_task],
            process=Process.sequential, verbose=False)


def ask(question):
    results = "\n".join("[%s] %s" % (i, t) for i, t in kb.search(question))
    out = crew.kickoff(inputs={"question": question, "results": results})
    notes = out.tasks_output[0].raw
    reply = out.tasks_output[-1].raw
    return notes, reply


# Run it
def check(reply, notes):
    """The same check as 06_two_agents.py: the reply may only cite ids that are in the notes."""
    if notes.strip().upper().startswith("NOTHING FOUND"):
        return "don't know" in reply.lower().replace("’", "'")
    cited = set(re.findall(r"\[([^\]]+)\]", reply))
    sources = set(re.findall(r"\[([^\]]+)\]", notes))
    return bool(cited) and cited <= sources


TESTS = [
    "How long is the warranty on the Falcon S2 Pro, and can I return it?",
    "The display says E-4210. What should I do?",
    "Do you sell the Pixel 9 phone?",
]

print("Crew engine:", USING)
print()
good = 0
for question in TESTS:
    notes, reply = ask(question)
    ok = check(reply, notes)
    good += ok
    print("Q:", question)
    print("   notes :", notes.replace("\n", "\n           "))
    print("   reply :", reply.replace("\n", " "))
    print("   %s" % ("GOOD: the reply stands on the notes" if ok else "BAD: the reply is not backed by the notes"))
    print()
print("RESULT CHECK: %d of %d replies are backed by the hand-off." % (good, len(TESTS)))
if not write_task.context:
    print("   The writer ran without the research notes.")


# App
import gradio as gr


def run_crew(question):
    if not question.strip():
        return "", "", ""
    notes, reply = ask(question)
    return notes, reply, ("GOOD: the reply stands on the notes" if check(reply, notes) else "BAD: not backed by the notes")


with gr.Blocks(title="The crew") as app:
    gr.Markdown("## Researcher and Writer, as a crew\nThe same two agents as Saturday - described as roles instead of wired as a graph.")
    box = gr.Textbox(label="Customer question", placeholder="for example: The display says E-4210")
    notes_box = gr.Textbox(label="The Researcher's notes (task 1 output)", lines=5)
    reply_box = gr.Textbox(label="The Writer's reply (task 2 output)", lines=3)
    verdict_box = gr.Textbox(label="Check")
    box.submit(run_crew, box, [notes_box, reply_box, verdict_box])
    gr.Button("Ask the crew", variant="primary").click(run_crew, box, [notes_box, reply_box, verdict_box])
    gr.Examples(TESTS, inputs=box)

if __name__ == "__main__" and "--check" not in sys.argv:
    app.launch(inbrowser=True)
