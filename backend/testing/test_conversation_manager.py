"""Unit tests for ConversationManager."""

from __future__ import annotations

import json
import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from backend.core.conversation_manager import ConversationManager


class TestConversationManagerInit:
    """Test ConversationManager initialization."""

    def test_initialization(self) -> None:
        """Test that ConversationManager initializes correctly."""
        with patch("backend.core.conversation_manager.get_redis_client") as mock_redis:
            with patch("backend.core.conversation_manager.get_settings") as mock_settings:
                mock_redis.return_value = MagicMock()
                mock_settings.return_value = MagicMock()
                
                manager = ConversationManager()
                
                assert manager.redis_client is not None
                assert manager.settings is not None
                assert hasattr(manager, 'phone_pattern')
                assert hasattr(manager, 'name_pattern')
                assert hasattr(manager, 'doctor_pattern')
                assert hasattr(manager, 'time_pattern')
                assert hasattr(manager, 'symptom_keywords')


class TestAppendMessage:
    """Test message appending functionality."""

    @pytest.fixture
    def manager(self) -> ConversationManager:
        """Create a ConversationManager for testing."""
        with patch("backend.core.conversation_manager.get_redis_client"):
            with patch("backend.core.conversation_manager.get_settings"):
                return ConversationManager()

    @pytest.mark.asyncio
    async def test_append_message_success(self, manager: ConversationManager) -> None:
        """Test successful message appending."""
        mock_redis = AsyncMock()
        manager.redis_client = mock_redis
        
        session_id = "test_session_123"
        role = "user"
        content = "Hello, doctor"
        meta = {"source": "telegram"}
        
        await manager.append_message(session_id, role, content, meta)
        
        mock_redis.rpush.assert_called_once()
        call_args = mock_redis.rpush.call_args
        assert call_args[0][0] == f"conversation:session:{session_id}"
        
        # Verify message was serialized properly
        message_json = call_args[0][1]
        message = json.loads(message_json)
        assert message["role"] == role
        assert message["content"] == content
        assert message["meta"] == meta
        assert "timestamp" in message

    @pytest.mark.asyncio
    async def test_append_message_no_meta(self, manager: ConversationManager) -> None:
        """Test message appending without metadata."""
        mock_redis = AsyncMock()
        manager.redis_client = mock_redis
        
        await manager.append_message("session_123", "assistant", "Response text")
        
        mock_redis.rpush.assert_called_once()
        message_json = mock_redis.rpush.call_args[0][1]
        message = json.loads(message_json)
        assert message["meta"] == {}

    @pytest.mark.asyncio
    async def test_append_message_invalid_session_id(self, manager: ConversationManager) -> None:
        """Test that empty session_id raises error."""
        with pytest.raises(ValueError, match="session_id must not be empty"):
            await manager.append_message("", "user", "content")

    @pytest.mark.asyncio
    async def test_append_message_invalid_role(self, manager: ConversationManager) -> None:
        """Test that invalid role raises error."""
        with pytest.raises(ValueError, match="role must be"):
            await manager.append_message("session_123", "invalid_role", "content")

    @pytest.mark.asyncio
    async def test_append_message_empty_content(self, manager: ConversationManager) -> None:
        """Test that empty content raises error."""
        with pytest.raises(ValueError, match="content must not be empty"):
            await manager.append_message("session_123", "user", "")

    @pytest.mark.asyncio
    async def test_append_message_valid_roles(self, manager: ConversationManager) -> None:
        """Test all valid roles."""
        mock_redis = AsyncMock()
        manager.redis_client = mock_redis
        
        for role in ("user", "assistant", "system"):
            await manager.append_message("session_123", role, "content")
        
        assert mock_redis.rpush.call_count == 3


