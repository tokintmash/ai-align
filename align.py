import pandas as pd
from docx import Document
from openai import OpenAI

# Initialize OpenAI client (replace 'your-api-key' with your actual key)
client = OpenAI(api_key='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')

def read_text_file(file_path):
    """Reads a text file and returns a list of paragraphs."""
    with open(file_path, 'r', encoding='utf-8') as f:
        return [line.strip() for line in f if line.strip()]

def chatgpt_match(source, targets):
    """Uses ChatGPT to find the best matching target paragraph by meaning."""
    prompt = f"Find the best matching translation for the following source paragraph: '{source}'.\n\nOptions:\n" + "\n".join([f"- {tgt}" for tgt in targets])
    
    response = client.chat.completions.create(
        model="o4-mini",
        messages=[{"role": "system", "content": "You are a language matching AI that aligns text by meaning."},
                  {"role": "user", "content": prompt}],
        max_tokens=100
    )
    
    best_match = response.choices[0].message.content.strip()
    return best_match if best_match in targets else targets[0]  # Fallback to the first target if unsure

def align_paragraphs(source_paragraphs, target_paragraphs):
    """Aligns paragraphs using ChatGPT for semantic meaning."""
    aligned_data = []
    
    for src in source_paragraphs:
        if not target_paragraphs:
            break
        best_match = chatgpt_match(src, target_paragraphs)
        aligned_data.append((src, best_match))
        target_paragraphs.remove(best_match)  # Prevent duplicate matches
    
    return aligned_data

def export_to_excel(aligned_data, output_file):
    """Exports aligned paragraphs to an Excel file."""
    df = pd.DataFrame(aligned_data, columns=['Source Text', 'Target Text'])
    df.to_excel(output_file, index=False)
    print(f"Excel file saved: {output_file}")

def export_to_word(aligned_data, output_file):
    """Exports aligned paragraphs to a Word document as a table."""
    doc = Document()
    table = doc.add_table(rows=1, cols=2)
    table.style = 'Table Grid'
    
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Source Text'
    hdr_cells[1].text = 'Target Text'
    
    for source, target in aligned_data:
        row_cells = table.add_row().cells
        row_cells[0].text = source
        row_cells[1].text = target
    
    doc.save(output_file)
    print(f"Word file saved: {output_file}")

# Example Usage
source_file = "source.txt"  # Replace with actual source file path
target_file = "target.txt"  # Replace with actual target file path

source_paragraphs = read_text_file(source_file)
target_paragraphs = read_text_file(target_file)

aligned_data = align_paragraphs(source_paragraphs, target_paragraphs)
export_to_excel(aligned_data, "aligned_output.xlsx")
export_to_word(aligned_data, "aligned_output.docx")
