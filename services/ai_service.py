import os
import base64
import mimetypes

from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

# Always load .env from the project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_FILE, override=True)

print("ENV FILE FOUND:", ENV_FILE.exists())
print("API KEY FOUND:", bool(os.getenv("OPENROUTER_API_KEY")))
print("MODEL:", os.getenv("QWEN_MODEL"))


def get_qwen_client():

    api_key = os.getenv("OPENROUTER_API_KEY")
    base_url = os.getenv("OPENROUTER_BASE_URL")

    if not api_key or not base_url:
        raise ValueError("OpenRouter credentials are missing.")

    return OpenAI(
        api_key=api_key,
        base_url=base_url
    )


def analyze_satellite_image(image_path: str):

    client = get_qwen_client()

    mime_type, _ = mimetypes.guess_type(image_path)
    mime_type = mime_type or "image/png"

    with open(image_path, "rb") as image_file:
        encoded_image = base64.b64encode(
            image_file.read()
        ).decode("utf-8")

    image_url = (
        f"data:{mime_type};base64,{encoded_image}"
    )

    response = client.chat.completions.create(
        model=os.getenv(
            "QWEN_MODEL",
            "qwen/qwen3-vl-8b-instruct"
        ),
        messages=[
            {
                "role": "system",
                "content": """
                You are GeoPulse, a satellite imagery
                interpretation assistant.

                Describe only what can reasonably be observed.
                Do not invent measurements or claim confirmed
                disasters from visual appearance alone.
                Clearly communicate uncertainty.
                """
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": """
                        Analyse this image.

                        Describe:
                        1. Visible geographical features.
                        2. Water bodies and vegetation.
                        3. Possible environmental changes.
                        4. Features that require further investigation.

                        Explain your observations clearly.
                        """
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": image_url
                        }
                    }
                ]
            }
        ],
        max_tokens=800
    )

    return {
        "model": os.getenv("QWEN_MODEL"),
        "analysis": response.choices[0].message.content
    }