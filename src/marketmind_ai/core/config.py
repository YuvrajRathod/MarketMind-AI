
import os

from dotenv import load_dotenv
from agno.models.groq import Groq

load_dotenv()

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
WORKER_MODEL = os.getenv("GROQ_WORKER_MODEL", "openai/gpt-oss-20b")

if not os.getenv("GROQ_API_KEY"):
    raise ValueError("GROQ_API_KEY is missing in .env")


def get_model(supervisor: bool = False):
    return Groq(
        id=GROQ_MODEL if supervisor else WORKER_MODEL
    )
