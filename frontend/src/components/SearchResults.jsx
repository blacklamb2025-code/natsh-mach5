import React, { useEffect, useState } from "react";
import { useApp } from "@/context/AppContext";
import { api } from "@/lib/api";
import { BackButton } from "@/components/bits";
import { BusinessCard } from "@/components/BusinessCard";

export function SearchResults({ query }) {
  const { openModal } = useApp();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(false);
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    setLoadError(false);
    api.search(query)
      .then((d) => { if (alive) { setItems(d); setLoading(false); } })
      .catch(() => { if (alive) { setLoadError(true); setLoading(false); } });
    return () => { alive = false; };
  }, [query, retry]);

  return (
    <section className="max-w-6xl mx-auto px-4 py-8" data-testid="search-results">
      <div className="mb-4"><BackButton /></div>
      <h2 className="font-cond font-900 uppercase text-4xl text-white tracking-wide">
        Resultados <span className="text-[#FFD60A]">"{query}"</span>
      </h2>
      <p className="text-white/50 mt-1 text-base">{items.length} coincidencias.</p>

      {loading ? (
        <p className="text-white/70 mt-8" role="status">Buscando…</p>
      ) : loadError ? (
        <div className="mt-8 border-y border-[#DC2626]/50 py-5" role="alert" data-testid="search-error">
          <p className="text-white">No pudimos realizar la búsqueda ahora.</p>
          <button type="button" onClick={() => setRetry((value) => value + 1)} className="mt-3 rounded-full border border-white/40 px-4 py-2 text-sm font-semibold text-white hover:border-[#FFD60A] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#FFD60A]">
            Reintentar
          </button>
        </div>
      ) : items.length === 0 ? (
        <div className="mt-8 border-y border-white/25 py-5" data-testid="search-empty">
          <p className="text-white/80">No encontramos negocios publicados para “{query}”.</p>
          <button type="button" onClick={() => openModal("sumaTaller")} className="mt-3 rounded-full bg-[#FFD60A] px-4 py-2 text-sm font-bold text-[#0B0C10] hover:brightness-95 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white">
            Sumá tu negocio gratis
          </button>
        </div>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 mt-6">
          {items.map((b) => <BusinessCard key={b.id} business={b} />)}
        </div>
      )}
    </section>
  );
}
