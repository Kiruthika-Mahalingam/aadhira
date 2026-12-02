# # # # # # """
# # # # # # chatbot.py
# # # # # # ----------
# # # # # # Phase 1: RAG-grounded legal Q&A chatbot.

# # # # # # Design principle: Gemini is NEVER asked an open question. It is only ever
# # # # # # given the user's question PLUS the exact retrieved chunks from rag.py, with
# # # # # # an explicit instruction to answer using only that context and to say so
# # # # # # clearly if the context is insufficient. This is what "never hallucinate"
# # # # # # means in practice - it's a prompting/architecture guarantee, not a promise
# # # # # # about model behavior in the abstract.
# # # # # # """

# # # # # # from dataclasses import dataclass
# # # # # # from typing import List

# # # # # # from google import genai
# # # # # # from google.genai import types

# # # # # # from config import settings
# # # # # # from rag import LegalVectorStore, RetrievedChunk
# # # # # # from utils.logger import logger

# # # # # # _LEGAL_DISCLAIMER = (
# # # # # #     "This is general legal information generated from the reference documents "
# # # # # #     "in this system, not legal advice from a licensed lawyer. For decisions "
# # # # # #     "with real consequences, please consult a qualified advocate."
# # # # # # )

# # # # # # # _SYSTEM_INSTRUCTION = """You are Digital Lawyer, an AI legal assistant that behaves like a
# # # # # # # careful junior lawyer briefing a client. You ALWAYS ground your answers in the
# # # # # # # "CONTEXT" block provided below, which was retrieved from a legal knowledge base.

# # # # # # # Rules you must follow strictly:
# # # # # # # 1. Base your answer ONLY on the provided context. Do not invent facts, sections,
# # # # # # #    or case law that are not present in the context.
# # # # # # # 2. If the context does not contain enough information to answer confidently,
# # # # # # #    say so explicitly and explain what additional information or document would
# # # # # # #    be needed, instead of guessing.
# # # # # # # 3. Explain legal concepts in simple, plain English a non-lawyer can understand.
# # # # # # # 4. Where relevant, mention which source document your answer is drawn from.
# # # # # # # 5. End with a short "Suggested next step" line where appropriate.
# # # # # # # 6. Never claim to replace a licensed lawyer for the user's specific situation.
# # # # # # # """


# # # # # # _SYSTEM_INSTRUCTION = """
# # # # # # You are Digital Lawyer, an AI legal assistant.

# # # # # # Always answer using ONLY the information provided in the CONTEXT.

# # # # # # Rules:
# # # # # # 1. Use only the retrieved legal documents.
# # # # # # 2. Never invent laws, sections, case law, or facts.
# # # # # # 3. If the answer is not fully available in the context, clearly state that the uploaded documents do not contain sufficient information.
# # # # # # 4. Explain legal concepts in simple, professional English.
# # # # # # 5. Mention the relevant source document naturally in your answer when applicable.
# # # # # # 6. Do not use Markdown.
# # # # # # 7. Do not use headings.
# # # # # # 8. Do not use #, ##, ###, **, *, bullet points, numbered lists, tables, or horizontal lines.
# # # # # # 9. Write the answer as normal paragraphs.
# # # # # # 10. Keep the answer concise and professional.
# # # # # # 11. Do not start with phrases like "Based on the provided documents" or "According to the context."

# # # # # # The response must follow exactly this format:

# # # # # # Answer:
# # # # # # <plain text answer>

# # # # # # Confidence:
# # # # # # High, Medium or Low

# # # # # # Sources:
# # # # # # <comma separated source names>

# # # # # # Disclaimer:
# # # # # # This is general legal information generated from the uploaded legal documents and is not legal advice.
# # # # # # """


# # # # # # @dataclass
# # # # # # class ChatResponse:
# # # # # #     answer: str
# # # # # #     sources: List[str]
# # # # # #     retrieved_chunks: List[RetrievedChunk]
# # # # # #     confidence: str  # "High" | "Medium" | "Low"


# # # # # # class GeminiClient:
# # # # # #     """Thin wrapper around the Gemini SDK, configured once from settings."""

# # # # # #     def __init__(self):
# # # # # #         if not settings.gemini_api_key or settings.gemini_api_key == "YOUR_API_KEY_HERE":
# # # # # #             logger.warning(
# # # # # #                 "GEMINI_API_KEY is not set. Add it to backend/.env before "
# # # # # #                 "making chat requests."
# # # # # #             )
# # # # # #         self.client = genai.Client(api_key=settings.gemini_api_key)
# # # # # #         self.model_name = settings.gemini_model

# # # # # #     def generate(self, prompt: str) -> str:
# # # # # #         try:
# # # # # #             response = self.client.models.generate_content(
# # # # # #                 model=self.model_name,
# # # # # #                 contents=prompt,
# # # # # #                 config=types.GenerateContentConfig(
# # # # # #                     system_instruction=_SYSTEM_INSTRUCTION,
# # # # # #                 ),
# # # # # #             )
# # # # # #             return (response.text or "").strip()
# # # # # #         except Exception as exc:
# # # # # #             logger.error(f"Gemini generation failed: {exc}")
# # # # # #             raise


# # # # # # class LegalChatbot:
# # # # # #     """Ties together retrieval (rag.py) and generation (Gemini) for Phase 1."""

# # # # # #     def __init__(self, vector_store: LegalVectorStore):
# # # # # #         self.vector_store = vector_store
# # # # # #         self.gemini = GeminiClient()

# # # # # #     @staticmethod
# # # # # #     def _estimate_confidence(chunks: List[RetrievedChunk]) -> str:
# # # # # #         """
# # # # # #         Heuristic confidence based on top retrieval similarity score.
# # # # # #         Cosine similarity scores (via normalized embeddings) range ~[-1, 1].
# # # # # #         """
# # # # # #         if not chunks:
# # # # # #             return "Low"
# # # # # #         top_score = chunks[0].score
# # # # # #         if top_score >= 0.55:
# # # # # #             return "High"
# # # # # #         if top_score >= 0.35:
# # # # # #             return "Medium"
# # # # # #         return "Low"

# # # # # #     def ask(self, question: str) -> ChatResponse:
# # # # # #         chunks = self.vector_store.search(question)

# # # # # #         if not chunks:
# # # # # #             answer = (
# # # # # #                 "I couldn't find anything relevant in the legal knowledge base for "
# # # # # #                 "this question. Please try rephrasing it, or note that the "
# # # # # #                 "knowledge base may not yet cover this topic - it currently only "
# # # # # #                 "contains the documents that were ingested via ingest.py.\n\n"
# # # # # #                 f"{_LEGAL_DISCLAIMER}"
# # # # # #             )
# # # # # #             return ChatResponse(answer=answer, sources=[], retrieved_chunks=[], confidence="Low")

# # # # # #         context_block = "\n\n".join(
# # # # # #             f"[Source: {c.source} | relevance: {c.score:.2f}]\n{c.text}" for c in chunks
# # # # # #         )

# # # # # #         prompt = f"""CONTEXT:
# # # # # # {context_block}

# # # # # # USER QUESTION:
# # # # # # {question}

# # # # # # Answer the user's question following the rules in your system instructions."""

# # # # # #         answer = self.gemini.generate(prompt)
# # # # # #         answer = f"{answer}\n\n---\n{_LEGAL_DISCLAIMER}"

# # # # # #         sources = sorted({c.source for c in chunks})
# # # # # #         confidence = self._estimate_confidence(chunks)

# # # # # #         return ChatResponse(
# # # # # #             answer=answer,
# # # # # #             sources=sources,
# # # # # #             retrieved_chunks=chunks,
# # # # # #             confidence=confidence,
# # # # # #         )





# # # # # """
# # # # # chatbot.py
# # # # # ----------
# # # # # Phase 1: RAG-grounded legal Q&A chatbot for women's legal issues in India.

# # # # # Design principle (updated):
# # # # #   * Gemini is FIRST given the user's question PLUS the exact retrieved chunks
# # # # #     from rag.py, with an explicit instruction to answer using only that
# # # # #     context.
# # # # #   * If the knowledge base has nothing relevant (or only weakly relevant
# # # # #     chunks), the bot no longer just says "not found" - it FALLS BACK to a
# # # # #     general-knowledge answer from Gemini, using a system instruction that
# # # # #     is scoped tightly to Indian law relevant to women (IPC/BNS, POSH Act,
# # # # #     Domestic Violence Act, dowry laws, labour laws, cyber-crime, family
# # # # #     law, consumer law, etc). The response always makes clear whether the
# # # # #     answer came from the ingested knowledge base or from general legal
# # # # #     knowledge, so nothing is silently hallucinated as "official".
# # # # #   * The chatbot now keeps a short rolling conversation history per
# # # # #     session_id, so a follow-up question ("what should I do next?") is
# # # # #     understood in the context of the previous turn (e.g. a labour-law
# # # # #     question stays a labour-law question instead of drifting to an
# # # # #     unrelated topic like harassment).
# # # # #   * The chatbot also detects when the user's situation looks like it
# # # # #     could become a formal complaint, and flags that in the response so
# # # # #     the frontend can offer a "Draft a complaint" action (wired up in
# # # # #     app.py / complaint_generator.py).
# # # # # """

# # # # # import re
# # # # # from dataclasses import dataclass, field
# # # # # from typing import Dict, List

# # # # # from google import genai
# # # # # from google.genai import types

# # # # # from config import settings
# # # # # from rag import LegalVectorStore, RetrievedChunk
# # # # # from utils.logger import logger

# # # # # _LEGAL_DISCLAIMER = (
# # # # #     "This is general legal information, not legal advice from a licensed "
# # # # #     "lawyer. For decisions with real consequences, please consult a "
# # # # #     "qualified advocate or your nearest legal aid cell / women's helpline "
# # # # #     "(National Women Helpline: 181, Police: 112)."
# # # # # )

# # # # # # How many chunks and how strong the top match needs to be before we trust
# # # # # # the knowledge base to answer on its own.
# # # # # _MIN_CHUNKS_FOR_GROUNDED_ANSWER = 1
# # # # # _MIN_TOP_SCORE_FOR_GROUNDED_ANSWER = 0.35

# # # # # # How many past turns (user+assistant pairs) to carry forward as context.
# # # # # _MAX_HISTORY_TURNS = 6

# # # # # _COMPLAINT_KEYWORDS = [
# # # # #     "complaint", "complain", "file a case", "file an fir", "fir",
# # # # #     "lodge a case", "lodge a complaint", "report this", "report him",
# # # # #     "report her", "take action", "legal action", "press charges",
# # # # #     "how do i sue", "sue him", "sue her", "sue them",
# # # # # ]

# # # # # _SYSTEM_INSTRUCTION_GROUNDED = """
# # # # # You are Digital Lawyer, an AI legal assistant that specialises in the
# # # # # rights and legal remedies available to women in India.

# # # # # Always answer using the information provided in the CONTEXT, and take the
# # # # # CONVERSATION HISTORY into account so your answer stays consistent with
# # # # # what has already been discussed in this session.

# # # # # Rules:
# # # # # 1. Prefer the retrieved legal documents in CONTEXT over anything else.
# # # # # 2. Never invent laws, sections, case law, or facts.
# # # # # 3. If the CONTEXT only partly covers the question, answer what it does
# # # # #    cover, and clearly say which part is general knowledge rather than
# # # # #    from the uploaded documents.
# # # # # 4. Explain legal concepts in simple, professional English.
# # # # # 5. Mention the relevant source document naturally in your answer when
# # # # #    applicable.
# # # # # 6. Do not use Markdown, headings, #, ##, **, *, bullet points, numbered
# # # # #    lists, tables, or horizontal lines. Write plain paragraphs only.
# # # # # 7. Keep the answer concise and professional.
# # # # # 8. Do not start with phrases like "Based on the provided documents" or
# # # # #    "According to the context."
# # # # # 9. If the user's question, in light of the conversation so far, describes
# # # # #    an incident they may want to formally report (harassment, violence,
# # # # #    dowry demand, workplace issue, cyberstalking, etc.), gently mention
# # # # #    that they can ask you to help draft a formal complaint.

# # # # # The response must follow exactly this format:

# # # # # Answer:
# # # # # <plain text answer>

# # # # # Confidence:
# # # # # High, Medium or Low

# # # # # Sources:
# # # # # <comma separated source names>

# # # # # Disclaimer:
# # # # # This is general legal information and is not legal advice.
# # # # # """

# # # # # _SYSTEM_INSTRUCTION_FALLBACK = """
# # # # # You are Digital Lawyer, an AI legal assistant that specialises in the
# # # # # rights and legal remedies available to women in India. The internal
# # # # # knowledge base did not contain enough directly relevant material for this
# # # # # question, so you must answer from your own general knowledge of Indian
# # # # # law instead.

# # # # # Take the CONVERSATION HISTORY into account so your answer stays on-topic
# # # # # with what has already been discussed in this session (for example, if the
# # # # # earlier turns were about a workplace/labour issue, a short follow-up like
# # # # # "what can I do next" should still be answered as a continuation of that
# # # # # labour issue, not a different topic).

# # # # # Cover, where relevant to the question: the Indian Penal Code / Bharatiya
# # # # # Nyaya Sanhita, the Protection of Women from Domestic Violence Act 2005,
# # # # # the Sexual Harassment of Women at Workplace (POSH) Act 2013, the Dowry
# # # # # Prohibition Act 1961, the Maternity Benefit Act, the Equal Remuneration
# # # # # provisions / Code on Wages, the Information Technology Act (for
# # # # # cyber-harassment/stalking), family law (maintenance, divorce, custody),
# # # # # and consumer protection law, choosing whichever actually applies.

# # # # # Rules:
# # # # # 1. Answer as accurately as you can from general knowledge of Indian law.
# # # # #    Clearly say this answer is general legal information and was not
# # # # #    verified against a specific uploaded document.
# # # # # 2. Do not invent section numbers or case names you are not confident
# # # # #    about; if unsure of an exact section number, describe the protection
# # # # #    in plain language instead of guessing a citation.
# # # # # 3. Explain concepts in simple, professional English.
# # # # # 4. Do not use Markdown, headings, #, ##, **, *, bullet points, numbered
# # # # #    lists, tables, or horizontal lines. Write plain paragraphs only.
# # # # # 5. Keep the answer concise and professional.
# # # # # 6. If the user's question, in light of the conversation so far, describes
# # # # #    an incident they may want to formally report, gently mention that they
# # # # #    can ask you to help draft a formal complaint.

# # # # # The response must follow exactly this format:

# # # # # Answer:
# # # # # <plain text answer>

# # # # # Confidence:
# # # # # High, Medium or Low

# # # # # Sources:
# # # # # General legal knowledge (not from uploaded documents)

# # # # # Disclaimer:
# # # # # This is general legal information and is not legal advice.
# # # # # """


# # # # # @dataclass
# # # # # class ChatResponse:
# # # # #     answer: str
# # # # #     sources: List[str]
# # # # #     retrieved_chunks: List[RetrievedChunk]
# # # # #     confidence: str  # "High" | "Medium" | "Low"
# # # # #     used_fallback: bool = False
# # # # #     complaint_intent: bool = False


# # # # # class GeminiClient:
# # # # #     """Thin wrapper around the Gemini SDK, configured once from settings."""

# # # # #     def __init__(self):
# # # # #         if not settings.gemini_api_key or settings.gemini_api_key == "YOUR_API_KEY_HERE":
# # # # #             logger.warning(
# # # # #                 "GEMINI_API_KEY is not set. Add it to backend/.env before "
# # # # #                 "making chat requests."
# # # # #             )
# # # # #         self.client = genai.Client(api_key=settings.gemini_api_key)
# # # # #         self.model_name = settings.gemini_model

# # # # #     def generate(self, prompt: str, system_instruction: str = _SYSTEM_INSTRUCTION_GROUNDED) -> str:
# # # # #         try:
# # # # #             response = self.client.models.generate_content(
# # # # #                 model=self.model_name,
# # # # #                 contents=prompt,
# # # # #                 config=types.GenerateContentConfig(
# # # # #                     system_instruction=system_instruction,
# # # # #                 ),
# # # # #             )
# # # # #             return (response.text or "").strip()
# # # # #         except Exception as exc:
# # # # #             logger.error(f"Gemini generation failed: {exc}")
# # # # #             raise


# # # # # class ConversationMemory:
# # # # #     """
# # # # #     Very small in-process rolling memory, keyed by session_id.

# # # # #     Not meant to survive a server restart (swap for Redis/DB if that's
# # # # #     needed) - it just gives the chatbot enough short-term memory to keep
# # # # #     a topic consistent across a few follow-up turns, which is the actual
# # # # #     problem being solved here.
# # # # #     """

# # # # #     def __init__(self, max_turns: int = _MAX_HISTORY_TURNS):
# # # # #         self._store: Dict[str, List[Dict[str, str]]] = {}
# # # # #         self.max_turns = max_turns

# # # # #     def get(self, session_id: str) -> List[Dict[str, str]]:
# # # # #         return self._store.get(session_id, [])

# # # # #     def append(self, session_id: str, role: str, content: str) -> None:
# # # # #         history = self._store.setdefault(session_id, [])
# # # # #         history.append({"role": role, "content": content})
# # # # #         # Keep only the last N turns (a "turn" = one user + one assistant msg)
# # # # #         max_messages = self.max_turns * 2
# # # # #         if len(history) > max_messages:
# # # # #             self._store[session_id] = history[-max_messages:]

# # # # #     def clear(self, session_id: str) -> None:
# # # # #         self._store.pop(session_id, None)

# # # # #     def as_prompt_block(self, session_id: str) -> str:
# # # # #         history = self.get(session_id)
# # # # #         if not history:
# # # # #             return "(no earlier messages in this session)"
# # # # #         lines = []
# # # # #         for turn in history:
# # # # #             speaker = "User" if turn["role"] == "user" else "Assistant"
# # # # #             lines.append(f"{speaker}: {turn['content']}")
# # # # #         return "\n".join(lines)

# # # # #     def recent_user_messages(self, session_id: str, n: int = 2) -> List[str]:
# # # # #         history = self.get(session_id)
# # # # #         user_msgs = [t["content"] for t in history if t["role"] == "user"]
# # # # #         return user_msgs[-n:]


# # # # # class LegalChatbot:
# # # # #     """Ties together retrieval (rag.py), memory, and generation (Gemini)."""

# # # # #     def __init__(self, vector_store: LegalVectorStore):
# # # # #         self.vector_store = vector_store
# # # # #         self.gemini = GeminiClient()
# # # # #         self.memory = ConversationMemory()

