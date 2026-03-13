from flask import Flask, render_template, request, jsonify

from ciede2000 import rgb_to_lab, ciede2000_delta

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/calculate", methods=["POST"])
def calculate():
    data = request.get_json(silent=True)
    if not data or "rgb1" not in data or "rgb2" not in data:
        return jsonify({"error": "Missing rgb1 or rgb2 in request body"}), 400

    try:
        r1, g1, b1 = (int(data["rgb1"][0]), int(data["rgb1"][1]), int(data["rgb1"][2]))
        r2, g2, b2 = (int(data["rgb2"][0]), int(data["rgb2"][1]), int(data["rgb2"][2]))
    except (TypeError, ValueError, IndexError) as exc:
        return jsonify({"error": f"Invalid RGB values: {exc}"}), 400

    for name, components in (("rgb1", (r1, g1, b1)), ("rgb2", (r2, g2, b2))):
        for ch in components:
            if not (0 <= ch <= 255):
                return jsonify({"error": f"Channel value in {name} out of range [0, 255]: {ch}"}), 400

    lab1 = rgb_to_lab(r1, g1, b1)
    lab2 = rgb_to_lab(r2, g2, b2)
    delta_e = ciede2000_delta(*lab1, *lab2)

    return jsonify(
        {
            "delta_e": round(delta_e, 4),
            "lab1": [round(v, 4) for v in lab1],
            "lab2": [round(v, 4) for v in lab2],
            "rgb1": [r1, g1, b1],
            "rgb2": [r2, g2, b2],
        }
    )


if __name__ == "__main__":
    app.run()
