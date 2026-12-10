import React, { useEffect, useMemo, useState } from "react";
import { Search } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { api } from "@/lib/api";
import { getCategory } from "@/data/categories";
import { BackButton } from "@/components/bits";
import { BusinessCard, NearMeToggle } from "@/components/BusinessCard";
import { coordsForBusiness, haversineKm } from "@/lib/geo";

export function BusinessList({ vehicle, category }) {
  const { nearMe, userCoords, openModal } = useApp();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(false);
  const [retry, setRetry] = useState(0);
  const [query, setQuery] = useState("");
  const [zone, setZone] = useState("Todas");
  const cat = getCategory(category);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    setLoadError(false);
    api.getBusinesses({ vehicle, category })
      .then((d) => { if (alive) { setItems(d); setLoading(false); } })
      .catch(() => { if (alive) { setLoadError(true); setLoading(false); } });
    return () => { alive = false; };
  }, [vehicle, category, retry]);

  const zones = useMemo(
    () => [...new Set(items.map((item) => item.zone).filter(Boolean))].sort((a, b) => a.localeCompare(b, "es")),
    [items]
  );

  const filteredItems = useMemo(() => {
    const needle = query.trim().toLocaleLowerCase("es");
    return items.filter((item) => {
      const matchesZone = zone === "Todas" || item.zone === zone;
      const text = [
        item.name,
        item.zone,
        item.description,
        ...(item.services || []),
      ].filter(Boolean).join(" ").toLocaleLowerCase("es");
      return matchesZone && (!needle || text.includes(needle));
    });
  }, [items, query, zone]);

  const ordered = useMemo(() => {
    if (!nearMe) return filteredItems.map((b) => ({ b }));
    const origin = userCoords || [-34.9214, -57.9544];
    return filteredItems
      .map((b) => ({ b, d: haversineKm(origin, coordsForBusiness(b)) }))
      .sort((a, z) => a.d - z.d)
      .map((x) => ({ b: x.b, d: x.d }));
  }, [filteredItems, nearMe, userCoords]);

  return (
    <section className="max-w-6xl mx-auto px-4 py-8" data-testid="business-list">
      <div className="mb-4 flex items-center justify-between">
        <BackButton />
        <NearMeToggle />
      </div>
      <h2 className="font-cond font-900 uppercase text-4xl text-white tracking-wide" style={{ color: cat?.color }}>
        {cat?.label}
      </h2>
      <p className="text-white/65 mt-1 text-base">
        {loading ? "Cargando negocios…" : `${filteredItems.length} de ${items.length} negocios publicados.`}
      </p>

      <div className="mt-5 max-w-xl relative">
        <Search size={17} className="absolute left-3 top-1/2 -translate-y-1/2 text-white/50" aria-hidden="true" />
        <input
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Buscar por negocio, servicio o localidad"
          aria-label="Buscar en esta guía"
          data-testid="guide-search"
          className="w-full rounded-lg border border-[#1F2330] bg-[#12141C] py-3 pl-10 pr-4 text-sm text-white placeholder:text-white/50 focus:border-[#FFD60A] focus:outline-none focus:ring-2 focus:ring-[#FFD60A]/30"
        />
      </div>

      {zones.length > 0 && (
        <div className="mt-4" aria-label="Filtrar por localidad">
          <p className="font-cond uppercase tracking-wide text-xs text-white/65 mb-2">Localidad</p>
          <div className="no-scrollbar flex gap-2 overflow-x-auto pb-2">
            {["Todas", ...zones].map((place) => (
              <button
                key={place}
                type="button"
                aria-pressed={zone === place}
                onClick={() => setZone(place)}
                className={`shrink-0 rounded-full border px-3 py-1.5 text-xs font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#FFD60A] ${
                  zone === place
                    ? "border-[#FFD60A] bg-[#FFD60A] text-[#0B0C10]"
                    : "border-white/30 bg-[#12141C] text-white/80 hover:border-[#FFD60A]/70"
                }`}
                data-testid={`locality-${place.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`}
              >
                {place}
              </button>
            ))}
          </div>
        </div>
      )}

      {loading ? (
        <p className="text-white/70 mt-8" role="status">Cargando negocios…</p>
      ) : loadError ? (
        <div className="mt-8 border-y border-[#DC2626]/50 py-5" role="alert" data-testid="list-error">
          <p className="text-white">No pudimos cargar esta guía ahora.</p>
          <button type="button" className="mt-3 rounded-full border border-white/40 px-4 py-2 text-sm font-semibold text-white hover:border-[#FFD60A] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#FFD60A]" onClick={() => setRetry((value) => value + 1)}>
            Reintentar
          </button>
        </div>
      ) : items.length === 0 ? (
        <div className="mt-8 border-y border-white/25 py-5" data-testid="empty-list">
          <p className="text-white/80">Todavía no hay negocios publicados en esta categoría.</p>
          <button type="button" onClick={() => openModal("sumaTaller")} className="mt-3 rounded-full bg-[#FFD60A] px-4 py-2 text-sm font-bold text-[#0B0C10] hover:brightness-95 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white">
            Sumá tu negocio gratis
          </button>
        </div>
      ) : filteredItems.length === 0 ? (
        <div className="mt-8 border-y border-white/25 py-5" data-testid="empty-list">
          <p className="text-white/80">No hay coincidencias con esa búsqueda y localidad.</p>
          <button type="button" onClick={() => { setQuery(""); setZone("Todas"); }} className="mt-3 rounded-full border border-white/40 px-4 py-2 text-sm font-semibold text-white hover:border-[#FFD60A] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#FFD60A]">
            Limpiar filtros
          </button>
          <button type="button" onClick={() => openModal("sumaTaller")} className="ml-2 mt-3 rounded-full bg-[#FFD60A] px-4 py-2 text-sm font-bold text-[#0B0C10] hover:brightness-95 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white">
            Sumá tu negocio gratis
          </button>
        </div>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 mt-6">
          {ordered.map(({ b, d }) => <BusinessCard key={b.id} business={b} distanceKm={d} />)}
        </div>
      )}
    </section>
  );
}
