# src/app/endpoints/chat.py
import time
from fastapi import APIRouter, HTTPException
from app.logger import logger
from schemas.request import GeminiRequest, OpenAIChatRequest
from app.services.gemini_client import get_gemini_client, GeminiClientNotInitializedError
from app.services.session_manager import get_translate_session_manager, get_gemini_chat_manager

import json
from fastapi.responses import StreamingResponse

router = APIRouter()

@router.post("/translate")
async def translate_chat(request: GeminiRequest):
    try:
        gemini_client = get_gemini_client()
    except GeminiClientNotInitializedError as e:
        raise HTTPException(status_code=503, detail=str(e))

    session_manager = get_translate_session_manager()
    if not session_manager:
        raise HTTPException(status_code=503, detail="Session manager is not initialized.")
    try:
        # This call now correctly uses the fixed session manager
        response = await session_manager.get_response(request.model, request.message, request.files)
        return {"response": response.text}
    except Exception as e:
        logger.error(f"Error in /translate endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error during translation: {str(e)}")

def convert_to_openai_format(response_text: str, model: str, stream: bool = False, finish: bool = False):
    if stream:
        return {
            "id": f"chatcmpl-{int(time.time())}",
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "delta": {
                        "content": response_text,
                    } if response_text else {},
                    "finish_reason": "stop" if finish else None,
                }
            ],
        }
    return {
        "id": f"chatcmpl-{int(time.time())}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": response_text,
                },
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        },
    }

async def get_response_stream(user_id: str, session_id: str):
    """Handles streaming responses for a stateful session."""
    pass

def get_chat_response(user_id: str, session_id: str):
    """Handles non-streaming responses with conversation history."""
    pass

@router.post("/v1/chat/completions")
async def chat_completions(request: OpenAIChatRequest):
    chat_manager = get_gemini_chat_manager()
    if not chat_manager:
        raise HTTPException(status_code=503, detail="Chat session manager is not initialized.")

    is_stream = request.stream if request.stream is not None else False

    if not request.messages:
        raise HTTPException(status_code=400, detail="No messages provided.")

    valid_messages = []
    for msg in request.messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        
        # Handle content being a list (common in Continue/OpenAI newer specs)
        if isinstance(content, list):
            text_parts = []
            for part in content:
                if isinstance(part, dict) and part.get("type") == "text":
                    text_parts.append(part.get("text", ""))
                elif isinstance(part, str):
                    text_parts.append(part)
            content = " ".join(text_parts)

        if content:
            valid_messages.append({"role": role, "content": content})

    if not valid_messages:
        raise HTTPException(status_code=400, detail="No valid messages found.")

    if not request.model:
        raise HTTPException(status_code=400, detail="Model not specified.")

    # Get model name string safely
    model_name = request.model.value if hasattr(request.model, "value") else str(request.model)

    try:
        if is_stream:
            async def event_generator():
                # Send initial role chunk
                role_chunk = {
                    "id": f"chatcmpl-{int(time.time())}",
                    "object": "chat.completion.chunk",
                    "created": int(time.time()),
                    "model": model_name,
                    "choices": [{"index": 0, "delta": {"role": "assistant"}, "finish_reason": None}]
                }
                yield f"data: {json.dumps(role_chunk)}\n\n"

                # Stream the content chunks as they arrive from Gemini session
                async for chunk in chat_manager.get_response_stream(model_name, valid_messages, files=None):
                    if chunk.text_delta:
                        data_chunk = convert_to_openai_format(chunk.text_delta, model_name, stream=True)
                        yield f"data: {json.dumps(data_chunk)}\n\n"
                
                # Send the final chunk with finish_reason
                final_chunk = convert_to_openai_format("", model_name, stream=True, finish=True)
                yield f"data: {json.dumps(final_chunk)}\n\n"
                
                # Send the [DONE] signal
                yield "data: [DONE]\n\n"
            
            return StreamingResponse(event_generator(), media_type="text/event-stream")
        else:
            # Generate the full response for non-streaming requests
            response = await chat_manager.get_chat_response(model_name, valid_messages, files=None)
            return convert_to_openai_format(response.text, model_name, stream=False)
            
    except Exception as e:
        logger.error(f"Error in /v1/chat/completions endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error processing chat completion: {str(e)}")
