# Especificación UI/UX — `frontend` (`RF-18`)

## 1. Experiencia Principal
SPA construida con **React 18 + Vite + Tailwind CSS + Leaflet (`leaflet` + tiles OpenStreetMap)** estructurada en cuatro vistas integradas:

1. **Explorador Geográfico de Edificios (Mapa + Catálogo Split-Screen):**
   - Mapa interactivo centrado en Lima Metropolitana con pines personalizados mostrando el precio base y disponibilidad de cada edificio.
   - Filtros instantáneos por distrito, etapa constructiva, búsqueda por radio en km alrededor de una zona estratégica (San Isidro Financiero, Malecón de Miraflores, Barranco Bohemio, Surco Monterrico) y criterios de departamento (dormitorios, presupuesto máximo, orientación).
2. **Radiografía Interna del Edificio (Matriz Arquitectónica por Pisos):**
   - Mini-mapa de ubicación exacta (`latitude`, `longitude`), dirección, amenidades y etapa de entrega.
   - **Selector Visual de Pisos (`Piso N` → `Piso 1`):** muestra cada departamento dentro del edificio coloreado por disponibilidad (`Verde: Disponible`, `Ámbar: Reservado`, `Gris: Vendido`) con su piso, torre, número de unidad, orientación/vista, tipología (`Flat`, `Dúplex`, `Penthouse`, `Studio`), metraje techado y terraza, dormitorios, baños, estacionamientos y depósito.
   - Sección de consultas públicas sobre el edificio.
3. **Ficha del Departamento, Simulador Hipotecario y Reserva:**
   - Calculadora hipotecaria interactiva conectada a `/api/sales/quote`, agendamiento de visita y botón de separación inmediata con emisión de contrato `DMG-2026-XXXX`.
4. **Mis Reservas y Panel Inmobiliario (`agent` / `admin`):**
   - Historial de reservas y visitas del comprador; creación de nuevos edificios geolocalizados, alta de departamentos por piso y confirmación/cancelación de ventas para asesores y administradores.
