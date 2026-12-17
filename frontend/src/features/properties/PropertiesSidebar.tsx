import {
  ArrowUpTrayIcon,
  CheckIcon,
  PencilSquareIcon,
  PlusIcon,
  TrashIcon,
  XMarkIcon,
} from "@heroicons/react/24/outline";
import { type FormEvent, useEffect, useRef, useState } from "react";
import { ApiError, createProperty, deleteProperty, updateProperty } from "../../services/apiClient";
import type { Property } from "../../types/api";
import { type AreaUnit, formatArea } from "../../utils/geo";
import { useI18n } from "../../i18n/I18nContext";

interface PropertiesSidebarProps {
  token: string;
  properties: Property[];
  selectedPropertyId: string | null;
  areaUnit: AreaUnit;
  onSelect: (id: string) => void;
  onCreated: (prop: Property, requestToken: string) => void;
  onUpdated: (prop: Property, requestToken: string) => void;
  onDeleted: (propertyId: string, requestToken: string) => void;
  onUnauthorized: () => void;
}

export function PropertiesSidebar({
  token,
  properties,
  selectedPropertyId,
  areaUnit,
  onSelect,
  onCreated,
  onUpdated,
  onDeleted,
  onUnauthorized,
}: PropertiesSidebarProps) {
  const { language, localize: l } = useI18n();
  const [name, setName] = useState("");
  const [boundary, setBoundary] = useState<GeoJSON.GeoJsonObject | null>(null);
  const [boundaryName, setBoundaryName] = useState<string | null>(null);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [creating, setCreating] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [editAreaHa, setEditAreaHa] = useState("");
  const [savingEdit, setSavingEdit] = useState(false);
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [actionsVisibleId, setActionsVisibleId] = useState<string | null>(null);
  const deletingIdsRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    if (!actionsVisibleId) return;
    const timer = window.setTimeout(() => {
      setActionsVisibleId(null);
    }, 60_000);
    return () => window.clearTimeout(timer);
  }, [actionsVisibleId]);
  const [error, setError] = useState<string | null>(null);

  async function handleBoundaryFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    try {
      const parsed = JSON.parse(await file.text()) as {
        type?: string;
        geometry?: GeoJSON.GeoJsonObject;
        features?: Array<{ geometry?: GeoJSON.GeoJsonObject }>;
      };
      let geom: GeoJSON.GeoJsonObject | undefined;
      if (parsed.type === "FeatureCollection") {
        const features = parsed.features ?? [];
        if (features.length !== 1) {
          throw new Error(
            l(
              "O arquivo de perímetro deve conter exatamente 1 polígono.",
              "The boundary file must contain exactly one polygon.",
            ),
          );
        }
        geom = features[0]?.geometry;
      } else if (parsed.type === "Feature") {
        geom = parsed.geometry;
      } else {
        geom = parsed as GeoJSON.GeoJsonObject;
      }
      if (!geom) {
        throw new Error(l("GeoJSON sem geometria válida.", "GeoJSON has no valid geometry."));
      }
      setBoundary(geom);
      setBoundaryName(file.name);
    } catch (err: unknown) {
      setBoundary(null);
      setBoundaryName(null);
      const expectedErrors = [
        l("O arquivo de perímetro deve conter exatamente 1 polígono.", "The boundary file must contain exactly one polygon."),
        l("GeoJSON sem geometria válida.", "GeoJSON has no valid geometry."),
      ];
      setError(
        err instanceof Error && expectedErrors.includes(err.message)
          ? err.message
          : l("Perímetro GeoJSON inválido.", "Invalid GeoJSON boundary."),
      );
    } finally {
      e.target.value = "";
    }
  }

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setCreating(true);
    try {
      const created = await createProperty(token, {
        name,
        total_area_ha: 0,
        boundary,
      });
      setName("");
      setBoundary(null);
      setBoundaryName(null);
      onCreated(created, token);
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setError(err instanceof Error ? err.message : l("Erro ao criar propriedade.", "Failed to create property."));
    } finally {
      setCreating(false);
    }
  }

  async function handleSaveEdit(e: FormEvent, prop: Property) {
    e.preventDefault();
    setError(null);
    setSavingEdit(true);
    try {
      const updated = await updateProperty(token, prop.id, {
        name: editName,
        ...(prop.boundary ? {} : { total_area_ha: editAreaHa ? Number(editAreaHa) : 0 }),
      });
      setEditingId(null);
      onUpdated(updated, token);
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setError(err instanceof Error ? err.message : l("Erro ao atualizar propriedade.", "Failed to update property."));
    } finally {
      setSavingEdit(false);
    }
  }

  return (
    <aside className="w-full lg:w-80 shrink-0 rounded-2xl border border-slate-800 bg-slate-900/90 p-5 flex flex-col gap-5">
      <div>
        <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
          {l("Propriedades", "Properties")}
        </h2>
        <div className="mt-3 space-y-2 max-h-60 overflow-y-auto">
          {properties.length === 0 ? (
            <p className="text-xs text-slate-500">
              {l("Nenhuma propriedade cadastrada ainda.", "No properties registered yet.")}
            </p>
          ) : (
            properties.map((prop) => {
              const active = prop.id === selectedPropertyId;
              const isEditing = editingId === prop.id;
              return (
                <div
                  key={prop.id}
                  className={`rounded-xl border px-3 py-2.5 text-sm transition-colors ${
                    active
                      ? "border-emerald-500 bg-emerald-500/10 text-white shadow-sm shadow-emerald-950/40 hover:border-emerald-400 hover:bg-emerald-500/15"
                      : "border-slate-800 bg-slate-950/60 text-slate-300 hover:border-emerald-500/60 hover:bg-slate-900/90 hover:text-white cursor-pointer"
                  }`}
                >
                  {isEditing ? (
                    <form onSubmit={(e) => handleSaveEdit(e, prop)} className="space-y-2">
                      <input
                        type="text"
                        required
                        minLength={2}
                        value={editName}
                        onChange={(e) => setEditName(e.target.value)}
                        className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-white"
                      />
                      <input
                        type="number"
                        min={0}
                        step="0.01"
                        disabled={Boolean(prop.boundary)}
                        value={editAreaHa}
                        onChange={(e) => setEditAreaHa(e.target.value)}
                        className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-white disabled:opacity-50"
                      />
                      {prop.boundary && (
                        <p className="text-[11px] text-sky-300">
                          {l(
                            "Área vinculada ao perímetro (redesenhe no mapa para alterar).",
                            "Area is linked to the boundary (redraw it on the map to change it).",
                          )}
                        </p>
                      )}
                      <div className="flex gap-2">
                        <button
                          type="submit"
                          disabled={savingEdit}
                          className="inline-flex items-center gap-1 rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white cursor-pointer"
                        >
                          <CheckIcon className="h-3.5 w-3.5" aria-hidden="true" />
                          {savingEdit ? l("Salvando...", "Saving...") : l("Salvar", "Save")}
                        </button>
                        <button
                          type="button"
                          onClick={() => setEditingId(null)}
                          className="inline-flex items-center gap-1 rounded border border-slate-700 px-2.5 py-1 text-xs text-slate-300 cursor-pointer"
                        >
                          <XMarkIcon className="h-3.5 w-3.5" aria-hidden="true" />
                          {l("Cancelar", "Cancel")}
                        </button>
                      </div>
                    </form>
                  ) : (
                    <div
                      role="button"
                      tabIndex={0}
                      onKeyDown={(e) => {
                        if (e.target !== e.currentTarget) return;
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          if (actionsVisibleId === prop.id) {
                            setConfirmDeleteId(null);
                            setActionsVisibleId(null);
                            setEditingId(prop.id);
                            setEditName(prop.name);
                            setEditAreaHa(String(prop.total_area_ha));
                            return;
                          }
                          if (selectedPropertyId === prop.id) {
                            setActionsVisibleId(prop.id);
                            return;
                          }
                          setActionsVisibleId(null);
                          setConfirmDeleteId(null);
                          onSelect(prop.id);
                        }
                      }}
                      onClick={() => {
                        if (actionsVisibleId === prop.id) {
                          setConfirmDeleteId(null);
                          setActionsVisibleId(null);
                          setEditingId(prop.id);
                          setEditName(prop.name);
                          setEditAreaHa(String(prop.total_area_ha));
                          return;
                        }
                        setActionsVisibleId(null);
                        setConfirmDeleteId(null);
                        onSelect(prop.id);
                      }}
                      onDoubleClick={() => setActionsVisibleId(prop.id)}
                      title={l(
                        "Clique duas vezes para editar ou excluir",
                        "Double-click to edit or delete",
                      )}
                      className="flex items-start justify-between gap-2 cursor-pointer"
                    >
                      <div className="flex-1 text-left">
                        <div className="font-semibold">{prop.name}</div>
                        <div className="text-xs text-slate-400">
                          {l("Área declarada:", "Declared area:")}{" "}
                          {formatArea(
                            prop.total_area_ha,
                            areaUnit,
                            language === "pt" ? "pt-BR" : "en-US",
                          )}
                        </div>
                      </div>
                      {actionsVisibleId === prop.id && (
                        <div
                          className="flex items-center gap-1.5"
                          onClick={(e) => e.stopPropagation()}
                        >
                          <button
                            type="button"
                            aria-label={`${l("Editar", "Edit")} ${prop.name}`}
                            title={l("Editar", "Edit")}
                            onClick={() => {
                              onSelect(prop.id);
                              setConfirmDeleteId(null);
                              setEditingId(prop.id);
                              setEditName(prop.name);
                              setEditAreaHa(String(prop.total_area_ha));
                            }}
                            className="rounded border border-slate-700 p-1 text-slate-300 hover:border-emerald-500 hover:text-white cursor-pointer"
                          >
                            <PencilSquareIcon className="h-3.5 w-3.5" aria-hidden="true" />
                          </button>
                          {confirmDeleteId === prop.id ? (
                            <>
                              <button
                                type="button"
                                disabled={deletingId === prop.id}
                                onClick={async () => {
                                  if (deletingIdsRef.current.has(prop.id)) return;
                                  deletingIdsRef.current.add(prop.id);
                                  setError(null);
                                  setDeletingId(prop.id);
                                  try {
                                    await deleteProperty(token, prop.id);
                                    setConfirmDeleteId(null);
                                    onDeleted(prop.id, token);
                                  } catch (err: unknown) {
                                    if (err instanceof ApiError && err.status === 401) {
                                      onUnauthorized();
                                      return;
                                    }
                                    setError(
                                      err instanceof Error
                                        ? err.message
                                        : l("Erro ao excluir propriedade.", "Failed to delete property."),
                                    );
                                  } finally {
                                    deletingIdsRef.current.delete(prop.id);
                                    setDeletingId(null);
                                  }
                                }}
                                className="rounded bg-rose-600 px-2 py-0.5 text-[11px] font-semibold text-white hover:bg-rose-500 disabled:opacity-50 cursor-pointer"
                              >
                                {deletingId === prop.id ? "..." : l("Confirmar", "Confirm")}
                              </button>
                              <button
                                type="button"
                                onClick={() => setConfirmDeleteId(null)}
                                className="rounded border border-slate-700 px-2 py-0.5 text-[11px] text-slate-300 cursor-pointer"
                              >
                                {l("Cancelar", "Cancel")}
                              </button>
                            </>
                          ) : (
                            <button
                              type="button"
                              aria-label={`${l("Excluir", "Delete")} ${prop.name}`}
                              title={l("Excluir", "Delete")}
                              onClick={() => {
                                setEditingId(null);
                                setConfirmDeleteId(prop.id);
                              }}
                              className="rounded border border-rose-500/40 p-1 text-rose-300 hover:bg-rose-500/10 cursor-pointer"
                            >
                              <TrashIcon className="h-3.5 w-3.5" aria-hidden="true" />
                            </button>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      </div>

      <div className="border-t border-slate-800 pt-4 space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            {l("Nova Propriedade", "New Property")}
          </h3>
          {!showCreateForm && (
            <button
              type="button"
              aria-label={l("Nova Propriedade", "New Property")}
              title={l("Nova Propriedade", "New Property")}
              onClick={() => setShowCreateForm(true)}
              className="inline-flex items-center justify-center rounded-lg bg-emerald-600 p-1.5 text-white hover:bg-emerald-500 transition-colors cursor-pointer"
            >
              <PlusIcon className="h-4 w-4" aria-hidden="true" />
            </button>
          )}
        </div>

        {showCreateForm && (
          <form onSubmit={handleCreate} className="space-y-3">
            <input
              type="text"
              autoFocus
              required
              minLength={2}
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder={l(
                "Nome da propriedade (ex.: Fazenda Cassol)",
                "Property name (e.g. Example Forest)",
              )}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white focus:border-emerald-500 focus:outline-none"
            />
            <label className="flex items-center gap-2 rounded-lg border border-dashed border-slate-700 bg-slate-950/60 px-3 py-2 text-xs text-slate-300 hover:border-sky-500 transition-colors cursor-pointer">
              <ArrowUpTrayIcon className="h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
              <span className="truncate">
                {boundaryName
                  ? `${l("Perímetro:", "Boundary:")} ${boundaryName}`
                  : l("Perímetro (GeoJSON opcional)", "Boundary (optional GeoJSON)")}
              </span>
              <input
                type="file"
                accept=".geojson,.json"
                onChange={handleBoundaryFile}
                className="hidden"
              />
            </label>
            {error && <p className="text-xs text-rose-400">{error}</p>}
            <div className="flex items-center gap-2">
              <button
                type="submit"
                disabled={creating}
                aria-label={l("Salvar Propriedade", "Save Property")}
                title={
                  creating ? l("Salvando...", "Saving...") : l("Salvar Propriedade", "Save Property")
                }
                className="inline-flex items-center justify-center rounded-lg bg-emerald-600 p-2 text-white hover:bg-emerald-500 disabled:opacity-50 transition-colors cursor-pointer"
              >
                <CheckIcon className="h-4 w-4" aria-hidden="true" />
              </button>
              <button
                type="button"
                disabled={creating}
                aria-label={l("Cancelar cadastro", "Cancel creation")}
                title={l("Cancelar", "Cancel")}
                onClick={(e) => {
                  setName("");
                  setBoundary(null);
                  setBoundaryName(null);
                  setError(null);
                  setShowCreateForm(false);
                  e.currentTarget.form?.reset();
                }}
                className="inline-flex items-center justify-center rounded-lg border border-slate-700 p-2 text-slate-300 hover:border-slate-500 hover:text-white disabled:opacity-50 transition-colors cursor-pointer"
              >
                <XMarkIcon className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
          </form>
        )}
      </div>
    </aside>
  );
}
