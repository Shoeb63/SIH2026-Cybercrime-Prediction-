import { MapContainer, TileLayer, CircleMarker, Tooltip } from "react-leaflet";
import "leaflet/dist/leaflet.css";

export default function MapPanel({ predictedLocation, alternateLocations }) {
  if (!predictedLocation.lat || !predictedLocation.lng) {
    return (
      <div className="h-full flex items-center justify-center text-[12.5px] text-ink-faint">
        Coordinates unavailable for this zone
      </div>
    );
  }

  const center = [predictedLocation.lat, predictedLocation.lng];

  return (
    <MapContainer
      center={center}
      zoom={12}
      scrollWheelZoom={false}
      style={{ height: "100%", width: "100%" }}
      key={`${center[0]}-${center[1]}`}
    >
      <TileLayer
        attribution='&copy; OpenStreetMap contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />

      {alternateLocations
        .filter((l) => l.name !== predictedLocation.name)
        .map((loc) =>
          loc.lat && loc.lng ? (
            <CircleMarker
              key={loc.name}
              center={[loc.lat, loc.lng]}
              radius={7}
              pathOptions={{ color: "#5b8dbe", fillColor: "#5b8dbe", fillOpacity: 0.5, weight: 1.5 }}
            >
              <Tooltip direction="top" offset={[0, -6]}>
                {loc.name.replace(/_/g, " ")} · {(loc.confidence_score * 100).toFixed(1)}%
              </Tooltip>
            </CircleMarker>
          ) : null
        )}

      <CircleMarker
        center={center}
        radius={11}
        pathOptions={{ color: "#d9a441", fillColor: "#d9a441", fillOpacity: 0.75, weight: 2 }}
      >
        <Tooltip direction="top" offset={[0, -10]} permanent>
          {predictedLocation.name.replace(/_/g, " ")}
        </Tooltip>
      </CircleMarker>
    </MapContainer>
  );
}