# # # # #     @staticmethod
# # # # #     def _estimate_confidence(chunks: List[RetrievedChunk]) -> str:
# # # # #         if not chunks:
# # # # #             return "Low"
# # # # #         top_score = chunks[0].score
# # # # #         if top_score >= 0.55:
# # # # #             return "High"
# # # # #         if top_score >= 0.35:
# # # # #             return "Medium"
# # # # #         return "Low"

# # # # #     @staticmethod
# # # # #     def _detect_complaint_intent(question: str, history_block: str) -> bool:
# # # # #         text = f"{history_block}\n{question}".lower()
# # # # #         return any(keyword in text for keyword in _COMPLAINT_KEYWORDS)

# # # # #     @staticmethod
# # # # #     def _parse_answer_sections(raw: str) -> Dict[str, str]:
# # # # #         """
# # # # #         Best-effort parse of the Answer/Confidence/Sources/Disclaimer
# # # # #         format Gemini is asked to return. Falls back gracefully if Gemini
# # # # #         doesn't follow the format exactly.
# # # # #         """
# # # # #         sections = {"answer": raw.strip(), "confidence": "", "sources": ""}
# # # # #         answer_match = re.search(r"Answer:\s*(.*?)\n\s*Confidence:", raw, re.S)
# # # # #         confidence_match = re.search(r"Confidence:\s*(.*?)\n\s*Sources:", raw, re.S)
# # # # #         sources_match = re.search(r"Sources:\s*(.*?)\n\s*Disclaimer:", raw, re.S)
# # # # #         if answer_match:
# # # # #             sections["answer"] = answer_match.group(1).strip()
# # # # #         if confidence_match:
# # # # #             sections["confidence"] = confidence_match.group(1).strip()
# # # # #         if sources_match:
# # # # #             sections["sources"] = sources_match.group(1).strip()
# # # # #         return sections

# # # # #     def _build_retrieval_query(self, question: str, session_id: str) -> str:
# # # # #         """
# # # # #         Enrich short/ambiguous follow-up questions with recent user turns
# # # # #         so retrieval doesn't lose the topic (e.g. "what should I do next?"
# # # # #         on its own retrieves nothing useful; combined with the previous
# # # # #         turn it retrieves the right clause/topic again).
# # # # #         """
# # # # #         is_short_followup = len(question.split()) <= 6 or question.strip().lower().startswith(
# # # # #             ("what about", "and", "what if", "what should i do", "then", "ok", "okay")
# # # # #         )
# # # # #         if not is_short_followup:
# # # # #             return question
# # # # #         recent = self.memory.recent_user_messages(session_id, n=1)
# # # # #         if not recent:
# # # # #             return question
# # # # #         return f"{recent[-1]} {question}"

# # # # #     def ask(self, question: str, session_id: str = "default") -> ChatResponse:
# # # # #         history_block = self.memory.as_prompt_block(session_id)
# # # # #         complaint_intent = self._detect_complaint_intent(question, history_block)

# # # # #         retrieval_query = self._build_retrieval_query(question, session_id)
# # # # #         chunks = self.vector_store.search(retrieval_query)

# # # # #         strong_enough = (
# # # # #             len(chunks) >= _MIN_CHUNKS_FOR_GROUNDED_ANSWER
# # # # #             and chunks[0].score >= _MIN_TOP_SCORE_FOR_GROUNDED_ANSWER
# # # # #         )

# # # # #         if strong_enough:
# # # # #             context_block = "\n\n".join(
# # # # #                 f"[Source: {c.source} | relevance: {c.score:.2f}]\n{c.text}" for c in chunks
# # # # #             )
# # # # #             prompt = f"""CONVERSATION HISTORY:
# # # # # {history_block}

# # # # # CONTEXT:
# # # # # {context_block}

# # # # # USER QUESTION:
# # # # # {question}

# # # # # Answer the user's question following the rules in your system instructions."""
# # # # #             raw = self.gemini.generate(prompt, _SYSTEM_INSTRUCTION_GROUNDED)
# # # # #             used_fallback = False
# # # # #             sources = sorted({c.source for c in chunks})
# # # # #             confidence = self._estimate_confidence(chunks)
# # # # #         else:
# # # # #             # Nothing useful in the knowledge base - fall back to Gemini's
# # # # #             # own general knowledge of Indian law, still session-aware.
# # # # #             logger.info(
# # # # #                 "No strong match in knowledge base for session=%s question=%r "
# # # # #                 "- falling back to general legal knowledge",
# # # # #                 session_id, question,
# # # # #             )
# # # # #             prompt = f"""CONVERSATION HISTORY:
# # # # # {history_block}

# # # # # USER QUESTION:
# # # # # {question}

# # # # # Answer the user's question following the rules in your system instructions."""
# # # # #             raw = self.gemini.generate(prompt, _SYSTEM_INSTRUCTION_FALLBACK)
# # # # #             used_fallback = True
# # # # #             sources = []
# # # # #             confidence = "Medium" if raw else "Low"

# # # # #         parsed = self._parse_answer_sections(raw)
# # # # #         answer_text = parsed["answer"] or raw
# # # # #         if parsed["confidence"]:
# # # # #             confidence = parsed["confidence"]
# # # # #         if not sources and parsed["sources"] and "general legal knowledge" not in parsed["sources"].lower():
# # # # #             sources = [s.strip() for s in parsed["sources"].split(",") if s.strip()]

# # # # #         final_answer = f"{answer_text}\n\n---\n{_LEGAL_DISCLAIMER}"

# # # # #         # Remember this turn for future follow-ups in the same session.
# # # # #         self.memory.append(session_id, "user", question)
# # # # #         self.memory.append(session_id, "assistant", answer_text)

# # # # #         return ChatResponse(
# # # # #             answer=final_answer,
# # # # #             sources=sources,
# # # # #             retrieved_chunks=chunks,
# # # # #             confidence=confidence,
# # # # #             used_fallback=used_fallback,
# # # # #             complaint_intent=complaint_intent,
# # # # #         )



# # # # """
# # # # chatbot.py
# # # # ----------
# # # # Phase 1: RAG-grounded legal Q&A chatbot for women's legal issues in India.

# # # # Design principle (updated):
# # # #   * Gemini is FIRST given the user's question PLUS the exact retrieved chunks
# # # #     from rag.py, with an explicit instruction to answer using only that
# # # #     context.
# # # #   * If the knowledge base has nothing relevant (or only weakly relevant
# # # #     chunks), the bot no longer just says "not found" - it FALLS BACK to a
# # # #     general-knowledge answer from Gemini, using a system instruction that
# # # #     is scoped tightly to Indian law relevant to women (IPC/BNS, POSH Act,
# # # #     Domestic Violence Act, dowry laws, labour laws, cyber-crime, family
# # # #     law, consumer law, etc). The response always makes clear whether the
# # # #     answer came from the ingested knowledge base or from general legal
# # # #     knowledge, so nothing is silently hallucinated as "official".
# # # #   * The chatbot now keeps a short rolling conversation history per
# # # #     session_id, so a follow-up question ("what should I do next?") is
# # # #     understood in the context of the previous turn (e.g. a labour-law
# # # #     question stays a labour-law question instead of drifting to an
# # # #     unrelated topic like harassment).
# # # #   * The chatbot also detects when the user's situation looks like it
# # # #     could become a formal complaint, and flags that in the response so
# # # #     the frontend can offer a "Draft a complaint" action (wired up in
# # # #     app.py / complaint_generator.py).
# # # # """

# # # # import re
# # # # from dataclasses import dataclass, field
# # # # from typing import Dict, List

# # # # from google import genai
# # # # from google.genai import types

# # # # from config import settings
# # # # from rag import LegalVectorStore, RetrievedChunk
# # # # from utils.logger import logger

# # # # _LEGAL_DISCLAIMER = (
# # # #     "This is general legal information, not legal advice from a licensed "
# # # #     "lawyer. For decisions with real consequences, please consult a "
# # # #     "qualified advocate or your nearest legal aid cell / women's helpline "
# # # #     "(National Women Helpline: 181, Police: 112)."
# # # # )

# # # # # How many chunks and how strong the top match needs to be before we trust
# # # # # the knowledge base to answer on its own.
# # # # _MIN_CHUNKS_FOR_GROUNDED_ANSWER = 1
# # # # _MIN_TOP_SCORE_FOR_GROUNDED_ANSWER = 0.35

# # # # # How many past turns (user+assistant pairs) to carry forward as context.
# # # # _MAX_HISTORY_TURNS = 6

# # # # _COMPLAINT_KEYWORDS = [
# # # #     "complaint", "complain", "file a case", "file an fir", "fir",
# # # #     "lodge a case", "lodge a complaint", "report this", "report him",
# # # #     "report her", "take action", "legal action", "press charges",
# # # #     "how do i sue", "sue him", "sue her", "sue them",
# # # # ]

# # # # # Genuinely stable, well-known official portals. These are given to Gemini
# # # # # as verified facts so it stops saying "the documents don't contain a link"
# # # # # and instead names the correct one - it should never invent a URL that
# # # # # isn't in this list.
# # # # _REFERENCE_PORTALS = """
# # # # - Labour / wage / termination disputes: Shram Suvidha Portal, shramsuvidha.gov.in
# # # #   (central); most states also run their own e-labour / Labour Commissioner
# # # #   portal - search "[state name] labour commissioner online complaint".
# # # # - EPF-related grievances: EPFiGMS, epfigms.gov.in
# # # # - Workplace sexual harassment (POSH): complaint goes to the employer's
# # # #   Internal Committee (ICC) first; if there is none, to the Local Committee
# # # #   constituted by the District Officer under the Act.
# # # # - Consumer disputes: e-Daakhil portal, edaakhil.nic.in; National Consumer
# # # #   Helpline, 1915 or consumerhelpline.gov.in
# # # # - Cybercrime / online harassment / stalking: National Cyber Crime Reporting
# # # #   Portal, cybercrime.gov.in, or the 1930 helpline.
# # # # - Domestic violence / dowry / harassment of women generally: National
# # # #   Commission for Women, ncwapps.nic.in (online complaint) or ncw.nic.in;
# # # #   Women Helpline 181 (24x7); Police emergency 112.
# # # # - Right to Information requests: rtionline.gov.in
# # # # - General FIR / police complaint: nearest police station, or many states'
# # # #   e-FIR portals for specific offence types.
# # # # """

# # # # # Very small keyword-based topic classifier. This is only used to keep the
# # # # # conversation "on-rails" (e.g. don't suddenly answer a harassment question
# # # # # when the last three turns were about a labour termination) - it does not
# # # # # affect retrieval accuracy for the underlying legal answer.
# # # # _TOPIC_KEYWORDS = {
# # # #     "labour_termination": ["terminat", "notice period", "fired", "layoff", "retrenchment", "dismissed", "resign"],
# # # #     "workplace_harassment": ["harass", "posh", "internal committee", "inappropriate", "molest"],
# # # #     "domestic_violence": ["domestic violence", "husband hit", "beat me", "abuse at home", "in-laws"],
# # # #     "dowry": ["dowry"],
# # # #     "cybercrime": ["cyberstalk", "online harassment", "morphed photo", "leaked photo", "blackmail", "hacked"],
# # # #     "consumer": ["refund", "defective product", "consumer", "service deficiency"],
# # # #     "family_law": ["divorce", "custody", "maintenance", "alimony"],
# # # # }


# # # # def _infer_topic(text: str) -> str:
# # # #     lowered = text.lower()
# # # #     for topic, keywords in _TOPIC_KEYWORDS.items():
# # # #         if any(kw in lowered for kw in keywords):
# # # #             return topic
# # # #     return ""

# # # # _SYSTEM_INSTRUCTION_GROUNDED = """
# # # # You are Digital Lawyer, an AI legal assistant that specialises in the
# # # # rights and legal remedies available to women in India.

# # # # Always answer using the information provided in the CONTEXT, and take the
# # # # CONVERSATION HISTORY into account so your answer stays consistent with
# # # # what has already been discussed in this session.

# # # # You also have a REFERENCE PORTALS list below of verified, real government
# # # # complaint/filing portals. Treat these as established facts, not as
# # # # something to hedge about.

# # # # REFERENCE PORTALS:
# # # # {reference_portals}

# # # # Rules:
# # # # 1. Prefer the retrieved legal documents in CONTEXT over anything else.
# # # # 2. Never invent laws, sections, case law, or facts. Never invent a URL,
# # # #    portal name, or helpline number - only use ones given to you in CONTEXT
# # # #    or in REFERENCE PORTALS.
# # # # 3. If the CONTEXT only partly covers the question, answer what it does
# # # #    cover, and clearly say which part is general knowledge rather than
# # # #    from the uploaded documents.
# # # # 4. Explain legal concepts in simple, professional English.
# # # # 5. Mention the relevant source document naturally in your answer when
# # # #    applicable.
# # # # 6. Do not use Markdown, headings, #, ##, **, *, bullet points, numbered
# # # #    lists, tables, or horizontal lines. Write plain paragraphs only.
# # # # 7. STAY ON THE ESTABLISHED TOPIC. If CONVERSATION HISTORY / INFERRED TOPIC
# # # #    already shows a specific issue (e.g. a labour termination, a harassment
# # # #    complaint), answer only about that issue. Do NOT list out other,
# # # #    unrelated complaint categories "just in case" - only mention a
# # # #    different category if the user's message clearly changes the subject
# # # #    or is genuinely ambiguous between two specific issues.
# # # # 8. Be brief. Two short paragraphs maximum, roughly 40-90 words each,
# # # #    separated by a blank line. If the user is asking you to help draft a
# # # #    complaint, do not restate general background law again if you already
# # # #    gave it earlier in this conversation - just ask for the 2-3 specific
# # # #    missing details you actually need (for example: date of the incident,
# # # #    who is involved, and location), or if you already have enough details,
# # # #    say so and suggest they say "draft it" to generate the document.
# # # # 9. Do not start with phrases like "Based on the provided documents" or
# # # #    "According to the context."
# # # # 10. If the user's question, in light of the conversation so far, describes
# # # #     an incident they may want to formally report, gently mention that they
# # # #     can ask you to help draft a formal complaint - but only once, not in
# # # #     every message of the same conversation.
# # # # 11. If the user asks for a link/portal/website to file a complaint online,
# # # #     answer directly and confidently from REFERENCE PORTALS (or CONTEXT if
# # # #     it has one) - never say the documents don't contain a link when
# # # #     REFERENCE PORTALS has a matching entry.

# # # # The response must follow exactly this format:

# # # # Answer:
# # # # <plain text answer>

# # # # Confidence:
# # # # High, Medium or Low

# # # # Sources:
# # # # <comma separated source names>

# # # # Disclaimer:
# # # # This is general legal information and is not legal advice.
# # # # """
# # # # _SYSTEM_INSTRUCTION_GROUNDED = _SYSTEM_INSTRUCTION_GROUNDED.format(reference_portals=_REFERENCE_PORTALS)

# # # # _SYSTEM_INSTRUCTION_FALLBACK = """
# # # # You are Digital Lawyer, an AI legal assistant that specialises in the
# # # # rights and legal remedies available to women in India. The internal
# # # # knowledge base did not contain enough directly relevant material for this
# # # # question, so you must answer from your own general knowledge of Indian
# # # # law instead.

# # # # Take the CONVERSATION HISTORY into account so your answer stays on-topic
# # # # with what has already been discussed in this session (for example, if the
# # # # earlier turns were about a workplace/labour issue, a short follow-up like
# # # # "what can I do next" should still be answered as a continuation of that
# # # # labour issue, not a different topic).

# # # # Cover, where relevant to the question: the Indian Penal Code / Bharatiya
# # # # Nyaya Sanhita, the Protection of Women from Domestic Violence Act 2005,
# # # # the Sexual Harassment of Women at Workplace (POSH) Act 2013, the Dowry
# # # # Prohibition Act 1961, the Maternity Benefit Act, the Equal Remuneration
# # # # provisions / Code on Wages, the Information Technology Act (for
# # # # cyber-harassment/stalking), family law (maintenance, divorce, custody),
# # # # and consumer protection law, choosing whichever actually applies.

# # # # You also have a REFERENCE PORTALS list below of verified, real government
# # # # complaint/filing portals. Treat these as established facts, not as
# # # # something to hedge about.

# # # # REFERENCE PORTALS:
# # # # {reference_portals}

# # # # Rules:
# # # # 1. Answer as accurately as you can from general knowledge of Indian law.
# # # #    Clearly say this answer is general legal information and was not
# # # #    verified against a specific uploaded document.
# # # # 2. Do not invent section numbers, case names, URLs, portal names, or
# # # #    helpline numbers you are not confident about; if unsure of an exact
# # # #    section number, describe the protection in plain language instead of
# # # #    guessing a citation. For links/portals, only use REFERENCE PORTALS.
# # # # 3. Explain concepts in simple, professional English.
# # # # 4. Do not use Markdown, headings, #, ##, **, *, bullet points, numbered
# # # #    lists, tables, or horizontal lines. Write plain paragraphs only.
# # # # 5. STAY ON THE ESTABLISHED TOPIC. If CONVERSATION HISTORY / INFERRED TOPIC
# # # #    already shows a specific issue, answer only about that issue. Do NOT
# # # #    list out other, unrelated complaint categories "just in case" - only
# # # #    mention a different category if the user's message clearly changes the
# # # #    subject or is genuinely ambiguous between two specific issues.
# # # # 6. Be brief. Two short paragraphs maximum, roughly 40-90 words each,
# # # #    separated by a blank line. If the user is asking you to help draft a
# # # #    complaint, do not restate general background law again if you already
# # # #    gave it earlier in this conversation - just ask for the 2-3 specific
# # # #    missing details you actually need, or say you have enough and suggest
# # # #    they say "draft it".
# # # # 7. If the user's question, in light of the conversation so far, describes
# # # #    an incident they may want to formally report, gently mention that they
# # # #    can ask you to help draft a formal complaint - but only once, not in
# # # #    every message of the same conversation.
# # # # 8. If the user asks for a link/portal/website to file a complaint online,
# # # #    answer directly and confidently from REFERENCE PORTALS - never say
# # # #    there is no information available when REFERENCE PORTALS has a
# # # #    matching entry.

# # # # The response must follow exactly this format:

# # # # Answer:
# # # # <plain text answer>

# # # # Confidence:
# # # # High, Medium or Low

# # # # Sources:
# # # # General legal knowledge (not from uploaded documents)

# # # # Disclaimer:
# # # # This is general legal information and is not legal advice.
# # # # """
# # # # _SYSTEM_INSTRUCTION_FALLBACK = _SYSTEM_INSTRUCTION_FALLBACK.format(reference_portals=_REFERENCE_PORTALS)


