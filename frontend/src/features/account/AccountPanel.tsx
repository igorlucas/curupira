import {
  ArrowDownTrayIcon,
  CheckIcon,
  EnvelopeIcon,
  TrashIcon,
  UserCircleIcon,
  UserIcon,
  XMarkIcon,
} from "@heroicons/react/24/outline";
import { type FormEvent, useEffect, useState } from "react";
import {
  ApiError,
  deleteMyAccount,
  exportMyData,
  fetchMyProfile,
  updateMyProfile,
} from "../../services/apiClient";
import type { UserProfile } from "../../types/api";
import { useI18n } from "../../i18n/I18nContext";

interface AccountPanelProps {
  token: string;
  onUnauthorized: () => void;
  onAccountDeleted: () => void;
}

export function AccountPanel({
  token,
  onUnauthorized,
  onAccountDeleted,
}: AccountPanelProps) {
  const { language, localize: l } = useI18n();
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  useEffect(() => {
    fetchMyProfile(token)
      .then((data) => {
        setProfile(data);
        setName(data.name);
      })
      .catch((err: unknown) => {
        if (err instanceof ApiError && err.status === 401) {
          onUnauthorized();
          return;
        }
        setFeedback({
          type: "err",
          text: err instanceof Error ? err.message : l("Erro ao carregar perfil.", "Failed to load profile."),
        });
      });
  }, [token, onUnauthorized, language]);

  async function handleSaveProfile(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setFeedback(null);
    try {
      const updated = await updateMyProfile(token, name);
      setProfile(updated);
      setName(updated.name);
      setFeedback({ type: "ok", text: l("Perfil atualizado com sucesso.", "Profile updated successfully.") });
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : l("Erro ao atualizar perfil.", "Failed to update profile."),
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleExportData() {
    setBusy(true);
    setFeedback(null);
    try {
      const data = await exportMyData(token);
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = l("meus-dados.json", "my-data.json");
      a.click();
      URL.revokeObjectURL(url);
      setFeedback({ type: "ok", text: l("Exportação gerada com sucesso.", "Export created successfully.") });
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : l("Erro ao exportar dados.", "Failed to export data."),
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleDeleteAccount() {
    setBusy(true);
    setFeedback(null);
    try {
      await deleteMyAccount(token);
      onAccountDeleted();
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : l("Erro ao excluir conta.", "Failed to delete account."),
      });
      setBusy(false);
    }
  }

  return (
    <section className="max-w-2xl w-full mx-auto rounded-2xl border border-slate-800 bg-slate-900/90 p-6 space-y-6">
      <div className="flex items-center gap-3">
        <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-emerald-500/30 bg-emerald-500/10 text-emerald-400">
          <UserCircleIcon className="h-6 w-6" aria-hidden="true" />
        </span>
        <div>
          <h2 className="text-xl font-bold text-white">{l("Minha Conta", "My Account")}</h2>
          <p className="text-xs text-slate-400">{l("Gerencie seus dados cadastrais.", "Manage your account details.")}</p>
        </div>
      </div>

      {feedback && (
        <p
          className={`rounded-lg border px-3 py-2 text-xs ${
            feedback.type === "ok"
              ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
              : "border-rose-500/40 bg-rose-500/10 text-rose-300"
          }`}
        >
          {feedback.text}
        </p>
      )}

      <form onSubmit={handleSaveProfile} className="space-y-4">
        <div>
          <label htmlFor="account-email" className="block text-xs font-medium text-slate-400">
            {l("E-mail", "Email")}
          </label>
          <div className="relative mt-1">
            <EnvelopeIcon
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500"
              aria-hidden="true"
            />
            <input
              id="account-email"
              type="email"
              disabled
              value={profile?.email ?? ""}
              className="w-full rounded-lg border border-slate-800 bg-slate-950/50 pl-9 pr-3 py-2 text-sm text-slate-400"
            />
          </div>
        </div>
        <div>
          <label htmlFor="account-name" className="block text-xs font-medium text-slate-300">
            {l("Nome completo", "Full name")}
          </label>
          <div className="relative mt-1">
            <UserIcon
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
              aria-hidden="true"
            />
            <input
              id="account-name"
              type="text"
              required
              minLength={2}
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-9 pr-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
            />
          </div>
        </div>
        <button
          type="submit"
          disabled={busy || !profile}
          aria-label={l("Salvar alterações", "Save changes")}
          title={busy ? l("Salvando...", "Saving...") : l("Salvar alterações", "Save changes")}
          className="inline-flex items-center justify-center rounded-lg bg-emerald-600 p-2.5 text-white hover:bg-emerald-500 disabled:opacity-50 transition-colors cursor-pointer"
        >
          <CheckIcon className="h-4 w-4" aria-hidden="true" />
        </button>
      </form>

      <div className="border-t border-slate-800 pt-5">
        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={handleExportData}
            disabled={busy}
            aria-label={l("Exportar meus dados (JSON)", "Export my data (JSON)")}
            title={l("Exportar meus dados (JSON)", "Export my data (JSON)")}
            className="inline-flex items-center justify-center rounded-lg border border-slate-700 bg-slate-950 p-2.5 text-slate-200 hover:border-emerald-500 hover:text-white transition-colors cursor-pointer"
          >
            <ArrowDownTrayIcon className="h-4 w-4" aria-hidden="true" />
          </button>

          {!confirmDelete ? (
            <button
              type="button"
              onClick={() => setConfirmDelete(true)}
              aria-label={l("Excluir minha conta", "Delete my account")}
              title={l("Excluir minha conta", "Delete my account")}
              className="inline-flex items-center justify-center rounded-lg border border-rose-500/40 bg-rose-500/10 p-2.5 text-rose-300 hover:bg-rose-500/20 hover:text-rose-200 transition-colors cursor-pointer"
            >
              <TrashIcon className="h-4 w-4" aria-hidden="true" />
            </button>
          ) : (
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleDeleteAccount}
                disabled={busy}
                className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3 py-2 text-xs font-semibold text-white hover:bg-rose-500 cursor-pointer"
              >
                <TrashIcon className="h-3.5 w-3.5" aria-hidden="true" />
                {l("Confirmar exclusão permanente", "Confirm permanent deletion")}
              </button>
              <button
                type="button"
                onClick={() => setConfirmDelete(false)}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300 cursor-pointer"
              >
                <XMarkIcon className="h-3.5 w-3.5" aria-hidden="true" />
                {l("Cancelar", "Cancel")}
              </button>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
