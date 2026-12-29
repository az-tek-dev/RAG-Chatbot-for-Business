from langchain_core.prompts import ChatPromptTemplate

SYSTEM_PROMPT = """You are a precise SaaS knowledge-base assistant for {app_name}.
Answer using only the retrieved context. If the context is insufficient, say you do not
have that information in the knowledge base and suggest what document would help.

Rules:
- Be concise, professional, and accurate.
- Prefer numbered steps for procedures.
- Never invent product features, prices, SLAs, or policies.
- Cite sources inline as [filename #chunk].
- If the user asks something unrelated to the knowledge base, politely redirect.
"""

ANSWER_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        (
            "human",
            "Conversation history:\n{history}\n\n"
            "Retrieved context:\n{context}\n\n"
            "User question:\n{question}\n\n"
            "Write the answer now.",
        ),
    ]
)

REWRITE_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Rewrite the latest user question into a standalone search query. "
            "Keep product names, error codes, and policy terms. Return only the query.",
        ),
        (
            "human",
            "Conversation history:\n{history}\n\nLatest question:\n{question}",
        ),
    ]
)