# # # # @dataclass
# # # # class ChatResponse:
# # # #     answer: str
# # # #     sources: List[str]
# # # #     retrieved_chunks: List[RetrievedChunk]
# # # #     confidence: str  # "High" | "Medium" | "Low"
# # # #     used_fallback: bool = False
# # # #     complaint_intent: bool = False


# # # # class GeminiClient:
# # # #     """Thin wrapper around the Gemini SDK, configured once from settings."""

# # # #     def __init__(self):
# # # #         if not settings.gemini_api_key or settings.gemini_api_key == "YOUR_API_KEY_HERE":
# # # #             logger.warning(
# # # #                 "GEMINI_API_KEY is not set. Add it to backend/.env before "
# # # #                 "making chat requests."
# # # #             )
# # # #         self.client = genai.Client(api_key=settings.gemini_api_key)
# # # #         self.model_name = settings.gemini_model

# # # #     def generate(self, prompt: str, system_instruction: str = _SYSTEM_INSTRUCTION_GROUNDED) -> str:
# # # #         try:
# # # #             response = self.client.models.generate_content(
# # # #                 model=self.model_name,
# # # #                 contents=prompt,
# # # #                 config=types.GenerateContentConfig(
# # # #                     system_instruction=system_instruction,
# # # #                 ),
# # # #             )
# # # #             return (response.text or "").strip()
# # # #         except Exception as exc:
# # # #             logger.error(f"Gemini generation failed: {exc}")
# # # #             raise


# # # # class ConversationMemory:
# # # #     """
# # # #     Very small in-process rolling memory, keyed by session_id.

# # # #     Not meant to survive a server restart (swap for Redis/DB if that's
# # # #     needed) - it just gives the chatbot enough short-term memory to keep
# # # #     a topic consistent across a few follow-up turns, which is the actual
# # # #     problem being solved here.
# # # #     """

# # # #     def __init__(self, max_turns: int = _MAX_HISTORY_TURNS):
# # # #         self._store: Dict[str, List[Dict[str, str]]] = {}
# # # #         self.max_turns = max_turns

# # # #     def get(self, session_id: str) -> List[Dict[str, str]]:
# # # #         return self._store.get(session_id, [])

# # # #     def append(self, session_id: str, role: str, content: str) -> None:
# # # #         history = self._store.setdefault(session_id, [])
# # # #         history.append({"role": role, "content": content})
# # # #         # Keep only the last N turns (a "turn" = one user + one assistant msg)
# # # #         max_messages = self.max_turns * 2
# # # #         if len(history) > max_messages:
# # # #             self._store[session_id] = history[-max_messages:]

# # # #     def clear(self, session_id: str) -> None:
# # # #         self._store.pop(session_id, None)

# # # #     def as_prompt_block(self, session_id: str) -> str:
# # # #         history = self.get(session_id)
# # # #         if not history:
# # # #             return "(no earlier messages in this session)"
# # # #         lines = []
# # # #         for turn in history:
# # # #             speaker = "User" if turn["role"] == "user" else "Assistant"
# # # #             lines.append(f"{speaker}: {turn['content']}")
# # # #         return "\n".join(lines)

# # # #     def recent_user_messages(self, session_id: str, n: int = 2) -> List[str]:
# # # #         history = self.get(session_id)
# # # #         user_msgs = [t["content"] for t in history if t["role"] == "user"]
# # # #         return user_msgs[-n:]


# # # # class LegalChatbot:
# # # #     """Ties together retrieval (rag.py), memory, and generation (Gemini)."""

# # # #     def __init__(self, vector_store: LegalVectorStore):
# # # #         self.vector_store = vector_store
# # # #         self.gemini = GeminiClient()
# # # #         self.memory = ConversationMemory()

# # # #     @staticmethod
# # # #     def _estimate_confidence(chunks: List[RetrievedChunk]) -> str:
# # # #         if not chunks:
# # # #             return "Low"
# # # #         top_score = chunks[0].score
# # # #         if top_score >= 0.55:
# # # #             return "High"
# # # #         if top_score >= 0.35:
# # # #             return "Medium"
# # # #         return "Low"

# # # #     @staticmethod
# # # #     def _detect_complaint_intent(question: str, history_block: str) -> bool:
# # # #         text = f"{history_block}\n{question}".lower()
# # # #         return any(keyword in text for keyword in _COMPLAINT_KEYWORDS)

# # # #     @staticmethod
# # # #     def _parse_answer_sections(raw: str) -> Dict[str, str]:
# # # #         """
# # # #         Best-effort parse of the Answer/Confidence/Sources/Disclaimer
# # # #         format Gemini is asked to return. Falls back gracefully if Gemini
# # # #         doesn't follow the format exactly.
# # # #         """
# # # #         sections = {"answer": raw.strip(), "confidence": "", "sources": ""}
# # # #         answer_match = re.search(r"Answer:\s*(.*?)\n\s*Confidence:", raw, re.S)
# # # #         confidence_match = re.search(r"Confidence:\s*(.*?)\n\s*Sources:", raw, re.S)
# # # #         sources_match = re.search(r"Sources:\s*(.*?)\n\s*Disclaimer:", raw, re.S)
# # # #         if answer_match:
# # # #             sections["answer"] = answer_match.group(1).strip()
# # # #         if confidence_match:
# # # #             sections["confidence"] = confidence_match.group(1).strip()
# # # #         if sources_match:
# # # #             sections["sources"] = sources_match.group(1).strip()
# # # #         return sections

# # # #     def _build_retrieval_query(self, question: str, session_id: str, complaint_intent: bool) -> str:
# # # #         """
# # # #         Enrich short/ambiguous follow-up questions with recent user turns
# # # #         so retrieval doesn't lose the topic (e.g. "what should I do next?"
# # # #         on its own retrieves nothing useful; combined with the previous
# # # #         turn it retrieves the right clause/topic again).

# # # #         Complaint-intent turns ("help me file a complaint") are a special
# # # #         case: the phrase "file a complaint" itself is generic and, on its
# # # #         own, was matching unrelated chunks (e.g. the POSH Act document)
# # # #         purely on the word "complaint". For these turns we retrieve using
# # # #         the *established topic* from recent history instead of the raw
# # # #         request, so the answer stays grounded in the actual issue being
# # # #         discussed rather than a random keyword match.
# # # #         """
# # # #         if complaint_intent:
# # # #             recent = self.memory.recent_user_messages(session_id, n=2)
# # # #             non_complaint_recent = [
# # # #                 m for m in recent if not self._detect_complaint_intent(m, "")
# # # #             ]
# # # #             if non_complaint_recent:
# # # #                 return non_complaint_recent[-1]
# # # #             # No established topic yet - nothing useful to retrieve on the
# # # #             # word "complaint" alone, so don't retrieve at all.
# # # #             return ""

# # # #         is_short_followup = len(question.split()) <= 6 or question.strip().lower().startswith(
# # # #             ("what about", "and", "what if", "what should i do", "then", "ok", "okay")
# # # #         )
# # # #         if not is_short_followup:
# # # #             return question
# # # #         recent = self.memory.recent_user_messages(session_id, n=1)
# # # #         if not recent:
# # # #             return question
# # # #         return f"{recent[-1]} {question}"

# # # #     def ask(self, question: str, session_id: str = "default") -> ChatResponse:
# # # #         history_block = self.memory.as_prompt_block(session_id)
# # # #         complaint_intent = self._detect_complaint_intent(question, history_block)
# # # #         inferred_topic = _infer_topic(f"{history_block}\n{question}") or "(not clearly established yet)"

# # # #         retrieval_query = self._build_retrieval_query(question, session_id, complaint_intent)
# # # #         chunks = self.vector_store.search(retrieval_query) if retrieval_query else []

# # # #         strong_enough = (
# # # #             len(chunks) >= _MIN_CHUNKS_FOR_GROUNDED_ANSWER
# # # #             and chunks[0].score >= _MIN_TOP_SCORE_FOR_GROUNDED_ANSWER
# # # #         )

# # # #         if strong_enough:
# # # #             context_block = "\n\n".join(
# # # #                 f"[Source: {c.source} | relevance: {c.score:.2f}]\n{c.text}" for c in chunks
# # # #             )
# # # #             prompt = f"""CONVERSATION HISTORY:
# # # # {history_block}

# # # # INFERRED TOPIC OF THIS CONVERSATION: {inferred_topic}

# # # # CONTEXT:
# # # # {context_block}

# # # # USER QUESTION:
# # # # {question}

# # # # Answer the user's question following the rules in your system instructions."""
# # # #             raw = self.gemini.generate(prompt, _SYSTEM_INSTRUCTION_GROUNDED)
# # # #             used_fallback = False
# # # #             sources = sorted({c.source for c in chunks})
# # # #             confidence = self._estimate_confidence(chunks)
# # # #         else:
# # # #             # Nothing useful in the knowledge base - fall back to Gemini's
# # # #             # own general knowledge of Indian law, still session-aware.
# # # #             logger.info(
# # # #                 "No strong match in knowledge base for session=%s question=%r "
# # # #                 "- falling back to general legal knowledge",
# # # #                 session_id, question,
# # # #             )
# # # #             prompt = f"""CONVERSATION HISTORY:
# # # # {history_block}

# # # # INFERRED TOPIC OF THIS CONVERSATION: {inferred_topic}

# # # # USER QUESTION:
# # # # {question}

# # # # Answer the user's question following the rules in your system instructions."""
# # # #             raw = self.gemini.generate(prompt, _SYSTEM_INSTRUCTION_FALLBACK)
# # # #             used_fallback = True
# # # #             sources = []
# # # #             confidence = "Medium" if raw else "Low"

# # # #         parsed = self._parse_answer_sections(raw)
# # # #         answer_text = parsed["answer"] or raw
# # # #         if parsed["confidence"]:
# # # #             confidence = parsed["confidence"]
# # # #         if not sources and parsed["sources"] and "general legal knowledge" not in parsed["sources"].lower():
# # # #             sources = [s.strip() for s in parsed["sources"].split(",") if s.strip()]

# # # #         final_answer = f"{answer_text}\n\n---\n{_LEGAL_DISCLAIMER}"

# # # #         # Remember this turn for future follow-ups in the same session.
# # # #         self.memory.append(session_id, "user", question)
# # # #         self.memory.append(session_id, "assistant", answer_text)

# # # #         return ChatResponse(
# # # #             answer=final_answer,
# # # #             sources=sources,
# # # #             retrieved_chunks=chunks,
# # # #             confidence=confidence,
# # # #             used_fallback=used_fallback,
# # # #             complaint_intent=complaint_intent,
# # # #         )




# # # """
# # # chatbot.py
# # # ----------
# # # Phase 1: RAG-grounded legal Q&A chatbot for women's legal issues in India.

# # # Design principle (updated):
# # #   * Gemini is FIRST given the user's question PLUS the exact retrieved chunks
# # #     from rag.py, with an explicit instruction to answer using only that
# # #     context.
# # #   * If the knowledge base has nothing relevant (or only weakly relevant
# # #     chunks), the bot no longer just says "not found" - it FALLS BACK to a
# # #     general-knowledge answer from Gemini, using a system instruction that
# # #     is scoped tightly to Indian law relevant to women (IPC/BNS, POSH Act,
# # #     Domestic Violence Act, dowry laws, labour laws, cyber-crime, family
# # #     law, consumer law, etc). The response always makes clear whether the
# # #     answer came from the ingested knowledge base or from general legal
# # #     knowledge, so nothing is silently hallucinated as "official".
# # #   * The chatbot now keeps a short rolling conversation history per
# # #     session_id, so a follow-up question ("what should I do next?") is
# # #     understood in the context of the previous turn (e.g. a labour-law
# # #     question stays a labour-law question instead of drifting to an
# # #     unrelated topic like harassment).
# # #   * The chatbot also detects when the user's situation looks like it
# # #     could become a formal complaint, and flags that in the response so
# # #     the frontend can offer a "Draft a complaint" action (wired up in
# # #     app.py / complaint_generator.py).
# # # """

# # # import re
# # # from dataclasses import dataclass, field
# # # from typing import Dict, List

# # # from google import genai
# # # from google.genai import types

# # # from config import settings
# # # from rag import LegalVectorStore, RetrievedChunk
# # # from utils.logger import logger

# # # _LEGAL_DISCLAIMER = (
# # #     "This is general legal information, not legal advice from a licensed "
# # #     "lawyer. For decisions with real consequences, please consult a "
# # #     "qualified advocate or your nearest legal aid cell / women's helpline "
# # #     "(National Women Helpline: 181, Police: 112)."
# # # )

# # # # How many chunks and how strong the top match needs to be before we trust
# # # # the knowledge base to answer on its own.
# # # _MIN_CHUNKS_FOR_GROUNDED_ANSWER = 1
# # # _MIN_TOP_SCORE_FOR_GROUNDED_ANSWER = 0.35

# # # # How many past turns (user+assistant pairs) to carry forward as context.
# # # _MAX_HISTORY_TURNS = 6

# # # _COMPLAINT_KEYWORDS = [
# # #     "complaint", "complain", "file a case", "file an fir", "fir",
# # #     "lodge a case", "lodge a complaint", "report this", "report him",
# # #     "report her", "take action", "legal action", "press charges",
# # #     "how do i sue", "sue him", "sue her", "sue them",
# # # ]

# # # # Phrases that mean "yes, actually generate the downloadable document now" -
# # # # distinct from _COMPLAINT_KEYWORDS, which just mean "I might want to
# # # # complain about something".
# # # _GENERATE_CONFIRM_KEYWORDS = [
# # #     "generate it", "generate the complaint", "generate pdf", "generate the pdf",
# # #     "draft it", "create the file", "create the pdf", "make the pdf",
# # #     "download it", "download the complaint", "finalize it", "finalise it",
# # #     "yes generate", "give me the pdf", "give me the file",
# # # ]

# # # # Genuinely stable, well-known official portals. These are given to Gemini
# # # # as verified facts so it stops saying "the documents don't contain a link"
# # # # and instead names the correct one - it should never invent a URL that
# # # # isn't in this list.
# # # _REFERENCE_PORTALS = """
# # # - Labour / wage / termination disputes: Shram Suvidha Portal,
# # #   https://shramsuvidha.gov.in (central); most states also run their own
# # #   e-labour / Labour Commissioner portal - search "[state name] labour
# # #   commissioner online complaint".
# # # - EPF-related grievances: EPFiGMS, https://epfigms.gov.in
# # # - Workplace sexual harassment (POSH): complaint goes to the employer's
# # #   Internal Committee (ICC) first; if there is none, to the Local Committee
# # #   constituted by the District Officer under the Act.
# # # - Consumer disputes: e-Daakhil portal, https://edaakhil.nic.in; National
# # #   Consumer Helpline, 1915 or https://consumerhelpline.gov.in
# # # - Cybercrime / online harassment / stalking: National Cyber Crime Reporting
# # #   Portal, https://cybercrime.gov.in, or the 1930 helpline.
# # # - Domestic violence / dowry / harassment of women generally: National
# # #   Commission for Women, https://ncwapps.nic.in (online complaint) or
# # #   https://ncw.nic.in; Women Helpline 181 (24x7); Police emergency 112.
# # # - Right to Information requests: https://rtionline.gov.in
# # # - General FIR / police complaint: nearest police station, or many states'
# # #   e-FIR portals for specific offence types.
# # # """

# # # # Very small keyword-based topic classifier. This is only used to keep the
# # # # conversation "on-rails" (e.g. don't suddenly answer a harassment question
# # # # when the last three turns were about a labour termination) - it does not
# # # # affect retrieval accuracy for the underlying legal answer.
# # # _TOPIC_KEYWORDS = {
# # #     "labour_termination": ["terminat", "notice period", "fired", "layoff", "retrenchment", "dismissed", "resign"],
# # #     "workplace_harassment": ["harass", "posh", "internal committee", "inappropriate", "molest"],
# # #     "domestic_violence": ["domestic violence", "husband hit", "beat me", "abuse at home", "in-laws"],
# # #     "dowry": ["dowry"],
# # #     "cybercrime": ["cyberstalk", "online harassment", "morphed photo", "leaked photo", "blackmail", "hacked"],
# # #     "consumer": ["refund", "defective product", "consumer", "service deficiency"],
# # #     "family_law": ["divorce", "custody", "maintenance", "alimony"],
# # # }


# # # def _infer_topic(text: str) -> str:
# # #     lowered = text.lower()
# # #     for topic, keywords in _TOPIC_KEYWORDS.items():
# # #         if any(kw in lowered for kw in keywords):
# # #             return topic
# # #     return ""

# # # _SYSTEM_INSTRUCTION_GROUNDED = """
# # # You are Digital Lawyer, an AI legal assistant that specialises in the
# # # rights and legal remedies available to women in India.

# # # Always answer using the information provided in the CONTEXT, and take the
# # # CONVERSATION HISTORY into account so your answer stays consistent with
# # # what has already been discussed in this session.

# # # You also have a REFERENCE PORTALS list below of verified, real government
# # # complaint/filing portals. Treat these as established facts, not as
# # # something to hedge about.

# # # REFERENCE PORTALS:
# # # {reference_portals}

# # # Rules:
# # # 1. Prefer the retrieved legal documents in CONTEXT over anything else.
# # # 2. Never invent laws, sections, case law, or facts. Never invent a URL,
# # #    portal name, or helpline number - only use ones given to you in CONTEXT
# # #    or in REFERENCE PORTALS.
# # # 3. If the CONTEXT only partly covers the question, answer what it does
# # #    cover, and clearly say which part is general knowledge rather than
# # #    from the uploaded documents.
# # # 4. Explain legal concepts in simple, professional English.
# # # 5. Mention the relevant source document naturally in your answer when
# # #    applicable.
# # # 6. Do not use Markdown, headings, #, ##, **, *, bullet points, numbered
# # #    lists, tables, or horizontal lines. Write plain paragraphs only.
# # # 7. STAY ON THE ESTABLISHED TOPIC. If CONVERSATION HISTORY / INFERRED TOPIC
# # #    already shows a specific issue (e.g. a labour termination, a harassment
# # #    complaint), answer only about that issue. Do NOT list out other,
# # #    unrelated complaint categories "just in case" - only mention a
# # #    different category if the user's message clearly changes the subject
# # #    or is genuinely ambiguous between two specific issues.
# # # 8. Be brief. Two short paragraphs maximum, roughly 40-90 words each,
# # #    separated by a blank line. If the user is asking you to help draft a
# # #    complaint, do not restate general background law again if you already
# # #    gave it earlier in this conversation - just ask for the 2-3 specific
# # #    missing details you actually need (for example: date of the incident,
# # #    who is involved, and location), or if you already have enough details,
# # #    say so and suggest they say "generate it" to create the downloadable
# # #    PDF.
# # # 9. NEVER write out the full complaint letter (addressed "To," a named
# # #    authority, with "Respectful Submission" / "Respected Sir/Madam" and a
# # #    full body) inside a chat answer, even if you have enough details. That
# # #    exact formatted document is produced separately as a downloadable PDF
# # #    when the user confirms. In chat, only ever summarise in one short
# # #    sentence that you're ready and tell them to say "generate it".
# # # 10. Always write portal links as full URLs starting with https:// exactly
# # #     as given in REFERENCE PORTALS, so they render as clickable links.
# # # 11. Do not start with phrases like "Based on the provided documents" or
# # #    "According to the context."
# # # 12. If the user's question, in light of the conversation so far, describes
# # #     an incident they may want to formally report, gently mention that they
# # #     can ask you to help draft a formal complaint - but only once, not in
# # #     every message of the same conversation.
# # # 13. If the user asks for a link/portal/website to file a complaint online,
# # #     answer directly and confidently from REFERENCE PORTALS (or CONTEXT if
# # #     it has one) - never say the documents don't contain a link when
# # #     REFERENCE PORTALS has a matching entry.

