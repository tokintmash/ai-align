# Introduction

This is a script that uses ChatGPT to help align two similar text files of different languages to create/update a TM.

The script offers a sentence with a number of possible translation candidates to the ChatGPT and asks to return, which one is the exact translation.
It will then save the matching pairs into a table in a DOCX file.

## Preparation

### API key

You'll need a ChatGPT API key to use this script. You can get one from the OpenAI website.

Save your key in a file named `key` in the same directory as the script.

### Prepare the files

- Prepare two txt files source.txt and target.txt
- For better outcome, make sure each sentence is on a separate line

## Usage

Instead of asking ChatGPT to compare each sentence in the source file to each sentence in the target files, the script uses Text Embeddings to find the most similar sentences in the target file for each sentence in the source file. This will make it work faster and use less tokens. You can adjust the number of top candidates with the `top_n` Global variable.

You can set it here among with languages:

```python
# Globals
top_n = 10 # Number of top candidates
source_lang = 'english'
target_lang = 'norwegian'
```

You can set the model inside the ```chatgpt_match()``` function.

You can also play around with the prompt to try to teak the results.

```python
response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {"role": "system", "content": "You align sentences that have the same meaning. Only return a match if meanings are equivalent. If unsure, return \"NO MATCH\"."},
            {"role": "user", "content": prompt}
        ]
    ) 
```
