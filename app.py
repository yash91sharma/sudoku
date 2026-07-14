"""Local Flask UI for the Sudoku generator.

GET  /            -> the page (difficulty selector + Generate button + preview)
POST /generate    -> generate a puzzle at the chosen difficulty, write the PDF
                     into the project directory, return its filename/path
GET  /pdf/<name>  -> serve a generated PDF (used for the inline preview)
"""

import os

from flask import Flask, jsonify, render_template, request, send_from_directory

from sudoku_engine import generate, render_pdf

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate_route():
    data = request.get_json(silent=True) or request.form
    difficulty = (data.get("difficulty") or "easy").lower()
    if difficulty not in ("easy", "medium", "hard"):
        return jsonify(error="invalid difficulty"), 400

    puzzle, _solution, actual = generate(difficulty)
    path = render_pdf(puzzle, difficulty, BASE_DIR)
    filename = os.path.basename(path)
    return jsonify(
        filename=filename,
        path=path,
        requested=difficulty,
        actual=actual,
        pdf_url=f"/pdf/{filename}",
    )


@app.route("/pdf/<path:name>")
def serve_pdf(name):
    # Only serve PDFs from the project directory.
    if not name.endswith(".pdf"):
        return "Not found", 404
    return send_from_directory(BASE_DIR, name)


if __name__ == "__main__":
    # Bind to 0.0.0.0 so the container's forwarded port reaches the host browser.
    app.run(host="0.0.0.0", port=5000, debug=True)
