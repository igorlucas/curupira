import { type FormEvent, useState } from "react";
import { ApiError, createProperty } from "../../services/apiClient";
import type { Property } from "../../types/api";

interface PropertiesSidebarProps {
  token: string;
  properties: Property[];
  selectedPropertyId: string | null;
  onSelect: (id: string) => void;
  onCreated: (prop: Property, requestToken: string) => void;
  onUnauthorized: () => void;
}

export function PropertiesSidebar({
  token,
  properties,
  selectedPropertyId,
  onSelect,
  onCreated,
  onUnauthorized,
}: PropertiesSidebarProps) {
  const [name, setName] = useState("");
  const [areaHa, setAreaHa] = useState("");
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setCreating(true);
    try {
      const created = await createProperty(token, {
        name,
        total_area_ha: areaHa ? Number(areaHa) : 0,
      });
      setName("");
      setAreaHa("");
      onCreated(created, token);
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setError(err instanceof Error ? err.message : "Erro ao criar fazenda.");
    } finally {
      setCreating(false);
    }
  }

  return (
    <aside className="w-full lg:w-80 shrink-0 rounded-2xl border border-slate-800 bg-slate-900/90 p-5 flex flex-col gap-5">
      <div>
        <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
          Propriedades
        </h2>
        <div className="mt-3 space-y-2 max-h-60 overflow-y-auto">
          {properties.length === 0 ? (
            <p className="text-xs text-slate-500">Nenhuma fazenda cadastrada ainda.</p>
          ) : (
            properties.map((prop) => {
              const active = prop.id === selectedPropertyId;
              return (
                <button
                  key={prop.id}
                  type="button"
                  onClick={() => onSelect(prop.id)}
                  className={`w-full text-left rounded-xl border px-3 py-2.5 text-sm transition-colors cursor-pointer ${
                    active
                      ? "border-emerald-500 bg-emerald-500/10 text-white"
                      : "border-slate-800 bg-slate-950/60 text-slate-300 hover:border-slate-700"
                  }`}
                >
                  <div className="font-semibold">{prop.name}</div>
                  <div className="text-xs text-slate-400">
                    Área declarada: {prop.total_area_ha.toLocaleString("pt-BR")} ha
                  </div>
                </button>
              );
            })
          )}
        </div>
      </div>

      <form onSubmit={handleCreate} className="border-t border-slate-800 pt-4 space-y-3">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
          Nova Fazenda
        </h3>
        <input
          type="text"
          required
          minLength={2}
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Nome da fazenda (ex.: Fazenda Cassol)"
          className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white focus:border-emerald-500 focus:outline-none"
        />
        <input
          type="number"
          min={0}
          step="0.01"
          value={areaHa}
          onChange={(e) => setAreaHa(e.target.value)}
          placeholder="Área total estimada (ha)"
          className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white focus:border-emerald-500 focus:outline-none"
        />
        {error && <p className="text-xs text-rose-400">{error}</p>}
        <button
          type="submit"
          disabled={creating}
          className="w-full rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-50 cursor-pointer"
        >
          {creating ? "Salvando..." : "+ Cadastrar Fazenda"}
        </button>
      </form>
    </aside>
  );
}
