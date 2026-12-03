
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

api_key = os.getenv("CAIMEX_API_KEY")
base_url = os.getenv("CAIMEX_BASE_URL")
model = os.getenv("CAIMEX_MODEL")

if not api_key:
    raise ValueError("API key missing. Check your .env file.")

client = OpenAI(
    api_key=api_key,
    base_url=base_url
)

print("Connecting to CAIMEX...")

try:
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You are Tengesa AI, a business assistant for Zimbabwean SMEs."
            },
            {
                "role": "user",
                "content": "Introduce yourself and explain how you can help a small business owner."
            }
        ]
    )

    print("\nCAIMEX RESPONSE:")
    print(response.choices[0].message.content)

    print("\nCAIMEX CONNECTION SUCCESSFUL!")

except Exception as error:
    print("\nCONNECTION FAILED:")
    print(error)
