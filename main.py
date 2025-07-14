import re
from docx import Document
from openai import OpenAI
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from nltk.tokenize import sent_tokenize

# Load OpenAI client
with open("key", "r") as f:
    key = f.read()
client = OpenAI(api_key=key)

top_n = 10  # can be overridden
default_model = "text-embedding-3-small"

def is_trivial_sentence(text):
    text = text.strip()
    if not text or re.fullmatch(r'\d+|(\d+\.)+|[.,\-–—:;!?]+', text):
        return True
    return False

def read_text_file(file_path, language):
    sentences = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            text = line.strip()
            if text:
                filtered = [s for s in sent_tokenize(text, language=language) if not is_trivial_sentence(s)]
                sentences.extend(filtered)
    return sentences

def get_embedding(text, client, model=default_model):
    response = client.embeddings.create(input=[text], model=model)
    return response.data[0].embedding

def get_top_n_similar_indices(source_embedding, target_embeddings, top_n):
    similarities = cosine_similarity([source_embedding], target_embeddings)[0]
    return np.argsort(similarities)[-top_n:][::-1]

def chatgpt_match(source, candidate_targets, client):
    prompt = f"Find the best matching translation for the following paragraph: '{source}'.\n\nOptions:\n" + "\n".join(
        [f"{i+1}. {tgt}" for i, tgt in enumerate(candidate_targets)]) + \
        "\n\nIf there is no good match, respond with 'NO MATCH'. Otherwise, respond with only the number of the best match."

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {"role": "system", "content": "You align sentences that have the same meaning. Only return a match if meanings are equivalent. If unsure, return \"NO MATCH\"."},
            {"role": "user", "content": prompt}
        ]
    )

    result = response.choices[0].message.content.strip()
    if "NO MATCH" in result.upper():
        return None

    for word in result.split():
        if word.isdigit():
            index = int(word) - 1
            if 0 <= index < len(candidate_targets):
                return candidate_targets[index]
    return None

def align_paragraphs(source_paragraphs, target_paragraphs, target_embeddings, top_n, model, client):
    aligned_data = []
    unmatched_source = []
    used_targets = set()

    for src in source_paragraphs:
        src_embedding = get_embedding(src, client, model=model)
        available_targets = [t for i, t in enumerate(target_paragraphs) if i not in used_targets]
        available_embeddings = [e for i, e in enumerate(target_embeddings) if i not in used_targets]

        if not available_targets:
            unmatched_source.append(src)
            continue

        top_indices = get_top_n_similar_indices(src_embedding, available_embeddings, top_n)
        candidates = [available_targets[i] for i in top_indices]
        best_match = chatgpt_match(src, candidates, client)

        if best_match is None:
            unmatched_source.append(src)
        else:
            aligned_data.append((src, best_match))
            for i, t in enumerate(target_paragraphs):
                if t == best_match and i not in used_targets:
                    used_targets.add(i)
                    break

    unmatched_target = [t for i, t in enumerate(target_paragraphs) if i not in used_targets]
    return aligned_data, unmatched_source, unmatched_target
