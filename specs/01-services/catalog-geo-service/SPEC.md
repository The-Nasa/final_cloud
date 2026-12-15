# Especificación del Microservicio — `catalog-geo-service`

## 1. Propósito
Es el núcleo geoespacial e inmobiliario de **DomusGeo** (`RF-05..RF-13`). Administra:
1. **Edificios geolocalizados (`Building`):** dirección, distrito, ciudad, coordenadas GPS (`latitude`, `longitude`), número total de pisos, etapa de construcción, año de entrega y amenidades.
2. **Departamentos dentro de cada edificio (`Apartment`):** código de unidad, piso exacto dentro del edificio (`1..total_floors`), torre/bloque, orientación/vista (`EXTERIOR_STREET`, `PARK_VIEW`, `INTERIOR`, `PANORAMIC`), tipología (`STUDIO`, `FLAT`, `DUPLEX`, `PENTHOUSE`), áreas ($m^2$ total, techada y terraza/balcón), dormitorios, baños, cocheras, depósito, precio USD, cuota de mantenimiento y disponibilidad (`AVAILABLE`, `RESERVED`, `SOLD`).
3. **Consultas sobre el edificio (`BuildingInquiry`):** preguntas o comentarios de interesados por edificio.

## 2. Reglas de Negocio Clave
- Todo edificio exige coordenadas GPS válidas (`-90 <= latitude <= 90`, `-180 <= longitude <= 180`).
- La búsqueda geoespacial soporta cálculo de distancia esférica **Haversine** en kilómetros (`lat`, `lng`, `radius_km`) devolviendo `distance_km` calculada para cada edificio, así como filtrado por *bounding box* del mapa.
- El piso de un departamento (`floor`) nunca puede ser menor a `1` ni exceder `building.total_floors`, y la combinación `(building_id, tower, unit_number)` es única.
- El endpoint `/api/catalog/buildings/{building_id}/floors` agrupa todos los departamentos del edificio piso por piso de arriba hacia abajo (`total_floors` → `1`), entregando contadores de unidades disponibles, reservadas y vendidas por nivel.
