import pandas as pd
from docx import Document
from openai import OpenAI
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

# Initialize OpenAI client
client = OpenAI(api_key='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')

# Candiates amount
top_n = 3

def read_text_file(file_path):
    """Reads a text file and returns a list of paragraphs."""
    with open(file_path, 'r', encoding='utf-8') as f:
        return [line.strip() for line in f if line.strip()]
    
def read_docx_file(file_path):
    """Reads a Word document and returns a list of paragraphs."""
    doc = Document(file_path)
    return [para.text.strip() for para in doc.paragraphs if para.text.strip()]

def read_file(file_path):
    """Reads a file and returns a list of paragraphs based on file extension."""
    if file_path.lower().endswith('.docx'):
        return read_docx_file(file_path)
    else:
        return read_text_file(file_path)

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
        model="o4-mini",
        messages=[
            {"role": "system", "content": "You are a language matching AI that aligns text by meaning. Only return a match if the meaning is very similar."},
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


# def chatgpt_match(source, targets):
#     """Uses ChatGPT to find the best matching target paragraph by meaning, or returns None if no good match."""
#     prompt = f"Find the best matching translation for the following paragraph: '{source}'.\n\nOptions:\n" + "\n".join([f"{i+1}. {tgt}" for i, tgt in enumerate(targets)]) + "\n\nIf there is no good match, respond with 'NO MATCH'. Otherwise, respond with only the number of the best match."
    
#     response = client.chat.completions.create(
#         model="o4-mini",
#         messages=[{"role": "system", "content": "You are a language matching AI that aligns text by meaning. Only return a match if the meaning is very similar."},
#                   {"role": "user", "content": prompt}]
#         # max_tokens=50
#     )
    
#     result = response.choices[0].message.content.strip()
    
#     if "NO MATCH" in result:
#         return None
    
#     # Try to extract a number from the response
#     try:
#         # Look for the first number in the response
#         for word in result.split():
#             if word.isdigit() and 1 <= int(word) <= len(targets):
#                 return targets[int(word)-1]
#     except:
#         pass
    
#     # If we couldn't parse the number or no good match was found
#     return None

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


# def align_paragraphs(source_paragraphs, target_paragraphs):
#     """Aligns paragraphs using ChatGPT for semantic meaning, handling unmatched paragraphs."""
#     aligned_data = []
#     unmatched_source = []
#     used_targets = set()
    
#     for src in source_paragraphs:
#         # Get only unused target paragraphs
#         available_targets = [t for i, t in enumerate(target_paragraphs) if i not in used_targets]
        
#         if not available_targets:
#             unmatched_source.append(src)
#             continue
            
#         best_match = chatgpt_match(src, available_targets)
        
#         if best_match is None:
#             # No good match found
#             unmatched_source.append(src)
#         else:
#             # Found a match
#             aligned_data.append((src, best_match))
#             # Find and mark the index of the used target
#             for i, t in enumerate(target_paragraphs):
#                 if t == best_match and i not in used_targets:
#                     used_targets.add(i)
#                     break
    
#     # Collect unused target paragraphs
#     unmatched_target = [t for i, t in enumerate(target_paragraphs) if i not in used_targets]
    
#     return aligned_data, unmatched_source, unmatched_target

# def export_to_excel(aligned_data, unmatched_source, unmatched_target, output_file):
#     """Exports aligned paragraphs and unmatched paragraphs to an Excel file."""
#     # Create a DataFrame for aligned pairs
#     df_aligned = pd.DataFrame(aligned_data, columns=['Source Text', 'Target Text'])
    
#     # Create DataFrames for unmatched paragraphs
#     df_unmatched_source = pd.DataFrame(unmatched_source, columns=['Unmatched Source'])
#     df_unmatched_target = pd.DataFrame(unmatched_target, columns=['Unmatched Target'])
    
#     # Export to Excel with multiple sheets
#     with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
#         df_aligned.to_excel(writer, sheet_name='Aligned Pairs', index=False)
#         df_unmatched_source.to_excel(writer, sheet_name='Unmatched Source', index=False)
#         df_unmatched_target.to_excel(writer, sheet_name='Unmatched Target', index=False)
    
#     print(f"Excel file saved: {output_file}")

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
source_file = "source.docx"  # Replace with actual source file path
target_file = "target.docx"  # Replace with actual target file path

source_paragraphs = read_file(source_file)
target_paragraphs = read_file(target_file)
print("Computing embeddings for target paragraphs...")
target_embeddings = [get_embedding(t, client) for t in target_paragraphs]


# aligned_data, unmatched_source, unmatched_target = align_paragraphs(source_paragraphs, target_paragraphs)
aligned_data, unmatched_source, unmatched_target = align_paragraphs(
    source_paragraphs,
    target_paragraphs,
    target_embeddings,
    top_n  # or 3–10 depending on size
)


# export_to_excel(aligned_data, unmatched_source, unmatched_target, "aligned_output.xlsx")
export_to_word(aligned_data, unmatched_source, unmatched_target, "aligned_output.docx")
