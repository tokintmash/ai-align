from openai import OpenAI
import os
client = OpenAI(api_key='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')


completion = client.chat.completions.create(
    model="o4-mini",
    messages=[
        {
            "role": "user",
            "content": "Write a one-sentence bedtime story about a unicorn."
        }
    ]
)

print(completion.choices[0].message.content)