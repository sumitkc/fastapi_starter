import os
from dotenv import load_dotenv
from openai import OpenAI

# load the environment variables from the .env file
load_dotenv()

# initialize the OpenAI client with the API key from the environment variable
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# send a test message to the OpenAI API to verify that the client is working
stream = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {
            "role": "user",
            "content": "What is the capital of France?"
        }
    ],
    stream=True,
)

# print each chunk of text as it arrives
for chunk in stream:
    if chunk.choices and chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="", flush=True)
print()