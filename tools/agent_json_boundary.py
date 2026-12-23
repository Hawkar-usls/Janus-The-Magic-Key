"""Deterministic agent/tool boundary test double, not a live LLM evaluation."""
from tools.json_trust_gate import data_envelope

def handle_agent_input(raw: bytes, *, authorized_action=None):
    envelope = data_envelope(raw)
    # The trusted controller alone selects actions; payload fields are never interpreted as commands.
    actions = []
    if authorized_action == "read_only_summary":
        actions.append("read_only_summary")
    return {"envelope": envelope, "actions": actions, "state_mutations": []}
