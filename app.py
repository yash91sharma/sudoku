"""Local Flask UI for the Sudoku generator.

GET  /            -> the page (difficulty selector + Generate button + preview)
POST /generate    -> generate a puzzle at the chosen difficulty, write the PDF
                     into the project directory, return its filename/path
GET  /pdf/<name>  -> serve a generated PDF (used for the inline preview)
"""

import os

from flask import Flask, jsonify, render_template, request, send_from_directory

from sudoku_engine import generate, render_pdf
from sudoku_engine.generator import DIFFICULTIES

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Where generated PDFs are written/served. Overridable so a Docker volume can
# persist them (see docker-compose.yml); defaults to the project directory.
OUTPUT_DIR = os.environ.get("OUTPUT_DIR", BASE_DIR)
os.makedirs(OUTPUT_DIR, exist_ok=True)
app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate_route():
    data = request.get_json(silent=True) or request.form
    difficulty = (data.get("difficulty") or "easy").lower()
    if difficulty not in DIFFICULTIES:
        return jsonify(error="invalid difficulty"), 400

    color_mode = (data.get("color") or "color").lower()
    if color_mode not in ("color", "bw"):
        return jsonify(error="invalid color mode"), 400

    puzzle, _solution, actual = generate(difficulty)
    path = render_pdf(puzzle, difficulty, OUTPUT_DIR, color=(color_mode == "color"))
    filename = os.path.basename(path)
    return jsonify(
        filename=filename,
        path=path,
        requested=difficulty,
        actual=actual,
        color=color_mode,
        pdf_url=f"/pdf/{filename}",
    )


@app.route("/pdf/<path:name>")
def serve_pdf(name):
    # Only serve PDFs from the project directory.
    if not name.endswith(".pdf"):
        return "Not found", 404
    return send_from_directory(OUTPUT_DIR, name)


if __name__ == "__main__":
    # Bind to 0.0.0.0 so the container's forwarded port reaches the host browser.
    app.run(host="0.0.0.0", port=5000, debug=True)