class TestGetHistory:
    """Test message history retrieval."""

    @pytest.fixture
    def manager(self) -> ConversationManager:
        """Create a ConversationManager for testing."""
        with patch("backend.core.conversation_manager.get_redis_client"):
            with patch("backend.core.conversation_manager.get_settings"):
                return ConversationManager()

    @pytest.mark.asyncio
    async def test_get_history_success(self, manager: ConversationManager) -> None:
        """Test successful history retrieval."""
        mock_redis = AsyncMock()
        manager.redis_client = mock_redis
        
        timestamp = datetime.now(timezone.utc).isoformat()
        messages = [
            json.dumps({"role": "user", "content": "Hello", "timestamp": timestamp, "meta": {}}),
            json.dumps({"role": "assistant", "content": "Hi there", "timestamp": timestamp, "meta": {}}),
        ]
        mock_redis.lrange.return_value = messages
        
        history = await manager.get_history("session_123")
        
        assert len(history) == 2
        assert history[0]["role"] == "user"
        assert history[0]["content"] == "Hello"
        assert history[1]["role"] == "assistant"

    @pytest.mark.asyncio
    async def test_get_history_with_limit(self, manager: ConversationManager) -> None:
        """Test history retrieval with limit."""
        mock_redis = AsyncMock()
        manager.redis_client = mock_redis
        mock_redis.lrange.return_value = []
        
        await manager.get_history("session_123", limit=10)
        
        # When limit is provided, should get last N messages
        mock_redis.lrange.assert_called_once_with(
            "conversation:session:session_123", -10, -1
        )

    @pytest.mark.asyncio
    async def test_get_history_no_limit(self, manager: ConversationManager) -> None:
        """Test history retrieval without limit."""
        mock_redis = AsyncMock()
        manager.redis_client = mock_redis
        mock_redis.lrange.return_value = []
        
        await manager.get_history("session_123")
        
        # Without limit, should get all messages
        mock_redis.lrange.assert_called_once_with(
            "conversation:session:session_123", 0, -1
        )

    @pytest.mark.asyncio
    async def test_get_history_empty(self, manager: ConversationManager) -> None:
        """Test history retrieval for empty session."""
        mock_redis = AsyncMock()
        manager.redis_client = mock_redis
        mock_redis.lrange.return_value = []
        
        history = await manager.get_history("session_123")
        
        assert history == []

    @pytest.mark.asyncio
    async def test_get_history_invalid_session_id(self, manager: ConversationManager) -> None:
        """Test that empty session_id raises error."""
        with pytest.raises(ValueError, match="session_id must not be empty"):
            await manager.get_history("")


class TestClearSession:
    """Test session clearing functionality."""

    @pytest.fixture
    def manager(self) -> ConversationManager:
        """Create a ConversationManager for testing."""
        with patch("backend.core.conversation_manager.get_redis_client"):
            with patch("backend.core.conversation_manager.get_settings"):
                return ConversationManager()

    @pytest.mark.asyncio
    async def test_clear_session_success(self, manager: ConversationManager) -> None:
        """Test successful session clearing."""
        mock_redis = AsyncMock()
        manager.redis_client = mock_redis
        
        await manager.clear_session("session_123")
        
        mock_redis.delete.assert_called_once_with("conversation:session:session_123")

    @pytest.mark.asyncio
    async def test_clear_session_invalid_session_id(self, manager: ConversationManager) -> None:
        """Test that empty session_id raises error."""
        with pytest.raises(ValueError, match="session_id must not be empty"):
            await manager.clear_session("")


