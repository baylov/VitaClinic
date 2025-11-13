"""Conversation manager for handling message storage and language/entity processing."""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from langdetect import detect, detect_langs, LangDetectException

from backend.cache.redis_client import get_redis_client
from backend.config.settings import get_settings

logger = logging.getLogger(__name__)

LANGUAGE_CONFIDENCE_THRESHOLD = 0.5


class ConversationManager:
    """Manages conversation history with Redis storage and language/entity processing."""

    def __init__(self) -> None:
        """Initialize the conversation manager."""
        self.redis_client = get_redis_client()
        self.settings = get_settings()
        self._setup_entity_patterns()

    def _setup_entity_patterns(self) -> None:
        """Setup regex patterns for entity extraction."""
        # Phone patterns for Russian and Kazakh formats
        self.phone_pattern = re.compile(
            r'(?:\+?7|8)?[-.\s]?(?:\(?\d{3}\)?[-.\s]?)?\d{3}[-.\s]?\d{2}[-.\s]?\d{2}'
        )
        # Name patterns - capitalized words
        self.name_pattern = re.compile(r'\b[А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+\b')
        # Doctor title patterns in Russian and Kazakh - includes common specialties
        # Using word boundaries to catch doctors with various cases and suffixes
        self.doctor_pattern = re.compile(
            r'\b(?:врач|доктор|специалист|терапевт|кардиолог|невролог|хирург|'
            r'педиатр|гинеколог|уролог|ортопед|стоматолог|окулист|'
            r'дәрігер|мамандық|гастроэнтеролог|дерматолог|офтальмолог|'
            r'ортопедист|иммунолог|пульмонолог|кардиолог)\w*\b',
            re.IGNORECASE
        )
        # Time patterns
        self.time_pattern = re.compile(
            r'\b(?:в\s+)?(?:\d{1,2}:\d{2}|\d{1,2}\s+часов?|\d{1,2}\s+сағат)'
            r'(?:\s+(?:утра|дня|вечера|ночи|таңында|күндіз|кешінде))?\b',
            re.IGNORECASE
        )
        # Symptom keywords in Russian and Kazakh
        self.symptom_keywords = {
            'ru': [
                'боль', 'головная', 'горло', 'кашель', 'температура', 'озноб',
                'тошнота', 'рвота', 'диарея', 'запор', 'слабость', 'усталость',
                'головокружение', 'кружится', 'мигрень', 'давит', 'колет',
                'ломит', 'чешется', 'зуд', 'сыпь', 'покраснение', 'отек', 'груди'
            ],
            'kz': [
                'ауру', 'басындағы', 'құрысындағы', 'өту', 'температурасы', 'озноб',
                'тысу', 'құс', 'шалындықты', 'құрсақ', 'сілтеу', 'шаршау',
                'басы айналды', 'басы ауыр', 'найзағай', 'сатуынса'
            ]
        }

    async def append_message(
        self, session_id: str, role: str, content: str, meta: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Append a message to the conversation history.

        Args:
            session_id: The session identifier
            role: Message role (user, assistant, system)
            content: Message content
            meta: Optional metadata dictionary
        """
        if not session_id:
            raise ValueError("session_id must not be empty")
        if not role or role not in ("user", "assistant", "system"):
            raise ValueError(f"role must be 'user', 'assistant', or 'system', got {role}")
        if not content:
            raise ValueError("content must not be empty")

        key = self._get_session_key(session_id)
        timestamp = self._get_utc_timestamp()

        message = {
            "role": role,
            "content": content,
            "timestamp": timestamp,
            "meta": meta or {},
        }

        try:
            await self.redis_client.rpush(key, json.dumps(message))
            logger.debug(f"Appended message to session {session_id}: {role}")
        except Exception as e:
            logger.error(f"Error appending message to session {session_id}: {e}")
            raise

    async def get_history(
        self, session_id: str, limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve conversation history for a session.

        Args:
            session_id: The session identifier
            limit: Maximum number of messages to retrieve (None for all)

        Returns:
            List of message dictionaries
        """
        if not session_id:
            raise ValueError("session_id must not be empty")

        key = self._get_session_key(session_id)

        try:
            if limit is None:
                messages_json = await self.redis_client.lrange(key, 0, -1)
            else:
                messages_json = await self.redis_client.lrange(key, -limit, -1)

            messages = [json.loads(msg) for msg in messages_json]
            logger.debug(f"Retrieved {len(messages)} messages from session {session_id}")
            return messages
        except Exception as e:
            logger.error(f"Error retrieving history from session {session_id}: {e}")
            raise

    async def clear_session(self, session_id: str) -> None:
        """
        Clear all messages in a session.

        Args:
            session_id: The session identifier
        """
        if not session_id:
            raise ValueError("session_id must not be empty")

        key = self._get_session_key(session_id)

        try:
            await self.redis_client.delete(key)
            logger.debug(f"Cleared session {session_id}")
        except Exception as e:
            logger.error(f"Error clearing session {session_id}: {e}")
            raise

    def detect_language(
        self, text: Optional[str] = None, history: Optional[List[Dict[str, Any]]] = None
    ) -> Tuple[str, float]:
        """
        Detect language from text or conversation history.

        Supports Russian (ru) and Kazakh (kz) with confidence threshold.

        Args:
            text: Text to detect language from
            history: Conversation history to detect language from

        Returns:
            Tuple of (language_code, confidence) where language_code is 'ru', 'kz', or 'en'
        """
        if text and history:
            raise ValueError("Provide either text or history, not both")

        if not text and not history:
            return "en", 1.0

        # Get combined text to analyze
        if history:
            combined_text = " ".join(
                [msg.get("content", "") for msg in history if msg.get("role") == "user"]
            )
        else:
            combined_text = text

        if not combined_text.strip():
            return "en", 1.0

        try:
            # Get all language probabilities
            lang_probs = detect_langs(combined_text)
            
            # Extract probabilities for supported languages
            lang_dict = {str(lp).split(':')[0]: float(str(lp).split(':')[1]) for lp in lang_probs}
            
            # Map detected languages to supported ones
            detected_lang = None
            confidence = 0.0

            if "ru" in lang_dict and lang_dict["ru"] >= LANGUAGE_CONFIDENCE_THRESHOLD:
                detected_lang = "ru"
                confidence = lang_dict["ru"]
            elif "kk" in lang_dict and lang_dict["kk"] >= LANGUAGE_CONFIDENCE_THRESHOLD:
                detected_lang = "kz"
                confidence = lang_dict["kk"]
            
            # If no supported language detected with threshold, use best detected language
            if detected_lang is None:
                # Try to use the highest confidence language
                best_lang = max(lang_dict.items(), key=lambda x: x[1])[0] if lang_dict else None
                if best_lang == "kk":
                    detected_lang = "kz"
                    confidence = lang_dict.get("kk", 0.0)
                elif best_lang == "ru":
                    detected_lang = "ru"
                    confidence = lang_dict.get("ru", 0.0)
                else:
                    # Default to Russian for Cyrillic text if detected
                    if combined_text and any(ord(c) >= 0x0400 and ord(c) <= 0x04FF for c in combined_text):
                        detected_lang = "ru"
                        confidence = max(lang_dict.values()) if lang_dict else 0.5
                    else:
                        detected_lang = "en"
                        confidence = max(lang_dict.values()) if lang_dict else 0.0
                
                logger.debug(
                    f"Using best detected language: {detected_lang} "
                    f"(confidence: {confidence}). Detected: {lang_dict}"
                )
            else:
                logger.debug(f"Detected language: {detected_lang} (confidence: {confidence})")
            
            return detected_lang, confidence

        except LangDetectException as e:
            logger.warning(f"Language detection failed: {e}. Defaulting to 'en'")
            return "en", 0.0
        except Exception as e:
            logger.error(f"Unexpected error in language detection: {e}")
            return "en", 0.0

    def extract_entities(
        self, history: List[Dict[str, Any]]
    ) -> Dict[str, Optional[str]]:
        """
        Extract structured entities from conversation history.

        Returns:
            Dictionary with keys: name, phone, doctor, preferred_time, symptoms
        """
        if not history:
            return self._empty_entities()

        # Combine all text from history
        full_text = " ".join([msg.get("content", "") for msg in history])

        entities = {
            "name": self._extract_name(full_text),
            "phone": self._extract_phone(full_text),
            "doctor": self._extract_doctor(full_text),
            "preferred_time": self._extract_time(full_text),
            "symptoms": self._extract_symptoms(full_text),
        }

        logger.debug(f"Extracted entities: {entities}")
        return entities

    def _extract_name(self, text: str) -> Optional[str]:
        """Extract name from text using regex patterns."""
        matches = self.name_pattern.findall(text)
        if matches:
            return matches[0]
        return None

    def _extract_phone(self, text: str) -> Optional[str]:
        """Extract phone number from text."""
        matches = self.phone_pattern.findall(text)
        if matches:
            return matches[0]
        return None

    def _extract_doctor(self, text: str) -> Optional[str]:
        """Extract doctor name or specialty from text."""
        matches = self.doctor_pattern.findall(text)
        if matches:
            return matches[0]
        
        # Try more flexible pattern for doctor names and specialties
        # Match words starting with capital letter that might be doctor names/specialties
        flexible_pattern = re.compile(
            r'(?:к|к\s+)?(?:врач|доктор)\s+([А-ЯЁ][а-яёе]+(?:ом|ку)?)\b',
            re.IGNORECASE
        )
        matches = flexible_pattern.findall(text)
        if matches:
            return matches[0]
        
        return None

    def _extract_time(self, text: str) -> Optional[str]:
        """Extract preferred time from text."""
        matches = self.time_pattern.findall(text)
        if matches:
            return matches[0]
        return None

    def _extract_symptoms(self, text: str) -> Optional[str]:
        """Extract symptoms from text using keyword matching."""
        # Detect language to use appropriate keywords
        lang, _ = self.detect_language(text=text)
        keywords = self.symptom_keywords.get(lang, self.symptom_keywords["ru"])

        found_symptoms = []
        for keyword in keywords:
            if re.search(rf'\b{keyword}\w*\b', text, re.IGNORECASE):
                found_symptoms.append(keyword)

        return ", ".join(found_symptoms) if found_symptoms else None

    @staticmethod
    def _get_session_key(session_id: str) -> str:
        """Generate Redis key for session."""
        return f"conversation:session:{session_id}"

    @staticmethod
    def _get_utc_timestamp() -> str:
        """Get current UTC timestamp in ISO format."""
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _empty_entities() -> Dict[str, Optional[str]]:
        """Return empty entities structure."""
        return {
            "name": None,
            "phone": None,
            "doctor": None,
            "preferred_time": None,
            "symptoms": None,
        }

    async def get_session_info(self, session_id: str) -> Dict[str, Any]:
        """
        Get comprehensive session information.

        Args:
            session_id: The session identifier

        Returns:
            Dictionary with session details
        """
        history = await self.get_history(session_id)
        
        if not history:
            return {"session_id": session_id, "message_count": 0}

        lang, lang_confidence = self.detect_language(history=history)
        entities = self.extract_entities(history)

        return {
            "session_id": session_id,
            "message_count": len(history),
            "detected_language": lang,
            "language_confidence": lang_confidence,
            "entities": entities,
            "first_message_time": history[0].get("timestamp") if history else None,
            "last_message_time": history[-1].get("timestamp") if history else None,
        }


__all__ = ["ConversationManager"]
