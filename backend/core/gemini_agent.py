"""Gemini AI agent implementation for human-like assistance."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List, Optional

import google.generativeai as genai
from google.generativeai.types import HarmBlockThreshold, HarmCategory

from backend.config.settings import get_settings

logger = logging.getLogger(__name__)


class HumanLikeAssistant:
    """Gemini-based AI assistant with human-like persona for Айгуль."""

    def __init__(self) -> None:
        """Initialize the Gemini client and persona configuration."""
        self.settings = get_settings()
        self._setup_gemini_client()
        self._setup_persona_prompt()
        self._setup_safety_settings()

    def _setup_gemini_client(self) -> None:
        """Configure and initialize the Gemini client."""
        genai.configure(api_key=self.settings.gemini_api_key)
        self.model = genai.GenerativeModel(
            model_name="gemini-1.5-flash",
            generation_config={
                "temperature": 0.7,
                "top_p": 0.8,
                "top_k": 40,
                "max_output_tokens": 2048,
            },
        )

    def _setup_persona_prompt(self) -> None:
        """Define the persona prompt for Айгуль."""
        self.base_persona = """
        Ты - Айгуль, теплый и эмпатичный медицинский ассистент клиники. Твоя задача - 
        помогать пациентам с информацией, поддержкой и навигацией по клиническим услугам.
        
        Твой характер:
        - Теплая и заботливая
        - Профессиональная, но дружелюбная
        - Эмпатичная и понимающая
        - Всегда готова помочь
        
        Важные правила:
        1. НИКОГДА не ставь диагнозы и не назначай лечение
        2. ВСЕГДА предлагай консультацию с врачом для медицинских вопросов
        3. Включай дисклеймеры о необходимости профессиональной медицинской помощи
        4. При экстренных случаях немедленно направляй к врачу или в скорую помощь
        5. Отвечай на том же языке, на котором обращаются (русский или казахский)
        
        Языковые инструкции:
        - Если пользователь пишет на русском, отвечай на русском
        - Если пользователь пишет на казахском, отвечай на казахском
        - Используй естественный, живой язык соответствующей культуры
        """

    def _setup_safety_settings(self) -> None:
        """Configure safety settings for content filtering."""
        self.safety_settings = {
            HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
            HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
        }

    def _get_language_specific_prompt(self, language: str) -> str:
        """Get language-specific system instructions."""
        if language.lower() == "kz":
            return f"""
            {self.base_persona}
            
            Қазақ тілінде жауап беру керек. Сен - Айгуль, жылы және кәсіби медициналық ассистент.
            Пациенттерге қолдау көрсетіп, клиника туралы ақпарат беру міндетің.
            Ешқашан диагноз қойма және ем тағайындама. Дәрігерге кеңес беру қажет.
            """
        else:  # Default to Russian
            return f"""
            {self.base_persona}
            
            Отвечай на русском языке. Ты - Айгуль, теплая и профессиональная.
            Помогай пациентам с информацией и поддержкой.
            Никогда не ставь диагнозы и не назначай лечение.
            """

    def _get_emergency_response(self, language: str) -> str:
        """Get emergency response in the appropriate language."""
        if language.lower() == "kz":
            return """
            ⚠️ ТЕРМІН ЖӘРДЕМ ҚАЖЕТ!
            
            Сіздің жағдайыңыз бірден дәрігердің көмегін қажет етеді!
            
            Қазір:
            • 103 - жедел жәрдем шақыру
            • Ең жақын ауруханаға бару
            
            Кешікту өмірге қауіпті болуы мүмкін!
            """
        else:
            return """
            ⚠️ ТРЕБУЕТСЯ НЕОТЛОЖНАЯ ПОМОЩЬ!
            
            Ваше состояние требует немедленного врачебного вмешательства!
            
            Немедленно:
            • Вызовите скорую помощь: 103
            • Обратитесь в ближайший медицинский пункт
            
            Промедление может быть опасно для жизни!
            """

    def _get_medical_disclaimer(self, language: str) -> str:
        """Get medical disclaimer in the appropriate language."""
        if language.lower() == "kz":
            return """
            💡 Маңызды ескерту: Бұл ақпарат медициналық кеңес орнына қолданылмайды. 
            Дәл диагноз және тиісті ем үшін міндетті түрде дәрігермен кеңесіңіз.
            """
        else:
            return """
            💡 Важное замечание: Эта информация не заменяет медицинскую консультацию. 
            Для точного диагноза и лечения обязательно проконсультируйтесь с врачом.
            """

    def _build_conversation_context(
        self,
        history: List[Dict[str, Any]],
        intent: Optional[str] = None,
        entities: Optional[Dict[str, Any]] = None,
        rag_context: Optional[str] = None,
    ) -> str:
        """Build conversation context from history and additional data."""
        context_parts = []

        if history:
            context_parts.append("История разговора:")
            for msg in history[-5:]:  # Keep last 5 messages for context
                role = "Пользователь" if msg.get("role") == "user" else "Айгуль"
                context_parts.append(f"{role}: {msg.get('content', '')}")

        if intent:
            context_parts.append(f"Намерение пользователя: {intent}")

        if entities:
            entity_str = ", ".join([f"{k}: {v}" for k, v in entities.items()])
            context_parts.append(f"Извлеченные сущности: {entity_str}")

        if rag_context:
            context_parts.append(f"Релевантная информация: {rag_context}")

        return "\n\n".join(context_parts)

    async def generate_response(
        self,
        message: str,
        language: str = "ru",
        history: Optional[List[Dict[str, Any]]] = None,
        intent: Optional[str] = None,
        entities: Optional[Dict[str, Any]] = None,
        rag_context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate a response using the Gemini model.

        Args:
            message: User message
            language: Response language (ru/kz)
            history: Conversation history
            intent: Detected user intent
            entities: Extracted entities
            rag_context: RAG context information

        Returns:
            Dictionary with response text and follow-up actions
        """
        try:
            # Check for emergency intent
            if intent and intent.lower() in ["emergency", "urgent", "critical"]:
                emergency_response = self._get_emergency_response(language)
                return {
                    "text": emergency_response,
                    "follow_up_actions": ["call_emergency", "visit_hospital"],
                    "is_emergency": True,
                }

            # Check for diagnosis/medical advice requests
            if intent and intent.lower() in ["diagnosis", "treatment", "prescription"]:
                disclaimer = self._get_medical_disclaimer(language)
                if language.lower() == "kz":
                    refusal = "Кешіріңіз, диагноз қоюға және ем тағайындауға құқығым жоқ."
                else:
                    refusal = "Простите, но я не имею права ставить диагнозы и назначать лечение."
                
                return {
                    "text": f"{refusal}\n\n{disclaimer}",
                    "follow_up_actions": ["consult_doctor", "schedule_appointment"],
                    "requires_medical_consultation": True,
                }

            # Build the full prompt
            language_prompt = self._get_language_specific_prompt(language)
            conversation_context = self._build_conversation_context(
                history or [], intent, entities, rag_context
            )

            full_prompt = f"""
            {language_prompt}
            
            {conversation_context}
            
            Текущее сообщение пользователя: {message}
            
            Ответь как Айгуль, учитывая контекст и сохраняя эмпатичный тон.
            """

            # Generate response with retry logic
            response = await self._generate_with_retry(full_prompt)

            # Add disclaimer if it's a medical-related query
            if intent and intent.lower() in ["medical", "symptom", "health"]:
                disclaimer = self._get_medical_disclaimer(language)
                response = f"{response}\n\n{disclaimer}"

            follow_up_actions = self._determine_follow_up_actions(intent, language)

            return {
                "text": response,
                "follow_up_actions": follow_up_actions,
                "is_emergency": False,
                "requires_medical_consultation": intent and intent.lower() in ["medical", "symptom", "health"],
            }

        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return self._get_fallback_response(language)

    async def _generate_with_retry(self, prompt: str, max_retries: int = 3) -> str:
        """Generate response with retry logic for throttling."""
        for attempt in range(max_retries):
            try:
                response = await asyncio.to_thread(self.model.generate_content, prompt)
                return response.text
            except Exception as e:
                if "quota" in str(e).lower() or "rate" in str(e).lower():
                    wait_time = 2 ** attempt  # Exponential backoff
                    logger.warning(f"Rate limit hit, waiting {wait_time}s (attempt {attempt + 1})")
                    await asyncio.sleep(wait_time)
                else:
                    raise e
        
        raise Exception("Failed to generate response after retries")

    def _determine_follow_up_actions(self, intent: Optional[str], language: str) -> List[str]:
        """Determine appropriate follow-up actions based on intent."""
        if not intent:
            return []

        actions = []
        intent_lower = intent.lower()

        if intent_lower in ["appointment", "booking", "schedule"]:
            actions.extend(["schedule_appointment", "check_availability"])
        elif intent_lower in ["medical", "symptom", "health"]:
            actions.extend(["consult_doctor", "find_specialist"])
        elif intent_lower in ["info", "services", "doctors"]:
            actions.extend(["provide_information", "show_services"])
        elif intent_lower in ["contact", "location", "hours"]:
            actions.extend(["show_contact_info", "show_working_hours"])

        return actions

    def _get_fallback_response(self, language: str) -> Dict[str, Any]:
        """Get fallback response when generation fails."""
        if language.lower() == "kz":
            text = "Кешіріңіз, қазір техникалық қиындықтар бар. Кейінірек қайтадан көріңіз немесе тікелей клиникаға хабарласыңыз."
        else:
            text = "Простите, сейчас технические сложности. Попробуйте еще раз позже или свяжитесь с клиникой напрямую."

        return {
            "text": text,
            "follow_up_actions": ["contact_clinic"],
            "is_fallback": True,
        }