
from typing import Optional, Union, Literal
from pydantic import BaseModel, Field


# Represents one message in a conversation
class ChatMessage(BaseModel):

    role: Literal["system", "user", "assistant", "tool"]

    content: Optional[Union[str, list, dict]] = None

    name: Optional[str] = None

    tool_call_id: Optional[str] = None


# Represents the complete incoming chat request
class ChatCompletionRequest(BaseModel):

    model: str = "auto"

    messages: list[ChatMessage] = Field(min_length=1)

    stream: bool = False

    temperature: float = Field(default=0.7, ge=0, le=2)

    max_tokens: Optional[int] = Field(default=500, gt=0)

    tools: Optional[list[dict]] = None

    tool_choice: Optional[Union[str, dict]] = None

    response_format: Optional[dict] = None


# Represents one AI response choice
class ChatChoice(BaseModel):

    index: int

    message: ChatMessage

    finish_reason: str = "stop"


# Represents the final AI response
class ChatCompletionResponse(BaseModel):

    id: str

    object: str = "chat.completion"

    model: str

    choices: list[ChatChoice]

    usage: dict
