import pandas as pd
from docx import Document
from openai import OpenAI
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from nltk.tokenize import sent_tokenize
import re

# Download NLTK resources (only needed once)
# import nltk
# nltk.download('punkt_tab')


# Initialize OpenAI client
f = open("key", "r")
key = f.read()
client = OpenAI(api_key=key)

# Globals
top_n = 10 # Number of top candidates
source_lang = 'english'
target_lang = 'norwegian'

def is_trivial_sentence(text):
    """Returns True if the text is trivial and should be skipped."""
    text = text.strip()

    # Empty or whitespace
    if not text:
        return True

    # Only digits (e.g. "1", "23")
    if re.fullmatch(r'\d+', text):
        return True

    # Numbered headings (e.g. "1.", "1.1", "2.3.5")
    if re.fullmatch(r'(\d+\.)+(\d+)?', text):
        return True

    # Only punctuation (common ones)
    if re.fullmatch(r'[\.\,\-\–\—\:\;\!\?]+', text):
        return True

    return False

# def read_text_file(file_path, language):
#     """Reads a text file and returns a list of sentences, preserving sentence boundaries."""
#     sentences = []
#     with open(file_path, 'r', encoding='utf-8') as f:
#         for line in f:
#             text = line.strip()
#             if text:
#                 # Tokenize each paragraph/line separately
#                 sentences.extend(sent_tokenize(text, language=language))
#     return sentences

def read_text_file(file_path, language):
    """Reads a text file and returns a list of filtered sentences, preserving sentence boundaries."""
    sentences = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            text = line.strip()
            if text:
                # Tokenize and filter
                filtered = [
                    s for s in sent_tokenize(text, language=language)
                    if not is_trivial_sentence(s)
                ]
                sentences.extend(filtered)
    return sentences


def read_docx_file_sentence_level(file_path, language):
    doc = Document(file_path)
    sentences = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            # Tokenize each paragraph separately
            sentences.extend(sent_tokenize(text, language=language))
    return sentences


def read_file(file_path, language):
    if file_path.lower().endswith('.docx'):
        return read_docx_file_sentence_level(file_path, language)
    else:
        # fallback for text files, could apply sentence tokenization here too if needed
        return read_text_file(file_path, language)

# Embedding    
def get_embedding(text, client, model="text-embedding-3-small"):
    response = client.embeddings.create(
        input=[text],
        model=model
    )
    return response.data[0].embedding

def get_top_n_similar_indices(source_embedding, target_embeddings, top_n):
    similarities = cosine_similarity([source_embedding], target_embeddings)[0]
    return np.argsort(similarities)[-top_n:][::-1]  # Most similar first

def chatgpt_match(source, candidate_targets):
    prompt = f"Find the best matching translation for the following paragraph: '{source}'.\n\nOptions:\n" + "\n".join([f"{i+1}. {tgt}" for i, tgt in enumerate(candidate_targets)]) + "\n\nIf there is no good match, respond with 'NO MATCH'. Otherwise, respond with only the number of the best match."
    
    # Test prints
    print(f"Source: {source}")
    print(f"Candidates: {candidate_targets}")
    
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

def align_paragraphs(source_paragraphs, target_paragraphs, target_embeddings, top_n):
    aligned_data = []
    unmatched_source = []
    used_targets = set()

    for src in source_paragraphs:
        src_embedding = get_embedding(src, client)

        # Filter out already used target embeddings
        available_targets = [t for i, t in enumerate(target_paragraphs) if i not in used_targets]
        available_embeddings = [e for i, e in enumerate(target_embeddings) if i not in used_targets]

        if not available_targets:
            unmatched_source.append(src)
            continue

        # Get top-N similar candidates
        top_indices = get_top_n_similar_indices(src_embedding, available_embeddings, top_n)
        candidates = [available_targets[i] for i in top_indices]

        best_match = chatgpt_match(src, candidates)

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

def export_to_word(aligned_data, unmatched_source, unmatched_target, output_file):
    """Exports aligned paragraphs and unmatched paragraphs to a Word document."""
    doc = Document()
    
    # Add aligned pairs section
    doc.add_heading('Aligned Pairs', level=1)
    table = doc.add_table(rows=1, cols=2)
    table.style = 'Table Grid'
    
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Source Text'
    hdr_cells[1].text = 'Target Text'
    
    for source, target in aligned_data:
        row_cells = table.add_row().cells
        row_cells[0].text = source
        row_cells[1].text = target
    
    # Add unmatched source section
    if unmatched_source:
        doc.add_heading('Unmatched Source Paragraphs', level=1)
        for src in unmatched_source:
            doc.add_paragraph(src)
    
    # Add unmatched target section
    if unmatched_target:
        doc.add_heading('Unmatched Target Paragraphs', level=1)
        for tgt in unmatched_target:
            doc.add_paragraph(tgt)
    
    doc.save(output_file)
    print(f"Word file saved: {output_file}")

# Example Usage
# source_file = "uploads/source_file.txt"  # Replace with actual source file path
# target_file = "uploads/target_file.txt"  # Replace with actual target file path

# source_paragraphs = read_file(source_file, source_lang)
# target_paragraphs = read_file(target_file, target_lang)
# print("Computing embeddings for target paragraphs...")
# target_embeddings = [get_embedding(t, client) for t in target_paragraphs]


# aligned_data, unmatched_source, unmatched_target = align_paragraphs(
#     source_paragraphs,
#     target_paragraphs,
#     target_embeddings,
#     top_n  # or 3–10 depending on size
# )

def run_alignment(source_file, target_file, source_lang, target_lang, top_n):
    client = OpenAI(api_key=key)
    source_paragraphs = read_file(source_file, source_lang)
    target_paragraphs = read_file(target_file, target_lang)
    
    target_embeddings = [get_embedding(t, client) for t in target_paragraphs]
    
    aligned_data, unmatched_source, unmatched_target = align_paragraphs(
        source_paragraphs,
        target_paragraphs,
        target_embeddings,
        top_n  # or 3–10 depending on size
    )
    
    export_to_word(aligned_data, unmatched_source, unmatched_target, "aligned_output.docx")
    return "aligned_output.docx"
    
# export_to_excel(aligned_data, unmatched_source, unmatched_target, "aligned_output.xlsx")
# export_to_word(aligned_data, unmatched_source, unmatched_target, "aligned_output.docx")
