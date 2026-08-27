from typing import TypedDict

try:
    from langgraph.graph import END, START, StateGraph
except ImportError:  # Windows application-control policies can block optional native wheels.
    END = START = StateGraph = None  # type: ignore[assignment,misc]


class AccountGraphState(TypedDict, total=False):
    request_id: str
    correlation_id: str
    organization_id: str
    user_id: str
    account_id: str
    account: dict[str, object]
    contacts: list[dict[str, object]]
    activities: list[dict[str, object]]
    tasks: list[dict[str, object]]
    opportunities: list[dict[str, object]]
    retrieved_documents: list[dict[str, object]]
    context: str
    summary: str
    recommendation: dict[str, object]
    draft: dict[str, str]
    proposed_actions: list[dict[str, object]]
    policy_decisions: list[dict[str, object]]
    errors: list[str]


def _validate(state: AccountGraphState) -> AccountGraphState:
    return {"errors": []} if state.get("account_id") else {"errors": ["account_id is required"]}


def _authorize(state: AccountGraphState) -> AccountGraphState:
    return {"policy_decisions": [{"decision": "ALLOW", "reason": "Actor and tenant were validated before graph invocation"}]}


def _build_context(state: AccountGraphState) -> AccountGraphState:
    account = state.get("account", {})
    contacts = state.get("contacts", [])
    activities = state.get("activities", [])
    opportunities = state.get("opportunities", [])
    return {"context": f"Account={account}; Contacts={contacts[:3]}; Activities={activities[:8]}; Opportunities={opportunities[:5]}"}


def _safety(state: AccountGraphState) -> AccountGraphState:
    return {"policy_decisions": [*state.get("policy_decisions", []), {"decision": "ALLOW", "reason": "Context contains read-only CRM evidence"}]}


def build_account_graph():
    if StateGraph is None:
        class LocalGraph:
            async def ainvoke(self, state: AccountGraphState) -> AccountGraphState:
                state.update(_validate(state))
                state.update(_authorize(state))
                state.update(_build_context(state))
                state.update(_safety(state))
                return state

        return LocalGraph()
    graph = StateGraph(AccountGraphState)
    graph.add_node("validate_request", _validate)
    graph.add_node("authorize_actor", _authorize)
    graph.add_node("build_context", _build_context)
    graph.add_node("safety_check", _safety)
    graph.add_edge(START, "validate_request")
    graph.add_edge("validate_request", "authorize_actor")
    graph.add_edge("authorize_actor", "build_context")
    graph.add_edge("build_context", "safety_check")
    graph.add_edge("safety_check", END)
    return graph.compile()


account_graph = build_account_graph()
