import React, { useEffect, useRef } from "react";
import L from "leaflet";
import { formatUSD } from "../api";

export default function LeafletMap({
  buildings = [],
  selectedBuildingId,
  onSelectBuilding,
  geoCenter = null,
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const layerGroupRef = useRef(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = L.map(containerRef.current, {
      center: [-12.115, -77.03],
      zoom: 12,
      scrollWheelZoom: true,
    });

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(map);

    layerGroupRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const group = layerGroupRef.current;
    if (!map || !group) return;

    group.clearLayers();
    const bounds = [];

    if (geoCenter && geoCenter.lat && geoCenter.lng && geoCenter.radius_km) {
      const circle = L.circle([geoCenter.lat, geoCenter.lng], {
        radius: geoCenter.radius_km * 1000,
        color: "#059669",
        fillColor: "#10b981",
        fillOpacity: 0.12,
        weight: 2,
      });
      circle.addTo(group);
    }

    buildings.forEach((b) => {
      if (typeof b.latitude !== "number" || typeof b.longitude !== "number") return;
      bounds.push([b.latitude, b.longitude]);
      const isSelected = b.id === selectedBuildingId;
      const shortPrice = `$${Math.round((b.min_price_usd || 0) / 1000)}k`;
      const icon = L.divIcon({
        className: "",
        html: `<div class="domus-pin ${isSelected ? "domus-pin-active" : ""}">${shortPrice} · ${b.available_units} disp.</div>`,
        iconSize: [110, 30],
        iconAnchor: [55, 15],
      });

      const marker = L.marker([b.latitude, b.longitude], { icon });
      marker.bindTooltip(
        `<div style="font-weight:700">${b.name}</div><div>${b.district} · ${b.total_floors} pisos</div><div>Desde ${formatUSD(b.min_price_usd)}</div>`,
        { direction: "top", offset: [0, -10] }
      );
      marker.on("click", () => {
        if (onSelectBuilding) onSelectBuilding(b);
      });
      marker.addTo(group);
    });

    if (selectedBuildingId) {
      const target = buildings.find((x) => x.id === selectedBuildingId);
      if (target) {
        map.setView([target.latitude, target.longitude], Math.max(map.getZoom(), 14), { animate: true });
        return;
      }
    }

    if (bounds.length > 1) {
      map.fitBounds(bounds, { padding: [42, 42], maxZoom: 14 });
    } else if (bounds.length === 1) {
      map.setView(bounds[0], 14);
    }
  }, [buildings, selectedBuildingId, geoCenter, onSelectBuilding]);

  return <div ref={containerRef} className="w-full h-full rounded-2xl overflow-hidden" />;
}
