import React, { useCallback, useEffect, useState } from "react";
import {
  Building2,
  Calculator,
  Calendar,
  Car,
  CheckCircle2,
  Compass,
  FileCheck2,
  Layers,
  LogIn,
  LogOut,
  MapPin,
  Navigation,
  PlusCircle,
  ShieldCheck,
  Sparkles,
  User,
} from "lucide-react";
import LeafletMap from "./components/LeafletMap.jsx";
import { apiFetch, formatUSD } from "./api.js";

const GEO_PRESETS = [
  { id: "all", label: "Todo Lima Metropolitana", lat: null, lng: null, radius_km: null },
  { id: "miraflores", label: "Malecón Miraflores (Radio 3 km)", lat: -12.1319, lng: -77.0305, radius_km: 3.0 },
  { id: "sanisidro", label: "El Olivar San Isidro (Radio 3 km)", lat: -12.1008, lng: -77.0347, radius_km: 3.0 },
  { id: "barranco", label: "Barranco Cultural (Radio 3.5 km)", lat: -12.1502, lng: -77.0218, radius_km: 3.5 },
  { id: "surco", label: "Golf Los Incas Surco (Radio 4 km)", lat: -12.0875, lng: -76.9682, radius_km: 4.0 },
];

const STAGE_LABELS = {
  IMMEDIATE: { text: "Entrega Inmediata", cls: "bg-emerald-100 text-emerald-800 border-emerald-200" },
  IN_CONSTRUCTION: { text: "En Construcción", cls: "bg-amber-100 text-amber-800 border-amber-200" },
  PLANS: { text: "En Planos (Preventa)", cls: "bg-sky-100 text-sky-800 border-sky-200" },
};

const ORIENTATION_LABELS = {
  PANORAMIC: "Vista Panorámica",
  PARK_VIEW: "Vista a Parque",
  EXTERIOR_STREET: "Vista Exterior",
  INTERIOR: "Vista Interior Silenciosa",
};

const STATUS_STYLES = {
  AVAILABLE: { label: "Disponible", card: "border-emerald-300 bg-emerald-50/70 hover:bg-emerald-100/70", dot: "bg-emerald-500" },
  RESERVED: { label: "Reservado", card: "border-amber-300 bg-amber-50/70", dot: "bg-amber-500" },
  SOLD: { label: "Vendido", card: "border-slate-200 bg-slate-100 opacity-75", dot: "bg-slate-400" },
};

