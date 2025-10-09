from flask import Flask, render_template, request
import os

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
    
    source_filepath = os.path.join(UPLOAD_FOLDER, source_file.filename)
    source_file.save(source_filepath)
    
    target_filepath = os.path.join(UPLOAD_FOLDER, target_file.filename)
    target_file.save(target_filepath)
    
    return render_template(
        "index.html",
        message="Files uploaded successfully",
        source_filename=source_file.filename,
        target_filename=target_file.filename
    )

if __name__ == "__main__":
    app.run(host="localhost", port=8080, debug=True)