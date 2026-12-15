"""Idempotent realistic seed of geolocated Lima buildings and internal apartments."""
from __future__ import annotations

import json
from sqlalchemy.orm import Session

from app.models import Apartment, Building, BuildingInquiry


def seed_catalog_data(db: Session) -> None:
    if db.query(Building).count() > 0:
        return

    projects = [
        {
            "building": {
                "name": "Torre Malecón Reserva",
                "developer_name": "Pacífico Urbano Desarrollos",
                "description": "Edificio residencial frente al Malecón Cisneros con vista directa al océano Pacífico y acabados en cuarzo y madera estructurada.",
                "address": "Malecón de la Reserva 740, Miraflores",
                "district": "Miraflores",
                "city": "Lima",
                "latitude": -12.1319,
                "longitude": -77.0305,
                "total_floors": 16,
                "construction_stage": "IMMEDIATE",
                "delivery_year": 2026,
                "amenities_json": json.dumps(["Infinity Pool Rooftop", "Gimnasio Technogym", "Lobby Doble Altura 24/7", "Coworking Vista Mar", "Bike Parking"]),
                "image_url": "https://images.unsplash.com/photo-1545324418-cc1a3fa10c00?auto=format&fit=crop&w=1000&q=80",
            },
            "apartments": [
                ("201", 2, "Torre Mar", "INTERIOR", "STUDIO", 54.0, 50.0, 4.0, 1, 1, 1, False, 128000.0, 115.0, "Kitchenette abierto con balcón íntimo y walk-in closet", "AVAILABLE"),
                ("601", 6, "Torre Mar", "EXTERIOR_STREET", "FLAT", 92.0, 84.0, 8.0, 2, 2, 1, True, 215000.0, 170.0, "Sala-comedor con mampara piso-techo y balcón corrido", "AVAILABLE"),
                ("602", 6, "Torre Mar", "PARK_VIEW", "FLAT", 108.0, 98.0, 10.0, 3, 2, 2, True, 248000.0, 190.0, "Dormitorio principal en suite con vista lateral al parque", "RESERVED"),
                ("1101", 11, "Torre Mar", "PANORAMIC", "FLAT", 126.0, 112.0, 14.0, 3, 3, 2, True, 312000.0, 225.0, "Vista frontal asegurada a los acantilados de Miraflores", "AVAILABLE"),
                ("PH-1601", 16, "Torre Mar", "PANORAMIC", "PENTHOUSE", 210.0, 155.0, 55.0, 3, 4, 3, True, 520000.0, 340.0, "Penthouse dúplex con terraza lounge privada y jacuzzi", "AVAILABLE"),
            ],
        },
        {
            "building": {
                "name": "Residencial Bosque El Olivar",
                "developer_name": "Inmobiliaria San Isidro Prime",
                "description": "Arquitectura eco-eficiente con certificación EDGE a media cuadra del Bosque El Olivar, ascensor directo a sala y aislamiento acústico.",
                "address": "Av. Paz Soldán 295, San Isidro",
                "district": "San Isidro",
                "city": "Lima",
                "latitude": -12.1008,
                "longitude": -77.0347,
                "total_floors": 12,
                "construction_stage": "IN_CONSTRUCTION",
                "delivery_year": 2027,
                "amenities_json": json.dumps(["Jardín Zen Central", "Sala Gourmet & Cava", "Coworking Ejecutivo", "Pet Spa", "Cargadores Vehículos Eléctricos"]),
                "image_url": "https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=1000&q=80",
            },
            "apartments": [
                ("301", 3, "Torre Olivar", "PARK_VIEW", "FLAT", 104.0, 96.0, 8.0, 2, 2, 1, True, 245000.0, 195.0, "Ascensor directo, cocina isla en granito negro y balcón verde", "AVAILABLE"),
                ("502", 5, "Torre Olivar", "INTERIOR", "FLAT", 88.0, 84.0, 4.0, 2, 2, 1, False, 198000.0, 165.0, "Distribución silenciosa hacia jardín zen interior", "SOLD"),
                ("801", 8, "Torre Olivar", "PARK_VIEW", "FLAT", 138.0, 124.0, 14.0, 3, 3, 2, True, 336000.0, 240.0, "Estar familiar independiente + terraza hacia copa de olivos", "AVAILABLE"),
                ("1001", 10, "Torre Olivar", "PANORAMIC", "DUPLEX", 176.0, 148.0, 28.0, 3, 3, 2, True, 425000.0, 290.0, "Dúplex esquinero con doble altura en sala y zona BBQ", "AVAILABLE"),
                ("PH-1201", 12, "Torre Olivar", "PANORAMIC", "PENTHOUSE", 225.0, 165.0, 60.0, 4, 4, 3, True, 575000.0, 360.0, "Penthouse exclusivo de piso completo con ascensor privado", "RESERVED"),
            ],
        },
        {
            "building": {
                "name": "Edificio Galería Osma",
                "developer_name": "Atelier Urbano Barranco",
                "description": "Proyecto boutique de espíritu artístico en el corazón cultural de Barranco, techos de 2.85m, ladrillo rococho y balcones metálicos.",
                "address": "Av. Pedro de Osma 318, Barranco",
                "district": "Barranco",
                "city": "Lima",
                "latitude": -12.1502,
                "longitude": -77.0218,
                "total_floors": 10,
                "construction_stage": "IMMEDIATE",
                "delivery_year": 2026,
                "amenities_json": json.dumps(["Rooftop Bar & Fogatero", "Galería de Arte en Lobby", "Taller Creativo / Cowork", "Lavandería Café", "Estacionamiento Bicicletas"]),
                "image_url": "https://images.unsplash.com/photo-1460317442991-0ec209397118?auto=format&fit=crop&w=1000&q=80",
            },
            "apartments": [
                ("102", 1, "Bloque Bohemio", "INTERIOR", "STUDIO", 58.0, 44.0, 14.0, 1, 1, 0, False, 118000.0, 95.0, "Loft en primer nivel con patio jardín privado de 14 m2", "AVAILABLE"),
                ("401", 4, "Bloque Bohemio", "EXTERIOR_STREET", "STUDIO", 52.0, 48.0, 4.0, 1, 1, 1, False, 124000.0, 100.0, "Balcón hacia alameda histórica de Pedro de Osma", "AVAILABLE"),
                ("701", 7, "Bloque Bohemio", "EXTERIOR_STREET", "FLAT", 82.0, 75.0, 7.0, 2, 2, 1, True, 179000.0, 145.0, "Estilo industrial con ventanales negros y cocina integrada", "AVAILABLE"),
                ("901", 9, "Bloque Bohemio", "PANORAMIC", "DUPLEX", 128.0, 102.0, 26.0, 2, 3, 1, True, 272000.0, 205.0, "Dúplex tipo loft con terraza mirador al mar de Barranco", "AVAILABLE"),
            ],
        },
        {
            "building": {
                "name": "Condominio Golf Los Incas Sky",
                "developer_name": "Andes Residencial Grupo",
                "description": "Complejo familiar de dos torres rodeado de 2,400 m2 de áreas verdes privadas, piscina temperada semi-olímpica y seguridad biométrica.",
                "address": "Av. Circunvalación del Golf Los Incas 480, Santiago de Surco",
                "district": "Santiago de Surco",
                "city": "Lima",
                "latitude": -12.0875,
                "longitude": -76.9682,
                "total_floors": 18,
                "construction_stage": "IN_CONSTRUCTION",
                "delivery_year": 2027,
                "amenities_json": json.dumps(["Piscina Temperada 25m", "Club House Familiar", "Cine Privado", "Kids Zone & Parque Interno", "Gimnasio & Sauna"]),
                "image_url": "https://images.unsplash.com/photo-1515263487990-61b07816b324?auto=format&fit=crop&w=1000&q=80",
            },
            "apartments": [
                ("402", 4, "Torre A", "PARK_VIEW", "FLAT", 96.0, 88.0, 8.0, 3, 2, 1, True, 188000.0, 155.0, "Vista al parque central del condominio, cocina cerrada opcional", "AVAILABLE"),
                ("903", 9, "Torre B", "EXTERIOR_STREET", "FLAT", 115.0, 105.0, 10.0, 3, 3, 2, True, 229000.0, 185.0, "Balcón terraza con vista hacia el Golf Los Incas", "AVAILABLE"),
                ("1401", 14, "Torre A", "PANORAMIC", "FLAT", 142.0, 128.0, 14.0, 4, 3, 2, True, 289000.0, 220.0, "Amplio familiar de 4 dormitorios + cuarto de estudio", "AVAILABLE"),
                ("1801", 18, "Torre B", "PANORAMIC", "PENTHOUSE", 198.0, 150.0, 48.0, 4, 4, 3, True, 398000.0, 295.0, "Penthouse familiar con terraza perimetral 270 grados", "SOLD"),
            ],
        },
        {
            "building": {
                "name": "Mirador Costa Verde Suites",
                "developer_name": "Vértice Inmobiliaria",
                "description": "Departamentos modernos en preventa en planos con alta rentabilidad de valorización y conexión rápida a San Isidro y el circuito de playas.",
                "address": "Av. Del Ejército 1120, Magdalena del Mar",
                "district": "Magdalena del Mar",
                "city": "Lima",
                "latitude": -12.0964,
                "longitude": -77.0695,
                "total_floors": 14,
                "construction_stage": "PLANS",
                "delivery_year": 2028,
                "amenities_json": json.dumps(["Mirador Sunset Piso 14", "Zona Parrillas", "Coworking Wi-Fi 6", "Gimnasio Urbano", "Seguridad CCTV 24/7"]),
                "image_url": "https://images.unsplash.com/photo-1567496898669-ee935f5f647a?auto=format&fit=crop&w=1000&q=80",
            },
            "apartments": [
                ("303", 3, "Torre Pacífico", "INTERIOR", "STUDIO", 44.0, 42.0, 2.0, 1, 1, 0, False, 86000.0, 80.0, "Ticket de entrada ideal para inversión y renta joven", "AVAILABLE"),
                ("704", 7, "Torre Pacífico", "EXTERIOR_STREET", "FLAT", 68.0, 63.0, 5.0, 2, 2, 1, False, 129000.0, 110.0, "2 dormitorios bien iluminados con balcón funcional", "AVAILABLE"),
                ("1102", 11, "Torre Pacífico", "PANORAMIC", "FLAT", 84.0, 77.0, 7.0, 3, 2, 1, True, 162000.0, 135.0, "Vista despejada al mar desde sala y dormitorio máster", "AVAILABLE"),
                ("1401", 14, "Torre Pacífico", "PANORAMIC", "DUPLEX", 132.0, 106.0, 26.0, 3, 3, 2, True, 238000.0, 180.0, "Dúplex en último piso a precio de preventa en planos", "AVAILABLE"),
            ],
        },
    ]

    for entry in projects:
        building = Building(**entry["building"])
        db.add(building)
        db.flush()

        for (
            unit_number,
            floor,
            tower,
            orientation,
            typology,
            total_m2,
            covered_m2,
            terrace_m2,
            beds,
            baths,
            parking,
            storage,
            price,
            maint,
            highlights,
            st,
        ) in entry["apartments"]:
            db.add(
                Apartment(
                    building_id=building.id,
                    unit_number=unit_number,
                    floor=floor,
                    tower=tower,
                    orientation=orientation,
                    typology=typology,
                    total_area_m2=total_m2,
                    covered_area_m2=covered_m2,
                    terrace_area_m2=terrace_m2,
                    bedrooms=beds,
                    bathrooms=baths,
                    parking_spots=parking,
                    has_storage=storage,
                    price_usd=price,
                    maintenance_fee_usd=maint,
                    layout_highlights=highlights,
                    status=st,
                )
            )

        db.add(
            BuildingInquiry(
                building_id=building.id,
                author_name="Andrea Ríos",
                author_email="andrea.rios@correo.pe",
                comment=f"Excelente ubicación en {building.district}. ¿Cuentan con financiamiento bancario directo?",
            )
        )

    db.commit()
