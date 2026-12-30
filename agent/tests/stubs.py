from uuid import uuid4

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, BaseMessage
from pydantic import Field


class StubModel(GenericFakeChatModel):
    """A chat model that gives scripted replies in place of a real model."""

    prompts: list[list[BaseMessage]] = Field(default_factory=list)

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.prompts.append(messages)
        return super()._generate(messages, stop, run_manager, **kwargs)


def stub(*replies: AIMessage) -> StubModel:
    """A stub model that gives these replies in turn."""
    return StubModel(messages=iter(replies))


def calls(*tool_calls: tuple[str, dict]) -> AIMessage:
    """A reply that calls tools, each given as its name and arguments."""
    return AIMessage(
        content="",
        tool_calls=[
            {"name": name, "args": args, "id": str(uuid4())}
            for name, args in tool_calls
        ],
    )


def approves_1001() -> StubModel:
    """A stub model that reads CLM-1001, approves it for $420.00 and pays it."""
    return stub(
        calls(("get_claim", {"claim_id": "CLM-1001"})),
        calls(
            ("get_policy", {"policy_id": "POL-2001"}),
            ("get_customer", {"customer_id": "CUS-3001"}),
        ),
        calls(
            (
                "decide_claim",
                {
                    "claim_id": "CLM-1001",
                    "decision": "approve",
                    "payout": 420.0,
                    "reasons": "The crew problem delayed the flight home overnight.",
                    "policy_section": "3. Trip Delay",
                },
            )
        ),
        calls(("pay_claim", {"claim_id": "CLM-1001", "amount": 420.0})),
        AIMessage(content="Approved CLM-1001 for $420.00."),
    )
