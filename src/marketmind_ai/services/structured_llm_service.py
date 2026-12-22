from marketmind_ai.core.observability import track_operation
import json
import os
import time

from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel


load_dotenv()

MAX_ATTEMPTS = 2


@track_operation("structured_llm_generation")
def generate_structured_response(
    instructions: str,
    payload: dict,
    schema: type[BaseModel],
) -> BaseModel:

    client = Groq(
        api_key=os.environ["GROQ_API_KEY"],
        max_retries=0,
        timeout=60.0,
    )

    model = os.getenv(
        "GROQ_WORKER_MODEL",
        "openai/gpt-oss-20b",
    )

    system_prompt = (
        instructions
        + "\nReturn only a valid JSON object."
        + "\nFollow this JSON schema:\n"
        + json.dumps(schema.model_json_schema())
    )

    last_error = None

    for attempt in range(MAX_ATTEMPTS):

        try:

            response = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt,
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            payload,
                            ensure_ascii=False,
                        ),
                    },
                ],
                response_format={
                    "type": "json_object"
                },
                temperature=0,
                max_completion_tokens=3000,
            )

            content = response.choices[0].message.content

            if not content:
                raise ValueError("Empty LLM response")

            return schema.model_validate_json(content)

        except Exception as exc:

            last_error = exc

            status_code = getattr(
                exc, "status_code", None
            )

            if status_code in {401, 403, 404, 429}:
                break

            if attempt + 1 < MAX_ATTEMPTS:
                time.sleep(1)

    raise RuntimeError(
        f"Structured generation failed: {last_error}"
    )
