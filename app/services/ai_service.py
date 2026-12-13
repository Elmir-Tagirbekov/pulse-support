from app.agents.support_agent import SupportAgent


def generate_response(message: str) -> str:

    agent = SupportAgent()

    return agent.get_response(message)