export default function App() {
  const [activeTab, setActiveTab] = useState("explorer");
  const [token, setToken] = useState(() => localStorage.getItem("domus_token") || "");
  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("domus_user") || "null");
    } catch {
      return null;
    }
  });

  const [buildings, setBuildings] = useState([]);
  const [selectedBuildingId, setSelectedBuildingId] = useState(null);
  const [floorMatrix, setFloorMatrix] = useState(null);
  const [inquiries, setInquiries] = useState([]);
  const [selectedApartment, setSelectedApartment] = useState(null);

  const [geoPreset, setGeoPreset] = useState(GEO_PRESETS[0]);
  const [districtFilter, setDistrictFilter] = useState("");
  const [stageFilter, setStageFilter] = useState("");

  const [quoteParams, setQuoteParams] = useState({ down_payment_pct: 20, annual_rate_pct: 8.5, term_years: 20 });
  const [quoteResult, setQuoteResult] = useState(null);

  const [reservations, setReservations] = useState([]);
  const [visits, setVisits] = useState([]);

  const [showAuthModal, setShowAuthModal] = useState(false);
  const [authMode, setAuthMode] = useState("login");
  const [authForm, setAuthForm] = useState({
    full_name: "",
    email: "",
    phone: "+51999888777",
    document_id: "71223344",
    password: "",
  });

  const [inquiryForm, setInquiryForm] = useState({ author_name: "", author_email: "", comment: "" });
  const [visitDate, setVisitDate] = useState("2026-12-22T11:00");
  const [visitMode, setVisitMode] = useState("IN_PERSON");
  const [reservationFee, setReservationFee] = useState(1500);
  const [toast, setToast] = useState(null);

  const [newBuildingForm, setNewBuildingForm] = useState({
    name: "",
    developer_name: "DomusGeo Desarrollos",
    description: "Proyecto residencial moderno con ubicación estratégica y áreas comunes.",
    address: "",
    district: "Miraflores",
    latitude: -12.125,
    longitude: -77.029,
    total_floors: 12,
    construction_stage: "IN_CONSTRUCTION",
    delivery_year: 2027,
  });

  const [newAptForm, setNewAptForm] = useState({
    unit_number: "504",
    floor: 5,
    tower: "Torre Principal",
    orientation: "PARK_VIEW",
    typology: "FLAT",
    total_area_m2: 95,
    covered_area_m2: 86,
    terrace_area_m2: 9,
    bedrooms: 2,
    bathrooms: 2,
    parking_spots: 1,
    has_storage: true,
    price_usd: 210000,
    maintenance_fee_usd: 165,
    layout_highlights: "Sala comedor luminosa con terraza y cocina integrada",
  });

  const notify = (msg, type = "ok") => {
    setToast({ msg, type });
    setTimeout(() => setToast(null), 4200);
  };

  const loadBuildings = useCallback(async () => {
    const params = new URLSearchParams();
    if (districtFilter) params.set("district", districtFilter);
    if (stageFilter) params.set("construction_stage", stageFilter);
    if (geoPreset.lat !== null) {
      params.set("lat", geoPreset.lat);
      params.set("lng", geoPreset.lng);
      params.set("radius_km", geoPreset.radius_km);
    }
    const qs = params.toString() ? `?${params.toString()}` : "";
    const data = await apiFetch(`/api/catalog/buildings${qs}`);
    setBuildings(data);
    if (data.length > 0 && (!selectedBuildingId || !data.some((b) => b.id === selectedBuildingId))) {
      setSelectedBuildingId(data[0].id);
    }
  }, [districtFilter, stageFilter, geoPreset, selectedBuildingId]);

  const loadBuildingDetailAndFloors = useCallback(async (buildingId) => {
    if (!buildingId) return;
    const [matrix, inq] = await Promise.all([
      apiFetch(`/api/catalog/buildings/${buildingId}/floors`),
      apiFetch(`/api/catalog/buildings/${buildingId}/inquiries`),
    ]);
    setFloorMatrix(matrix);
    setInquiries(inq);
    const firstAvail = matrix.floors
      ?.flatMap((f) => f.apartments)
      .find((a) => a.status === "AVAILABLE") || matrix.floors?.[0]?.apartments?.[0];
    if (firstAvail) {
      setSelectedApartment({ ...firstAvail, building: matrix.building });
    }
  }, []);

  const loadSalesRecords = useCallback(async () => {
    if (!token) {
      setReservations([]);
      setVisits([]);
      return;
    }
    try {
      const [resList, visList] = await Promise.all([
        apiFetch("/api/sales/reservations", { token }),
        apiFetch("/api/sales/visits", { token }),
      ]);
      setReservations(resList);
      setVisits(visList);
    } catch {
      // session expired
    }
  }, [token]);

  useEffect(() => {
    loadBuildings().catch((e) => notify(e.message, "err"));
  }, [loadBuildings]);

  useEffect(() => {
    if (selectedBuildingId) {
      loadBuildingDetailAndFloors(selectedBuildingId).catch((e) => notify(e.message, "err"));
    }
  }, [selectedBuildingId, loadBuildingDetailAndFloors]);

  useEffect(() => {
    loadSalesRecords();
  }, [loadSalesRecords]);

  useEffect(() => {
    if (!selectedApartment) return;
    apiFetch("/api/sales/quote", {
      method: "POST",
      body: {
        apartment_id: selectedApartment.id,
        down_payment_pct: Number(quoteParams.down_payment_pct),
        annual_rate_pct: Number(quoteParams.annual_rate_pct),
        term_years: Number(quoteParams.term_years),
      },
    })
      .then(setQuoteResult)
      .catch(() => setQuoteResult(null));
  }, [selectedApartment, quoteParams]);

  const handleLoginSubmit = async (e) => {
    e.preventDefault();
    try {
      if (authMode === "register") {
        await apiFetch("/api/auth/register", { method: "POST", body: authForm });
      }
      const res = await apiFetch("/api/auth/login", {
        method: "POST",
        body: { email: authForm.email, password: authForm.password },
      });
      setToken(res.access_token);
      setUser(res.user);
      localStorage.setItem("domus_token", res.access_token);
      localStorage.setItem("domus_user", JSON.stringify(res.user));
      setShowAuthModal(false);
      notify(`Bienvenido(a), ${res.user.full_name}`);
    } catch (err) {
      notify(err.message, "err");
    }
  };

  const quickDemoLogin = async (email, password) => {
    try {
      const res = await apiFetch("/api/auth/login", { method: "POST", body: { email, password } });
      setToken(res.access_token);
      setUser(res.user);
      localStorage.setItem("domus_token", res.access_token);
      localStorage.setItem("domus_user", JSON.stringify(res.user));
      setShowAuthModal(false);
      notify(`Sesión iniciada como ${res.user.role.toUpperCase()} (${res.user.email})`);
    } catch (err) {
      notify(err.message, "err");
    }
  };

  const handleLogout = () => {
    setToken("");
    setUser(null);
    localStorage.removeItem("domus_token");
    localStorage.removeItem("domus_user");
    notify("Sesión cerrada");
  };

  const handleReserve = async () => {
    if (!token) {
      setShowAuthModal(true);
      return;
    }
    try {
      const contract = await apiFetch("/api/sales/reservations", {
        method: "POST",
        token,
        body: {
          apartment_id: selectedApartment.id,
          reservation_fee_usd: Number(reservationFee),
          financing_years: Number(quoteParams.term_years),
          down_payment_pct: Number(quoteParams.down_payment_pct),
          notes: `Separación online desde matriz piso ${selectedApartment.floor}`,
        },
      });
      notify(`Reserva creada con éxito: Contrato ${contract.contract_code}`);
      await Promise.all([loadBuildings(), loadBuildingDetailAndFloors(selectedBuildingId), loadSalesRecords()]);
      setActiveTab("contracts");
    } catch (err) {
      notify(err.message, "err");
    }
  };

  const handleScheduleVisit = async () => {
    if (!token) {
      setShowAuthModal(true);
      return;
    }
    try {
      await apiFetch("/api/sales/visits", {
        method: "POST",
        token,
        body: {
          apartment_id: selectedApartment.id,
          visit_mode: visitMode,
          scheduled_date: visitDate,
          notes: `Visita solicitada para Dpto ${selectedApartment.unit_number} (Piso ${selectedApartment.floor})`,
        },
      });
      notify("Visita agendada correctamente");
      await loadSalesRecords();
    } catch (err) {
      notify(err.message, "err");
    }
  };

  const handlePostInquiry = async (e) => {
    e.preventDefault();
    if (!selectedBuildingId) return;
    try {
      await apiFetch(`/api/catalog/buildings/${selectedBuildingId}/inquiries`, {
        method: "POST",
        body: inquiryForm,
      });
      setInquiryForm({ author_name: "", author_email: "", comment: "" });
      await loadBuildingDetailAndFloors(selectedBuildingId);
      notify("Consulta publicada en el edificio");
    } catch (err) {
      notify(err.message, "err");
    }
  };

  const handleReservationStatusChange = async (reservationId, newStatus) => {
    try {
      await apiFetch(`/api/sales/reservations/${reservationId}/status`, {
        method: "PATCH",
        token,
        body: { status: newStatus },
      });
      notify(`Contrato actualizado a ${newStatus}`);
      await Promise.all([loadBuildings(), loadBuildingDetailAndFloors(selectedBuildingId), loadSalesRecords()]);
    } catch (err) {
      notify(err.message, "err");
    }
  };

  const handleCreateBuilding = async (e) => {
    e.preventDefault();
    try {
      const created = await apiFetch("/api/catalog/buildings", {
        method: "POST",
        token,
        body: {
          ...newBuildingForm,
          latitude: Number(newBuildingForm.latitude),
          longitude: Number(newBuildingForm.longitude),
          total_floors: Number(newBuildingForm.total_floors),
          delivery_year: Number(newBuildingForm.delivery_year),
          amenities: ["Lobby 24/7", "Rooftop Panorámico", "Coworking", "Gimnasio"],
        },
      });
      notify(`Edificio "${created.name}" registrado en mapa GPS`);
      await loadBuildings();
      setSelectedBuildingId(created.id);
    } catch (err) {
      notify(err.message, "err");
    }
  };

  const handleCreateApartment = async (e) => {
    e.preventDefault();
    if (!selectedBuildingId) return;
    try {
      await apiFetch("/api/catalog/apartments", {
        method: "POST",
        token,
        body: {
          ...newAptForm,
          building_id: selectedBuildingId,
          floor: Number(newAptForm.floor),
          total_area_m2: Number(newAptForm.total_area_m2),
          covered_area_m2: Number(newAptForm.covered_area_m2),
          terrace_area_m2: Number(newAptForm.terrace_area_m2),
          bedrooms: Number(newAptForm.bedrooms),
          bathrooms: Number(newAptForm.bathrooms),
          parking_spots: Number(newAptForm.parking_spots),
          price_usd: Number(newAptForm.price_usd),
          maintenance_fee_usd: Number(newAptForm.maintenance_fee_usd),
        },
      });
      notify(`Departamento ${newAptForm.unit_number} agregado al piso ${newAptForm.floor}`);
      await Promise.all([loadBuildings(), loadBuildingDetailAndFloors(selectedBuildingId)]);
    } catch (err) {
      notify(err.message, "err");
    }
  };

  const currentBuilding = floorMatrix?.building;
  const isStaff = user && (user.role === "admin" || user.role === "agent");

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 bg-slate-900 text-white border-b border-slate-800 shadow-md">
        <div className="max-w-7xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-emerald-500 flex items-center justify-center shadow-lg shadow-emerald-500/20">
              <Building2 className="h-6 w-6 text-slate-950" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-extrabold text-lg tracking-tight">DomusGeo</span>
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 font-semibold">
                  GPS + Pisos
                </span>
              </div>
              <p className="text-xs text-slate-400">Venta de Departamentos Geolocalizados por Edificio</p>
            </div>
          </div>

          <nav className="flex items-center gap-1.5 bg-slate-800/90 p-1 rounded-xl">
            <button
              onClick={() => setActiveTab("explorer")}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition ${
                activeTab === "explorer" ? "bg-emerald-500 text-slate-950" : "text-slate-300 hover:text-white"
              }`}
            >
              <MapPin className="h-3.5 w-3.5" /> Mapa & Edificios
            </button>
            <button
              onClick={() => setActiveTab("building")}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition ${
                activeTab === "building" ? "bg-emerald-500 text-slate-950" : "text-slate-300 hover:text-white"
              }`}
            >
              <Layers className="h-3.5 w-3.5" /> Pisos & Departamentos
            </button>
            <button
              onClick={() => setActiveTab("contracts")}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition ${
                activeTab === "contracts" ? "bg-emerald-500 text-slate-950" : "text-slate-300 hover:text-white"
              }`}
            >
              <FileCheck2 className="h-3.5 w-3.5" /> Reservas {reservations.length > 0 && `(${reservations.length})`}
            </button>
          </nav>

          <div className="flex items-center gap-2">
            {user ? (
              <div className="flex items-center gap-2.5 bg-slate-800 px-3 py-1.5 rounded-xl border border-slate-700">
                <User className="h-4 w-4 text-emerald-400" />
                <div className="text-left">
                  <p className="text-xs font-semibold leading-none">{user.full_name}</p>
                  <p className="text-[10px] text-emerald-400 uppercase font-bold mt-0.5">{user.role}</p>
                </div>
                <button
                  onClick={handleLogout}
                  className="ml-1 p-1.5 rounded-lg hover:bg-slate-700 text-slate-300"
                  title="Cerrar sesión"
                >
                  <LogOut className="h-4 w-4" />
                </button>
              </div>
            ) : (
              <button
                onClick={() => setShowAuthModal(true)}
                className="px-3.5 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs flex items-center gap-1.5 transition"
              >
                <LogIn className="h-4 w-4" /> Ingresar / Demo
              </button>
            )}
          </div>
        </div>
      </header>

      {toast && (
        <div
          className={`fixed bottom-5 right-5 z-50 px-4 py-3 rounded-xl shadow-xl border text-sm font-semibold flex items-center gap-2 ${
            toast.type === "err"
              ? "bg-rose-950 text-rose-100 border-rose-700"
              : "bg-slate-900 text-emerald-300 border-emerald-500/40"
          }`}
        >
          <Sparkles className="h-4 w-4" />
          <span>{toast.msg}</span>
        </div>
      )}

      {/* TAB 1: GEOSPATIAL MAP & BUILDINGS EXPLORER */}
      {activeTab === "explorer" && (
        <main className="max-w-7xl w-full mx-auto px-4 py-5 flex-1 flex flex-col gap-4">
          {/* Geo Filter Bar */}
          <section className="bg-white p-4 rounded-2xl shadow-sm border border-slate-200 flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1">
                <Navigation className="h-3.5 w-3.5 text-emerald-600" /> Zona GPS (Haversine):
              </span>
              {GEO_PRESETS.map((preset) => (
                <button
                  key={preset.id}
                  onClick={() => setGeoPreset(preset)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition ${
                    geoPreset.id === preset.id
                      ? "bg-slate-900 text-white border-slate-900"
                      : "bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100"
                  }`}
                >
                  {preset.label}
                </button>
              ))}
            </div>

            <div className="flex items-center gap-2">
              <input
                type="text"
                placeholder="Filtrar distrito..."
                value={districtFilter}
                onChange={(e) => setDistrictFilter(e.target.value)}
                className="px-3 py-1.5 rounded-xl border border-slate-200 text-xs focus:outline-none focus:border-emerald-500"
              />
              <select
                value={stageFilter}
                onChange={(e) => setStageFilter(e.target.value)}
                className="px-3 py-1.5 rounded-xl border border-slate-200 text-xs bg-white"
              >
                <option value="">Todas las etapas</option>
                <option value="IMMEDIATE">Entrega Inmediata</option>
                <option value="IN_CONSTRUCTION">En Construcción</option>
                <option value="PLANS">En Planos</option>
              </select>
            </div>
          </section>

          {/* Split Screen: Interactive Leaflet Map + Building List */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 flex-1">
            <div className="lg:col-span-7 h-[460px] lg:h-[620px] bg-white p-2 rounded-2xl shadow-sm border border-slate-200 relative">
              <LeafletMap
                buildings={buildings}
                selectedBuildingId={selectedBuildingId}
                geoCenter={geoPreset.lat ? geoPreset : null}
                onSelectBuilding={(b) => setSelectedBuildingId(b.id)}
              />
            </div>

            <div className="lg:col-span-5 flex flex-col gap-3 max-h-[620px] overflow-y-auto pr-1">
              {buildings.map((b) => {
                const st = STAGE_LABELS[b.construction_stage] || STAGE_LABELS.IMMEDIATE;
                const active = b.id === selectedBuildingId;
                return (
                  <div
                    key={b.id}
                    onClick={() => setSelectedBuildingId(b.id)}
                    className={`bg-white rounded-2xl p-4 border transition cursor-pointer shadow-sm ${
                      active ? "border-emerald-500 ring-2 ring-emerald-500/20" : "border-slate-200 hover:border-slate-300"
                    }`}
                  >
                    <div className="flex gap-3.5">
                      <img
                        src={b.image_url}
                        alt={b.name}
                        className="w-24 h-24 rounded-xl object-cover flex-shrink-0 bg-slate-200"
                      />
                      <div className="flex-1 min-w-0">
                        <div className="flex items-start justify-between gap-2">
                          <span className={`text-[10px] px-2 py-0.5 rounded-full border font-bold ${st.cls}`}>
                            {st.text} · {b.delivery_year}
                          </span>
                          {b.distance_km !== undefined && (
                            <span className="text-[11px] font-bold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full">
                              {b.distance_km} km
                            </span>
                          )}
                        </div>
                        <h3 className="font-bold text-slate-900 text-base mt-1 truncate">{b.name}</h3>
                        <p className="text-xs text-slate-500 truncate">{b.address}</p>
                        <p className="text-[11px] text-slate-400 font-mono mt-0.5">
                          GPS: {b.latitude.toFixed(4)}, {b.longitude.toFixed(4)} · {b.total_floors} pisos
                        </p>
                      </div>
                    </div>

                    <div className="mt-3 pt-3 border-t border-slate-100 flex items-center justify-between">
                      <div>
                        <span className="text-[11px] text-slate-500">Departamentos desde</span>
                        <p className="text-base font-extrabold text-slate-900">{formatUSD(b.min_price_usd)}</p>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-semibold text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-lg">
                          {b.available_units} disponibles / {b.total_units}
                        </span>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            setSelectedBuildingId(b.id);
                            setActiveTab("building");
                          }}
                          className="px-3 py-1.5 rounded-xl bg-slate-900 hover:bg-emerald-600 text-white text-xs font-bold transition"
                        >
                          Ver Pisos →
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </main>
      )}

      {/* TAB 2: INTERNAL BUILDING FLOOR MATRIX & APARTMENT SPECS */}
      {activeTab === "building" && currentBuilding && (
        <main className="max-w-7xl w-full mx-auto px-4 py-5 flex-1 flex flex-col gap-5">
          {/* Building Header */}
          <section className="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold uppercase tracking-wider text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full">
                  {currentBuilding.district}, {currentBuilding.city}
                </span>
                <span className="text-xs font-mono text-slate-500">
                  Lat {currentBuilding.latitude} · Lng {currentBuilding.longitude}
                </span>
              </div>
              <h1 className="text-2xl font-extrabold text-slate-900 mt-1">{currentBuilding.name}</h1>
              <p className="text-sm text-slate-600">
                {currentBuilding.address} · <strong>{currentBuilding.total_floors} pisos</strong> · Constructora{" "}
                {currentBuilding.developer_name}
              </p>
              <div className="flex flex-wrap gap-1.5 mt-2.5">
                {(currentBuilding.amenities || []).map((am) => (
                  <span key={am} className="text-[11px] bg-slate-100 text-slate-700 px-2.5 py-1 rounded-lg font-medium">
                    ✦ {am}
                  </span>
                ))}
              </div>
            </div>

            <div className="flex items-center gap-2">
              <select
                value={selectedBuildingId || ""}
                onChange={(e) => setSelectedBuildingId(e.target.value)}
                className="px-3 py-2 rounded-xl border border-slate-300 text-xs font-semibold bg-white"
              >
                {buildings.map((b) => (
                  <option key={b.id} value={b.id}>
                    Cambiar edificio: {b.name} ({b.district})
                  </option>
                ))}
              </select>
            </div>
          </section>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            {/* Architectural Floor-by-Floor Cross Section */}
            <div className="lg:col-span-7 flex flex-col gap-4">
              <div className="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h2 className="text-base font-extrabold text-slate-900 flex items-center gap-2">
                      <Layers className="h-5 w-5 text-emerald-600" /> Radiografía de Departamentos por Piso
                    </h2>
                    <p className="text-xs text-slate-500">
                      Selecciona cualquier departamento dentro del edificio para ver su distribución, orientación y cuota
                    </p>
                  </div>
                  <div className="flex items-center gap-3 text-[11px] font-semibold">
                    <span className="flex items-center gap-1"><i className="w-2.5 h-2.5 rounded-full bg-emerald-500 inline-block" /> Disponible</span>
                    <span className="flex items-center gap-1"><i className="w-2.5 h-2.5 rounded-full bg-amber-500 inline-block" /> Reservado</span>
                    <span className="flex items-center gap-1"><i className="w-2.5 h-2.5 rounded-full bg-slate-400 inline-block" /> Vendido</span>
                  </div>
                </div>

                <div className="space-y-3">
                  {(floorMatrix?.floors || []).map((fl) => (
                    <div
                      key={fl.floor}
                      className="flex flex-col sm:flex-row items-stretch gap-3 p-3 rounded-xl bg-slate-50 border border-slate-200/80"
                    >
                      <div className="sm:w-24 flex sm:flex-col items-center justify-center bg-slate-900 text-white rounded-xl px-3 py-2 flex-shrink-0">
                        <span className="text-[10px] uppercase tracking-wider text-slate-400 font-bold">Nivel</span>
                        <span className="text-lg font-extrabold leading-tight">Piso {fl.floor}</span>
                      </div>

                      <div className="flex-1 grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                        {fl.apartments.map((apt) => {
                          const st = STATUS_STYLES[apt.status] || STATUS_STYLES.AVAILABLE;
                          const isCurrent = selectedApartment?.id === apt.id;
                          return (
                            <button
                              key={apt.id}
                              onClick={() => setSelectedApartment({ ...apt, building: currentBuilding })}
                              className={`text-left p-3 rounded-xl border transition ${st.card} ${
                                isCurrent ? "ring-2 ring-slate-900 shadow-md" : ""
                              }`}
                            >
                              <div className="flex items-center justify-between">
                                <span className="font-extrabold text-sm text-slate-900">
                                  Dpto {apt.unit_number} · <span className="font-semibold text-xs">{apt.typology}</span>
                                </span>
                                <span className="flex items-center gap-1 text-[10px] font-bold uppercase">
                                  <i className={`w-2 h-2 rounded-full ${st.dot}`} /> {st.label}
                                </span>
                              </div>
                              <p className="text-[11px] text-slate-600 mt-0.5">
                                {apt.tower} · {ORIENTATION_LABELS[apt.orientation] || apt.orientation}
                              </p>
                              <div className="mt-2 flex items-center justify-between text-xs">
                                <span className="text-slate-700 font-medium">
                                  {apt.total_area_m2} m² · {apt.bedrooms} dorm · {apt.bathrooms} baños
                                </span>
                                <span className="font-extrabold text-slate-900">{formatUSD(apt.price_usd)}</span>
                              </div>
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Building Inquiries Section */}
              <div className="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm">
                <h3 className="text-sm font-extrabold text-slate-900 mb-3">
                  Consultas y Comentarios sobre {currentBuilding.name}
                </h3>
                <div className="space-y-2.5 mb-4 max-h-48 overflow-y-auto">
                  {inquiries.map((inq) => (
                    <div key={inq.id} className="p-3 rounded-xl bg-slate-50 border border-slate-100 text-xs">
                      <div className="flex justify-between font-bold text-slate-800">
                        <span>{inq.author_name}</span>
                        <span className="text-slate-400 font-normal">{inq.author_email}</span>
                      </div>
                      <p className="text-slate-600 mt-1">{inq.comment}</p>
                    </div>
                  ))}
                </div>
                <form onSubmit={handlePostInquiry} className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                  <input
                    required
                    placeholder="Tu nombre"
                    value={inquiryForm.author_name}
                    onChange={(e) => setInquiryForm({ ...inquiryForm, author_name: e.target.value })}
                    className="px-3 py-2 rounded-xl border border-slate-200 text-xs"
                  />
                  <input
                    required
                    type="email"
                    placeholder="Tu correo"
                    value={inquiryForm.author_email}
                    onChange={(e) => setInquiryForm({ ...inquiryForm, author_email: e.target.value })}
                    className="px-3 py-2 rounded-xl border border-slate-200 text-xs"
                  />
                  <div className="sm:col-span-3 flex gap-2">
                    <input
                      required
                      placeholder="Escribe una consulta sobre ubicación, vistas o entrega..."
                      value={inquiryForm.comment}
                      onChange={(e) => setInquiryForm({ ...inquiryForm, comment: e.target.value })}
                      className="flex-1 px-3 py-2 rounded-xl border border-slate-200 text-xs"
                    />
                    <button className="px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-bold">
                      Enviar
                    </button>
                  </div>
                </form>
              </div>
            </div>

            {/* Selected Apartment Complete Physical & Commercial Card + Mortgage Simulator */}
            <div className="lg:col-span-5">
              {selectedApartment && (
                <div className="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm sticky top-20 space-y-4">
                  <div className="flex items-start justify-between border-b border-slate-100 pb-3">
                    <div>
                      <span className="text-[11px] font-bold uppercase text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full">
                        {selectedApartment.tower} · Piso {selectedApartment.floor} · {selectedApartment.typology}
                      </span>
                      <h2 className="text-xl font-extrabold text-slate-900 mt-1">
                        Departamento {selectedApartment.unit_number}
                      </h2>
                      <p className="text-xs text-slate-500 flex items-center gap-1 mt-0.5">
                        <Compass className="h-3.5 w-3.5 text-emerald-600" />
                        {ORIENTATION_LABELS[selectedApartment.orientation] || selectedApartment.orientation}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="text-2xl font-extrabold text-slate-900">{formatUSD(selectedApartment.price_usd)}</p>
                      <p className="text-[11px] text-slate-500">
                        {formatUSD(selectedApartment.price_per_m2_usd)} / m² · Mant. {formatUSD(selectedApartment.maintenance_fee_usd)}
                      </p>
                    </div>
                  </div>

                  {/* Detailed Physical Matrix Inside Building */}
                  <div className="grid grid-cols-3 gap-2 text-center">
                    <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-100">
                      <p className="text-[10px] text-slate-500 uppercase font-bold">Área Total</p>
                      <p className="text-sm font-extrabold text-slate-900">{selectedApartment.total_area_m2} m²</p>
                    </div>
                    <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-100">
                      <p className="text-[10px] text-slate-500 uppercase font-bold">Área Techada</p>
                      <p className="text-sm font-extrabold text-slate-900">{selectedApartment.covered_area_m2} m²</p>
                    </div>
                    <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-100">
                      <p className="text-[10px] text-slate-500 uppercase font-bold">Terraza / Balcón</p>
                      <p className="text-sm font-extrabold text-emerald-700">{selectedApartment.terrace_area_m2} m²</p>
                    </div>
                    <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-100">
                      <p className="text-[10px] text-slate-500 uppercase font-bold">Dormitorios</p>
                      <p className="text-sm font-extrabold text-slate-900">{selectedApartment.bedrooms}</p>
                    </div>
                    <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-100">
                      <p className="text-[10px] text-slate-500 uppercase font-bold">Baños</p>
                      <p className="text-sm font-extrabold text-slate-900">{selectedApartment.bathrooms}</p>
                    </div>
                    <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-100">
                      <p className="text-[10px] text-slate-500 uppercase font-bold flex items-center justify-center gap-1">
                        <Car className="h-3 w-3" /> Cocheras
                      </p>
                      <p className="text-sm font-extrabold text-slate-900">
                        {selectedApartment.parking_spots} {selectedApartment.has_storage ? "+ Depósito" : ""}
                      </p>
                    </div>
                  </div>

                  <p className="text-xs text-slate-600 bg-slate-50 p-3 rounded-xl border border-slate-100">
                    <strong>Distribución interna:</strong> {selectedApartment.layout_highlights}
                  </p>

                  {/* Live Mortgage Simulator */}
                  <div className="p-4 rounded-xl bg-slate-900 text-white space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold flex items-center gap-1.5 text-emerald-400">
                        <Calculator className="h-4 w-4" /> Simulador Hipotecario en Vivo
                      </span>
                      <span className="text-[11px] text-slate-400">TEA {quoteParams.annual_rate_pct}%</span>
                    </div>

                    <div className="grid grid-cols-2 gap-3 text-xs">
                      <label className="block">
                        <span className="text-slate-400">Cuota Inicial ({quoteParams.down_payment_pct}%)</span>
                        <input
                          type="range"
                          min="10"
                          max="60"
                          step="5"
                          value={quoteParams.down_payment_pct}
                          onChange={(e) => setQuoteParams({ ...quoteParams, down_payment_pct: Number(e.target.value) })}
                          className="w-full accent-emerald-400 mt-1"
                        />
                      </label>
                      <label className="block">
                        <span className="text-slate-400">Plazo ({quoteParams.term_years} años)</span>
                        <input
                          type="range"
                          min="5"
                          max="30"
                          step="5"
                          value={quoteParams.term_years}
                          onChange={(e) => setQuoteParams({ ...quoteParams, term_years: Number(e.target.value) })}
                          className="w-full accent-emerald-400 mt-1"
                        />
                      </label>
                    </div>

                    {quoteResult && (
                      <div className="pt-2 border-t border-slate-800 flex items-center justify-between">
                        <div className="text-xs">
                          <span className="text-slate-400">Inicial: </span>
                          <strong>{formatUSD(quoteResult.down_payment_usd)}</strong>
                        </div>
                        <div className="text-right">
                          <span className="text-[11px] text-slate-400 block">Cuota + Mantenimiento</span>
                          <span className="text-lg font-extrabold text-emerald-400">
                            {formatUSD(quoteResult.monthly_total_usd)} / mes
                          </span>
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Visit & Reservation Actions */}
                  {selectedApartment.status === "AVAILABLE" ? (
                    <div className="space-y-2.5">
                      <div className="flex gap-2">
                        <input
                          type="datetime-local"
                          value={visitDate}
                          onChange={(e) => setVisitDate(e.target.value)}
                          className="flex-1 px-2.5 py-2 rounded-xl border border-slate-200 text-xs"
                        />
                        <select
                          value={visitMode}
                          onChange={(e) => setVisitMode(e.target.value)}
                          className="px-2.5 py-2 rounded-xl border border-slate-200 text-xs bg-white"
                        >
                          <option value="IN_PERSON">Presencial</option>
                          <option value="VIRTUAL">Tour Virtual</option>
                        </select>
                        <button
                          onClick={handleScheduleVisit}
                          className="px-3 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-900 font-bold text-xs flex items-center gap-1"
                        >
                          <Calendar className="h-3.5 w-3.5" /> Visitar
                        </button>
                      </div>

                      <div className="flex items-center gap-2">
                        <div className="flex-1">
                          <button
                            onClick={handleReserve}
                            className="w-full py-3 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-extrabold text-sm shadow-lg shadow-emerald-600/20 transition"
                          >
                            Separar Departamento ({formatUSD(reservationFee)})
                          </button>
                        </div>
                      </div>
                    </div>
                  ) : (
                    <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-xs font-semibold text-center">
                      Esta unidad se encuentra actualmente <strong>{STATUS_STYLES[selectedApartment.status]?.label}</strong>.
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </main>
      )}

      {/* TAB 3: RESERVATIONS, CONTRACTS & STAFF INVENTORY MANAGEMENT */}
      {activeTab === "contracts" && (
        <main className="max-w-7xl w-full mx-auto px-4 py-6 flex-1 space-y-6">
          {!user ? (
            <div className="bg-white rounded-2xl p-10 text-center border border-slate-200">
              <ShieldCheck className="h-10 w-10 text-emerald-600 mx-auto mb-2" />
              <h2 className="text-lg font-extrabold">Inicia sesión para gestionar contratos y visitas</h2>
              <p className="text-xs text-slate-500 mt-1 mb-4">
                Puedes ingresar con un clic usando los perfiles demo de Comprador, Asesora o Administrador.
              </p>
              <button
                onClick={() => setShowAuthModal(true)}
                className="px-5 py-2.5 rounded-xl bg-slate-900 text-white text-xs font-bold"
              >
                Abrir Acceso Rápido
              </button>
            </div>
          ) : (
            <>
              <section className="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm">
                <h2 className="text-base font-extrabold text-slate-900 mb-3 flex items-center gap-2">
                  <FileCheck2 className="h-5 w-5 text-emerald-600" /> Contratos de Separación y Venta ({reservations.length})
                </h2>
                {reservations.length === 0 ? (
                  <p className="text-xs text-slate-500">Aún no hay reservas registradas en esta cuenta.</p>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {reservations.map((r) => (
                      <div key={r.id} className="p-4 rounded-xl border border-slate-200 bg-slate-50 space-y-2">
                        <div className="flex items-center justify-between">
                          <span className="font-mono text-xs font-extrabold px-2.5 py-0.5 rounded-md bg-slate-900 text-emerald-300">
                            {r.contract_code}
                          </span>
                          <span className="text-xs font-bold uppercase text-slate-700">{r.status}</span>
                        </div>
                        <h3 className="font-bold text-sm text-slate-900">{r.building_name}</h3>
                        <p className="text-xs text-slate-600">{r.unit_label}</p>
                        <p className="text-xs text-slate-500">
                          Titular: <strong>{r.buyer_name}</strong> ({r.buyer_email}) · Precio:{" "}
                          <strong>{formatUSD(r.agreed_price_usd)}</strong> · Separación: {formatUSD(r.reservation_fee_usd)}
                        </p>
                        {isStaff && r.status === "ACTIVE" && (
                          <div className="pt-2 flex gap-2">
                            <button
                              onClick={() => handleReservationStatusChange(r.id, "CONFIRMED")}
                              className="px-3 py-1.5 rounded-lg bg-emerald-600 text-white text-xs font-bold flex items-center gap-1"
                            >
                              <CheckCircle2 className="h-3.5 w-3.5" /> Confirmar Venta (SOLD)
                            </button>
                            <button
                              onClick={() => handleReservationStatusChange(r.id, "CANCELLED")}
                              className="px-3 py-1.5 rounded-lg bg-rose-100 text-rose-800 text-xs font-bold"
                            >
                              Cancelar y Liberar
                            </button>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </section>

              {isStaff && (
                <section className="grid grid-cols-1 md:grid-cols-2 gap-5">
                  <form onSubmit={handleCreateBuilding} className="bg-white rounded-2xl p-5 border border-slate-200 space-y-3">
                    <h3 className="text-sm font-extrabold flex items-center gap-1.5">
                      <PlusCircle className="h-4 w-4 text-emerald-600" /> Registrar Nuevo Edificio con Coordenadas GPS
                    </h3>
                    <div className="grid grid-cols-2 gap-2 text-xs">
                      <input
                        required
                        placeholder="Nombre del Edificio"
                        value={newBuildingForm.name}
                        onChange={(e) => setNewBuildingForm({ ...newBuildingForm, name: e.target.value })}
                        className="col-span-2 px-3 py-2 rounded-xl border border-slate-200"
                      />
                      <input
                        required
                        placeholder="Dirección exacta"
                        value={newBuildingForm.address}
                        onChange={(e) => setNewBuildingForm({ ...newBuildingForm, address: e.target.value })}
                        className="px-3 py-2 rounded-xl border border-slate-200"
                      />
                      <input
                        required
                        placeholder="Distrito"
                        value={newBuildingForm.district}
                        onChange={(e) => setNewBuildingForm({ ...newBuildingForm, district: e.target.value })}
                        className="px-3 py-2 rounded-xl border border-slate-200"
                      />
                      <input
                        required
                        type="number"
                        step="0.0001"
                        placeholder="Latitud GPS"
                        value={newBuildingForm.latitude}
                        onChange={(e) => setNewBuildingForm({ ...newBuildingForm, latitude: e.target.value })}
                        className="px-3 py-2 rounded-xl border border-slate-200"
                      />
                      <input
                        required
                        type="number"
                        step="0.0001"
                        placeholder="Longitud GPS"
                        value={newBuildingForm.longitude}
                        onChange={(e) => setNewBuildingForm({ ...newBuildingForm, longitude: e.target.value })}
                        className="px-3 py-2 rounded-xl border border-slate-200"
                      />
                      <input
                        required
                        type="number"
                        placeholder="Total de pisos"
                        value={newBuildingForm.total_floors}
                        onChange={(e) => setNewBuildingForm({ ...newBuildingForm, total_floors: e.target.value })}
                        className="px-3 py-2 rounded-xl border border-slate-200"
                      />
                      <select
                        value={newBuildingForm.construction_stage}
                        onChange={(e) => setNewBuildingForm({ ...newBuildingForm, construction_stage: e.target.value })}
                        className="px-3 py-2 rounded-xl border border-slate-200 bg-white"
                      >
                        <option value="IMMEDIATE">Entrega Inmediata</option>
                        <option value="IN_CONSTRUCTION">En Construcción</option>
                        <option value="PLANS">En Planos</option>
                      </select>
                    </div>
                    <button className="w-full py-2.5 rounded-xl bg-slate-900 text-white text-xs font-bold">
                      Guardar Edificio en Mapa
                    </button>
                  </form>

                  <form onSubmit={handleCreateApartment} className="bg-white rounded-2xl p-5 border border-slate-200 space-y-3">
                    <h3 className="text-sm font-extrabold flex items-center gap-1.5">
                      <PlusCircle className="h-4 w-4 text-emerald-600" /> Agregar Departamento en {currentBuilding?.name}
                    </h3>
                    <div className="grid grid-cols-3 gap-2 text-xs">
                      <input
                        required
                        placeholder="Unidad (ej. 904)"
                        value={newAptForm.unit_number}
                        onChange={(e) => setNewAptForm({ ...newAptForm, unit_number: e.target.value })}
                        className="px-3 py-2 rounded-xl border border-slate-200"
                      />
                      <input
                        required
                        type="number"
                        placeholder="Piso"
                        value={newAptForm.floor}
                        onChange={(e) => setNewAptForm({ ...newAptForm, floor: e.target.value })}
                        className="px-3 py-2 rounded-xl border border-slate-200"
                      />
                      <input
                        required
                        placeholder="Torre"
                        value={newAptForm.tower}
                        onChange={(e) => setNewAptForm({ ...newAptForm, tower: e.target.value })}
                        className="px-3 py-2 rounded-xl border border-slate-200"
                      />
                      <select
                        value={newAptForm.typology}
                        onChange={(e) => setNewAptForm({ ...newAptForm, typology: e.target.value })}
                        className="px-3 py-2 rounded-xl border border-slate-200 bg-white"
                      >
                        <option value="STUDIO">Studio</option>
                        <option value="FLAT">Flat</option>
                        <option value="DUPLEX">Dúplex</option>
                        <option value="PENTHOUSE">Penthouse</option>
                      </select>
                      <select
                        value={newAptForm.orientation}
                        onChange={(e) => setNewAptForm({ ...newAptForm, orientation: e.target.value })}
                        className="col-span-2 px-3 py-2 rounded-xl border border-slate-200 bg-white"
                      >
                        <option value="PARK_VIEW">Vista a Parque</option>
                        <option value="PANORAMIC">Vista Panorámica</option>
                        <option value="EXTERIOR_STREET">Vista Exterior</option>
                        <option value="INTERIOR">Vista Interior</option>
                      </select>
                      <input
                        required
                        type="number"
                        placeholder="Área Total m2"
                        value={newAptForm.total_area_m2}
                        onChange={(e) => setNewAptForm({ ...newAptForm, total_area_m2: e.target.value })}
                        className="px-3 py-2 rounded-xl border border-slate-200"
                      />
                      <input
                        required
                        type="number"
                        placeholder="Dormitorios"
                        value={newAptForm.bedrooms}
                        onChange={(e) => setNewAptForm({ ...newAptForm, bedrooms: e.target.value })}
                        className="px-3 py-2 rounded-xl border border-slate-200"
                      />
                      <input
                        required
                        type="number"
                        placeholder="Precio USD"
                        value={newAptForm.price_usd}
                        onChange={(e) => setNewAptForm({ ...newAptForm, price_usd: e.target.value })}
                        className="px-3 py-2 rounded-xl border border-slate-200"
                      />
                    </div>
                    <button className="w-full py-2.5 rounded-xl bg-emerald-600 text-white text-xs font-bold">
                      Registrar Unidad en el Edificio
                    </button>
                  </form>
                </section>
              )}
            </>
          )}
        </main>
      )}

      {/* Auth & Quick Demo Roles Modal */}
      {showAuthModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="font-extrabold text-lg text-slate-900">Acceso a DomusGeo</h3>
              <button onClick={() => setShowAuthModal(false)} className="text-xs text-slate-400 hover:text-slate-700">
                Cerrar ✕
              </button>
            </div>

            <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
              <p className="text-[11px] font-bold uppercase text-slate-500">Ingreso rápido con cuentas demo:</p>
              <div className="grid grid-cols-3 gap-2">
                <button
                  type="button"
                  onClick={() => quickDemoLogin("comprador@domusgeo.pe", "CompradorDomus!2026")}
                  className="py-2 px-2 rounded-lg bg-emerald-100 hover:bg-emerald-200 text-emerald-900 text-xs font-bold"
                >
                  Comprador
                </button>
                <button
                  type="button"
                  onClick={() => quickDemoLogin("asesor@domusgeo.pe", "AsesorDomus!2026")}
                  className="py-2 px-2 rounded-lg bg-sky-100 hover:bg-sky-200 text-sky-900 text-xs font-bold"
                >
                  Asesora
                </button>
                <button
                  type="button"
                  onClick={() => quickDemoLogin("admin@domusgeo.pe", "AdminDomus!2026")}
                  className="py-2 px-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold"
                >
                  Admin
                </button>
              </div>
            </div>

            <div className="flex gap-2 text-xs font-bold border-b border-slate-200 pb-2">
              <button
                onClick={() => setAuthMode("login")}
                className={authMode === "login" ? "text-emerald-600" : "text-slate-400"}
              >
                Iniciar Sesión
              </button>
              <span>·</span>
              <button
                onClick={() => setAuthMode("register")}
                className={authMode === "register" ? "text-emerald-600" : "text-slate-400"}
              >
                Crear Cuenta Comprador
              </button>
            </div>

            <form onSubmit={handleLoginSubmit} className="space-y-2.5 text-xs">
              {authMode === "register" && (
                <>
                  <input
                    required
                    placeholder="Nombre completo"
                    value={authForm.full_name}
                    onChange={(e) => setAuthForm({ ...authForm, full_name: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200"
                  />
                  <div className="grid grid-cols-2 gap-2">
                    <input
                      required
                      placeholder="Teléfono"
                      value={authForm.phone}
                      onChange={(e) => setAuthForm({ ...authForm, phone: e.target.value })}
                      className="px-3 py-2 rounded-xl border border-slate-200"
                    />
                    <input
                      required
                      placeholder="DNI / Documento"
                      value={authForm.document_id}
                      onChange={(e) => setAuthForm({ ...authForm, document_id: e.target.value })}
                      className="px-3 py-2 rounded-xl border border-slate-200"
                    />
                  </div>
                </>
              )}
              <input
                required
                type="email"
                placeholder="Correo electrónico"
                value={authForm.email}
                onChange={(e) => setAuthForm({ ...authForm, email: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200"
              />
              <input
                required
                type="password"
                placeholder="Contraseña"
                value={authForm.password}
                onChange={(e) => setAuthForm({ ...authForm, password: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200"
              />
              <button className="w-full py-2.5 rounded-xl bg-emerald-600 text-white font-bold">
                {authMode === "login" ? "Entrar" : "Registrarme e Ingresar"}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
