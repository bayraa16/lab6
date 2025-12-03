from flask import Flask, render_template
import osmium
import statistics
import os

app = Flask(__name__)

# ==============================
# OSM цэгийн өгөгдөл унших класс
# ==============================
class OSMHandler(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.nodes = []

    def node(self, n):
        if n.location.valid():
            self.nodes.append((n.location.lat, n.location.lon))


# ==============================
# Зам, барилгын өгөгдөл цуглуулах класс
# ==============================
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


# ==============================
# OSM өгөгдлөөс координат ба төв авах функц
# ==============================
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


# ==============================
# Default index
# ==============================
@app.route("/")
def index():
    coords, center = get_osm_data("osm/map.osm")
    return render_template("index.html", coords=coords, center=center)


# ==============================
# Layout хуудсыг дуудах route
# ==============================
@app.route("/layout")
def view_layout():
    coords, center = get_osm_data("osm/map.osm")
    return render_template("layout.html", coords=coords, center=center)


# ==============================
# Layer (давхарга) харуулах route
# ==============================
@app.route("/layer")
def view_layer():
    handler = WayCollector()
    handler.apply_file("osm/map.osm", locations=True)

    roads = handler.roads
    buildings = handler.buildings

    # extent буюу хил тогтоох
    all_coords = [pt for way in roads + buildings for pt in way if pt]

    if all_coords:
        lats = [lat for lat, lon in all_coords]
        lons = [lon for lat, lon in all_coords]
        bounds = [[min(lats), min(lons)], [max(lats), max(lons)]]
    else:
        bounds = [[47.91, 106.89], [47.93, 106.94]]  # default fallback

    return render_template(
        "layer.html",
        roads=roads[:100],
        buildings=buildings[:100],
        bounds=bounds
    )


# ==============================
# Flask App Run
# ==============================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
