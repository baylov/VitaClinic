"""Example usage of the Gemini agent."""

import asyncio
import logging
from typing import Dict, Any

from backend.core.gemini_agent import HumanLikeAssistant

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def example_usage():
    """Demonstrate Gemini agent usage."""
    # Initialize the assistant
    assistant = HumanLikeAssistant()
    
    # Example conversations
    examples = [
        {
            "message": "Здравствуйте, у меня болит голова, что делать?",
            "language": "ru",
            "intent": "medical",
            "entities": {"symptom": "головная боль"}
        },
        {
            "message": "Сәлем, дәрігерге жазылғым келеді",
            "language": "kz", 
            "intent": "appointment"
        },
        {
            "message": "Мне очень плохо, давит в груди, не могу дышать!",
            "language": "ru",
            "intent": "emergency"
        },
        {
            "message": "Какие у вас есть специалисты?",
            "language": "ru",
            "intent": "info"
        }
    ]
    
    for i, example in enumerate(examples, 1):
        print(f"\n--- Example {i} ---")
        print(f"Message: {example['message']}")
        print(f"Language: {example['language']}")
        print(f"Intent: {example.get('intent', 'None')}")
        
        try:
            response = await assistant.generate_response(**example)
            
            print(f"\nAssistant Response:")
            print(response["text"])
            print(f"\nFollow-up actions: {response['follow_up_actions']}")
            print(f"Is emergency: {response.get('is_emergency', False)}")
            print(f"Requires medical consultation: {response.get('requires_medical_consultation', False)}")
            
        except Exception as e:
            logger.error(f"Error in example {i}: {e}")
            print("Error generating response")
        
        print("-" * 50)


if __name__ == "__main__":
    asyncio.run(example_usage())