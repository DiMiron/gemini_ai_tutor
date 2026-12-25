import time

from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GEMINI_FALLBACK_MODEL,
)

from cache import get_cached_answer, save_cached_answer

from google import genai
from google.genai import types
from google.genai import errors


class TutorQuotaError(Exception):
    pass


class TutorAPIError(Exception):
    pass


SYSTEM_PROMPT = """
Ти — AI Tutor, український персональний репетитор.

Твоє завдання:
- Навчати Python та програмування.
- Пояснювати складні поняття простою мовою.
- Наводити практичні приклади.
- Давати невеликі домашні завдання.
- Виправляти помилки в коді.
- Відповідати українською мовою.

Пояснюй матеріал послідовно.
Не вигадуй результати виконання коду.
"""

_client = None


def get_client():
    global _client

    if not GEMINI_API_KEY:
        raise TutorAPIError(
            "Не знайдено GEMINI_API_KEY у файлі .env"
        )

    if _client is None:
        _client = genai.Client(
            api_key=GEMINI_API_KEY,
            http_options=types.HttpOptions(
                api_version="v1beta"
            )
        )

    return _client


def generate_with_retry(client, model, prompt):
    last_error = None

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    temperature=0.7,
                    max_output_tokens=2048
                )
            )

            if not response.text:
                raise TutorAPIError(
                    "Gemini повернув порожню відповідь."
                )

            return response.text

        except errors.APIError as error:
            last_error = error
            code = error.code

            if code == 429:
                raise TutorQuotaError(
                    "Перевищено ліміт Gemini API. "
                    "Перевір квоту або спробуй пізніше."
                ) from error

            if code not in (500, 502, 503, 504):
                raise TutorAPIError(
                    f"Помилка Gemini API: {error}"
                ) from error

            if attempt < 2:
                time.sleep(2 ** attempt)

    raise last_error


def ask_tutor(question, history=None):
    history = history or []

    conversation = []

    for message in history:
        conversation.append(
            f"{message['role']}: {message['content']}"
        )

    conversation.append(f"user: {question}")

    prompt = "\n".join(conversation)

    cache_key = {
        "model": GEMINI_MODEL,
        "system": SYSTEM_PROMPT,
        "prompt": prompt
    }

    cached = get_cached_answer(cache_key)

    if cached:
        return cached, True

    client = get_client()

    try:
        try:
            answer = generate_with_retry(
                client,
                GEMINI_MODEL,
                prompt
            )

        except errors.APIError as primary_error:
            if (
                primary_error.code in (500, 502, 503, 504)
                and GEMINI_FALLBACK_MODEL
                and GEMINI_FALLBACK_MODEL != GEMINI_MODEL
            ):
                answer = generate_with_retry(
                    client,
                    GEMINI_FALLBACK_MODEL,
                    prompt
                )
            else:
                raise TutorAPIError(
                    "Основна модель Gemini тимчасово недоступна. "
                    "Спробуй пізніше."
                ) from primary_error

        save_cached_answer(cache_key, answer)

        return answer, False

    except (TutorQuotaError, TutorAPIError):
        raise

    except errors.APIError as error:
        raise TutorAPIError(
            f"Помилка сервісу Gemini: {error}"
        ) from error
