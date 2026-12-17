"""Nerón: AI agent that answers questions about the ads database and writes briefs.

LLM with tool use (src/agent/tools.py) and the system prompt prompts/neron_system.md.
Rules: numbers only from tools, cite the query used, say so when there is no data.

Status: skeleton, implemented in week 11.
"""

def build_agent(cfg):
    """Create the agent with its tools and system prompt."""
    raise NotImplementedError

def ask(agent, question, history=None):
    """Answer one question; returns text plus the tool calls used."""
    raise NotImplementedError

def write_brief(agent, brand):
    """Short creative brief for a brand, grounded in the data."""
    raise NotImplementedError