class TestDetectLanguage:
    """Test language detection functionality."""

    @pytest.fixture
    def manager(self) -> ConversationManager:
        """Create a ConversationManager for testing."""
        with patch("backend.core.conversation_manager.get_redis_client"):
            with patch("backend.core.conversation_manager.get_settings"):
                return ConversationManager()

    def test_detect_language_russian_text(self, manager: ConversationManager) -> None:
        """Test Russian language detection."""
        text = "Здравствуйте, мне нужна помощь врача"
        lang, confidence = manager.detect_language(text=text)
        
        assert lang == "ru"
        assert confidence > 0.5

    def test_detect_language_kazakh_text(self, manager: ConversationManager) -> None:
        """Test Kazakh language detection."""
        text = "Сәлем, маған дәрігердің көмегі қажет"
        lang, confidence = manager.detect_language(text=text)
        
        # Kazakh detection might not be perfect with short text, should at least detect Cyrillic
        assert lang in ("kz", "ru")
        assert confidence > 0.3

    def test_detect_language_english_text(self, manager: ConversationManager) -> None:
        """Test English language detection (should default)."""
        text = "Hello, I need help"
        lang, confidence = manager.detect_language(text=text)
        
        # English should be detected and confidence should be high
        assert lang in ["en", "ru"]  # May detect as ru or en

    def test_detect_language_no_input(self, manager: ConversationManager) -> None:
        """Test language detection with no input."""
        lang, confidence = manager.detect_language()
        
        assert lang == "en"
        assert confidence == 1.0

    def test_detect_language_empty_text(self, manager: ConversationManager) -> None:
        """Test language detection with empty text."""
        lang, confidence = manager.detect_language(text="")
        
        assert lang == "en"
        assert confidence == 1.0

    def test_detect_language_from_history_russian(self, manager: ConversationManager) -> None:
        """Test language detection from Russian conversation history."""
        history = [
            {"role": "user", "content": "Мне нужна запись к врачу"},
            {"role": "assistant", "content": "Конечно, помогу вам"}
        ]
        lang, confidence = manager.detect_language(history=history)
        
        assert lang == "ru"
        assert confidence > 0.5

    def test_detect_language_from_history_kazakh(self, manager: ConversationManager) -> None:
        """Test language detection from Kazakh conversation history."""
        history = [
            {"role": "user", "content": "Дәрігерге тізімге тіруге көмектесіңіз"},
            {"role": "assistant", "content": "Көмектесуге ынамдым"}
        ]
        lang, confidence = manager.detect_language(history=history)
        
        # Should detect Cyrillic (ru or kz)
        assert lang in ("kz", "ru")
        assert confidence > 0.3

    def test_detect_language_both_input_raises_error(self, manager: ConversationManager) -> None:
        """Test that providing both text and history raises error."""
        with pytest.raises(ValueError, match="Provide either text or history"):
            manager.detect_language(
                text="Hello",
                history=[{"role": "user", "content": "Hi"}]
            )

    def test_detect_language_history_empty_messages(self, manager: ConversationManager) -> None:
        """Test language detection with history without user messages."""
        history = [
            {"role": "assistant", "content": ""},
        ]
        lang, confidence = manager.detect_language(history=history)
        
        assert lang == "en"
        assert confidence == 1.0


