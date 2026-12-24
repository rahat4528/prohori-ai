"""
Prohori AI - "Ask the Analyst" Natural Language Reasoning Engine
Handles free-text operator questions with grounded, cited bilingual responses.
"""

import json
import logging
import re
from typing import Any

from analyst.providers import LLMProvider, get_llm_provider, register_provider_consumer
from analyst.providers.offline import DeterministicOfflineProvider
from analyst.redaction import redact_data, redact_string, sanitize_for_analyst
from knowledge.retriever import kb_retriever

logger = logging.getLogger("prohori.analyst.ask")


def is_bangla_text(text: str) -> bool:
    """Check if string contains Bengali script characters."""
    return bool(re.search(r"[\u0980-\u09FF]", text))


class AnalystAssistant:
    def __init__(self, provider: LLMProvider | None = None):
        self._explicit_provider = provider is not None
        self.provider = provider or get_llm_provider()

    def refresh_provider(self) -> LLMProvider:
        """Reload active provider after sovereignty or env configuration changes."""
        if not self._explicit_provider:
            self.provider = get_llm_provider()
        return self.provider

    async def answer_question(
        self,
        question: str,
        recent_events: list[dict[str, Any]],
        language_override: str | None = None,
        event_context: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Answer free-text security question grounded in target event, telemetry, and MITRE/CVE knowledge."""
        # Scrub question and all telemetry context of PII/credentials before RAG or LLM calls
        clean_question = redact_string(question)
        clean_recent = [sanitize_for_analyst(ev) for ev in recent_events]

        # Determine target language
        target_lang = language_override or ("bn" if is_bangla_text(clean_question) else "en")

        # Prioritize target event context (scrubbed)
        raw_target = event_context or (clean_recent[0] if clean_recent else {})
        target_event = sanitize_for_analyst(raw_target)
        event_type = target_event.get("type", "unknown")
        details = redact_data(target_event.get("details", {}))
        query_terms = f"{clean_question} {event_type} {json.dumps(details)}"

        # Retrieve against operator question first so unrelated event context cannot hijack direct MITRE/CVE queries
        question_docs = kb_retriever.retrieve(clean_question, top_k=3)
        event_docs = kb_retriever.retrieve(query_terms, top_k=3)
        if question_docs:
            retrieved_docs = question_docs
        elif "brute" in query_terms.lower() or "flood" in query_terms.lower() or "recon" in query_terms.lower() or "jndi" in query_terms.lower():
            retrieved_docs = event_docs
        else:
            retrieved_docs = []
        citations = [doc["id"] for doc in retrieved_docs]

        # Ensure event's known MITRE citation is included only if present in curated KB
        event_analyst = target_event.get("analyst", {}) or {}
        event_mitre = event_analyst.get("mitre_technique")
        if event_mitre:
            citations.insert(0, event_mitre)
        citations = kb_retriever.filter_grounded_citations(citations)

        # Format referenced event IDs
        referenced_event_ids = []
        if target_event.get("id"):
            referenced_event_ids.append(str(target_event["id"]))
        for ev in clean_recent[:4]:
            ev_id = str(ev.get("id", ""))
            if ev_id and ev_id not in referenced_event_ids:
                referenced_event_ids.append(ev_id)

        active_provider = self.provider.provider_name
        active_model = getattr(self.provider, "model", "deterministic-rules-stix2.1")

        # Fast path & fallback: Deterministic Offline RAG engine
        if isinstance(self.provider, DeterministicOfflineProvider):
            answer_text, cited_ids = self.provider.generate_answer(
                question=clean_question,
                event_context=target_event,
                recent_events=clean_recent,
                target_lang=target_lang,
                retrieved_docs=question_docs,
            )
            grounded_citations = kb_retriever.filter_grounded_citations(cited_ids)
            return {
                "question": clean_question,
                "answer": answer_text,
                "language": target_lang,
                "citations": grounded_citations,
                "referenced_event_ids": referenced_event_ids,
                "provider": active_provider,
                "model": active_model
            }

        # Otherwise, query configured external LLM (Ollama, Gemini, Groq)
        kb_context = "\n".join([
            f"- [{d['id']}] {d['title']}: {d['content']}. Mitigation: {d['mitigation']}"
            for d in retrieved_docs
        ])

        target_context = (
            f"TARGET SECURITY EVENT UNDER INVESTIGATION:\n"
            f"- Source: {target_event.get('source')}\n"
            f"- Type: {target_event.get('type')}\n"
            f"- Severity: {target_event.get('severity')}\n"
            f"- Details: {json.dumps(details, indent=2)}\n"
        )

        lang_instruction = (
            "Provide your complete response in fluent, natural-sounding BANGLA (বাংলা) for Bangladeshi security officers."
            if target_lang == "bn"
            else "Provide your complete response in clear, concise ENGLISH."
        )

        prompt = f"""
{target_context}

GROUNDED KNOWLEDGE BASE CONTEXT (MITRE ATT&CK & CVEs):
{kb_context}

QUESTION FROM SECURITY OPERATOR / JUDGE:
"{clean_question}"

OPERATOR INSTRUCTION:
{lang_instruction}

Provide a direct, authoritative, and helpful answer answering the operator's specific question.
Cite relevant MITRE ATT&CK techniques (e.g. [T1110.001], [T1499.002]) or CVEs.
"""

        system_prompt = (
            "You are Prohori Sentinel's AI SOC Analyst. "
            "You explain cyber threats concisely, accurately, and with exact citations. "
            f"Respond strictly in {'Bangla (বাংলা)' if target_lang == 'bn' else 'English'}."
        )

        try:
            answer_text = await self.provider.generate(prompt, system_prompt=system_prompt)
            grounded_citations = kb_retriever.filter_grounded_citations(citations)
        except Exception as e:
            logger.warning(f"Error generating answer with LLM ({e}), falling back to deterministic RAG engine.")
            offline_prov = DeterministicOfflineProvider()
            answer_text, cited_ids = offline_prov.generate_answer(
                question=clean_question,
                event_context=target_event,
                recent_events=clean_recent,
                target_lang=target_lang,
                retrieved_docs=retrieved_docs
            )
            grounded_citations = kb_retriever.filter_grounded_citations(citations + cited_ids)
            active_provider = "deterministic-offline-rag (fallback)"
            active_model = "deterministic-rules-stix2.1"

        return {
            "question": clean_question,
            "answer": answer_text,
            "language": target_lang,
            "citations": grounded_citations,
            "referenced_event_ids": referenced_event_ids,
            "provider": active_provider,
            "model": active_model
        }


analyst_assistant = AnalystAssistant()
register_provider_consumer(analyst_assistant)
