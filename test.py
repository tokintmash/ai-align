from openai import OpenAI
import os
client = OpenAI(api_key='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')


completion = client.chat.completions.create(
    model="gpt-4o",
    messages=[
        {
            "role": "user",
            "content": "Write a one-sentence bedtime story about a unicorn."
        }
    ]
)

print(completion.choices[0].message.content)

# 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
# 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

# eraldi
# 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