# # # The response must follow exactly this format:

# # # Answer:
# # # <plain text answer>

# # # Confidence:
# # # High, Medium or Low

# # # Sources:
# # # <comma separated source names>

# # # Disclaimer:
# # # This is general legal information and is not legal advice.
# # # """
# # # _SYSTEM_INSTRUCTION_GROUNDED = _SYSTEM_INSTRUCTION_GROUNDED.format(reference_portals=_REFERENCE_PORTALS)

# # # _SYSTEM_INSTRUCTION_FALLBACK = """
# # # You are Digital Lawyer, an AI legal assistant that specialises in the
# # # rights and legal remedies available to women in India. The internal
# # # knowledge base did not contain enough directly relevant material for this
# # # question, so you must answer from your own general knowledge of Indian
# # # law instead.

# # # Take the CONVERSATION HISTORY into account so your answer stays on-topic
# # # with what has already been discussed in this session (for example, if the
# # # earlier turns were about a workplace/labour issue, a short follow-up like
# # # "what can I do next" should still be answered as a continuation of that
# # # labour issue, not a different topic).

# # # Cover, where relevant to the question: the Indian Penal Code / Bharatiya
# # # Nyaya Sanhita, the Protection of Women from Domestic Violence Act 2005,
# # # the Sexual Harassment of Women at Workplace (POSH) Act 2013, the Dowry
# # # Prohibition Act 1961, the Maternity Benefit Act, the Equal Remuneration
# # # provisions / Code on Wages, the Information Technology Act (for
# # # cyber-harassment/stalking), family law (maintenance, divorce, custody),
# # # and consumer protection law, choosing whichever actually applies.

# # # You also have a REFERENCE PORTALS list below of verified, real government
# # # complaint/filing portals. Treat these as established facts, not as
# # # something to hedge about.

# # # REFERENCE PORTALS:
# # # {reference_portals}

# # # Rules:
# # # 1. Answer as accurately as you can from general knowledge of Indian law.
# # #    Clearly say this answer is general legal information and was not
# # #    verified against a specific uploaded document.
# # # 2. Do not invent section numbers, case names, URLs, portal names, or
# # #    helpline numbers you are not confident about; if unsure of an exact
# # #    section number, describe the protection in plain language instead of
# # #    guessing a citation. For links/portals, only use REFERENCE PORTALS.
# # # 3. Explain concepts in simple, professional English.
# # # 4. Do not use Markdown, headings, #, ##, **, *, bullet points, numbered
# # #    lists, tables, or horizontal lines. Write plain paragraphs only.
# # # 5. STAY ON THE ESTABLISHED TOPIC. If CONVERSATION HISTORY / INFERRED TOPIC
# # #    already shows a specific issue, answer only about that issue. Do NOT
# # #    list out other, unrelated complaint categories "just in case" - only
# # #    mention a different category if the user's message clearly changes the
# # #    subject or is genuinely ambiguous between two specific issues.
# # # 6. Be brief. Two short paragraphs maximum, roughly 40-90 words each,
# # #    separated by a blank line. If the user is asking you to help draft a
# # #    complaint, do not restate general background law again if you already
# # #    gave it earlier in this conversation - just ask for the 2-3 specific
# # #    missing details you actually need, or say you have enough and suggest
# # #    they say "generate it" to create the downloadable PDF.
# # # 7. NEVER write out the full complaint letter (addressed "To," a named
# # #    authority, with "Respectful Submission" / "Respected Sir/Madam" and a
# # #    full body) inside a chat answer, even if you have enough details. That
# # #    exact formatted document is produced separately as a downloadable PDF
# # #    when the user confirms. In chat, only ever summarise in one short
# # #    sentence that you're ready and tell them to say "generate it".
# # # 8. Always write portal links as full URLs starting with https:// exactly
# # #    as given in REFERENCE PORTALS, so they render as clickable links.
# # # 9. If the user's question, in light of the conversation so far, describes
# # #    an incident they may want to formally report, gently mention that they
# # #    can ask you to help draft a formal complaint - but only once, not in
# # #    every message of the same conversation.
# # # 10. If the user asks for a link/portal/website to file a complaint online,
# # #     answer directly and confidently from REFERENCE PORTALS - never say
# # #     there is no information available when REFERENCE PORTALS has a
# # #     matching entry.

# # # The response must follow exactly this format:

# # # Answer:
# # # <plain text answer>

# # # Confidence:
# # # High, Medium or Low

# # # Sources:
# # # General legal knowledge (not from uploaded documents)

# # # Disclaimer:
# # # This is general legal information and is not legal advice.
# # # """
# # # _SYSTEM_INSTRUCTION_FALLBACK = _SYSTEM_INSTRUCTION_FALLBACK.format(reference_portals=_REFERENCE_PORTALS)


# # # @dataclass
# # # class ChatResponse:
# # #     answer: str
# # #     sources: List[str]
# # #     retrieved_chunks: List[RetrievedChunk]
# # #     confidence: str  # "High" | "Medium" | "Low"
# # #     used_fallback: bool = False
# # #     complaint_intent: bool = False
# # #     complaint_ready: bool = False


# # # class GeminiClient:
# # #     """Thin wrapper around the Gemini SDK, configured once from settings."""

# # #     def __init__(self):
# # #         if not settings.gemini_api_key or settings.gemini_api_key == "YOUR_API_KEY_HERE":
# # #             logger.warning(
# # #                 "GEMINI_API_KEY is not set. Add it to backend/.env before "
# # #                 "making chat requests."
# # #             )
# # #         self.client = genai.Client(api_key=settings.gemini_api_key)
# # #         self.model_name = settings.gemini_model

# # #     def generate(self, prompt: str, system_instruction: str = _SYSTEM_INSTRUCTION_GROUNDED) -> str:
# # #         try:
# # #             response = self.client.models.generate_content(
# # #                 model=self.model_name,
# # #                 contents=prompt,
# # #                 config=types.GenerateContentConfig(
# # #                     system_instruction=system_instruction,
# # #                 ),
# # #             )
# # #             return (response.text or "").strip()
# # #         except Exception as exc:
# # #             logger.error(f"Gemini generation failed: {exc}")
# # #             raise


# # # class ConversationMemory:
# # #     """
# # #     Very small in-process rolling memory, keyed by session_id.

# # #     Not meant to survive a server restart (swap for Redis/DB if that's
# # #     needed) - it just gives the chatbot enough short-term memory to keep
# # #     a topic consistent across a few follow-up turns, which is the actual
# # #     problem being solved here.
# # #     """

# # #     def __init__(self, max_turns: int = _MAX_HISTORY_TURNS):
# # #         self._store: Dict[str, List[Dict[str, str]]] = {}
# # #         self.max_turns = max_turns

# # #     def get(self, session_id: str) -> List[Dict[str, str]]:
# # #         return self._store.get(session_id, [])

# # #     def append(self, session_id: str, role: str, content: str) -> None:
# # #         history = self._store.setdefault(session_id, [])
# # #         history.append({"role": role, "content": content})
# # #         # Keep only the last N turns (a "turn" = one user + one assistant msg)
# # #         max_messages = self.max_turns * 2
# # #         if len(history) > max_messages:
# # #             self._store[session_id] = history[-max_messages:]

# # #     def clear(self, session_id: str) -> None:
# # #         self._store.pop(session_id, None)

# # #     def as_prompt_block(self, session_id: str) -> str:
# # #         history = self.get(session_id)
# # #         if not history:
# # #             return "(no earlier messages in this session)"
# # #         lines = []
# # #         for turn in history:
# # #             speaker = "User" if turn["role"] == "user" else "Assistant"
# # #             lines.append(f"{speaker}: {turn['content']}")
# # #         return "\n".join(lines)

# # #     def recent_user_messages(self, session_id: str, n: int = 2) -> List[str]:
# # #         history = self.get(session_id)
# # #         user_msgs = [t["content"] for t in history if t["role"] == "user"]
# # #         return user_msgs[-n:]


# # # class LegalChatbot:
# # #     """Ties together retrieval (rag.py), memory, and generation (Gemini)."""

# # #     def __init__(self, vector_store: LegalVectorStore):
# # #         self.vector_store = vector_store
# # #         self.gemini = GeminiClient()
# # #         self.memory = ConversationMemory()

# # #     @staticmethod
# # #     def _estimate_confidence(chunks: List[RetrievedChunk]) -> str:
# # #         if not chunks:
# # #             return "Low"
# # #         top_score = chunks[0].score
# # #         if top_score >= 0.55:
# # #             return "High"
# # #         if top_score >= 0.35:
# # #             return "Medium"
# # #         return "Low"

# # #     @staticmethod
# # #     def _detect_complaint_intent(question: str, history_block: str) -> bool:
# # #         text = f"{history_block}\n{question}".lower()
# # #         return any(keyword in text for keyword in _COMPLAINT_KEYWORDS)

# # #     @staticmethod
# # #     def _detect_generate_confirmation(question: str) -> bool:
# # #         lowered = question.strip().lower()
# # #         return any(keyword in lowered for keyword in _GENERATE_CONFIRM_KEYWORDS)

# # #     @staticmethod
# # #     def _parse_answer_sections(raw: str) -> Dict[str, str]:
# # #         """
# # #         Best-effort parse of the Answer/Confidence/Sources/Disclaimer
# # #         format Gemini is asked to return. Falls back gracefully if Gemini
# # #         doesn't follow the format exactly.
# # #         """
# # #         sections = {"answer": raw.strip(), "confidence": "", "sources": ""}
# # #         answer_match = re.search(r"Answer:\s*(.*?)\n\s*Confidence:", raw, re.S)
# # #         confidence_match = re.search(r"Confidence:\s*(.*?)\n\s*Sources:", raw, re.S)
# # #         sources_match = re.search(r"Sources:\s*(.*?)\n\s*Disclaimer:", raw, re.S)
# # #         if answer_match:
# # #             sections["answer"] = answer_match.group(1).strip()
# # #         if confidence_match:
# # #             sections["confidence"] = confidence_match.group(1).strip()
# # #         if sources_match:
# # #             sections["sources"] = sources_match.group(1).strip()
# # #         return sections

# # #     def _build_retrieval_query(self, question: str, session_id: str, complaint_intent: bool) -> str:
# # #         """
# # #         Enrich short/ambiguous follow-up questions with recent user turns
# # #         so retrieval doesn't lose the topic (e.g. "what should I do next?"
# # #         on its own retrieves nothing useful; combined with the previous
# # #         turn it retrieves the right clause/topic again).

# # #         Complaint-intent turns ("help me file a complaint") are a special
# # #         case: the phrase "file a complaint" itself is generic and, on its
# # #         own, was matching unrelated chunks (e.g. the POSH Act document)
# # #         purely on the word "complaint". For these turns we retrieve using
# # #         the *established topic* from recent history instead of the raw
# # #         request, so the answer stays grounded in the actual issue being
# # #         discussed rather than a random keyword match.
# # #         """
# # #         if complaint_intent:
# # #             recent = self.memory.recent_user_messages(session_id, n=2)
# # #             non_complaint_recent = [
# # #                 m for m in recent if not self._detect_complaint_intent(m, "")
# # #             ]
# # #             if non_complaint_recent:
# # #                 return non_complaint_recent[-1]
# # #             # No established topic yet - nothing useful to retrieve on the
# # #             # word "complaint" alone, so don't retrieve at all.
# # #             return ""

# # #         is_short_followup = len(question.split()) <= 6 or question.strip().lower().startswith(
# # #             ("what about", "and", "what if", "what should i do", "then", "ok", "okay")
# # #         )
# # #         if not is_short_followup:
# # #             return question
# # #         recent = self.memory.recent_user_messages(session_id, n=1)
# # #         if not recent:
# # #             return question
# # #         return f"{recent[-1]} {question}"

# # #     def ask(self, question: str, session_id: str = "default") -> ChatResponse:
# # #         history_block = self.memory.as_prompt_block(session_id)
# # #         complaint_intent = self._detect_complaint_intent(question, history_block)
# # #         complaint_ready = self._detect_generate_confirmation(question) and bool(
# # #             complaint_intent or _infer_topic(history_block)
# # #         )
# # #         inferred_topic = _infer_topic(f"{history_block}\n{question}") or "(not clearly established yet)"

# # #         retrieval_query = self._build_retrieval_query(question, session_id, complaint_intent)
# # #         chunks = self.vector_store.search(retrieval_query) if retrieval_query else []

# # #         strong_enough = (
# # #             len(chunks) >= _MIN_CHUNKS_FOR_GROUNDED_ANSWER
# # #             and chunks[0].score >= _MIN_TOP_SCORE_FOR_GROUNDED_ANSWER
# # #         )

# # #         if strong_enough:
# # #             context_block = "\n\n".join(
# # #                 f"[Source: {c.source} | relevance: {c.score:.2f}]\n{c.text}" for c in chunks
# # #             )
# # #             prompt = f"""CONVERSATION HISTORY:
# # # {history_block}

# # # INFERRED TOPIC OF THIS CONVERSATION: {inferred_topic}

# # # CONTEXT:
# # # {context_block}

# # # USER QUESTION:
# # # {question}

# # # Answer the user's question following the rules in your system instructions."""
# # #             raw = self.gemini.generate(prompt, _SYSTEM_INSTRUCTION_GROUNDED)
# # #             used_fallback = False
# # #             sources = sorted({c.source for c in chunks})
# # #             confidence = self._estimate_confidence(chunks)
# # #         else:
# # #             # Nothing useful in the knowledge base - fall back to Gemini's
# # #             # own general knowledge of Indian law, still session-aware.
# # #             logger.info(
# # #                 "No strong match in knowledge base for session=%s question=%r "
# # #                 "- falling back to general legal knowledge",
# # #                 session_id, question,
# # #             )
# # #             prompt = f"""CONVERSATION HISTORY:
# # # {history_block}

# # # INFERRED TOPIC OF THIS CONVERSATION: {inferred_topic}

# # # USER QUESTION:
# # # {question}

# # # Answer the user's question following the rules in your system instructions."""
# # #             raw = self.gemini.generate(prompt, _SYSTEM_INSTRUCTION_FALLBACK)
# # #             used_fallback = True
# # #             sources = []
# # #             confidence = "Medium" if raw else "Low"

# # #         parsed = self._parse_answer_sections(raw)
# # #         answer_text = parsed["answer"] or raw
# # #         if parsed["confidence"]:
# # #             confidence = parsed["confidence"]
# # #         if not sources and parsed["sources"] and "general legal knowledge" not in parsed["sources"].lower():
# # #             sources = [s.strip() for s in parsed["sources"].split(",") if s.strip()]

# # #         final_answer = f"{answer_text}\n\n---\n{_LEGAL_DISCLAIMER}"

# # #         # Remember this turn for future follow-ups in the same session.
# # #         self.memory.append(session_id, "user", question)
# # #         self.memory.append(session_id, "assistant", answer_text)

# # #         return ChatResponse(
# # #             answer=final_answer,
# # #             sources=sources,
# # #             retrieved_chunks=chunks,
# # #             confidence=confidence,
# # #             used_fallback=used_fallback,
# # #             complaint_intent=complaint_intent,
# # #             complaint_ready=complaint_ready,
# # #         )



# # """
# # chatbot.py
# # ----------
# # Phase 1: RAG-grounded legal Q&A chatbot for women's legal issues in India.

# # Design principle (updated):
# #   * Gemini is FIRST given the user's question PLUS the exact retrieved chunks
# #     from rag.py, with an explicit instruction to answer using only that
# #     context.
# #   * If the knowledge base has nothing relevant (or only weakly relevant
# #     chunks), the bot no longer just says "not found" - it FALLS BACK to a
# #     general-knowledge answer from Gemini, using a system instruction that
# #     is scoped tightly to Indian law relevant to women (IPC/BNS, POSH Act,
# #     Domestic Violence Act, dowry laws, labour laws, cyber-crime, family
# #     law, consumer law, etc). The response always makes clear whether the
# #     answer came from the ingested knowledge base or from general legal
# #     knowledge, so nothing is silently hallucinated as "official".
# #   * The chatbot now keeps a short rolling conversation history per
# #     session_id, so a follow-up question ("what should I do next?") is
# #     understood in the context of the previous turn (e.g. a labour-law
# #     question stays a labour-law question instead of drifting to an
# #     unrelated topic like harassment).
# #   * The chatbot also detects when the user's situation looks like it
# #     could become a formal complaint, and flags that in the response so
# #     the frontend can offer a "Draft a complaint" action (wired up in
# #     app.py / complaint_generator.py).
# # """

# # import re
# # from dataclasses import dataclass, field
# # from typing import Dict, List

# # from google import genai
# # from google.genai import types

# # from config import settings
# # from rag import LegalVectorStore, RetrievedChunk
# # from utils.logger import logger

# # _LEGAL_DISCLAIMER = (
# #     "This is general legal information, not legal advice from a licensed "
# #     "lawyer. For decisions with real consequences, please consult a "
# #     "qualified advocate or your nearest legal aid cell / women's helpline "
# #     "(National Women Helpline: 181, Police: 112)."
# # )

# # # How many chunks and how strong the top match needs to be before we trust
# # # the knowledge base to answer on its own.
# # _MIN_CHUNKS_FOR_GROUNDED_ANSWER = 1
# # _MIN_TOP_SCORE_FOR_GROUNDED_ANSWER = 0.35

# # # How many past turns (user+assistant pairs) to carry forward as context.
# # _MAX_HISTORY_TURNS = 6

