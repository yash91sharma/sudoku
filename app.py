"""Local Flask UI for the Sudoku generator.

GET  /            -> the page (difficulty selector + Generate button + preview)
POST /generate    -> generate a puzzle at the chosen difficulty, stream the
                     PDF straight back in the response body (metadata about
                     the puzzle rides along in response headers). The PDF is
                     built in memory and never written to disk — the browser
                     is the only place it's ever saved.
"""

from io import BytesIO

from flask import Flask, jsonify, render_template, request, send_file

from sudoku_engine import generate, render_pdf_bytes
from sudoku_engine.generator import DIFFICULTIES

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
    filename, pdf_bytes = render_pdf_bytes(puzzle, difficulty, color=(color_mode == "color"))

    resp = send_file(BytesIO(pdf_bytes), mimetype="application/pdf", download_name=filename)
    # Puzzle metadata rides along as headers since the body is the PDF itself.
    resp.headers["X-Requested-Difficulty"] = difficulty
    resp.headers["X-Actual-Difficulty"] = actual
    resp.headers["X-Color-Mode"] = color_mode
    resp.headers["X-Filename"] = filename
    resp.headers["Access-Control-Expose-Headers"] = (
        "X-Requested-Difficulty, X-Actual-Difficulty, X-Color-Mode, X-Filename"
    )
    return resp


if __name__ == "__main__":
    # Bind to 0.0.0.0 so the container's forwarded port reaches the host browser.
    app.run(host="0.0.0.0", port=5000, debug=True)
