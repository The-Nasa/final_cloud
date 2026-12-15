# Tareas — `catalog-geo-service`

- [x] Definir contrato `specs/01-services/catalog-geo-service/openapi.yaml`
- [x] Implementar modelos `Building` (con `latitude`, `longitude`), `Apartment` (piso, torre, orientación, áreas) y `BuildingInquiry`
- [x] Implementar motor geoespacial Haversine (`radius_km`) y bounding box + matriz `/floors`
- [x] Sembrar edificios geolocalizados reales en Lima con departamentos distribuidos por pisos
- [x] Crear suite de pruebas unitarias `services/catalog-geo-service/tests/test_catalog_geo.py`