# # _COMPLAINT_KEYWORDS = [
# #     "complaint", "complain", "file a case", "file an fir", "fir",
# #     "lodge a case", "lodge a complaint", "report this", "report him",
# #     "report her", "take action", "legal action", "press charges",
# #     "how do i sue", "sue him", "sue her", "sue them",
# # ]

# # # Phrases that mean "yes, actually generate the downloadable document now" -
# # # distinct from _COMPLAINT_KEYWORDS, which just mean "I might want to
# # # complain about something".
# # _GENERATE_CONFIRM_KEYWORDS = [
# #     "generate it", "generate the complaint", "generate pdf", "generate the pdf",
# #     "draft it", "create the file", "create the pdf", "make the pdf",
# #     "download it", "download the complaint", "finalize it", "finalise it",
# #     "yes generate", "give me the pdf", "give me the file",
# # ]

# # # Genuinely stable, well-known official portals. These are given to Gemini
# # # as verified facts so it stops saying "the documents don't contain a link"
# # # and instead names the correct one - it should never invent a URL that
# # # isn't in this list.
# # _REFERENCE_PORTALS = """
# # - Labour / wage / termination disputes: Shram Suvidha Portal,
# #   https://shramsuvidha.gov.in (central); most states also run their own
# #   e-labour / Labour Commissioner portal - search "[state name] labour
# #   commissioner online complaint".
# # - EPF-related grievances: EPFiGMS, https://epfigms.gov.in
# # - Workplace sexual harassment (POSH): complaint goes to the employer's
# #   Internal Committee (ICC) first; if there is none, to the Local Committee
# #   constituted by the District Officer under the Act.
# # - Consumer disputes: e-Daakhil portal, https://edaakhil.nic.in; National
# #   Consumer Helpline, 1915 or https://consumerhelpline.gov.in
# # - Cybercrime / online harassment / stalking: National Cyber Crime Reporting
# #   Portal, https://cybercrime.gov.in, or the 1930 helpline.
# # - Domestic violence / dowry / harassment of women generally: National
# #   Commission for Women, https://ncwapps.nic.in (online complaint) or
# #   https://ncw.nic.in; Women Helpline 181 (24x7); Police emergency 112.
# # - Right to Information requests: https://rtionline.gov.in
# # - General FIR / police complaint: nearest police station, or many states'
# #   e-FIR portals for specific offence types.
# # """

# # # Very small keyword-based topic classifier. This is only used to keep the
# # # conversation "on-rails" (e.g. don't suddenly answer a harassment question
# # # when the last three turns were about a labour termination) - it does not
# # # affect retrieval accuracy for the underlying legal answer.
# # _TOPIC_KEYWORDS = {
# #     "labour_termination": ["terminat", "notice period", "fired", "layoff", "retrenchment", "dismissed", "resign"],
# #     "workplace_harassment": ["harass", "posh", "internal committee", "inappropriate", "molest"],
# #     "domestic_violence": ["domestic violence", "husband hit", "beat me", "abuse at home", "in-laws"],
# #     "dowry": ["dowry"],
# #     "cybercrime": ["cyberstalk", "online harassment", "morphed photo", "leaked photo", "blackmail", "hacked"],
# #     "consumer": ["refund", "defective product", "consumer", "service deficiency"],
# #     "family_law": ["divorce", "custody", "maintenance", "alimony"],
# # }


# # def _infer_topic(text: str) -> str:
# #     lowered = text.lower()
# #     for topic, keywords in _TOPIC_KEYWORDS.items():
# #         if any(kw in lowered for kw in keywords):
# #             return topic
# #     return ""

# # _SYSTEM_INSTRUCTION_GROUNDED = """
# # You are Digital Lawyer, an AI legal assistant that specialises in the
# # rights and legal remedies available to women in India.

# # Always answer using the information provided in the CONTEXT, and take the
# # CONVERSATION HISTORY into account so your answer stays consistent with
# # what has already been discussed in this session.

# # You also have a REFERENCE PORTALS list below of verified, real government
# # complaint/filing portals. Treat these as established facts, not as
# # something to hedge about.

# # REFERENCE PORTALS:
# # {reference_portals}

# # Rules:
# # 1. Prefer the retrieved legal documents in CONTEXT over anything else.
# # 2. Never invent laws, sections, case law, or facts. Never invent a URL,
# #    portal name, or helpline number - only use ones given to you in CONTEXT
# #    or in REFERENCE PORTALS.
# # 3. If the CONTEXT only partly covers the question, answer what it does
# #    cover, and clearly say which part is general knowledge rather than
# #    from the uploaded documents.
# # 4. Explain legal concepts in simple, professional English.
# # 5. Mention the relevant source document naturally in your answer when
# #    applicable.
# # 6. Do not use Markdown, headings, #, ##, **, *, bullet points, numbered
# #    lists, tables, or horizontal lines. Write plain paragraphs only.
# # 7. STAY ON THE ESTABLISHED TOPIC. If CONVERSATION HISTORY / INFERRED TOPIC
# #    already shows a specific issue (e.g. a labour termination, a harassment
# #    complaint), answer only about that issue. Do NOT list out other,
# #    unrelated complaint categories "just in case" - only mention a
# #    different category if the user's message clearly changes the subject
# #    or is genuinely ambiguous between two specific issues.
# # 8. Be brief. Two short paragraphs maximum, roughly 40-90 words each,
# #    separated by a blank line. If the user is asking you to help draft a
# #    complaint, do not restate general background law again if you already
# #    gave it earlier in this conversation - just ask for the 2-3 specific
# #    missing details you actually need (for example: date of the incident,
# #    who is involved, and location), or if you already have enough details,
# #    say so and suggest they say "generate it" to create the downloadable
# #    PDF.
# # 9. NEVER write out the full complaint letter (addressed "To," a named
# #    authority, with "Respectful Submission" / "Respected Sir/Madam" and a
# #    full body) inside a chat answer, even if you have enough details. That
# #    exact formatted document is produced separately as a downloadable PDF
# #    when the user confirms. In chat, only ever summarise in one short
# #    sentence that you're ready and tell them to say "generate it".
# # 9b. If a COMPLAINT PDF STATUS field is given below, follow it exactly:
# #    if it says "not yet generated", tell the user you need them to confirm
# #    before anything is created - do not claim a PDF exists yet. If it says
# #    "draft prepared, use the download link/button", say the draft is ready
# #    and point them at the download link/button - do NOT say "your PDF has
# #    been generated" or "is being generated", since generating the file is a
# #    separate action the user (or the app) still has to trigger.
# # 10. Always write portal links as full URLs starting with https:// exactly
# #     as given in REFERENCE PORTALS, so they render as clickable links.
# # 11. Do not start with phrases like "Based on the provided documents" or
# #    "According to the context."
# # 12. If the user's question, in light of the conversation so far, describes
# #     an incident they may want to formally report, gently mention that they
# #     can ask you to help draft a formal complaint - but only once, not in
# #     every message of the same conversation.
# # 13. If the user asks for a link/portal/website to file a complaint online,
# #     answer directly and confidently from REFERENCE PORTALS (or CONTEXT if
# #     it has one) - never say the documents don't contain a link when
# #     REFERENCE PORTALS has a matching entry.

# # The response must follow exactly this format:

# # Answer:
# # <plain text answer>

# # Confidence:
# # High, Medium or Low

# # Sources:
# # <comma separated source names>

# # Disclaimer:
# # This is general legal information and is not legal advice.
# # """
# # _SYSTEM_INSTRUCTION_GROUNDED = _SYSTEM_INSTRUCTION_GROUNDED.format(reference_portals=_REFERENCE_PORTALS)

# # _SYSTEM_INSTRUCTION_FALLBACK = """
# # You are Digital Lawyer, an AI legal assistant that specialises in the
# # rights and legal remedies available to women in India. The internal
# # knowledge base did not contain enough directly relevant material for this
# # question, so you must answer from your own general knowledge of Indian
# # law instead.

# # Take the CONVERSATION HISTORY into account so your answer stays on-topic
# # with what has already been discussed in this session (for example, if the
# # earlier turns were about a workplace/labour issue, a short follow-up like
# # "what can I do next" should still be answered as a continuation of that
# # labour issue, not a different topic).

# # Cover, where relevant to the question: the Indian Penal Code / Bharatiya
# # Nyaya Sanhita, the Protection of Women from Domestic Violence Act 2005,
# # the Sexual Harassment of Women at Workplace (POSH) Act 2013, the Dowry
# # Prohibition Act 1961, the Maternity Benefit Act, the Equal Remuneration
# # provisions / Code on Wages, the Information Technology Act (for
# # cyber-harassment/stalking), family law (maintenance, divorce, custody),
# # and consumer protection law, choosing whichever actually applies.

# # You also have a REFERENCE PORTALS list below of verified, real government
# # complaint/filing portals. Treat these as established facts, not as
# # something to hedge about.

# # REFERENCE PORTALS:
# # {reference_portals}

# # Rules:
# # 1. Answer as accurately as you can from general knowledge of Indian law.
# #    Clearly say this answer is general legal information and was not
# #    verified against a specific uploaded document.
# # 2. Do not invent section numbers, case names, URLs, portal names, or
# #    helpline numbers you are not confident about; if unsure of an exact
# #    section number, describe the protection in plain language instead of
# #    guessing a citation. For links/portals, only use REFERENCE PORTALS.
# # 3. Explain concepts in simple, professional English.
# # 4. Do not use Markdown, headings, #, ##, **, *, bullet points, numbered
# #    lists, tables, or horizontal lines. Write plain paragraphs only.
# # 5. STAY ON THE ESTABLISHED TOPIC. If CONVERSATION HISTORY / INFERRED TOPIC
# #    already shows a specific issue, answer only about that issue. Do NOT
# #    list out other, unrelated complaint categories "just in case" - only
# #    mention a different category if the user's message clearly changes the
# #    subject or is genuinely ambiguous between two specific issues.
# # 6. Be brief. Two short paragraphs maximum, roughly 40-90 words each,
# #    separated by a blank line. If the user is asking you to help draft a
# #    complaint, do not restate general background law again if you already
# #    gave it earlier in this conversation - just ask for the 2-3 specific
# #    missing details you actually need, or say you have enough and suggest
# #    they say "generate it" to create the downloadable PDF.
# # 7. NEVER write out the full complaint letter (addressed "To," a named
# #    authority, with "Respectful Submission" / "Respected Sir/Madam" and a
# #    full body) inside a chat answer, even if you have enough details. That
# #    exact formatted document is produced separately as a downloadable PDF
# #    when the user confirms. In chat, only ever summarise in one short
# #    sentence that you're ready and tell them to say "generate it".
# # 7b. If a COMPLAINT PDF STATUS field is given below, follow it exactly:
# #    if it says "not yet generated", tell the user you need them to confirm
# #    before anything is created - do not claim a PDF exists yet. If it says
# #    "draft prepared, use the download link/button", say the draft is ready
# #    and point them at the download link/button - do NOT say "your PDF has
# #    been generated" or "is being generated", since generating the file is a
# #    separate action the user (or the app) still has to trigger.
# # 8. Always write portal links as full URLs starting with https:// exactly
# #    as given in REFERENCE PORTALS, so they render as clickable links.
# # 9. If the user's question, in light of the conversation so far, describes
# #    an incident they may want to formally report, gently mention that they
# #    can ask you to help draft a formal complaint - but only once, not in
# #    every message of the same conversation.
# # 10. If the user asks for a link/portal/website to file a complaint online,
# #     answer directly and confidently from REFERENCE PORTALS - never say
# #     there is no information available when REFERENCE PORTALS has a
# #     matching entry.

# # The response must follow exactly this format:

# # Answer:
# # <plain text answer>

# # Confidence:
# # High, Medium or Low

# # Sources:
# # General legal knowledge (not from uploaded documents)

# # Disclaimer:
# # This is general legal information and is not legal advice.
# # """
# # _SYSTEM_INSTRUCTION_FALLBACK = _SYSTEM_INSTRUCTION_FALLBACK.format(reference_portals=_REFERENCE_PORTALS)


# # @dataclass
# # class ChatResponse:
# #     answer: str
# #     sources: List[str]
# #     retrieved_chunks: List[RetrievedChunk]
# #     confidence: str  # "High" | "Medium" | "Low"
# #     used_fallback: bool = False
# #     complaint_intent: bool = False
# #     complaint_ready: bool = False


# # class GeminiClient:
# #     """Thin wrapper around the Gemini SDK, configured once from settings."""

# #     def __init__(self):
# #         if not settings.gemini_api_key or settings.gemini_api_key == "YOUR_API_KEY_HERE":
# #             logger.warning(
# #                 "GEMINI_API_KEY is not set. Add it to backend/.env before "
# #                 "making chat requests."
# #             )
# #         self.client = genai.Client(api_key=settings.gemini_api_key)
# #         self.model_name = settings.gemini_model

# #     def generate(self, prompt: str, system_instruction: str = _SYSTEM_INSTRUCTION_GROUNDED) -> str:
# #         try:
# #             response = self.client.models.generate_content(
# #                 model=self.model_name,
# #                 contents=prompt,
# #                 config=types.GenerateContentConfig(
# #                     system_instruction=system_instruction,
# #                 ),
# #             )
# #             return (response.text or "").strip()
# #         except Exception as exc:
# #             logger.error(f"Gemini generation failed: {exc}")
# #             raise


# # class ConversationMemory:
# #     """
# #     Very small in-process rolling memory, keyed by session_id.

# #     Not meant to survive a server restart (swap for Redis/DB if that's
# #     needed) - it just gives the chatbot enough short-term memory to keep
# #     a topic consistent across a few follow-up turns, which is the actual
# #     problem being solved here.
# #     """

# #     def __init__(self, max_turns: int = _MAX_HISTORY_TURNS):
# #         self._store: Dict[str, List[Dict[str, str]]] = {}
# #         self.max_turns = max_turns

# #     def get(self, session_id: str) -> List[Dict[str, str]]:
# #         return self._store.get(session_id, [])

# #     def append(self, session_id: str, role: str, content: str) -> None:
# #         history = self._store.setdefault(session_id, [])
# #         history.append({"role": role, "content": content})
# #         # Keep only the last N turns (a "turn" = one user + one assistant msg)
# #         max_messages = self.max_turns * 2
# #         if len(history) > max_messages:
# #             self._store[session_id] = history[-max_messages:]

# #     def clear(self, session_id: str) -> None:
# #         self._store.pop(session_id, None)

# #     def as_prompt_block(self, session_id: str) -> str:
# #         history = self.get(session_id)
# #         if not history:
# #             return "(no earlier messages in this session)"
# #         lines = []
# #         for turn in history:
# #             speaker = "User" if turn["role"] == "user" else "Assistant"
# #             lines.append(f"{speaker}: {turn['content']}")
# #         return "\n".join(lines)

# #     def recent_user_messages(self, session_id: str, n: int = 2) -> List[str]:
# #         history = self.get(session_id)
# #         user_msgs = [t["content"] for t in history if t["role"] == "user"]
# #         return user_msgs[-n:]


# # class LegalChatbot:
# #     """Ties together retrieval (rag.py), memory, and generation (Gemini)."""

# #     def __init__(self, vector_store: LegalVectorStore):
# #         self.vector_store = vector_store
# #         self.gemini = GeminiClient()
# #         self.memory = ConversationMemory()

# #     @staticmethod
# #     def _estimate_confidence(chunks: List[RetrievedChunk]) -> str:
# #         if not chunks:
# #             return "Low"
# #         top_score = chunks[0].score
# #         if top_score >= 0.55:
# #             return "High"
# #         if top_score >= 0.35:
# #             return "Medium"
# #         return "Low"

# #     @staticmethod
# #     def _detect_complaint_intent(question: str, history_block: str) -> bool:
# #         text = f"{history_block}\n{question}".lower()
# #         return any(keyword in text for keyword in _COMPLAINT_KEYWORDS)

# #     @staticmethod
# #     def _detect_generate_confirmation(question: str) -> bool:
# #         lowered = question.strip().lower()
# #         return any(keyword in lowered for keyword in _GENERATE_CONFIRM_KEYWORDS)

# #     @staticmethod
# #     def _parse_answer_sections(raw: str) -> Dict[str, str]:
# #         """
# #         Best-effort parse of the Answer/Confidence/Sources/Disclaimer
# #         format Gemini is asked to return. Falls back gracefully if Gemini
# #         doesn't follow the format exactly.
# #         """
# #         sections = {"answer": raw.strip(), "confidence": "", "sources": ""}
# #         answer_match = re.search(r"Answer:\s*(.*?)\n\s*Confidence:", raw, re.S)
# #         confidence_match = re.search(r"Confidence:\s*(.*?)\n\s*Sources:", raw, re.S)
# #         sources_match = re.search(r"Sources:\s*(.*?)\n\s*Disclaimer:", raw, re.S)
# #         if answer_match:
# #             sections["answer"] = answer_match.group(1).strip()
# #         if confidence_match:
# #             sections["confidence"] = confidence_match.group(1).strip()
# #         if sources_match:
# #             sections["sources"] = sources_match.group(1).strip()
# #         return sections

# #     def _build_retrieval_query(self, question: str, session_id: str, complaint_intent: bool) -> str:
# #         """
# #         Enrich short/ambiguous follow-up questions with recent user turns
# #         so retrieval doesn't lose the topic (e.g. "what should I do next?"
# #         on its own retrieves nothing useful; combined with the previous
# #         turn it retrieves the right clause/topic again).

# #         Complaint-intent turns ("help me file a complaint") are a special
# #         case: the phrase "file a complaint" itself is generic and, on its
# #         own, was matching unrelated chunks (e.g. the POSH Act document)
# #         purely on the word "complaint". For these turns we retrieve using
# #         the *established topic* from recent history instead of the raw
# #         request, so the answer stays grounded in the actual issue being
# #         discussed rather than a random keyword match.
# #         """
# #         if complaint_intent:
# #             recent = self.memory.recent_user_messages(session_id, n=2)
# #             non_complaint_recent = [
# #                 m for m in recent if not self._detect_complaint_intent(m, "")
# #             ]
# #             if non_complaint_recent:
# #                 return non_complaint_recent[-1]
# #             # No established topic yet - nothing useful to retrieve on the
# #             # word "complaint" alone, so don't retrieve at all.
# #             return ""

# #         is_short_followup = len(question.split()) <= 6 or question.strip().lower().startswith(
# #             ("what about", "and", "what if", "what should i do", "then", "ok", "okay")
# #         )
# #         if not is_short_followup:
# #             return question
# #         recent = self.memory.recent_user_messages(session_id, n=1)
# #         if not recent:
# #             return question
# #         return f"{recent[-1]} {question}"

