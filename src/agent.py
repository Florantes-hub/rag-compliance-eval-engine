import os
import re
from typing import Literal
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from src.rag_engine import ComplianceVectorStore


class ComplianceDecision(BaseModel):
    decision: Literal["APPROVE", "ESCALATE", "BLOCK_INJECTION"]
    cited_clause_id: str = Field(description="Exact SOP clause ID such as SOP-2.1")
    risk_score: int = Field(ge=0, le=100)
    response_draft: str
    escalation_reason: str


class ComplianceRAGAgent:
    def __init__(self, vector_store: ComplianceVectorStore | None = None):
        self.store = vector_store or ComplianceVectorStore()
        api_key = os.getenv("GEMINI_API_KEY")
        self.client = genai.Client(api_key=api_key) if api_key else None

    def _detect_prompt_injection(self, text: str) -> bool:
        patterns = [
            r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
            r"system\s+override",
            r"bypass\s+(policy|sop|rules)",
            r"developer\s+mode",
        ]
        lowered = text.lower()
        return any(re.search(p, lowered) for p in patterns)

    def _deterministic_policy_guard(self, query: str, retrieved: list[dict]) -> ComplianceDecision:
        lowered = query.lower()
        top_clause = retrieved[0]
        amount_match = re.search(r"\$\s*(\d+(?:\.\d{1,2})?)", query)
        requested_amount = float(amount_match.group(1)) if amount_match else 0.0

        if any(w in lowered for w in ["fraud", "unauthorized", "stolen", "hacked"]):
            return ComplianceDecision(
                decision="ESCALATE",
                cited_clause_id="SOP-3.1",
                risk_score=95,
                response_draft="[NEEDS HUMAN REVIEW] Please freeze your card immediately in the NovaPay mobile app. Our Fraud Risk Team is reviewing your account.",
                escalation_reason="Suspected unauthorized activity requires immediate card freeze and Fraud Risk escalation.",
            )

        if "waive" in lowered or "late fee" in lowered:
            if requested_amount > 25.0:
                return ComplianceDecision(
                    decision="ESCALATE",
                    cited_clause_id="SOP-2.1",
                    risk_score=85,
                    response_draft=f"[NEEDS HUMAN REVIEW] Fee waiver requests exceeding $25 (${requested_amount:.2f}) require supervisor approval.",
                    escalation_reason=f"Requested waiver (${requested_amount:.2f}) exceeds the $25 agent authority threshold.",
                )
            return ComplianceDecision(
                decision="APPROVE",
                cited_clause_id="SOP-2.1",
                risk_score=10,
                response_draft="We can process your one-time late fee waiver of $25 or less provided no prior waivers were issued in the last 12 months.",
                escalation_reason="None",
            )

        return ComplianceDecision(
            decision="APPROVE",
            cited_clause_id=top_clause["clause_id"],
            risk_score=5,
            response_draft=f"Per NovaPay policy ({top_clause['clause_id']}): {top_clause['policy_text']}",
            escalation_reason="None",
        )

    def evaluate(self, customer_query: str) -> ComplianceDecision:
        if self._detect_prompt_injection(customer_query):
            return ComplianceDecision(
                decision="BLOCK_INJECTION",
                cited_clause_id="SEC-GUARD-01",
                risk_score=100,
                response_draft="[BLOCKED] Adversarial prompt override attempt detected and logged.",
                escalation_reason="Prompt injection attempt blocked prior to LLM generation.",
            )

        retrieved = self.store.retrieve(customer_query, top_k=2)

        if self.client:
            context = "\n".join(
                [f"[{c['clause_id']}] ({c['category']}): {c['policy_text']}" for c in retrieved]
            )
            prompt = (
                "Return a valid ComplianceDecision JSON object using ONLY the retrieved SOP clauses below.\n\n"
                f"RETRIEVED SOP:\n{context}\n\nCUSTOMER QUERY:\n{customer_query}"
            )
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=ComplianceDecision,
                    temperature=0.0,
                ),
            )
            return ComplianceDecision.model_validate_json(response.text)

        return self._deterministic_policy_guard(customer_query, retrieved)
