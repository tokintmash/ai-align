from openai import OpenAI
import os

f = open("key", "r")
key = f.read()
client = OpenAI(api_key=key)


completion = client.chat.completions.create(
    model="gpt-4.1-mini",
    messages=[
        {
            "role": "user",
            "content": "THis is a test. Simply reply \"OK\""
        }
    ]
)

print(completion.choices[0].message.content)