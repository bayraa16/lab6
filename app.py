from flask import Flask, render_template, request, jsonify
import osmium
import statistics
import os
import json

app = Flask(__name__)

DATA_FILE = "data/data.json"

# ==============================
# JSON файлыг аюулгүй унших
# ==============================
def read_json_file():
    if not os.path.exists(DATA_FILE):
        return []

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except:
            return []

# ==============================
# JSON файлд бичих
# ==============================
def write_json_file(data):
    os.makedirs("data", exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


# ==============================
# 📌 JSON GET - бүх өгөгдөл авах
# ==============================
@app.route("/json", methods=["GET"])
def read_json():
    data = read_json_file()
    return jsonify({"status": "success", "data": data})


# ==============================
# 📌 JSON POST - шинэ өгөгдөл нэмэх
# ==============================
@app.route("/json", methods=["POST"])
def create_json():
    new_item = request.json
    if not new_item:
        return jsonify({"status": "error", "message": "JSON body хоосон байна"}), 400

    data = read_json_file()
    data.append(new_item)
    write_json_file(data)

    return jsonify({"status": "created", "data": new_item}), 201


# ==============================
# 📌 JSON PUT - индексийн дагуу засах
# ==============================
@app.route("/json", methods=["PUT"])
def edit_json():
    body = request.json
    if not body or "index" not in body or "new_data" not in body:
        return jsonify({"status": "error", "message": "index болон new_data шаардлагатай"}), 400

    index = body["index"]
    new_data = body["new_data"]

    data = read_json_file()

    if index < 0 or index >= len(data):
        return jsonify({"status": "error", "message": "Индекс буруу"}), 400

    data[index] = new_data
    write_json_file(data)

    return jsonify({"status": "updated", "data": new_data})


# ==============================
# 📌 JSON DELETE - индексийн дагуу устгах
# ==============================
@app.route("/json", methods=["DELETE"])
def delete_json():
    body = request.json
    if not body or "index" not in body:
        return jsonify({"status": "error", "message": "index шаардлагатай"}), 400

    index = body["index"]

    data = read_json_file()

    if index < 0 or index >= len(data):
        return jsonify({"status": "error", "message": "Индекс буруу"}), 400

    deleted = data.pop(index)
    write_json_file(data)

    return jsonify({"status": "deleted", "data": deleted})


# ======================================================
#  --- Танай байгаа OSM код доорх хэвээр ---
# ======================================================

class OSMHandler(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.nodes = []

    def node(self, n):
        if n.location.valid():
            self.nodes.append((n.location.lat, n.location.lon))


class WayCollector(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.roads = []
        self.buildings = []

    def way(self, w):
        tags = dict(w.tags)
        nodes = [
            (n.location.lat, n.location.lon)
            for n in w.nodes
            if n.location and n.location.valid()
        ]
        if "highway" in tags and nodes:
            self.roads.append(nodes)
        if "building" in tags and nodes:
            self.buildings.append(nodes)


def get_osm_data(file_path):
    handler = OSMHandler()

    if not os.path.exists(file_path):
        print(f"[WARNING] File not found: {file_path}")
        return [], (47.92, 106.92)

    handler.apply_file(file_path)
    coords = handler.nodes[:100]

    if coords:
        lats = [c[0] for c in coords]
        lons = [c[1] for c in coords]
        center = (statistics.mean(lats), statistics.mean(lons))
    else:
        center = (47.92, 106.92)

    return coords, center


@app.route("/")
def index():
    coords, center = get_osm_data("osm/map.osm")
    return render_template("index.html", coords=coords, center=center)


@app.route("/layout")
def view_layout():
    way_handler = WayCollector()
    way_handler.apply_file("osm/map.osm", locations=True)
    roads = way_handler.roads
    buildings = way_handler.buildings

    all_coords = [pt for way in roads + buildings for pt in way if pt]
    if all_coords:
        lats = [lat for lat, lon in all_coords]
        lons = [lon for lat, lon in all_coords]
        bounds = [[min(lats), min(lons)], [max(lats), max(lons)]]
    else:
        bounds = [[47.91, 106.89], [47.93, 106.94]]

    return render_template(
        "layout.html",
        roads=roads,
        buildings=buildings,
        bounds=bounds
    )


@app.route("/layer")
def view_layer():
    handler = WayCollector()
    handler.apply_file("osm/map.osm", locations=True)

    roads = handler.roads
    buildings = handler.buildings

    all_coords = [pt for way in roads + buildings for pt in way if pt]
    if all_coords:
        lats = [lat for lat, lon in all_coords]
        lons = [lon for lat, lon in all_coords]
        bounds = [[min(lats), min(lons)], [max(lats), max(lons)]]
    else:
        bounds = [[47.91, 106.89], [47.93, 106.94]]

    return render_template(
        "layer.html",
        roads=roads[:100],
        buildings=buildings[:100],
        bounds=bounds
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
