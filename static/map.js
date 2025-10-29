// ----------------------
// MAP INIT
// ----------------------
function initMap() {
    var map = L.map('map').setView([47.92, 106.92], 16);

    if (window.bounds) {
        map.fitBounds(window.bounds);
    }

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors'
    }).addTo(map);

    return map;
}


// ----------------------
// CREATE LAYERS
// ----------------------
function createLayers(roads, buildings) {
    var roadLayer = L.layerGroup();
    var buildingLayer = L.layerGroup();

    roads.forEach(function(path) {
        L.polyline(path, { color: 'blue' }).addTo(roadLayer);
    });

    buildings.forEach(function(area) {
        L.polygon(area, { color: 'green' }).addTo(buildingLayer);
    });

    return { roadLayer, buildingLayer };
}


// ----------------------
// INFO BOX UPDATE
// ----------------------
function setInfo(msg) {
    document.getElementById("infoBox").value = msg;
}


// ----------------------
// LAYOUT.HTML MAP + DRAW CONTROL
// ----------------------
function showLayoutMap() {
    var map = initMap();

    // Roads Layer
    var roadLayer = L.featureGroup();
    (window.roadsData || []).forEach(function(road) {
        var coords = road.map(pt => [pt[0], pt[1]]);
        L.polyline(coords, { color: 'blue', weight: 3 }).addTo(roadLayer);
    });

    // Buildings Layer
    var buildingLayer = L.featureGroup();
    (window.buildingsData || []).forEach(function(b) {
        var coords = b.map(pt => [pt[0], pt[1]]);
        L.polygon(coords, { color: 'red', fillColor: 'orange', fillOpacity: 0.5 }).addTo(buildingLayer);
    });

    // Drawn Items Layer
    var drawnItems = L.featureGroup().addTo(map);

    // Draw Toolbar
    var drawControl = new L.Control.Draw({
        position: 'topleft',
        draw: {
            marker: true,
            polyline: {
                shapeOptions: { color: 'blue', weight: 4 }
            },
            polygon: {
                allowIntersection: false,
                showArea: true,
                shapeOptions: { color: 'red', fillColor: 'green' }
            },
            rectangle: true,
            circle: false,
            circlemarker: false
        },
        edit: {
            featureGroup: drawnItems,
            remove: true
        }
    });
    map.addControl(drawControl);


    // -----------------------------------
    // LOAD EXISTING GEOJSON (GET /json)
    // -----------------------------------
    fetch('/json')
        .then(res => res.json())
        .then(data => {
            L.geoJSON(data, {
                onEachFeature: (feature, layer) => {
                    drawnItems.addLayer(layer);
                }
            });
        });


    // -----------------------------------
    // CREATE NEW OBJECT → POST /json
    // -----------------------------------
    map.on('draw:created', function(e) {
        var layer = e.layer;
        drawnItems.addLayer(layer);

        let feature = layer.toGeoJSON();
        feature.id = layer._leaflet_id;

        fetch('/json', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(feature)
        })
        .then(res => res.json())
        .then(data => console.log("Created:", data));
    });


    // -----------------------------------
    // EDIT OBJECT → PUT /json
    // -----------------------------------
    map.on('draw:edited', function(e) {
        e.layers.eachLayer(layer => {

            let feature = layer.toGeoJSON();
            feature.id = layer._leaflet_id;

            fetch('/json', {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(feature)
            })
            .then(res => res.json())
            .then(data => console.log("Edited:", data));
        });
    });


    // -----------------------------------
    // DELETE OBJECT → DELETE /json
    // -----------------------------------
    map.on('draw:deleted', function(e) {
        e.layers.eachLayer(layer => {

            fetch('/json', {
                method: 'DELETE',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ id: layer._leaflet_id })
            })
            .then(res => res.json())
            .then(data => console.log("Deleted:", data));
        });
    });


    // Layer Toggle Control
    L.control.layers(null, {
        "Зам (Lines)": roadLayer,
        "Барилга (Polygons)": buildingLayer,
        "Зурах хэсэг": drawnItems
    }).addTo(map);

    roadLayer.addTo(map);
    buildingLayer.addTo(map);
}


// ----------------------
// LAYER.HTML MAP (SELECT MENU)
// ----------------------
function showLayerMap() {
    var map = initMap();

    var roads = window.roadsData || [];
    var buildings = window.buildingsData || [];

    var { roadLayer, buildingLayer } = createLayers(roads, buildings);

    document.getElementById("loadBtn").addEventListener("click", function() {
        setInfo("Ачаалж байна...");

        map.removeLayer(roadLayer);
        map.removeLayer(buildingLayer);

        var selected = document.getElementById("layerSelect").value;

        if (selected === "roads") {
            roadLayer.addTo(map);
            setInfo("Замын polyline-уудыг харуулж байна.");
        }
        else if (selected === "buildings") {
            buildingLayer.addTo(map);
            setInfo("Барилгын polygon-уудыг харуулж байна.");
        }
        else if (selected === "both") {
            roadLayer.addTo(map);
            buildingLayer.addTo(map);
            setInfo("Зам болон барилгууд давхар харагдаж байна.");
        }
        else {
            setInfo("Давхарга байхгүй.");
        }
    });
}
