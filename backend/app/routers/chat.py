"""AI Chat endpoint."""
import logging
import httpx

from fastapi import APIRouter, HTTPException

from app.config import settings
from app.schemas import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["chat"])

SYSTEM_PROMPT = (
    "你是一个医学影像AI助手，专门帮助医生分析CBCT图像和进行牙齿分割。"
    "你可以帮助用户理解图像查看器的使用方法、解释分割结果、"
    "以及回答与医学影像处理相关的问题。请用简洁、专业的中文回答。"
)


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Handle chat messages by calling DeepSeek API."""
    if not settings.DEEPSEEK_API_KEY or settings.DEEPSEEK_API_KEY == "sk-your-api-key-here":
        raise HTTPException(
            status_code=503,
            detail="DeepSeek API key not configured. Please set DEEPSEEK_API_KEY in .env file."
        )

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "https://api.deepseek.com/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.DEEPSEEK_MODEL,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": request.message},
                    ],
                    "temperature": 0.7,
                    "max_tokens": 1024,
                },
            )

            if response.status_code != 200:
                error_detail = response.text
                logger.error(f"DeepSeek API error: {response.status_code} - {error_detail}")
                raise HTTPException(
                    status_code=502,
                    detail=f"DeepSeek API error: {response.status_code}"
                )

            data = response.json()
            reply = data["choices"][0]["message"]["content"]
            return ChatResponse(reply=reply)

    except httpx.TimeoutException:
        logger.error("DeepSeek API request timed out")
        raise HTTPException(status_code=504, detail="AI response timeout, please try again later")
    except httpx.RequestError as e:
        logger.error(f"DeepSeek API request error: {e}")
        raise HTTPException(status_code=502, detail="Failed to connect to AI service")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in chat: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")