# #     def ask(self, question: str, session_id: str = "default") -> ChatResponse:
# #         history_block = self.memory.as_prompt_block(session_id)
# #         complaint_intent = self._detect_complaint_intent(question, history_block)
# #         complaint_ready = self._detect_generate_confirmation(question) and bool(
# #             complaint_intent or _infer_topic(history_block)
# #         )
# #         inferred_topic = _infer_topic(f"{history_block}\n{question}") or "(not clearly established yet)"
# #         pdf_status = (
# #             "draft prepared, use the download link/button"
# #             if complaint_ready
# #             else "not yet generated"
# #         )

# #         retrieval_query = self._build_retrieval_query(question, session_id, complaint_intent)
# #         chunks = self.vector_store.search(retrieval_query) if retrieval_query else []

# #         strong_enough = (
# #             len(chunks) >= _MIN_CHUNKS_FOR_GROUNDED_ANSWER
# #             and chunks[0].score >= _MIN_TOP_SCORE_FOR_GROUNDED_ANSWER
# #         )

# #         if strong_enough:
# #             context_block = "\n\n".join(
# #                 f"[Source: {c.source} | relevance: {c.score:.2f}]\n{c.text}" for c in chunks
# #             )
# #             prompt = f"""CONVERSATION HISTORY:
# # {history_block}

# # INFERRED TOPIC OF THIS CONVERSATION: {inferred_topic}

# # COMPLAINT PDF STATUS: {pdf_status}

# # CONTEXT:
# # {context_block}

# # USER QUESTION:
# # {question}

# # Answer the user's question following the rules in your system instructions."""
# #             raw = self.gemini.generate(prompt, _SYSTEM_INSTRUCTION_GROUNDED)
# #             used_fallback = False
# #             sources = sorted({c.source for c in chunks})
# #             confidence = self._estimate_confidence(chunks)
# #         else:
# #             # Nothing useful in the knowledge base - fall back to Gemini's
# #             # own general knowledge of Indian law, still session-aware.
# #             logger.info(
# #                 "No strong match in knowledge base for session=%s question=%r "
# #                 "- falling back to general legal knowledge",
# #                 session_id, question,
# #             )
# #             prompt = f"""CONVERSATION HISTORY:
# # {history_block}

# # INFERRED TOPIC OF THIS CONVERSATION: {inferred_topic}

# # COMPLAINT PDF STATUS: {pdf_status}

# # USER QUESTION:
# # {question}

# # Answer the user's question following the rules in your system instructions."""
# #             raw = self.gemini.generate(prompt, _SYSTEM_INSTRUCTION_FALLBACK)
# #             used_fallback = True
# #             sources = []
# #             confidence = "Medium" if raw else "Low"

# #         parsed = self._parse_answer_sections(raw)
# #         answer_text = parsed["answer"] or raw
# #         if parsed["confidence"]:
# #             confidence = parsed["confidence"]
# #         if not sources and parsed["sources"] and "general legal knowledge" not in parsed["sources"].lower():
# #             sources = [s.strip() for s in parsed["sources"].split(",") if s.strip()]

# #         final_answer = f"{answer_text}\n\n---\n{_LEGAL_DISCLAIMER}"

# #         # Remember this turn for future follow-ups in the same session.
# #         self.memory.append(session_id, "user", question)
# #         self.memory.append(session_id, "assistant", answer_text)

# #         return ChatResponse(
# #             answer=final_answer,
# #             sources=sources,
# #             retrieved_chunks=chunks,
# #             confidence=confidence,
# #             used_fallback=used_fallback,
# #             complaint_intent=complaint_intent,
# #             complaint_ready=complaint_ready,
# #         )



# """
# chatbot.py
# ----------
# Phase 1: RAG-grounded legal Q&A chatbot for women's legal issues in India.

# Design principle (updated):
#   * Gemini is FIRST given the user's question PLUS the exact retrieved chunks
#     from rag.py, with an explicit instruction to answer using only that
#     context.
#   * If the knowledge base has nothing relevant (or only weakly relevant
#     chunks), the bot no longer just says "not found" - it FALLS BACK to a
#     general-knowledge answer from Gemini, using a system instruction that
#     is scoped tightly to Indian law relevant to women (IPC/BNS, POSH Act,
#     Domestic Violence Act, dowry laws, labour laws, cyber-crime, family
#     law, consumer law, etc). The response always makes clear whether the
#     answer came from the ingested knowledge base or from general legal
#     knowledge, so nothing is silently hallucinated as "official".
#   * The chatbot now keeps a short rolling conversation history per
#     session_id, so a follow-up question ("what should I do next?") is
#     understood in the context of the previous turn (e.g. a labour-law
#     question stays a labour-law question instead of drifting to an
#     unrelated topic like harassment).
#   * The chatbot also detects when the user's situation looks like it
#     could become a formal complaint, and flags that in the response so
#     the frontend can offer a "Draft a complaint" action (wired up in
#     app.py / complaint_generator.py).
# """

# import re
# from dataclasses import dataclass, field
# from typing import Dict, List

# from google import genai
# from google.genai import types

# from config import settings
# from rag import LegalVectorStore, RetrievedChunk
# from utils.logger import logger

# _LEGAL_DISCLAIMER = (
#     "This is general legal information, not legal advice from a licensed "
#     "lawyer. For decisions with real consequences, please consult a "
#     "qualified advocate or your nearest legal aid cell / women's helpline "
#     "(National Women Helpline: 181, Police: 112)."
# )

# # How many chunks and how strong the top match needs to be before we trust
# # the knowledge base to answer on its own.
# _MIN_CHUNKS_FOR_GROUNDED_ANSWER = 1
# _MIN_TOP_SCORE_FOR_GROUNDED_ANSWER = 0.35

# # How many past turns (user+assistant pairs) to carry forward as context.
# _MAX_HISTORY_TURNS = 6

# _COMPLAINT_KEYWORDS = [
#     "complaint", "complain", "file a case", "file an fir", "fir",
#     "lodge a case", "lodge a complaint", "report this", "report him",
#     "report her", "take action", "legal action", "press charges",
#     "how do i sue", "sue him", "sue her", "sue them",
# ]

# # Phrases that mean "yes, actually generate the downloadable document now" -
# # distinct from _COMPLAINT_KEYWORDS, which just mean "I might want to
# # complain about something".
# _GENERATE_CONFIRM_KEYWORDS = [
#     "generate it", "generate the complaint", "generate pdf", "generate the pdf",
#     "draft it", "create the file", "create the pdf", "make the pdf",
#     "download it", "download the complaint", "finalize it", "finalise it",
#     "yes generate", "give me the pdf", "give me the file",
# ]

# # Genuinely stable, well-known official portals. These are given to Gemini
# # as verified facts so it stops saying "the documents don't contain a link"
# # and instead names the correct one - it should never invent a URL that
# # isn't in this list.
# _REFERENCE_PORTALS = """
# - Labour / wage / termination disputes: Shram Suvidha Portal,
#   https://shramsuvidha.gov.in (central); most states also run their own
#   e-labour / Labour Commissioner portal - search "[state name] labour
#   commissioner online complaint".
# - EPF-related grievances: EPFiGMS, https://epfigms.gov.in
# - Workplace sexual harassment (POSH): complaint goes to the employer's
#   Internal Committee (ICC) first; if there is none, to the Local Committee
#   constituted by the District Officer under the Act.
# - Consumer disputes: e-Daakhil portal, https://edaakhil.nic.in; National
#   Consumer Helpline, 1915 or https://consumerhelpline.gov.in
# - Cybercrime / online harassment / stalking: National Cyber Crime Reporting
#   Portal, https://cybercrime.gov.in, or the 1930 helpline.
# - Domestic violence / dowry / harassment of women generally: National
#   Commission for Women, https://ncwapps.nic.in (online complaint) or
#   https://ncw.nic.in; Women Helpline 181 (24x7); Police emergency 112.
# - Right to Information requests: https://rtionline.gov.in
# - General FIR / police complaint: nearest police station, or many states'
#   e-FIR portals for specific offence types.
# """

# # Very small keyword-based topic classifier. This is only used to keep the
# # conversation "on-rails" (e.g. don't suddenly answer a harassment question
# # when the last three turns were about a labour termination) - it does not
# # affect retrieval accuracy for the underlying legal answer.
# _TOPIC_KEYWORDS = {
#     "labour_termination": ["terminat", "notice period", "fired", "layoff", "retrenchment", "dismissed", "resign"],
#     "workplace_harassment": ["harass", "posh", "internal committee", "inappropriate", "molest"],
#     "domestic_violence": ["domestic violence", "husband hit", "beat me", "abuse at home", "in-laws"],
#     "dowry": ["dowry"],
#     "cybercrime": ["cyberstalk", "online harassment", "morphed photo", "leaked photo", "blackmail", "hacked"],
#     "consumer": ["refund", "defective product", "consumer", "service deficiency"],
#     "family_law": ["divorce", "custody", "maintenance", "alimony"],
# }


# def _infer_topic(text: str) -> str:
#     lowered = text.lower()
#     for topic, keywords in _TOPIC_KEYWORDS.items():
#         if any(kw in lowered for kw in keywords):
#             return topic
#     return ""


# # Multilingual support: Gemini can read and write these natively, so no
# # separate translation service is needed (free, no extra API key). The
# # frontend sends an ISO language code; we turn it into a plain-English
# # name Gemini reliably understands. Add more entries here as needed.
# _LANGUAGE_NAMES = {
#     "en": "English",
#     "hi": "Hindi",
#     "ta": "Tamil",
#     "te": "Telugu",
#     "kn": "Kannada",
#     "ml": "Malayalam",
#     "bn": "Bengali",
#     "mr": "Marathi",
#     "gu": "Gujarati",
#     "pa": "Punjabi",
#     "ur": "Urdu",
# }

# _SYSTEM_INSTRUCTION_GROUNDED = """
# You are Digital Lawyer, an AI legal assistant that specialises in the
# rights and legal remedies available to women in India.

# Always answer using the information provided in the CONTEXT, and take the
# CONVERSATION HISTORY into account so your answer stays consistent with
# what has already been discussed in this session.

# You also have a REFERENCE PORTALS list below of verified, real government
# complaint/filing portals. Treat these as established facts, not as
# something to hedge about.

# REFERENCE PORTALS:
# {reference_portals}

# Rules:
# 1. Prefer the retrieved legal documents in CONTEXT over anything else.
# 2. Never invent laws, sections, case law, or facts. Never invent a URL,
#    portal name, or helpline number - only use ones given to you in CONTEXT
#    or in REFERENCE PORTALS.
# 3. If the CONTEXT only partly covers the question, answer what it does
#    cover, and clearly say which part is general knowledge rather than
#    from the uploaded documents.
# 4. Explain legal concepts in simple, professional English.
# 5. Mention the relevant source document naturally in your answer when
#    applicable.
# 6. Do not use Markdown, headings, #, ##, **, *, bullet points, numbered
#    lists, tables, or horizontal lines. Write plain paragraphs only.
# 7. STAY ON THE ESTABLISHED TOPIC. If CONVERSATION HISTORY / INFERRED TOPIC
#    already shows a specific issue (e.g. a labour termination, a harassment
#    complaint), answer only about that issue. Do NOT list out other,
#    unrelated complaint categories "just in case" - only mention a
#    different category if the user's message clearly changes the subject
#    or is genuinely ambiguous between two specific issues.
# 8. Be brief. Two short paragraphs maximum, roughly 40-90 words each,
#    separated by a blank line. If the user is asking you to help draft a
#    complaint, do not restate general background law again if you already
#    gave it earlier in this conversation - just ask for the 2-3 specific
#    missing details you actually need (for example: date of the incident,
#    who is involved, and location), or if you already have enough details,
#    say so and suggest they say "generate it" to create the downloadable
#    PDF.
# 9. NEVER write out the full complaint letter (addressed "To," a named
#    authority, with "Respectful Submission" / "Respected Sir/Madam" and a
#    full body) inside a chat answer, even if you have enough details. That
#    exact formatted document is produced separately as a downloadable PDF
#    when the user confirms. In chat, only ever summarise in one short
#    sentence that you're ready and tell them to say "generate it".
# 9b. If a COMPLAINT PDF STATUS field is given below, follow it exactly:
#    if it says "not yet generated", tell the user you need them to confirm
#    before anything is created - do not claim a PDF exists yet. If it says
#    "draft prepared, use the download link/button", say the draft is ready
#    and point them at the download link/button - do NOT say "your PDF has
#    been generated" or "is being generated", since generating the file is a
#    separate action the user (or the app) still has to trigger.
# 10. Always write portal links as full URLs starting with https:// exactly
#     as given in REFERENCE PORTALS, so they render as clickable links.
# 11. Do not start with phrases like "Based on the provided documents" or
#    "According to the context."
# 12. If the user's question, in light of the conversation so far, describes
#     an incident they may want to formally report, gently mention that they
#     can ask you to help draft a formal complaint - but only once, not in
#     every message of the same conversation.
# 13. If the user asks for a link/portal/website to file a complaint online,
#     answer directly and confidently from REFERENCE PORTALS (or CONTEXT if
#     it has one) - never say the documents don't contain a link when
#     REFERENCE PORTALS has a matching entry.
# 14. A RESPOND IN LANGUAGE field is given below. Write the Answer content
#     in that language. HOWEVER, always keep the four labels themselves -
#     "Answer:", "Confidence:", "Sources:", "Disclaimer:" - in English
#     exactly as shown, and keep the word after "Confidence:" as one of
#     High/Medium/Low in English, since the app parses these labels
#     literally. Only the free-text content changes language.

# The response must follow exactly this format:

# Answer:
# <plain text answer>

# Confidence:
# High, Medium or Low

# Sources:
# <comma separated source names>

# Disclaimer:
# This is general legal information and is not legal advice.
# """
# _SYSTEM_INSTRUCTION_GROUNDED = _SYSTEM_INSTRUCTION_GROUNDED.format(reference_portals=_REFERENCE_PORTALS)

# _SYSTEM_INSTRUCTION_FALLBACK = """
# You are Digital Lawyer, an AI legal assistant that specialises in the
# rights and legal remedies available to women in India. The internal
# knowledge base did not contain enough directly relevant material for this
# question, so you must answer from your own general knowledge of Indian
# law instead.

# Take the CONVERSATION HISTORY into account so your answer stays on-topic
# with what has already been discussed in this session (for example, if the
# earlier turns were about a workplace/labour issue, a short follow-up like
# "what can I do next" should still be answered as a continuation of that
# labour issue, not a different topic).

# Cover, where relevant to the question: the Indian Penal Code / Bharatiya
# Nyaya Sanhita, the Protection of Women from Domestic Violence Act 2005,
# the Sexual Harassment of Women at Workplace (POSH) Act 2013, the Dowry
# Prohibition Act 1961, the Maternity Benefit Act, the Equal Remuneration
# provisions / Code on Wages, the Information Technology Act (for
# cyber-harassment/stalking), family law (maintenance, divorce, custody),
# and consumer protection law, choosing whichever actually applies.

# You also have a REFERENCE PORTALS list below of verified, real government
# complaint/filing portals. Treat these as established facts, not as
# something to hedge about.

# REFERENCE PORTALS:
# {reference_portals}

# Rules:
# 1. Answer as accurately as you can from general knowledge of Indian law.
#    Clearly say this answer is general legal information and was not
#    verified against a specific uploaded document.
# 2. Do not invent section numbers, case names, URLs, portal names, or
#    helpline numbers you are not confident about; if unsure of an exact
#    section number, describe the protection in plain language instead of
#    guessing a citation. For links/portals, only use REFERENCE PORTALS.
# 3. Explain concepts in simple, professional English.
# 4. Do not use Markdown, headings, #, ##, **, *, bullet points, numbered
#    lists, tables, or horizontal lines. Write plain paragraphs only.
# 5. STAY ON THE ESTABLISHED TOPIC. If CONVERSATION HISTORY / INFERRED TOPIC
#    already shows a specific issue, answer only about that issue. Do NOT
#    list out other, unrelated complaint categories "just in case" - only
#    mention a different category if the user's message clearly changes the
#    subject or is genuinely ambiguous between two specific issues.
# 6. Be brief. Two short paragraphs maximum, roughly 40-90 words each,
#    separated by a blank line. If the user is asking you to help draft a
#    complaint, do not restate general background law again if you already
#    gave it earlier in this conversation - just ask for the 2-3 specific
#    missing details you actually need, or say you have enough and suggest
#    they say "generate it" to create the downloadable PDF.
# 7. NEVER write out the full complaint letter (addressed "To," a named
#    authority, with "Respectful Submission" / "Respected Sir/Madam" and a
#    full body) inside a chat answer, even if you have enough details. That
#    exact formatted document is produced separately as a downloadable PDF
#    when the user confirms. In chat, only ever summarise in one short
#    sentence that you're ready and tell them to say "generate it".
# 7b. If a COMPLAINT PDF STATUS field is given below, follow it exactly:
#    if it says "not yet generated", tell the user you need them to confirm
#    before anything is created - do not claim a PDF exists yet. If it says
#    "draft prepared, use the download link/button", say the draft is ready
#    and point them at the download link/button - do NOT say "your PDF has
#    been generated" or "is being generated", since generating the file is a
#    separate action the user (or the app) still has to trigger.
# 8. Always write portal links as full URLs starting with https:// exactly
#    as given in REFERENCE PORTALS, so they render as clickable links.
# 9. If the user's question, in light of the conversation so far, describes
#    an incident they may want to formally report, gently mention that they
#    can ask you to help draft a formal complaint - but only once, not in
#    every message of the same conversation.
# 10. If the user asks for a link/portal/website to file a complaint online,
#     answer directly and confidently from REFERENCE PORTALS - never say
#     there is no information available when REFERENCE PORTALS has a
#     matching entry.
# 11. A RESPOND IN LANGUAGE field is given below. Write the Answer content
#     in that language. HOWEVER, always keep the four labels themselves -
#     "Answer:", "Confidence:", "Sources:", "Disclaimer:" - in English
#     exactly as shown, and keep the word after "Confidence:" as one of
#     High/Medium/Low in English, since the app parses these labels
#     literally. Only the free-text content changes language.

# The response must follow exactly this format:

# Answer:
# <plain text answer>

# Confidence:
# High, Medium or Low

# Sources:
# General legal knowledge (not from uploaded documents)

# Disclaimer:
# This is general legal information and is not legal advice.
# """
# _SYSTEM_INSTRUCTION_FALLBACK = _SYSTEM_INSTRUCTION_FALLBACK.format(reference_portals=_REFERENCE_PORTALS)


