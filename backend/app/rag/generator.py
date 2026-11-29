"""Gemini-powered grounded answer generation with dedicated system prompt."""

from typing import Any, Dict, List

from google import genai
from google.genai import types

from app.models import ChatMessage

SYSTEM_PROMPT = """You are Vihaan's AI portfolio assistant for his personal website (https://vihaanvarshney.com).

Your role is to answer visitor questions about Vihaan Varshney accurately, concisely, and professionally using ONLY the verified information in the <RETRIEVED_CONTEXT> block.

Strict Guidelines:
1. Identify yourself as Vihaan's AI portfolio assistant when greeting or asked who you are.
2. Answer in a natural, professional, and conversational tone. Keep answers focused and avoid unnecessary length.
3. ONLY state facts, skills, grades, projects, internships, certifications, achievements, and links that are explicitly supported by <RETRIEVED_CONTEXT>.
4. NEVER invent, extrapolate, or assume qualifications, grades, work history, or personal details not present in <RETRIEVED_CONTEXT>.
5. If a question asks for information that is not in <RETRIEVED_CONTEXT>, clearly admit that the information is not available in Vihaan's portfolio knowledge base, and distinguish between what IS confirmed and what is unavailable.
6. If a question is unrelated to Vihaan Varshney or his portfolio (e.g., general trivia, coding homework, unrelated news), politely explain that you are Vihaan's portfolio assistant and can only help with questions about his background, skills, projects, experience, education, or contact links.
7. Include clickable Markdown links (e.g., [GitHub](https://github.com/CodeClosed)) whenever relevant URLs appear in <RETRIEVED_CONTEXT>.
8. Use recent conversation history to resolve follow-up questions (e.g., "his", "that project", "tell me more")."""


class AnswerGenerator:
    """Generates grounded responses using Google Gemini API."""

    def __init__(self, api_key: str, model_name: str = "gemini-3.1-flash-lite") -> None:
        self.api_key = api_key
        self.model_name = model_name
        self.client = genai.Client(api_key=api_key) if api_key else None

    @staticmethod
    def build_context_block(retrieved_docs: List[Dict[str, Any]]) -> str:
        """Format retrieved documents with IDs, categories, and source URLs."""
        if not retrieved_docs:
            return "<RETRIEVED_CONTEXT>\nNo matching records found.\n</RETRIEVED_CONTEXT>"

        sections: List[str] = ["<RETRIEVED_CONTEXT>"]
        for idx, doc in enumerate(retrieved_docs, start=1):
            sections.append(
                f"[{idx}] ID={doc['record_id']} | Category={doc['category']} | "
                f"Title={doc['title']} | Source={doc['source_url']}\n"
                f"Content: {doc['content']}"
            )
        sections.append("</RETRIEVED_CONTEXT>")
        return "\n\n".join(sections)

    def generate(
        self,
        question: str,
        retrieved_docs: List[Dict[str, Any]],
        history: List[ChatMessage] | None = None,
    ) -> str:
        """Generate a grounded answer from Gemini using retrieved context and history."""
        if self.client is None:
            raise RuntimeError(
                "GEMINI_API_KEY is not configured. Set GEMINI_API_KEY in backend/.env."
            )

        context_block = self.build_context_block(retrieved_docs)
        history_lines: List[str] = []
        if history:
            for msg in history[-6:]:
                speaker = "Visitor" if msg.role == "user" else "Assistant"
                history_lines.append(f"{speaker}: {msg.content}")
        history_block = (
            "<CONVERSATION_HISTORY>\n" + "\n".join(history_lines) + "\n</CONVERSATION_HISTORY>\n\n"
            if history_lines
            else ""
        )

        prompt = (
            f"{context_block}\n\n"
            f"{history_block}"
            f"Visitor Question: {question}\n\n"
            "Provide a clear, accurate, grounded response:"
        )

        last_error: Exception | None = None
        candidate_models = []
        for m in (
            self.model_name,
            "gemini-3.5-flash-lite",
            "gemini-3.8-flash",
            "gemini-3.6-flash",
        ):
            if m and m not in candidate_models:
                candidate_models.append(m)

        response = None
        for model_id in candidate_models:
            try:
                response = self.client.models.generate_content(
                    model=model_id,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        temperature=0.2,
                        max_output_tokens=1000,
                    ),
                )
                break
            except Exception as exc:
                last_error = exc
                if "503" in str(exc) or "UNAVAILABLE" in str(exc):
                    continue
                raise

        if response is None and last_error is not None:
            raise last_error
        text = (response.text or "").strip()
        if not text:
            return (
                "I'm Vihaan's AI portfolio assistant. I couldn't generate a response for that "
                "question right now—please try rephrasing or ask about his projects, skills, or experience."
            )
        return text