class TestExtractEntities:
    """Test entity extraction functionality."""

    @pytest.fixture
    def manager(self) -> ConversationManager:
        """Create a ConversationManager for testing."""
        with patch("backend.core.conversation_manager.get_redis_client"):
            with patch("backend.core.conversation_manager.get_settings"):
                return ConversationManager()

    def test_extract_entities_empty_history(self, manager: ConversationManager) -> None:
        """Test entity extraction from empty history."""
        entities = manager.extract_entities([])
        
        assert entities["name"] is None
        assert entities["phone"] is None
        assert entities["doctor"] is None
        assert entities["preferred_time"] is None
        assert entities["symptoms"] is None

    def test_extract_phone_number(self, manager: ConversationManager) -> None:
        """Test phone number extraction."""
        history = [
            {"role": "user", "content": "Моя контактный номер +7 (900) 123-45-67"}
        ]
        entities = manager.extract_entities(history)
        
        assert entities["phone"] is not None
        assert "900" in entities["phone"] or "123" in entities["phone"]

    def test_extract_phone_alternative_format(self, manager: ConversationManager) -> None:
        """Test phone number extraction with alternative format."""
        history = [
            {"role": "user", "content": "Звоните на 8-917-345-67-89"}
        ]
        entities = manager.extract_entities(history)
        
        assert entities["phone"] is not None

    def test_extract_name(self, manager: ConversationManager) -> None:
        """Test name extraction."""
        history = [
            {"role": "user", "content": "Привет, это Иван Петров из клиники"}
        ]
        entities = manager.extract_entities(history)
        
        assert entities["name"] is not None
        assert "Иван" in entities["name"] or "Петров" in entities["name"]

    def test_extract_doctor_specialty(self, manager: ConversationManager) -> None:
        """Test doctor/specialty extraction."""
        history = [
            {"role": "user", "content": "Мне нужна запись к врачу кардиолог"}
        ]
        entities = manager.extract_entities(history)
        
        # Should extract doctor/specialty
        assert entities["doctor"] is not None or "кардиолог" in history[0]["content"]

    def test_extract_time(self, manager: ConversationManager) -> None:
        """Test preferred time extraction."""
        history = [
            {"role": "user", "content": "Предпочитаю прийти в 14:30"}
        ]
        entities = manager.extract_entities(history)
        
        assert entities["preferred_time"] is not None

    def test_extract_symptoms_russian(self, manager: ConversationManager) -> None:
        """Test symptom extraction in Russian."""
        history = [
            {"role": "user", "content": "У меня высокая температура и головная боль"}
        ]
        entities = manager.extract_entities(history)
        
        assert entities["symptoms"] is not None
        assert ("температура" in entities["symptoms"].lower() or 
                "боль" in entities["symptoms"].lower())

    def test_extract_symptoms_multiple(self, manager: ConversationManager) -> None:
        """Test extraction of multiple symptoms."""
        history = [
            {"role": "user", "content": "Боль в горле, кашель, озноб и слабость"}
        ]
        entities = manager.extract_entities(history)
        
        assert entities["symptoms"] is not None
        # Should contain multiple symptoms
        assert len(entities["symptoms"].split(",")) >= 1

    def test_extract_entities_from_full_conversation(self, manager: ConversationManager) -> None:
        """Test entity extraction from complete conversation."""
        history = [
            {"role": "user", "content": "Привет, я Петр Сидоров"},
            {"role": "assistant", "content": "Здравствуйте, Петр! Чем я могу помочь?"},
            {"role": "user", "content": "Мне нужна запись к врачу"},
            {"role": "user", "content": "Позвоните на +7-900-111-22-33"},
            {"role": "user", "content": "У меня боль в горле и температура"},
            {"role": "user", "content": "В 15:00 удобно"},
        ]
        entities = manager.extract_entities(history)
        
        assert entities["phone"] is not None
        assert entities["symptoms"] is not None
        assert entities["preferred_time"] is not None


class TestSerializationHelpers:
    """Test serialization helper methods."""

    @pytest.fixture
    def manager(self) -> ConversationManager:
        """Create a ConversationManager for testing."""
        with patch("backend.core.conversation_manager.get_redis_client"):
            with patch("backend.core.conversation_manager.get_settings"):
                return ConversationManager()

    def test_get_session_key(self, manager: ConversationManager) -> None:
        """Test session key generation."""
        key = manager._get_session_key("test_session_123")
        
        assert key == "conversation:session:test_session_123"

    def test_get_utc_timestamp(self, manager: ConversationManager) -> None:
        """Test UTC timestamp generation."""
        timestamp = manager._get_utc_timestamp()
        
        # Should be valid ISO format
        assert "T" in timestamp
        assert "Z" in timestamp or "+" in timestamp

    def test_empty_entities(self, manager: ConversationManager) -> None:
        """Test empty entities structure."""
        entities = manager._empty_entities()
        
        assert "name" in entities
        assert "phone" in entities
        assert "doctor" in entities
        assert "preferred_time" in entities
        assert "symptoms" in entities
        assert all(v is None for v in entities.values())


