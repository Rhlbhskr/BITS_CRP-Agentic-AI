"""Shared deterministic weather tools for the reference architecture exercises."""
from kit_agent import Budget, LabAgent

GOAL = "Compare the demo temperatures in Dubai and London and state the difference as a number."


def get_temperature(city: str):
    values = {"dubai":38, "london":14}
    if not isinstance(city, str) or city.strip().lower() not in values:
        return "error: unknown city"
    return f"{values[city.strip().lower()]} C"


SCHEMA = {"type":"function", "function": {"name":"get_temperature",
          "description":"Read the deterministic demo temperature for Dubai or London.",
          "parameters":{"type":"object","properties":{"city":{"type":"string"}},"required":["city"]}}}


def make_agent(**kwargs):
    agent = LabAgent(**kwargs)
    agent.client.client = agent.client.client.with_options(timeout=25.0, max_retries=0)
    agent.register(get_temperature, SCHEMA)
    return agent
