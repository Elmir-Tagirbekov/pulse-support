from typing import Dict, List


class ConversationService:

    def __init__(self):
        self.conversations: Dict[str, List[dict]] = {}

    def conversation_exists(self, conversation_id: str) -> bool:
        return conversation_id in self.conversations

    def get_history(self, conversation_id: str) -> List[dict]:
        return self.conversations.get(conversation_id, [])

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str
    ) -> None:

        if conversation_id not in self.conversations:
            self.conversations[conversation_id] = []

        self.conversations[conversation_id].append({
            "role": role,
            "content": content
        })


conversation_service = ConversationService()