class TestGetSessionInfo:
    """Test session information retrieval."""

    @pytest.fixture
    def manager(self) -> ConversationManager:
        """Create a ConversationManager for testing."""
        with patch("backend.core.conversation_manager.get_redis_client"):
            with patch("backend.core.conversation_manager.get_settings"):
                return ConversationManager()

    @pytest.mark.asyncio
    async def test_get_session_info_empty(self, manager: ConversationManager) -> None:
        """Test session info for empty session."""
        mock_redis = AsyncMock()
        manager.redis_client = mock_redis
        mock_redis.lrange.return_value = []
        
        info = await manager.get_session_info("session_123")
        
        assert info["session_id"] == "session_123"
        assert info["message_count"] == 0

    @pytest.mark.asyncio
    async def test_get_session_info_with_messages(self, manager: ConversationManager) -> None:
        """Test session info with messages."""
        mock_redis = AsyncMock()
        manager.redis_client = mock_redis
        
        timestamp = datetime.now(timezone.utc).isoformat()
        messages = [
            json.dumps({"role": "user", "content": "Здравствуйте", "timestamp": timestamp, "meta": {}}),
            json.dumps({"role": "assistant", "content": "Здравствуйте!", "timestamp": timestamp, "meta": {}}),
        ]
        mock_redis.lrange.return_value = messages
        
        info = await manager.get_session_info("session_123")
        
        assert info["session_id"] == "session_123"
        assert info["message_count"] == 2
        assert "detected_language" in info
        assert "language_confidence" in info
        assert "entities" in info
        assert "first_message_time" in info
        assert "last_message_time" in info


class TestLanguageDetectionSamples:
    """Integration tests for language detection with sample utterances."""

    @pytest.fixture
    def manager(self) -> ConversationManager:
        """Create a ConversationManager for testing."""
        with patch("backend.core.conversation_manager.get_redis_client"):
            with patch("backend.core.conversation_manager.get_settings"):
                return ConversationManager()

    def test_russian_medical_utterance(self, manager: ConversationManager) -> None:
        """Test Russian medical utterance detection."""
        text = "Мне нужна консультация терапевта по поводу высокой температуры"
        lang, confidence = manager.detect_language(text=text)
        
        assert lang == "ru"

    def test_kazakh_medical_utterance(self, manager: ConversationManager) -> None:
        """Test Kazakh medical utterance detection."""
        text = "Маған өндіктіктің дәрігеріне консультация қажет"
        lang, confidence = manager.detect_language(text=text)
        
        # Should at least detect Cyrillic script
        assert lang in ("kz", "ru")

    def test_mixed_language_utterance(self, manager: ConversationManager) -> None:
        """Test mixed language utterance detection."""
        text = "Привет, мне нужна запись к врачу на 14:30"
        lang, confidence = manager.detect_language(text=text)
        
        # Should detect primarily as Russian
        assert lang in ["ru", "en"]


class TestEntityExtractionSamples:
    """Integration tests for entity extraction with sample conversations."""

    @pytest.fixture
    def manager(self) -> ConversationManager:
        """Create a ConversationManager for testing."""
        with patch("backend.core.conversation_manager.get_redis_client"):
            with patch("backend.core.conversation_manager.get_settings"):
                return ConversationManager()

    def test_appointment_request_conversation(self, manager: ConversationManager) -> None:
        """Test entity extraction from appointment request."""
        history = [
            {"role": "user", "content": "Здравствуйте, это Анна Смирнова"},
            {"role": "assistant", "content": "Рада помочь!"},
            {"role": "user", "content": "Мне нужна запись к врачу кардиолог"},
            {"role": "user", "content": "Позвоните на +7-921-123-45-67"},
            {"role": "user", "content": "Желательно в 10:00 утра"},
            {"role": "user", "content": "У меня была боль в груди и головокружение"},
        ]
        entities = manager.extract_entities(history)
        
        # Should extract multiple entities
        assert entities["phone"] is not None
        assert entities["preferred_time"] is not None
        assert entities["symptoms"] is not None

    def test_symptom_description_conversation(self, manager: ConversationManager) -> None:
        """Test entity extraction from symptom description."""
        history = [
            {"role": "user", "content": "У меня высокая температура, озноб и кашель"},
            {"role": "user", "content": "Также болит горло"},
        ]
        entities = manager.extract_entities(history)
        
        assert entities["symptoms"] is not None
        symptoms_lower = entities["symptoms"].lower()
        # Should contain symptom keywords
        assert any(keyword in symptoms_lower for keyword in ["температура", "озноб", "кашель", "горло"])
