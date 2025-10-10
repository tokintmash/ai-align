from flask import Flask, render_template, request, send_file
import os
from align import run_alignment

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route("/")
def home():
    message = "Hello message"
    return render_template('index.html', message=message)

@app.route("/upload", methods=["POST"])
def upload_file():
    if "source_file" not in request.files:
        return "No file part", 400
    
    source_file = request.files["source_file"]
    target_file = request.files["target_file"]
    
    if source_file.filename == "":
        return "No source file", 400
    
    if target_file.filename == "":
        return "No target file", 400
    
    source_filepath = os.path.join(UPLOAD_FOLDER, "source_file.txt")
    source_file.save(source_filepath)
    
    target_filepath = os.path.join(UPLOAD_FOLDER, "target_file.txt")
    target_file.save(target_filepath)
    
    api_key = request.form.get("api_key")
    # model = request.form.get("model")
    top_n = int(request.form.get("top_n", "3"))
    source_lang = request.form.get("source_lang")
    target_lang = request.form.get("target_lang")
    # top_n = 3
     
    output_path = run_alignment(
        source_filepath, target_filepath,
        source_lang, target_lang,
        api_key, top_n
        )
    
    return send_file(output_path, as_attachment=True)
    
    # return render_template(
    #     "index.html",
    #     message="Files uploaded successfully",
    #     source_filename=source_file.filename,
    #     target_filename=target_file.filename
    # ) 

if __name__ == "__main__":
    app.run(host="localhost", port=8080, debug=True)