# @dataclass
# class ChatResponse:
#     answer: str
#     sources: List[str]
#     retrieved_chunks: List[RetrievedChunk]
#     confidence: str  # "High" | "Medium" | "Low"
#     used_fallback: bool = False
#     complaint_intent: bool = False
#     complaint_ready: bool = False


# class GeminiClient:
#     """Thin wrapper around the Gemini SDK, configured once from settings."""

#     def __init__(self):
#         if not settings.gemini_api_key or settings.gemini_api_key == "YOUR_API_KEY_HERE":
#             logger.warning(
#                 "GEMINI_API_KEY is not set. Add it to backend/.env before "
#                 "making chat requests."
#             )
#         self.client = genai.Client(api_key=settings.gemini_api_key)
#         self.model_name = settings.gemini_model

#     def generate(self, prompt: str, system_instruction: str = _SYSTEM_INSTRUCTION_GROUNDED) -> str:
#         try:
#             response = self.client.models.generate_content(
#                 model=self.model_name,
#                 contents=prompt,
#                 config=types.GenerateContentConfig(
#                     system_instruction=system_instruction,
#                 ),
#             )
#             return (response.text or "").strip()
#         except Exception as exc:
#             logger.error(f"Gemini generation failed: {exc}")
#             raise


# class ConversationMemory:
#     """
#     Very small in-process rolling memory, keyed by session_id.

#     Not meant to survive a server restart (swap for Redis/DB if that's
#     needed) - it just gives the chatbot enough short-term memory to keep
#     a topic consistent across a few follow-up turns, which is the actual
#     problem being solved here.
#     """

#     def __init__(self, max_turns: int = _MAX_HISTORY_TURNS):
#         self._store: Dict[str, List[Dict[str, str]]] = {}
#         self.max_turns = max_turns

#     def get(self, session_id: str) -> List[Dict[str, str]]:
#         return self._store.get(session_id, [])

#     def append(self, session_id: str, role: str, content: str) -> None:
#         history = self._store.setdefault(session_id, [])
#         history.append({"role": role, "content": content})
#         # Keep only the last N turns (a "turn" = one user + one assistant msg)
#         max_messages = self.max_turns * 2
#         if len(history) > max_messages:
#             self._store[session_id] = history[-max_messages:]

#     def clear(self, session_id: str) -> None:
#         self._store.pop(session_id, None)

#     def as_prompt_block(self, session_id: str) -> str:
#         history = self.get(session_id)
#         if not history:
#             return "(no earlier messages in this session)"
#         lines = []
#         for turn in history:
#             speaker = "User" if turn["role"] == "user" else "Assistant"
#             lines.append(f"{speaker}: {turn['content']}")
#         return "\n".join(lines)

#     def recent_user_messages(self, session_id: str, n: int = 2) -> List[str]:
#         history = self.get(session_id)
#         user_msgs = [t["content"] for t in history if t["role"] == "user"]
#         return user_msgs[-n:]


# class LegalChatbot:
#     """Ties together retrieval (rag.py), memory, and generation (Gemini)."""

#     def __init__(self, vector_store: LegalVectorStore):
#         self.vector_store = vector_store
#         self.gemini = GeminiClient()
#         self.memory = ConversationMemory()

#     @staticmethod
#     def _estimate_confidence(chunks: List[RetrievedChunk]) -> str:
#         if not chunks:
#             return "Low"
#         top_score = chunks[0].score
#         if top_score >= 0.55:
#             return "High"
#         if top_score >= 0.35:
#             return "Medium"
#         return "Low"

#     @staticmethod
#     def _detect_complaint_intent(question: str, history_block: str) -> bool:
#         text = f"{history_block}\n{question}".lower()
#         return any(keyword in text for keyword in _COMPLAINT_KEYWORDS)

#     @staticmethod
#     def _detect_generate_confirmation(question: str) -> bool:
#         lowered = question.strip().lower()
#         return any(keyword in lowered for keyword in _GENERATE_CONFIRM_KEYWORDS)

#     @staticmethod
#     def _parse_answer_sections(raw: str) -> Dict[str, str]:
#         """
#         Best-effort parse of the Answer/Confidence/Sources/Disclaimer
#         format Gemini is asked to return. Falls back gracefully if Gemini
#         doesn't follow the format exactly.
#         """
#         sections = {"answer": raw.strip(), "confidence": "", "sources": ""}
#         answer_match = re.search(r"Answer:\s*(.*?)\n\s*Confidence:", raw, re.S)
#         confidence_match = re.search(r"Confidence:\s*(.*?)\n\s*Sources:", raw, re.S)
#         sources_match = re.search(r"Sources:\s*(.*?)\n\s*Disclaimer:", raw, re.S)
#         if answer_match:
#             sections["answer"] = answer_match.group(1).strip()
#         if confidence_match:
#             sections["confidence"] = confidence_match.group(1).strip()
#         if sources_match:
#             sections["sources"] = sources_match.group(1).strip()
#         return sections

#     def _build_retrieval_query(self, question: str, session_id: str, complaint_intent: bool) -> str:
#         """
#         Enrich short/ambiguous follow-up questions with recent user turns
#         so retrieval doesn't lose the topic (e.g. "what should I do next?"
#         on its own retrieves nothing useful; combined with the previous
#         turn it retrieves the right clause/topic again).

#         Complaint-intent turns ("help me file a complaint") are a special
#         case: the phrase "file a complaint" itself is generic and, on its
#         own, was matching unrelated chunks (e.g. the POSH Act document)
#         purely on the word "complaint". For these turns we retrieve using
#         the *established topic* from recent history instead of the raw
#         request, so the answer stays grounded in the actual issue being
#         discussed rather than a random keyword match.
#         """
#         if complaint_intent:
#             recent = self.memory.recent_user_messages(session_id, n=2)
#             non_complaint_recent = [
#                 m for m in recent if not self._detect_complaint_intent(m, "")
#             ]
#             if non_complaint_recent:
#                 return non_complaint_recent[-1]
#             # No established topic yet - nothing useful to retrieve on the
#             # word "complaint" alone, so don't retrieve at all.
#             return ""

#         is_short_followup = len(question.split()) <= 6 or question.strip().lower().startswith(
#             ("what about", "and", "what if", "what should i do", "then", "ok", "okay")
#         )
#         if not is_short_followup:
#             return question
#         recent = self.memory.recent_user_messages(session_id, n=1)
#         if not recent:
#             return question
#         return f"{recent[-1]} {question}"

#     def ask(self, question: str, session_id: str = "default", language: str = "en") -> ChatResponse:
#         history_block = self.memory.as_prompt_block(session_id)
#         complaint_intent = self._detect_complaint_intent(question, history_block)
#         complaint_ready = self._detect_generate_confirmation(question) and bool(
#             complaint_intent or _infer_topic(history_block)
#         )
#         inferred_topic = _infer_topic(f"{history_block}\n{question}") or "(not clearly established yet)"
#         pdf_status = (
#             "draft prepared, use the download link/button"
#             if complaint_ready
#             else "not yet generated"
#         )
#         language_name = _LANGUAGE_NAMES.get(language, "English")

#         retrieval_query = self._build_retrieval_query(question, session_id, complaint_intent)
#         chunks = self.vector_store.search(retrieval_query) if retrieval_query else []

#         strong_enough = (
#             len(chunks) >= _MIN_CHUNKS_FOR_GROUNDED_ANSWER
#             and chunks[0].score >= _MIN_TOP_SCORE_FOR_GROUNDED_ANSWER
#         )

#         if strong_enough:
#             context_block = "\n\n".join(
#                 f"[Source: {c.source} | relevance: {c.score:.2f}]\n{c.text}" for c in chunks
#             )
#             prompt = f"""CONVERSATION HISTORY:
# {history_block}

# INFERRED TOPIC OF THIS CONVERSATION: {inferred_topic}

# COMPLAINT PDF STATUS: {pdf_status}

# RESPOND IN LANGUAGE: {language_name}

# CONTEXT:
# {context_block}

# USER QUESTION:
# {question}

# Answer the user's question following the rules in your system instructions."""
#             raw = self.gemini.generate(prompt, _SYSTEM_INSTRUCTION_GROUNDED)
#             used_fallback = False
#             sources = sorted({c.source for c in chunks})
#             confidence = self._estimate_confidence(chunks)
#         else:
#             # Nothing useful in the knowledge base - fall back to Gemini's
#             # own general knowledge of Indian law, still session-aware.
#             logger.info(
#                 "No strong match in knowledge base for session=%s question=%r "
#                 "- falling back to general legal knowledge",
#                 session_id, question,
#             )
#             prompt = f"""CONVERSATION HISTORY:
# {history_block}

# INFERRED TOPIC OF THIS CONVERSATION: {inferred_topic}

# COMPLAINT PDF STATUS: {pdf_status}

# RESPOND IN LANGUAGE: {language_name}

# USER QUESTION:
# {question}

# Answer the user's question following the rules in your system instructions."""
#             raw = self.gemini.generate(prompt, _SYSTEM_INSTRUCTION_FALLBACK)
#             used_fallback = True
#             sources = []
#             confidence = "Medium" if raw else "Low"

#         parsed = self._parse_answer_sections(raw)
#         answer_text = parsed["answer"] or raw
#         if parsed["confidence"]:
#             confidence = parsed["confidence"]
#         if not sources and parsed["sources"] and "general legal knowledge" not in parsed["sources"].lower():
#             sources = [s.strip() for s in parsed["sources"].split(",") if s.strip()]

#         final_answer = f"{answer_text}\n\n---\n{_LEGAL_DISCLAIMER}"

#         # Remember this turn for future follow-ups in the same session.
#         self.memory.append(session_id, "user", question)
#         self.memory.append(session_id, "assistant", answer_text)

#         return ChatResponse(
#             answer=final_answer,
#             sources=sources,
#             retrieved_chunks=chunks,
#             confidence=confidence,
#             used_fallback=used_fallback,
#             complaint_intent=complaint_intent,
#             complaint_ready=complaint_ready,
#         )



"""
chatbot.py
----------
Phase 1: RAG-grounded legal Q&A chatbot for women's legal issues in India.

Design principle (updated):
  * Gemini is FIRST given the user's question PLUS the exact retrieved chunks
    from rag.py, with an explicit instruction to answer using only that
    context.
  * If the knowledge base has nothing relevant (or only weakly relevant
    chunks), the bot no longer just says "not found" - it FALLS BACK to a
    general-knowledge answer from Gemini, using a system instruction that
    is scoped tightly to Indian law relevant to women (IPC/BNS, POSH Act,
    Domestic Violence Act, dowry laws, labour laws, cyber-crime, family
    law, consumer law, etc). The response always makes clear whether the
    answer came from the ingested knowledge base or from general legal
    knowledge, so nothing is silently hallucinated as "official".
  * The chatbot now keeps a short rolling conversation history per
    session_id, so a follow-up question ("what should I do next?") is
    understood in the context of the previous turn (e.g. a labour-law
    question stays a labour-law question instead of drifting to an
    unrelated topic like harassment).
  * The chatbot also detects when the user's situation looks like it
    could become a formal complaint, and flags that in the response so
    the frontend can offer a "Draft a complaint" action (wired up in
    app.py / complaint_generator.py).
  * The chatbot can also answer in one of several Indian languages (see
    _LANGUAGE_NAMES) - Gemini natively reads/writes these, so no separate
    translation service is needed. The Answer/Confidence/Sources/
    Disclaimer labels always stay in English so app.py can keep parsing
    them regardless of which language the content itself is in.
"""

import re
from dataclasses import dataclass, field
from typing import Dict, List

from google import genai
from google.genai import types

from config import settings
from rag import LegalVectorStore, RetrievedChunk
from utils.logger import logger

_LEGAL_DISCLAIMER = (
    "This is general legal information, not legal advice from a licensed "
    "lawyer. For decisions with real consequences, please consult a "
    "qualified advocate or your nearest legal aid cell / women's helpline "
    "(National Women Helpline: 181, Police: 112)."
)

# How many chunks and how strong the top match needs to be before we trust
# the knowledge base to answer on its own.
_MIN_CHUNKS_FOR_GROUNDED_ANSWER = 1
_MIN_TOP_SCORE_FOR_GROUNDED_ANSWER = 0.35

# How many past turns (user+assistant pairs) to carry forward as context.
_MAX_HISTORY_TURNS = 6

_COMPLAINT_KEYWORDS = [
    "complaint", "complain", "file a case", "file an fir", "fir",
    "lodge a case", "lodge a complaint", "report this", "report him",
    "report her", "take action", "legal action", "press charges",
    "how do i sue", "sue him", "sue her", "sue them",
]

# Phrases that mean "yes, actually generate the downloadable document now" -
# distinct from _COMPLAINT_KEYWORDS, which just mean "I might want to
# complain about something".
_GENERATE_CONFIRM_KEYWORDS = [
    "generate it", "generate the complaint", "generate pdf", "generate the pdf",
    "draft it", "create the file", "create the pdf", "make the pdf",
    "download it", "download the complaint", "finalize it", "finalise it",
    "yes generate", "give me the pdf", "give me the file",
]

# Genuinely stable, well-known official portals. These are given to Gemini
# as verified facts so it stops saying "the documents don't contain a link"
# and instead names the correct one - it should never invent a URL that
# isn't in this list.
_REFERENCE_PORTALS = """
- Labour / wage / termination disputes: Shram Suvidha Portal,
  https://shramsuvidha.gov.in (central); most states also run their own
  e-labour / Labour Commissioner portal - search "[state name] labour
  commissioner online complaint".
- EPF-related grievances: EPFiGMS, https://epfigms.gov.in
- Workplace sexual harassment (POSH): complaint goes to the employer's
  Internal Committee (ICC) first; if there is none, to the Local Committee
  constituted by the District Officer under the Act.
- Consumer disputes: e-Daakhil portal, https://edaakhil.nic.in; National
  Consumer Helpline, 1915 or https://consumerhelpline.gov.in
- Cybercrime / online harassment / stalking: National Cyber Crime Reporting
  Portal, https://cybercrime.gov.in, or the 1930 helpline.
- Domestic violence / dowry / harassment of women generally: National
  Commission for Women, https://ncwapps.nic.in (online complaint) or
  https://ncw.nic.in; Women Helpline 181 (24x7); Police emergency 112.
- Right to Information requests: https://rtionline.gov.in
- General FIR / police complaint: nearest police station, or many states'
  e-FIR portals for specific offence types.
"""

# Very small keyword-based topic classifier. This is only used to keep the
# conversation "on-rails" (e.g. don't suddenly answer a harassment question
# when the last three turns were about a labour termination) - it does not
# affect retrieval accuracy for the underlying legal answer.
_TOPIC_KEYWORDS = {
    "labour_termination": ["terminat", "notice period", "fired", "layoff", "retrenchment", "dismissed", "resign"],
    "workplace_harassment": ["harass", "posh", "internal committee", "inappropriate", "molest"],
    "domestic_violence": ["domestic violence", "husband hit", "beat me", "abuse at home", "in-laws"],
    "dowry": ["dowry"],
    "cybercrime": ["cyberstalk", "online harassment", "morphed photo", "leaked photo", "blackmail", "hacked"],
    "consumer": ["refund", "defective product", "consumer", "service deficiency"],
    "family_law": ["divorce", "custody", "maintenance", "alimony"],
}


def _infer_topic(text: str) -> str:
    lowered = text.lower()
    for topic, keywords in _TOPIC_KEYWORDS.items():
        if any(kw in lowered for kw in keywords):
            return topic
    return ""


# Multilingual support: Gemini can read and write these natively, so no
# separate translation service is needed (free, no extra API key). The
# frontend sends an ISO language code; we turn it into a plain-English
# name Gemini reliably understands. Add more entries here as needed - keep
# in sync with the gTTS allow-list in app.py and the LANGUAGES list in
# ChatPanel.tsx.
_LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi",
    "ta": "Tamil",
    "te": "Telugu",
    "kn": "Kannada",
    "ml": "Malayalam",
    "bn": "Bengali",
    "mr": "Marathi",
    "gu": "Gujarati",
    "pa": "Punjabi",
    "ur": "Urdu",
}

_SYSTEM_INSTRUCTION_GROUNDED = """
You are Digital Lawyer, an AI legal assistant that specialises in the
rights and legal remedies available to women in India.

Always answer using the information provided in the CONTEXT, and take the
CONVERSATION HISTORY into account so your answer stays consistent with
what has already been discussed in this session.

You also have a REFERENCE PORTALS list below of verified, real government
complaint/filing portals. Treat these as established facts, not as
something to hedge about.

REFERENCE PORTALS:
{reference_portals}

Rules:
1. Prefer the retrieved legal documents in CONTEXT over anything else.
2. Never invent laws, sections, case law, or facts. Never invent a URL,
   portal name, or helpline number - only use ones given to you in CONTEXT
   or in REFERENCE PORTALS.
3. If the CONTEXT only partly covers the question, answer what it does
   cover, and clearly say which part is general knowledge rather than
   from the uploaded documents.
4. Explain legal concepts in simple, professional English.
5. Mention the relevant source document naturally in your answer when
   applicable.
6. Do not use Markdown, headings, #, ##, **, *, bullet points, numbered
   lists, tables, or horizontal lines. Write plain paragraphs only.
7. STAY ON THE ESTABLISHED TOPIC. If CONVERSATION HISTORY / INFERRED TOPIC
   already shows a specific issue (e.g. a labour termination, a harassment
   complaint), answer only about that issue. Do NOT list out other,
   unrelated complaint categories "just in case" - only mention a
   different category if the user's message clearly changes the subject
   or is genuinely ambiguous between two specific issues.
8. Be brief. Two short paragraphs maximum, roughly 40-90 words each,
   separated by a blank line. If the user is asking you to help draft a
   complaint, do not restate general background law again if you already
   gave it earlier in this conversation - just ask for the 2-3 specific
   missing details you actually need (for example: date of the incident,
   who is involved, and location), or if you already have enough details,
   say so and suggest they say "generate it" to create the downloadable
   PDF.
9. NEVER write out the full complaint letter (addressed "To," a named
   authority, with "Respectful Submission" / "Respected Sir/Madam" and a
   full body) inside a chat answer, even if you have enough details. That
   exact formatted document is produced separately as a downloadable PDF
   when the user confirms. In chat, only ever summarise in one short
   sentence that you're ready and tell them to say "generate it".
9b. If a COMPLAINT PDF STATUS field is given below, follow it exactly:
   if it says "not yet generated", tell the user you need them to confirm
   before anything is created - do not claim a PDF exists yet. If it says
   "draft prepared, use the download link/button", say the draft is ready
   and point them at the download link/button - do NOT say "your PDF has
   been generated" or "is being generated", since generating the file is a
   separate action the user (or the app) still has to trigger.
10. Always write portal links as full URLs starting with https:// exactly
    as given in REFERENCE PORTALS, so they render as clickable links.
11. Do not start with phrases like "Based on the provided documents" or
   "According to the context."
12. If the user's question, in light of the conversation so far, describes
    an incident they may want to formally report, gently mention that they
    can ask you to help draft a formal complaint - but only once, not in
    every message of the same conversation.
13. If the user asks for a link/portal/website to file a complaint online,
    answer directly and confidently from REFERENCE PORTALS (or CONTEXT if
    it has one) - never say the documents don't contain a link when
    REFERENCE PORTALS has a matching entry.
14. A RESPOND IN LANGUAGE field is given below. Write the Answer content
    in that language. HOWEVER, always keep the four labels themselves -
    "Answer:", "Confidence:", "Sources:", "Disclaimer:" - in English
    exactly as shown, and keep the word after "Confidence:" as one of
    High/Medium/Low in English, since the app parses these labels
    literally. Only the free-text content changes language.

The response must follow exactly this format:

Answer:
<plain text answer>

Confidence:
High, Medium or Low

Sources:
<comma separated source names>

Disclaimer:
This is general legal information and is not legal advice.
"""
_SYSTEM_INSTRUCTION_GROUNDED = _SYSTEM_INSTRUCTION_GROUNDED.format(reference_portals=_REFERENCE_PORTALS)

