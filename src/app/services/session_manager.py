# src/app/services/session_manager.py
import asyncio
from app.logger import logger
from app.services.gemini_client import get_gemini_client, GeminiClientNotInitializedError

class SessionManager:
    def __init__(self, client):
        self.client = client
        self.session = None
        self.model = None
        self.last_client_messages = None
        self.lock = asyncio.Lock()

    async def get_response_stream(self, model, messages, files=None):
        """
        Stateful streaming response. Detects if it can continue an existing session.
        """
        async with self.lock:
            new_prompt = messages[-1].get("content", "")
            model_value = model.value if hasattr(model, "value") else model

            is_continuation = False
            if self.session is not None and self.model == model_value and self.last_client_messages is not None:
                # If the client appended exactly [Assistant Response, New User Prompt]
                if len(messages) >= 2 and messages[:-2] == self.last_client_messages:
                    is_continuation = True
                # If the client appended ONLY the [New User Prompt] (some clients do this)
                elif len(messages) >= 1 and messages[:-1] == self.last_client_messages:
                    is_continuation = True

            if not is_continuation:
                logger.info("Starting a fresh stateful session (Context changed or new chat).")
                
                full_initial_prompt = ""
                for msg in messages:
                    role = msg.get("role", "user")
                    content = msg.get("content", "")
                    full_initial_prompt += f"{role.capitalize()}: {content}\n\n"
                
                self.session = self.client.start_chat(model=model_value)
                self.model = model_value
                self.last_client_messages = list(messages)
                
                async for chunk in self.session.send_message_stream(prompt=full_initial_prompt, files=files):
                    yield chunk
            else:
                logger.info("Continuing existing session. Skipping history upload for speed.")
                self.last_client_messages = list(messages)
                
                if isinstance(new_prompt, list):
                    text_parts = [p.get("text", "") if isinstance(p, dict) else str(p) for p in new_prompt]
                    new_prompt = " ".join(text_parts)

                async for chunk in self.session.send_message_stream(prompt=new_prompt, files=files):
                    yield chunk

    async def get_chat_response(self, model, messages, files=None):
        """
        Stateful non-streaming response. Detects if it can continue an existing session.
        """
        async with self.lock:
            new_prompt = messages[-1].get("content", "")
            model_value = model.value if hasattr(model, "value") else model

            is_continuation = False
            if self.session is not None and self.model == model_value and self.last_client_messages is not None:
                if len(messages) >= 2 and messages[:-2] == self.last_client_messages:
                    is_continuation = True
                elif len(messages) >= 1 and messages[:-1] == self.last_client_messages:
                    is_continuation = True

            if not is_continuation:
                logger.info("Starting a fresh stateful session (Context changed or new chat).")
                
                full_initial_prompt = ""
                for msg in messages:
                    role = msg.get("role", "user")
                    content = msg.get("content", "")
                    full_initial_prompt += f"{role.capitalize()}: {content}\n\n"
                
                self.session = self.client.start_chat(model=model_value)
                self.model = model_value
                self.last_client_messages = list(messages)
                
                return await self.session.send_message(prompt=full_initial_prompt, files=files)
            else:
                logger.info("Continuing existing session. Skipping history upload for speed.")
                self.last_client_messages = list(messages)
                
                if isinstance(new_prompt, list):
                    text_parts = [p.get("text", "") if isinstance(p, dict) else str(p) for p in new_prompt]
                    new_prompt = " ".join(text_parts)

                return await self.session.send_message(prompt=new_prompt, files=files)

    async def get_response(self, model, message, images):
        async with self.lock:
            # Start a new session if none exists or the model has changed
            if self.session is None or self.model != model:
                # If model is an Enum, use its value
                model_value = model.value if hasattr(model, "value") else model
                self.session = self.client.start_chat(model=model_value)
                self.model = model

            try:
                return await self.session.send_message(prompt=message, files=images)
            except Exception as e:
                logger.error(f"Error in session get_response: {e}", exc_info=True)
                raise

_translate_session_manager = None
_gemini_chat_manager = None

def init_session_managers():
    """
    Initialize session managers for translation and chat
    """
    global _translate_session_manager, _gemini_chat_manager
    try:
        client = get_gemini_client()
        _translate_session_manager = SessionManager(client)
        _gemini_chat_manager = SessionManager(client)
    except GeminiClientNotInitializedError:
        logger.warning("Session managers not initialized: Gemini client not available.")

def get_translate_session_manager():
    return _translate_session_manager

def get_gemini_chat_manager():
    return _gemini_chat_manager
