# ConversationManager

The `ConversationManager` class handles asynchronous Redis-based conversation storage with integrated language detection and entity extraction for medical conversations.

## Features

### 1. Redis-Based Conversation Storage
- **Async message append**: Store user and assistant messages with optional metadata
- **History retrieval**: Get conversation history with optional limit
- **Session management**: Clear sessions when conversations end
- **UTC timestamps**: All messages include ISO-formatted UTC timestamps
- **Session key format**: `conversation:session:{session_id}`

### 2. Language Detection
- **Supported languages**: Russian (ru), Kazakh (kz), English (en)
- **Detection methods**:
  - From raw text using langdetect
  - From conversation history (analyzes user messages)
- **Confidence threshold**: 0.5 (configurable)
- **Cyrillic fallback**: Detects Cyrillic script and defaults to Russian if needed
- **Robust error handling**: Defaults to English on detection errors

### 3. Entity Extraction
Extracts structured information from conversations using regex patterns and NLP rules:

- **name**: Patient name (capitalized first/last name pattern)
- **phone**: Phone number in Russian/Kazakh formats (+7, 8 prefixes)
- **doctor**: Doctor title or specialty (supports Russian and Kazakh)
- **preferred_time**: Appointment time preferences (HH:MM format or text)
- **symptoms**: Medical symptoms using keyword matching

#### Supported Specialties
Russian: врач, доктор, терапевт, кардиолог, невролог, хирург, педиатр, гинеколог, уролог, ортопед, стоматолог, окулист, гастроэнтеролог, дерматолог, офтальмолог, иммунолог, пульмонолог

Kazakh: дәрігер, мамандық

#### Symptom Keywords
**Russian**: боль, головная, горло, кашель, температура, озноб, тошнота, рвота, диарея, запор, слабость, усталость, головокружение, кружится, мигрень, давит, колет, ломит, чешется, зуд, сыпь, покраснение, отек, груди

**Kazakh**: ауру, басындағы, құрысындағы, өту, температурасы, озноб, тысу, құс, шалындықты, құрсақ, сілтеу, шаршау, басы айналды, басы ауыр, найзағай, сатуынса

### 4. Session Information
Get comprehensive session details including:
- Message count
- Detected language and confidence
- Extracted entities
- First and last message timestamps

## Installation

The ConversationManager is available in the backend package:

```python
from backend.core import ConversationManager
```

## Usage

### Basic Setup

```python
from backend.core import ConversationManager

# Initialize manager (requires configured Redis)
manager = ConversationManager()
```

### Append Messages

```python
import asyncio

async def handle_conversation():
    session_id = "patient_123"
    
    # Store user message
    await manager.append_message(
        session_id=session_id,
        role="user",
        content="Мне нужна запись к врачу",
        meta={"source": "telegram", "user_id": "12345"}
    )
    
    # Store assistant response
    await manager.append_message(
        session_id=session_id,
        role="assistant",
        content="Рада помочь! Какой врач вам нужен?"
    )

asyncio.run(handle_conversation())
```

### Retrieve Conversation History

```python
# Get all messages
history = await manager.get_history(session_id)

# Get last 10 messages
recent_history = await manager.get_history(session_id, limit=10)

# Process history
for msg in history:
    print(f"{msg['role']}: {msg['content']}")
    print(f"  Timestamp: {msg['timestamp']}")
    print(f"  Metadata: {msg['meta']}")
```

### Detect Language

```python
# From text
language, confidence = manager.detect_language(
    text="Здравствуйте, мне нужна помощь"
)
print(f"Detected: {language} ({confidence:.2f})")
# Output: Detected: ru (0.95)

# From conversation history
language, confidence = manager.detect_language(history=history)
print(f"Conversation language: {language}")
```

### Extract Entities

```python
entities = manager.extract_entities(history)

print(f"Patient name: {entities['name']}")
print(f"Phone: {entities['phone']}")
print(f"Doctor specialty: {entities['doctor']}")
print(f"Preferred time: {entities['preferred_time']}")
print(f"Symptoms: {entities['symptoms']}")
```

### Get Session Information

```python
session_info = await manager.get_session_info(session_id)

print(f"Messages: {session_info['message_count']}")
print(f"Language: {session_info['detected_language']}")
print(f"Entities: {session_info['entities']}")
```

### Clear Session

```python
# Remove all messages for a session
await manager.clear_session(session_id)
```

## Configuration

The ConversationManager uses settings from `backend/config/settings.py`:

```python
# Required:
REDIS_URL=redis://localhost:6379/0

# Optional:
ENABLE_LANGDETECT=true
ENABLE_FASTTEXT=false
```

## Data Format

### Message Structure

```json
{
  "role": "user",
  "content": "Message text",
  "timestamp": "2024-01-15T10:30:45.123456+00:00",
  "meta": {
    "source": "telegram",
    "user_id": "12345"
  }
}
```

### Entity Structure

```json
{
  "name": "Иван Петров",
  "phone": "+7-900-123-45-67",
  "doctor": "кардиолог",
  "preferred_time": "14:30",
  "symptoms": "боль, головокружение"
}
```

## Testing

Comprehensive test suite (42 tests) covering:
- Message storage and retrieval
- Language detection (Russian, Kazakh, English)
- Entity extraction (names, phones, doctors, times, symptoms)
- Session management
- Serialization helpers
- Edge cases and error handling

Run tests:
```bash
pytest backend/testing/test_conversation_manager.py -v
```

## Implementation Details

### Redis Key Structure
- Session messages: `conversation:session:{session_id}` (Redis list)
- Messages stored as JSON strings
- Automatic expiration not configured (can be added if needed)

### Language Detection Algorithm
1. Try langdetect with confidence threshold (0.5)
2. If threshold not met, check for Cyrillic script
3. Map detected language code to supported language (kk → kz, ru → ru)
4. Default to English if detection fails

### Entity Extraction Algorithm
1. Combine all user messages in history
2. Apply regex patterns for structured extraction
3. Use keyword matching for symptoms
4. Handle case variations in Cyrillic text
5. Return structured dictionary with optional fields

## Error Handling

- Empty session_id: ValueError
- Invalid role: ValueError (must be 'user', 'assistant', 'system')
- Empty content: ValueError
- Redis connection errors: Logged and re-raised
- Language detection errors: Log warning, default to English
- Entity extraction: Returns None for missing entities

## Performance Considerations

- Uses async/await for non-blocking Redis operations
- Lazy loading of symptom keywords
- Compiled regex patterns cached at initialization
- Message limit queries use Redis list ranges (O(N) but limited)
- Language detection may be expensive for long text (consider caching)

## Examples

See `examples/conversation_manager_example.py` for complete examples including:
- Store and retrieve conversation history
- Language detection on medical utterances
- Entity extraction from detailed conversations
- Session information retrieval
- Session cleanup
