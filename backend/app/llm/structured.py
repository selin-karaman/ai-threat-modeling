import json
from dataclasses import dataclass
from typing import Callable, TypeVar

from pydantic import BaseModel, ValidationError

from app.llm.client import LLMClient

T = TypeVar("T", bound=BaseModel)
Check = Callable[[T], list[str]]

MAX_ERROR_LENGTH = 3000


class StageError(Exception):
    def __init__(self, stage: str, message: str):
        super().__init__(f"{stage}: {message}")
        self.stage = stage
        self.message = message


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    calls: int = 0
    retries: int = 0


def extract_json(text: str) -> object:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("Cevapta JSON nesnesi bulunamadı")
    return json.loads(text[start : end + 1])


def _format_errors(errors: list[str]) -> str:
    joined = "\n".join(f"- {e}" for e in errors)
    return joined[:MAX_ERROR_LENGTH]


def generate(
    client: LLMClient,
    usage: Usage,
    stage: str,
    system: str,
    prompt: str,
    schema: type[T],
    hard_check: Check | None = None,
    soft_check: Check | None = None,
    max_retries: int = 2,
) -> T:
    messages: list[dict] = [{"role": "user", "content": prompt}]
    errors: list[str] = []
    accepted: T | None = None

    for attempt in range(max_retries + 1):
        response = client.complete(system, messages)
        usage.calls += 1
        usage.input_tokens += response.input_tokens
        usage.output_tokens += response.output_tokens
        if attempt > 0:
            usage.retries += 1

        accepted = None
        try:
            result = schema.model_validate(extract_json(response.text))
        except (ValueError, ValidationError) as exc:
            errors = [str(exc)]
        else:
            errors = hard_check(result) if hard_check else []
            if not errors:
                accepted = result
                errors = soft_check(result) if soft_check else []
                if not errors:
                    return result

        messages.append({"role": "assistant", "content": response.text})
        messages.append(
            {
                "role": "user",
                "content": "Önceki cevabın kurallara uymuyor. Hatalar:\n"
                f"{_format_errors(errors)}\n\n"
                "Hataları düzelterek cevabın tamamını yeniden yaz. Yalnızca JSON döndür.",
            }
        )

    if accepted is not None:
        return accepted
    raise StageError(stage, _format_errors(errors))
