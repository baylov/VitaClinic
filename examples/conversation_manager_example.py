"""Example usage of the ConversationManager for handling conversations with language detection and entity extraction."""

import asyncio
from backend.core.conversation_manager import ConversationManager


async def main():
    """Demonstrate ConversationManager functionality."""
    
    # Initialize the manager
    manager = ConversationManager()
    
    # Example 1: Store and retrieve conversation history
    print("=" * 60)
    print("Example 1: Store and retrieve conversation history")
    print("=" * 60)
    
    session_id = "patient_session_001"
    
    # Append messages to conversation
    await manager.append_message(
        session_id=session_id,
        role="user",
        content="Здравствуйте, мне нужна запись к врачу",
        meta={"source": "telegram", "user_id": "12345"}
    )
    
    await manager.append_message(
        session_id=session_id,
        role="assistant",
        content="Добрый день! Рада помочь вам. Какой врач вам нужен?"
    )
    
    await manager.append_message(
        session_id=session_id,
        role="user",
        content="Мне нужен кардиолог. Позвоните на +7-900-123-45-67"
    )
    
    # Retrieve conversation history
    history = await manager.get_history(session_id)
    print(f"Retrieved {len(history)} messages from session {session_id}")
    for msg in history:
        print(f"  {msg['role'].upper()}: {msg['content']}")
    
    # Example 2: Language detection
    print("\n" + "=" * 60)
    print("Example 2: Language detection")
    print("=" * 60)
    
    # From text
    russian_text = "Мне нужна помощь врача по поводу высокой температуры"
    lang, confidence = manager.detect_language(text=russian_text)
    print(f"Text: {russian_text}")
    print(f"Detected language: {lang}, confidence: {confidence:.2f}")
    
    # From conversation history
    lang_from_history, conf_from_history = manager.detect_language(history=history)
    print(f"\nDetected language from history: {lang_from_history}, confidence: {conf_from_history:.2f}")
    
    # Example 3: Entity extraction
    print("\n" + "=" * 60)
    print("Example 3: Entity extraction")
    print("=" * 60)
    
    detailed_conversation = [
        {
            "role": "user",
            "content": "Привет, я Иван Петров"
        },
        {
            "role": "assistant",
            "content": "Здравствуйте, Иван!"
        },
        {
            "role": "user",
            "content": "Мне нужна запись к кардиологу"
        },
        {
            "role": "user",
            "content": "У меня была боль в груди и головокружение"
        },
        {
            "role": "user",
            "content": "Можно в 14:30?"
        },
        {
            "role": "user",
            "content": "Позвоните на +7-921-456-78-90"
        }
    ]
    
    entities = manager.extract_entities(detailed_conversation)
    print("Extracted entities:")
    print(f"  Name: {entities['name']}")
    print(f"  Phone: {entities['phone']}")
    print(f"  Doctor: {entities['doctor']}")
    print(f"  Preferred time: {entities['preferred_time']}")
    print(f"  Symptoms: {entities['symptoms']}")
    
    # Example 4: Session information
    print("\n" + "=" * 60)
    print("Example 4: Get comprehensive session information")
    print("=" * 60)
    
    session_info = await manager.get_session_info(session_id)
    print(f"Session ID: {session_info['session_id']}")
    print(f"Message count: {session_info['message_count']}")
    print(f"Detected language: {session_info.get('detected_language')}")
    print(f"Language confidence: {session_info.get('language_confidence'):.2f}")
    print(f"Extracted entities: {session_info.get('entities')}")
    
    # Example 5: Clear session
    print("\n" + "=" * 60)
    print("Example 5: Clear session")
    print("=" * 60)
    
    await manager.clear_session(session_id)
    history_after_clear = await manager.get_history(session_id)
    print(f"Messages after clearing: {len(history_after_clear)}")


if __name__ == "__main__":
    # Note: This example requires a running Redis server
    # Make sure Redis is available at the REDIS_URL configured in settings
    print("ConversationManager Example")
    print("Note: This requires a running Redis server and proper environment configuration\n")
    
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"Error: {e}")
        print("Make sure Redis is running and configured correctly.")
