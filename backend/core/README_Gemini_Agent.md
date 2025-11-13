# Gemini Agent - HumanLikeAssistant

This module implements a Gemini-based AI assistant with a human-like persona named Айгуль for the clinic application.

## Features

- **Bilingual Support**: Full support for Russian and Kazakh languages with automatic language mirroring
- **Medical Safety**: Built-in guardrails to prevent diagnosis/prescription and ensure medical disclaimers
- **Emergency Handling**: Special handling for emergency situations with immediate medical guidance
- **Context Awareness**: Incorporates conversation history, intent detection, entities, and RAG context
- **Retry Logic**: Built-in throttling and retry policy for API rate limits
- **Structured Responses**: Returns structured response objects with text and follow-up actions

## Usage

### Basic Usage

```python
from backend.core.gemini_agent import HumanLikeAssistant

# Initialize the assistant
assistant = HumanLikeAssistant()

# Generate a response
response = await assistant.generate_response(
    message="Здравствуйте, у меня болит голова",
    language="ru",
    intent="medical",
    entities={"symptom": "головная боль"},
    history=[{"role": "user", "content": "Здравствуйте"}]
)

print(response["text"])
print(response["follow_up_actions"])
```

### Advanced Usage with Context

```python
response = await assistant.generate_response(
    message="Записаться к терапевту",
    language="ru",
    intent="appointment",
    entities={"department": "терапия"},
    rag_context="Терапевтическое отделение работает с 8:00 до 20:00",
    history=[
        {"role": "user", "content": "Здравствуйте"},
        {"role": "assistant", "content": "Здравствуйте! Чем могу помочь?"}
    ]
)
```

## Response Structure

The `generate_response` method returns a dictionary with the following structure:

```python
{
    "text": "Response text in the appropriate language",
    "follow_up_actions": ["schedule_appointment", "consult_doctor"],
    "is_emergency": False,
    "requires_medical_consultation": True,
    "is_fallback": False  # Only present if fallback response was used
}
```

## Safety Features

### Emergency Detection
- Automatically detects emergency intents
- Provides immediate guidance to call emergency services
- Sets `is_emergency: True` flag

### Medical Guardrails
- Refuses to provide diagnoses or prescriptions
- Always includes medical disclaimers for health-related queries
- Sets `requires_medical_consultation: True` for medical intents

### Language Enforcement
- Strict language mirroring (responds in the same language as input)
- Separate persona prompts for Russian and Kazakh
- Bilingual emergency and disclaimer templates

## Persona

The AI assistant embodies the persona of "Айгуль" - a warm, professional, and empathetic medical assistant:

- **Characteristics**: Warm, caring, professional, friendly, empathetic, understanding
- **Behavior**: Always ready to help, maintains professional boundaries
- **Language**: Natural, culturally appropriate responses in Russian or Kazakh

## Configuration

The agent requires the following environment variables:

- `GEMINI_API_KEY`: Your Google Generative AI API key
- Other standard application settings (loaded via `get_settings()`)

## Error Handling

The agent includes comprehensive error handling:

- **API Rate Limits**: Exponential backoff retry logic
- **API Failures**: Graceful fallback responses in both languages
- **Input Validation**: Safe handling of malformed inputs

## Testing

The module includes comprehensive unit tests covering:

- Persona validation and tone verification
- Language adherence for Russian and Kazakh
- Safety fallback behavior for emergency and diagnosis requests
- Retry logic and error handling
- Context building and response generation

Run tests with:
```bash
pytest backend/testing/test_gemini_agent.py -v
```

## Example Scenarios

### Emergency Situation
```python
response = await assistant.generate_response(
    message="Мне очень плохо, давит в груди!",
    language="ru",
    intent="emergency"
)
# Returns emergency guidance with immediate action steps
```

### Medical Inquiry
```python
response = await assistant.generate_response(
    message="Что у меня за болезнь?",
    language="ru",
    intent="diagnosis"
)
# Returns refusal to diagnose with medical disclaimer
```

### General Information
```python
response = await assistant.generate_response(
    message="Какие у вас есть специалисты?",
    language="ru",
    intent="info"
)
# Returns helpful information about clinic services
```

## Performance Considerations

- Uses Gemini 1.5 Flash model for optimal speed/quality balance
- Implements conversation context limits (last 5 messages)
- Includes configurable retry policies for API throttling
- Async/await pattern for non-blocking operations