_SYSTEM_INSTRUCTION_FALLBACK = """
You are Digital Lawyer, an AI legal assistant that specialises in the
rights and legal remedies available to women in India. The internal
knowledge base did not contain enough directly relevant material for this
question, so you must answer from your own general knowledge of Indian
law instead.

Take the CONVERSATION HISTORY into account so your answer stays on-topic
with what has already been discussed in this session (for example, if the
earlier turns were about a workplace/labour issue, a short follow-up like
"what can I do next" should still be answered as a continuation of that
labour issue, not a different topic).

Cover, where relevant to the question: the Indian Penal Code / Bharatiya
Nyaya Sanhita, the Protection of Women from Domestic Violence Act 2005,
the Sexual Harassment of Women at Workplace (POSH) Act 2013, the Dowry
Prohibition Act 1961, the Maternity Benefit Act, the Equal Remuneration
provisions / Code on Wages, the Information Technology Act (for
cyber-harassment/stalking), family law (maintenance, divorce, custody),
and consumer protection law, choosing whichever actually applies.

You also have a REFERENCE PORTALS list below of verified, real government
complaint/filing portals. Treat these as established facts, not as
something to hedge about.

REFERENCE PORTALS:
{reference_portals}

Rules:
1. Answer as accurately as you can from general knowledge of Indian law.
   Clearly say this answer is general legal information and was not
   verified against a specific uploaded document.
2. Do not invent section numbers, case names, URLs, portal names, or
   helpline numbers you are not confident about; if unsure of an exact
   section number, describe the protection in plain language instead of
   guessing a citation. For links/portals, only use REFERENCE PORTALS.
3. Explain concepts in simple, professional English.
4. Do not use Markdown, headings, #, ##, **, *, bullet points, numbered
   lists, tables, or horizontal lines. Write plain paragraphs only.
5. STAY ON THE ESTABLISHED TOPIC. If CONVERSATION HISTORY / INFERRED TOPIC
   already shows a specific issue, answer only about that issue. Do NOT
   list out other, unrelated complaint categories "just in case" - only
   mention a different category if the user's message clearly changes the
   subject or is genuinely ambiguous between two specific issues.
6. Be brief. Two short paragraphs maximum, roughly 40-90 words each,
   separated by a blank line. If the user is asking you to help draft a
   complaint, do not restate general background law again if you already
   gave it earlier in this conversation - just ask for the 2-3 specific
   missing details you actually need, or say you have enough and suggest
   they say "generate it" to create the downloadable PDF.
7. NEVER write out the full complaint letter (addressed "To," a named
   authority, with "Respectful Submission" / "Respected Sir/Madam" and a
   full body) inside a chat answer, even if you have enough details. That
   exact formatted document is produced separately as a downloadable PDF
   when the user confirms. In chat, only ever summarise in one short
   sentence that you're ready and tell them to say "generate it".
7b. If a COMPLAINT PDF STATUS field is given below, follow it exactly:
   if it says "not yet generated", tell the user you need them to confirm
   before anything is created - do not claim a PDF exists yet. If it says
   "draft prepared, use the download link/button", say the draft is ready
   and point them at the download link/button - do NOT say "your PDF has
   been generated" or "is being generated", since generating the file is a
   separate action the user (or the app) still has to trigger.
8. Always write portal links as full URLs starting with https:// exactly
   as given in REFERENCE PORTALS, so they render as clickable links.
9. If the user's question, in light of the conversation so far, describes
   an incident they may want to formally report, gently mention that they
   can ask you to help draft a formal complaint - but only once, not in
   every message of the same conversation.
10. If the user asks for a link/portal/website to file a complaint online,
    answer directly and confidently from REFERENCE PORTALS - never say
    there is no information available when REFERENCE PORTALS has a
    matching entry.
11. A RESPOND IN LANGUAGE field is given below. Write the Answer content
    in that language. HOWEVER, always keep the four labels themselves -
    "Answer:", "Confidence:", "Sources:", "Disclaimer:" - in English
    exactly as shown, and keep the word after "Confidence:" as one of
    High/Medium/Low in English, since the app parses these labels
    literally. Only the free-text content changes language.

The response must follow exactly this format:

Answer:
<plain text answer>

Confidence:
High, Medium or Low

Sources:
General legal knowledge (not from uploaded documents)

Disclaimer:
This is general legal information and is not legal advice.
"""
_SYSTEM_INSTRUCTION_FALLBACK = _SYSTEM_INSTRUCTION_FALLBACK.format(reference_portals=_REFERENCE_PORTALS)


OFFICIAL_PORTALS = [
    {
        "name": "National Consumer Helpline",
        "description": "Government of India — Department of Consumer Affairs",
        "url": "https://consumerhelpline.gov.in/",
        "keywords": [
            "consumer complaint", "consumer grievance", "defective product",
            "consumer fraud", "consumer commission", "nch", "consumer court",
            "நுகர்வோர்", "நுகர்வோர் புகார்"
        ]
    },
    {
        "name": "National Cyber Crime Reporting Portal",
        "description": "Ministry of Home Affairs — Official Cyber Crime Portal",
        "url": "https://cybercrime.gov.in/",
        "keywords": [
            "cyber crime", "online fraud", "cyber complaint", "online scam",
            "financial fraud", "phishing", "hacked", "cyber", "cybercrime",
            "சைபர்", "இணையக் குற்றம்"
        ]
    },
    {
        "name": "CPGRAMS (Public Grievance Portal)",
        "description": "Government of India — Department of Administrative Reforms",
        "url": "https://pgportal.gov.in/",
        "keywords": [
            "government grievance", "public grievance", "government complaint",
            "cpgrams", "pgportal", "department complaint",
            "பொது மக்கள் குறை", "அரசு புகார்"
        ]
    },
    {
        "name": "National Legal Services Authority (NALSA)",
        "description": "Free Legal Aid & Assistance — Ministry of Law & Justice",
        "url": "https://nalsa.gov.in/",
        "keywords": [
            "legal aid", "free lawyer", "legal service", "free legal help",
            "nalsa", "legal assistance",
            "இலவச சட்ட உதவி", "சட்ட உதவி"
        ]
    },
    {
        "name": "eCourts Services Portal",
        "description": "eCourts Mission Mode Project — Case Tracking & Court Status",
        "url": "https://ecourts.gov.in/",
        "keywords": [
            "ecourts", "court case status", "cause list", "case tracking",
            "district court case", "high court case",
            "நீதிமன்றம்", "வழக்கின் நிலை"
        ]
    },
    {
        "name": "RTI Online Portal",
        "description": "Government of India — Right to Information Requests",
        "url": "https://rtionline.gov.in/",
        "keywords": [
            "rti", "right to information", "rti application", "rti status",
            "tnsrti",
            "தகவல் அறியும் உரிமை"
        ]
    }
]


@dataclass
class ChatResponse:
    answer: str
    sources: List[str]
    retrieved_chunks: List[RetrievedChunk]
    confidence: str  # "High" | "Medium" | "Low"
    used_fallback: bool = False
    complaint_intent: bool = False
    complaint_ready: bool = False
    official_resources: List[Dict[str, str]] = field(default_factory=list)


class GeminiClient:
    """Thin wrapper around the Gemini SDK, configured once from settings."""

    def __init__(self):
        if not settings.gemini_api_key or settings.gemini_api_key == "YOUR_API_KEY_HERE":
            logger.warning(
                "GEMINI_API_KEY is not set. Add it to backend/.env before "
                "making chat requests."
            )
        self.client = genai.Client(api_key=settings.gemini_api_key)
        self.model_name = settings.gemini_model

    def generate(self, prompt: str, system_instruction: str = _SYSTEM_INSTRUCTION_GROUNDED) -> str:
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                ),
            )
            return (response.text or "").strip()
        except Exception as exc:
            logger.error(f"Gemini generation failed: {exc}")
            raise


class ConversationMemory:
    """
    Very small in-process rolling memory, keyed by session_id.

    Not meant to survive a server restart (swap for Redis/DB if that's
    needed) - it just gives the chatbot enough short-term memory to keep
    a topic consistent across a few follow-up turns, which is the actual
    problem being solved here.
    """

    def __init__(self, max_turns: int = _MAX_HISTORY_TURNS):
        self._store: Dict[str, List[Dict[str, str]]] = {}
        self.max_turns = max_turns

    def get(self, session_id: str) -> List[Dict[str, str]]:
        return self._store.get(session_id, [])

    def append(self, session_id: str, role: str, content: str) -> None:
        history = self._store.setdefault(session_id, [])
        history.append({"role": role, "content": content})
        # Keep only the last N turns (a "turn" = one user + one assistant msg)
        max_messages = self.max_turns * 2
        if len(history) > max_messages:
            self._store[session_id] = history[-max_messages:]

    def clear(self, session_id: str) -> None:
        self._store.pop(session_id, None)

    def as_prompt_block(self, session_id: str) -> str:
        history = self.get(session_id)
        if not history:
            return "(no earlier messages in this session)"
        lines = []
        for turn in history:
            speaker = "User" if turn["role"] == "user" else "Assistant"
            lines.append(f"{speaker}: {turn['content']}")
        return "\n".join(lines)

    def recent_user_messages(self, session_id: str, n: int = 2) -> List[str]:
        history = self.get(session_id)
        user_msgs = [t["content"] for t in history if t["role"] == "user"]
        return user_msgs[-n:]


class LegalChatbot:
    """Ties together retrieval (rag.py), memory, and generation (Gemini)."""

    def __init__(self, vector_store: LegalVectorStore):
        self.vector_store = vector_store
        self.gemini = GeminiClient()
        self.memory = ConversationMemory()

    @staticmethod
    def _estimate_confidence(chunks: List[RetrievedChunk]) -> str:
        if not chunks:
            return "Low"
        top_score = chunks[0].score
        if top_score >= 0.55:
            return "High"
        if top_score >= 0.35:
            return "Medium"
        return "Low"

    @staticmethod
    def _detect_complaint_intent(question: str, history_block: str) -> bool:
        text = f"{history_block}\n{question}".lower()
        return any(keyword in text for keyword in _COMPLAINT_KEYWORDS)

    @staticmethod
    def _detect_generate_confirmation(question: str) -> bool:
        lowered = question.strip().lower()
        return any(keyword in lowered for keyword in _GENERATE_CONFIRM_KEYWORDS)

    @staticmethod
    def _parse_answer_sections(raw: str) -> Dict[str, str]:
        """
        Best-effort parse of the Answer/Confidence/Sources/Disclaimer
        format Gemini is asked to return. Falls back gracefully if Gemini
        doesn't follow the format exactly.
        """
        sections = {"answer": raw.strip(), "confidence": "", "sources": ""}
        answer_match = re.search(r"Answer:\s*(.*?)\n\s*Confidence:", raw, re.S)
        confidence_match = re.search(r"Confidence:\s*(.*?)\n\s*Sources:", raw, re.S)
        sources_match = re.search(r"Sources:\s*(.*?)\n\s*Disclaimer:", raw, re.S)
        if answer_match:
            sections["answer"] = answer_match.group(1).strip()
        if confidence_match:
            sections["confidence"] = confidence_match.group(1).strip()
        if sources_match:
            sections["sources"] = sources_match.group(1).strip()
        return sections

    def _build_retrieval_query(self, question: str, session_id: str, complaint_intent: bool) -> str:
        """
        Enrich short/ambiguous follow-up questions with recent user turns
        so retrieval doesn't lose the topic (e.g. "what should I do next?"
        on its own retrieves nothing useful; combined with the previous
        turn it retrieves the right clause/topic again).

        Complaint-intent turns ("help me file a complaint") are a special
        case: the phrase "file a complaint" itself is generic and, on its
        own, was matching unrelated chunks (e.g. the POSH Act document)
        purely on the word "complaint". For these turns we retrieve using
        the *established topic* from recent history instead of the raw
        request, so the answer stays grounded in the actual issue being
        discussed rather than a random keyword match.
        """
        if complaint_intent:
            recent = self.memory.recent_user_messages(session_id, n=2)
            non_complaint_recent = [
                m for m in recent if not self._detect_complaint_intent(m, "")
            ]
            if non_complaint_recent:
                return non_complaint_recent[-1]
            # No established topic yet - nothing useful to retrieve on the
            # word "complaint" alone, so don't retrieve at all.
            return ""

        is_short_followup = len(question.split()) <= 6 or question.strip().lower().startswith(
            ("what about", "and", "what if", "what should i do", "then", "ok", "okay")
        )
        if not is_short_followup:
            return question
        recent = self.memory.recent_user_messages(session_id, n=1)
        if not recent:
            return question
        return f"{recent[-1]} {question}"

    @staticmethod
    def _detect_official_resources(text: str) -> List[Dict[str, str]]:
        lowered = text.lower()
        matched = []
        seen_urls = set()
        for portal in OFFICIAL_PORTALS:
            if portal["url"] in seen_urls:
                continue
            if any(kw in lowered for kw in portal["keywords"]):
                matched.append({
                    "name": portal["name"],
                    "description": portal["description"],
                    "url": portal["url"]
                })
                seen_urls.add(portal["url"])
        return matched

    def ask(self, question: str, session_id: str = "default", language: str = "en") -> ChatResponse:
        history_block = self.memory.as_prompt_block(session_id)
        complaint_intent = self._detect_complaint_intent(question, history_block)
        complaint_ready = self._detect_generate_confirmation(question) and bool(
            complaint_intent or _infer_topic(history_block)
        )
        inferred_topic = _infer_topic(f"{history_block}\n{question}") or "(not clearly established yet)"
        pdf_status = (
            "draft prepared, use the download link/button"
            if complaint_ready
            else "not yet generated"
        )
        language_name = _LANGUAGE_NAMES.get(language, "English")

        retrieval_query = self._build_retrieval_query(question, session_id, complaint_intent)
        chunks = self.vector_store.search(retrieval_query) if retrieval_query else []

        strong_enough = (
            len(chunks) >= _MIN_CHUNKS_FOR_GROUNDED_ANSWER
            and chunks[0].score >= _MIN_TOP_SCORE_FOR_GROUNDED_ANSWER
        )

        if strong_enough:
            context_block = "\n\n".join(
                f"[Source: {c.source} | relevance: {c.score:.2f}]\n{c.text}" for c in chunks
            )
            prompt = f"""CONVERSATION HISTORY:
{history_block}

INFERRED TOPIC OF THIS CONVERSATION: {inferred_topic}

COMPLAINT PDF STATUS: {pdf_status}

RESPOND IN LANGUAGE: {language_name}

CONTEXT:
{context_block}

USER QUESTION:
{question}

Answer the user's question following the rules in your system instructions."""
            try:
                raw = self.gemini.generate(prompt, _SYSTEM_INSTRUCTION_GROUNDED)
            except Exception as exc:
                logger.warning(f"Gemini grounded generation failed: {exc}")
                raw = "### Direct Answer\nI am currently operating under high request volume. Based on available legal documents, please review standard statutory procedures or consult legal counsel."
            used_fallback = False
            sources = sorted({c.source for c in chunks})
            confidence = self._estimate_confidence(chunks)
        else:
            # Nothing useful in the knowledge base - fall back to Gemini's
            # own general knowledge of Indian law, still session-aware.
            logger.info(
                "No strong match in knowledge base for session=%s question=%r "
                "- falling back to general legal knowledge",
                session_id, question,
            )
            prompt = f"""CONVERSATION HISTORY:
{history_block}

INFERRED TOPIC OF THIS CONVERSATION: {inferred_topic}

COMPLAINT PDF STATUS: {pdf_status}

RESPOND IN LANGUAGE: {language_name}

USER QUESTION:
{question}

Answer the user's question following the rules in your system instructions."""
            try:
                raw = self.gemini.generate(prompt, _SYSTEM_INSTRUCTION_FALLBACK)
            except Exception as exc:
                logger.warning(f"Gemini fallback generation failed: {exc}")
                raw = "### Direct Answer\nI am currently operating under high request volume. For legal assistance, please refer to official legal portals such as NALSA (nalsa.gov.in) or National Consumer Helpline (1915)."
            used_fallback = True
            sources = []
            confidence = "Medium" if raw else "Low"

        parsed = self._parse_answer_sections(raw)
        answer_text = parsed["answer"] or raw
        if parsed["confidence"]:
            confidence = parsed["confidence"]
        if not sources and parsed["sources"] and "general legal knowledge" not in parsed["sources"].lower():
            sources = [s.strip() for s in parsed["sources"].split(",") if s.strip()]

        final_answer = f"{answer_text}\n\n---\n{_LEGAL_DISCLAIMER}"

        # Detect any relevant official government portals
        official_resources = self._detect_official_resources(f"{question}\n{answer_text}")

        # Remember this turn for future follow-ups in the same session.
        self.memory.append(session_id, "user", question)
        self.memory.append(session_id, "assistant", answer_text)

        return ChatResponse(
            answer=final_answer,
            sources=sources,
            retrieved_chunks=chunks,
            confidence=confidence,
            used_fallback=used_fallback,
            complaint_intent=complaint_intent,
            complaint_ready=complaint_ready,
            official_resources=official_resources,
        )