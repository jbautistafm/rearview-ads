"""Provider-agnostic LLM client shared by the tagger and Nerón.

Provider, model and limits come from config.yaml (section llm) and the key
from .env (LLM_API_KEY). Start with a free tier; switch only if quality < target.

Status: skeleton, implemented in week 5.
"""

def get_client(cfg):
    """Return a client for the configured provider."""
    raise NotImplementedError

def complete_json(client, system_prompt, user_text, schema):
    """Call the model and return output validated against a JSON schema."""
    raise NotImplementedError
