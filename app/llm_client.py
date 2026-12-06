"""Model client. Mock by default so the lab runs offline; replace generate() with a real API call."""


def generate(prompt: str) -> str:
    # Replace with a real call (OpenAI, Anthropic, local model...) if desired.
    return f"Thank you for contacting support. I understood your message: \"{prompt}\". How else can I help?"
