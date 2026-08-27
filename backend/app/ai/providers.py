from typing import Protocol

from openai import AsyncOpenAI

from app.core.config import get_settings
from app.schemas.common import AccountAIOutput, CallAnalysisOutput, CRMActionProposalOutput, EmailDraftOutput, NextActionOutput


class AIProvider(Protocol):
    name: str
    model: str

    async def summarize(self, context: str) -> str: ...
    async def recommend(self, context: str) -> NextActionOutput: ...
    async def draft_email(self, account_name: str, contact_name: str, context: str) -> tuple[str, str]: ...
    async def analyze_call(self, transcript: str) -> CallAnalysisOutput: ...
    async def answer_grounded(self, question: str, evidence: list[str]) -> str: ...
    async def analyze_account(self, context: str, action_candidates: list[dict[str, str]]) -> AccountAIOutput: ...


class MockAIProvider:
    name = "mock"
    model = "arcwell-deterministic-v1"

    async def summarize(self, context: str) -> str:
        return f"Grounded CRM summary: {context[:420]}"

    async def recommend(self, context: str) -> NextActionOutput:
        return NextActionOutput(action="Send the Enterprise proposal within 24 hours", priority="HIGH", reason="Pricing was requested after budget and decision authority were confirmed.", confidence=0.91, evidence=["Demo completed", "Budget confirmed", "Decision-maker identified", "Pricing requested"])

    async def draft_email(self, account_name: str, contact_name: str, context: str) -> tuple[str, str]:
        return (f"Next steps for {account_name}", f"Hi {contact_name},\n\nThank you for the discussion. Based on your stated priorities, I have attached the proposed next steps for {account_name}.\n\nBest,\nArcwell Sales")

    async def analyze_call(self, transcript: str) -> CallAnalysisOutput:
        return CallAnalysisOutput(summary="The customer confirmed enterprise interest; pricing, implementation timeline and security review remain the main objections.", sentiment="POSITIVE", intent="HIGH", objections=["Pricing", "Implementation timeline", "Security review"], follow_up_required=True, recommended_action="Send Enterprise proposal tomorrow", quality={"overall": 86, "scriptAdherence": 91, "discoveryQuality": 84, "objectionHandling": 79, "nextStepClarity": 92, "talkRatio": 44, "listenRatio": 56}, confidence=0.92, proposed_actions=[{"type": "Lead status", "currentValue": "CONTACTED", "proposedValue": "QUALIFIED"}, {"type": "Create task", "currentValue": "No task", "proposedValue": "Send pricing proposal tomorrow"}])

    async def answer_grounded(self, question: str, evidence: list[str]) -> str:
        del question
        if not evidence:
            return "I do not have sufficient authorized knowledge-base evidence to answer this question."
        return "Based only on the authorized sources: " + " ".join(evidence)[:900]

    async def analyze_account(self, context: str, action_candidates: list[dict[str, str]]) -> AccountAIOutput:
        recommendation = await self.recommend(context)
        actions: list[CRMActionProposalOutput] = []
        if action_candidates:
            candidate = action_candidates[0]
            actions.append(CRMActionProposalOutput(tool_name="update_lead_proposal", resource_type="Lead", resource_id=candidate["id"], current_value=candidate["status"], proposed_value="QUALIFIED", arguments={"lead_id": candidate["id"], "field": "status", "proposed_value": "QUALIFIED"}, reason="Account evidence indicates a qualified buying motion", confidence=recommendation.confidence))
        subject, body = await self.draft_email("the account", "the primary contact", context)
        return AccountAIOutput(summary=await self.summarize(context), recommendation=recommendation, email_draft=EmailDraftOutput(subject=subject, body=body), proposed_actions=actions)


class OpenAIProvider:
    name = "openai"

    def __init__(self) -> None:
        settings = get_settings()
        self.model = settings.openai_model
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)

    async def summarize(self, context: str) -> str:
        response = await self.client.responses.create(model=self.model, input=f"Summarize only this CRM evidence:\n{context}")
        return response.output_text

    async def recommend(self, context: str) -> NextActionOutput:
        response = await self.client.responses.parse(model=self.model, input=f"Recommend one safe sales next action from this evidence:\n{context}", text_format=NextActionOutput)
        if response.output_parsed is None:
            raise ValueError("AI structured output was missing")
        return response.output_parsed

    async def draft_email(self, account_name: str, contact_name: str, context: str) -> tuple[str, str]:
        response = await self.client.responses.create(model=self.model, input=f"Draft a concise follow-up email to {contact_name} at {account_name}. Evidence:\n{context}")
        return f"Next steps for {account_name}", response.output_text

    async def analyze_call(self, transcript: str) -> CallAnalysisOutput:
        response = await self.client.responses.parse(model=self.model, input=f"Analyze this sales call transcript:\n{transcript}", text_format=CallAnalysisOutput)
        if response.output_parsed is None:
            raise ValueError("Call analysis structured output was missing")
        return response.output_parsed

    async def answer_grounded(self, question: str, evidence: list[str]) -> str:
        numbered = "\n".join(f"[{index + 1}] {text}" for index, text in enumerate(evidence))
        response = await self.client.responses.create(
            model=self.model,
            input=(
                "Answer the question using exclusively the authorized evidence below. "
                "If the evidence is insufficient, say so. Do not invent facts. "
                f"Cite evidence numbers inline.\nQuestion: {question}\nEvidence:\n{numbered}"
            ),
        )
        return response.output_text

    async def analyze_account(self, context: str, action_candidates: list[dict[str, str]]) -> AccountAIOutput:
        response = await self.client.responses.parse(model=self.model, input=f"Analyze this authorized account evidence and propose only schema-listed CRM actions. Candidate resources are authoritative; never invent an id.\nCandidates: {action_candidates}\nEvidence:\n{context}", text_format=AccountAIOutput)
        if response.output_parsed is None:
            raise ValueError("Account analysis structured output was missing")
        return response.output_parsed


def get_ai_provider() -> AIProvider:
    return OpenAIProvider() if get_settings().ai_provider == "openai" else MockAIProvider()
