"""Chat with durable preferences and restart-safe local mock posting."""
from pathlib import Path
from kit_memory import ConversationMemory, FactStore, memory_tools, with_memory
from project import HERE, SYSTEM, make_agent

ALLOWED = {"review_format", "review_language", "notification_preference"}


class MemoryChat:
    def __init__(self, *, client=None, directory=HERE, approve=None):
        directory = Path(directory)
        self.store = FactStore(str(directory / "memory.json"), user_id="u107")
        self.conversation = ConversationMemory(max_turns=10)
        self.agent = make_agent(client=client, approve=approve, journal_path=directory / "journal.json")
        for fn, schema in memory_tools(self.store, self.conversation):
            # Narrow the course's generic store to this project's written memory policy.
            schema["function"]["parameters"]["properties"]["slot"]["enum"] = sorted(ALLOWED)
            def limited(*, _fn=fn, **arguments):
                if arguments.get("slot") not in ALLOWED:
                    return "error: store only review_format, review_language or notification_preference"
                return _fn(**arguments)
            self.agent.register(limited, schema)

    def chat(self, text):
        self.agent.system = with_memory(SYSTEM + "\nSave explicit user preferences with remember_fact; recall before answering about them. "
                          "Use forget_fact when asked. Never store secrets, source code or tool output.", self.store, self.conversation)
        answer = self.agent.run(text)
        if any(s.get("action") == "forget_fact" and not str(s.get("observation")).startswith("error:") for s in self.agent.trace):
            # The final acknowledgement can echo the old value; do not save it back.
            self.conversation.scrub()
        else:
            self.conversation.add_turn(text, answer)
        return answer


if __name__ == "__main__":
    chat = MemoryChat()
    print("PR reviewer memory chat. Try 'Remember my review_format is bullets'; quit and restart; ask it; then ask to forget it.")
    while True:
        try:
            text = input("You: ").strip()
        except EOFError:
            break
        if not text:
            break
        print("Agent:", chat.chat(text))
