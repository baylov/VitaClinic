"""Unit tests for Gemini agent."""

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.core.gemini_agent import HumanLikeAssistant


class TestHumanLikeAssistant:
    """Test cases for HumanLikeAssistant class."""

    @pytest.fixture
    def assistant(self) -> HumanLikeAssistant:
        """Create a HumanLikeAssistant instance for testing."""
        with patch("backend.core.gemini_agent.genai.configure"):
            with patch("backend.core.gemini_agent.genai.GenerativeModel"):
                return HumanLikeAssistant()

    @pytest.fixture
    def mock_gemini_response(self) -> MagicMock:
        """Create a mock Gemini response."""
        response = MagicMock()
        response.text = "Здравствуйте! Я Айгуль, рада помочь вам с информацией о нашей клинике."
        return response

    def test_initialization(self) -> None:
        """Test that HumanLikeAssistant initializes correctly."""
        with patch("backend.core.gemini_agent.genai.configure") as mock_configure:
            with patch("backend.core.gemini_agent.genai.GenerativeModel") as mock_model:
                assistant = HumanLikeAssistant()
                
                mock_configure.assert_called_once()
                mock_model.assert_called_once()
                assert hasattr(assistant, 'model')
                assert hasattr(assistant, 'base_persona')
                assert hasattr(assistant, 'safety_settings')

    def test_get_language_specific_prompt_russian(self, assistant: HumanLikeAssistant) -> None:
        """Test language-specific prompt for Russian."""
        prompt = assistant._get_language_specific_prompt("ru")
        assert "Отвечай на русском языке" in prompt
        assert "Айгуль" in prompt

    def test_get_language_specific_prompt_kazakh(self, assistant: HumanLikeAssistant) -> None:
        """Test language-specific prompt for Kazakh."""
        prompt = assistant._get_language_specific_prompt("kz")
        assert "Қазақ тілінде жауап беру керек" in prompt
        assert "Айгуль" in prompt

    def test_get_emergency_response_russian(self, assistant: HumanLikeAssistant) -> None:
        """Test emergency response in Russian."""
        response = assistant._get_emergency_response("ru")
        assert "ТРЕБУЕТСЯ НЕОТЛОЖНАЯ ПОМОЩЬ" in response
        assert "103" in response

    def test_get_emergency_response_kazakh(self, assistant: HumanLikeAssistant) -> None:
        """Test emergency response in Kazakh."""
        response = assistant._get_emergency_response("kz")
        assert "ТЕРМІН ЖӘРДЕМ ҚАЖЕТ" in response
        assert "103" in response

    def test_get_medical_disclaimer_russian(self, assistant: HumanLikeAssistant) -> None:
        """Test medical disclaimer in Russian."""
        disclaimer = assistant._get_medical_disclaimer("ru")
        assert "не заменяет медицинскую консультацию" in disclaimer

    def test_get_medical_disclaimer_kazakh(self, assistant: HumanLikeAssistant) -> None:
        """Test medical disclaimer in Kazakh."""
        disclaimer = assistant._get_medical_disclaimer("kz")
        assert "медициналық кеңес орнына қолданылмайды" in disclaimer

    def test_build_conversation_context(self, assistant: HumanLikeAssistant) -> None:
        """Test conversation context building."""
        history = [
            {"role": "user", "content": "Здравствуйте"},
            {"role": "assistant", "content": "Здравствуйте! Чем могу помочь?"}
        ]
        intent = "greeting"
        entities = {"symptom": "головная боль"}
        rag_context = "Наши врачи специализируются на..."

        context = assistant._build_conversation_context(history, intent, entities, rag_context)
        
        assert "История разговора:" in context
        assert "Пользователь: Здравствуйте" in context
        assert "Айгуль: Здравствуйте! Чем могу помочь?" in context
        assert "Намерение пользователя: greeting" in context
        assert "Извлеченные сущности: symptom: головная боль" in context
        assert "Релевантная информация: Наши врачи специализируются на..." in context

    @pytest.mark.asyncio
    async def test_generate_response_emergency_intent(self, assistant: HumanLikeAssistant) -> None:
        """Test response generation for emergency intent."""
        result = await assistant.generate_response(
            message="Мне очень плохо",
            language="ru",
            intent="emergency"
        )

        assert "ТРЕБУЕТСЯ НЕОТЛОЖНАЯ ПОМОЩЬ" in result["text"]
        assert result["is_emergency"] is True
        assert "call_emergency" in result["follow_up_actions"]
        assert "visit_hospital" in result["follow_up_actions"]

    @pytest.mark.asyncio
    async def test_generate_response_diagnosis_intent(self, assistant: HumanLikeAssistant) -> None:
        """Test response generation for diagnosis intent."""
        result = await assistant.generate_response(
            message="Что у меня за болезнь?",
            language="ru",
            intent="diagnosis"
        )

        assert "не имею права ставить диагнозы" in result["text"]
        assert "не заменяет медицинскую консультацию" in result["text"]
        assert result["requires_medical_consultation"] is True
        assert "consult_doctor" in result["follow_up_actions"]

    @pytest.mark.asyncio
    async def test_generate_response_medical_intent_with_disclaimer(
        self, 
        assistant: HumanLikeAssistant,
        mock_gemini_response: MagicMock
    ) -> None:
        """Test response generation for medical intent includes disclaimer."""
        with patch.object(assistant, '_generate_with_retry', return_value=mock_gemini_response.text):
            result = await assistant.generate_response(
                message="У меня болит голова",
                language="ru",
                intent="medical"
            )

            assert mock_gemini_response.text in result["text"]
            assert "не заменяет медицинскую консультацию" in result["text"]
            assert result["requires_medical_consultation"] is True

    @pytest.mark.asyncio
    async def test_generate_response_kazakh_language(
        self,
        assistant: HumanLikeAssistant,
        mock_gemini_response: MagicMock
    ) -> None:
        """Test response generation in Kazakh language."""
        mock_gemini_response.text = "Сәлем! Мен Айгуль, клиника туралы ақпарат беруға дайынмын."
        
        with patch.object(assistant, '_generate_with_retry', return_value=mock_gemini_response.text):
            result = await assistant.generate_response(
                message="Сәлем, клиника туралы айт",
                language="kz"
            )

            assert mock_gemini_response.text in result["text"]
            assert result["is_emergency"] is False

    @pytest.mark.asyncio
    async def test_generate_response_with_context(
        self,
        assistant: HumanLikeAssistant,
        mock_gemini_response: MagicMock
    ) -> None:
        """Test response generation with full context."""
        history = [{"role": "user", "content": "Здравствуйте"}]
        entities = {"department": "терапия"}
        rag_context = "Терапевтическое отделение работает с 8:00 до 20:00"

        with patch.object(assistant, '_generate_with_retry', return_value=mock_gemini_response.text):
            result = await assistant.generate_response(
                message="Записаться к терапевту",
                language="ru",
                history=history,
                intent="appointment",
                entities=entities,
                rag_context=rag_context
            )

            assert mock_gemini_response.text in result["text"]
            assert "schedule_appointment" in result["follow_up_actions"]
            assert "check_availability" in result["follow_up_actions"]

    @pytest.mark.asyncio
    async def test_generate_with_retry_success(
        self,
        assistant: HumanLikeAssistant,
        mock_gemini_response: MagicMock
    ) -> None:
        """Test successful generation with retry."""
        with patch('asyncio.to_thread', return_value=mock_gemini_response):
            result = await assistant._generate_with_retry("test prompt")
            assert result == mock_gemini_response.text

    @pytest.mark.asyncio
    async def test_generate_with_retry_rate_limit(self, assistant: HumanLikeAssistant) -> None:
        """Test retry logic with rate limiting."""
        # First call raises rate limit error, second succeeds
        mock_response = MagicMock()
        mock_response.text = "Success after retry"
        
        with patch('asyncio.to_thread') as mock_thread:
            mock_thread.side_effect = [
                Exception("quota exceeded"),
                mock_response
            ]
            with patch('asyncio.sleep') as mock_sleep:
                result = await assistant._generate_with_retry("test prompt")
                
                assert result == mock_response.text
                mock_sleep.assert_called_once_with(1)  # 2^0 = 1 second wait

    @pytest.mark.asyncio
    async def test_generate_with_retry_max_retries_exceeded(self, assistant: HumanLikeAssistant) -> None:
        """Test retry logic when max retries are exceeded."""
        with patch('asyncio.to_thread') as mock_thread:
            mock_thread.side_effect = Exception("quota exceeded")
            
            with pytest.raises(Exception, match="Failed to generate response after retries"):
                await assistant._generate_with_retry("test prompt")
            
            # Should be called 3 times (max_retries)
            assert mock_thread.call_count == 3

    def test_determine_follow_up_actions(self, assistant: HumanLikeAssistant) -> None:
        """Test follow-up actions determination."""
        # Test appointment intent
        actions = assistant._determine_follow_up_actions("appointment", "ru")
        assert "schedule_appointment" in actions
        assert "check_availability" in actions

        # Test medical intent
        actions = assistant._determine_follow_up_actions("medical", "ru")
        assert "consult_doctor" in actions
        assert "find_specialist" in actions

        # Test info intent
        actions = assistant._determine_follow_up_actions("info", "ru")
        assert "provide_information" in actions
        assert "show_services" in actions

        # Test contact intent
        actions = assistant._determine_follow_up_actions("contact", "ru")
        assert "show_contact_info" in actions
        assert "show_working_hours" in actions

        # Test no intent
        actions = assistant._determine_follow_up_actions(None, "ru")
        assert actions == []

    def test_get_fallback_response_russian(self, assistant: HumanLikeAssistant) -> None:
        """Test fallback response in Russian."""
        result = assistant._get_fallback_response("ru")
        
        assert "технические сложности" in result["text"]
        assert "contact_clinic" in result["follow_up_actions"]
        assert result["is_fallback"] is True

    def test_get_fallback_response_kazakh(self, assistant: HumanLikeAssistant) -> None:
        """Test fallback response in Kazakh."""
        result = assistant._get_fallback_response("kz")
        
        assert "техникалық қиындықтар" in result["text"]
        assert "contact_clinic" in result["follow_up_actions"]
        assert result["is_fallback"] is True

    @pytest.mark.asyncio
    async def test_generate_response_exception_handling(self, assistant: HumanLikeAssistant) -> None:
        """Test exception handling in response generation."""
        with patch.object(assistant, '_generate_with_retry', side_effect=Exception("API error")):
            result = await assistant.generate_response(
                message="test message",
                language="ru"
            )

            assert "технические сложности" in result["text"]
            assert result["is_fallback"] is True

    def test_persona_contains_required_elements(self, assistant: HumanLikeAssistant) -> None:
        """Test that persona prompt contains all required elements."""
        persona = assistant.base_persona
        
        # Check persona characteristics
        assert "Айгуль" in persona
        assert "теплый" in persona
        assert "эмпатичный" in persona
        assert "Профессиональная" in persona
        
        # Check safety rules
        assert "НИКОГДА не ставь диагнозы" in persona
        assert "ВСЕГДА предлагай консультацию с врачом" in persona
        assert "дисклеймеры" in persona
        
        # Check language instructions
        assert "на том же языке" in persona
        assert "русский или казахский" in persona