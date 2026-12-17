import {
  CheckIcon,
  InboxStackIcon,
  PencilSquareIcon,
  TrashIcon,
  UserPlusIcon,
  UsersIcon,
  XMarkIcon,
} from "@heroicons/react/24/outline";
import { type FormEvent, useCallback, useEffect, useState } from "react";
import {
  ApiError,
  approveAccessRequest,
  createAdminUser,
  deleteAdminAccessRequest,
  deleteAdminUser,
  listAdminAccessRequests,
  listAdminUsers,
  rejectAccessRequest,
  updateAdminAccessRequest,
  updateAdminUser,
} from "../../services/apiClient";
import type { AdminAccessRequest, AdminUser } from "../../types/api";
import { useI18n } from "../../i18n/I18nContext";

interface AdminPanelProps {
  token: string;
  onUnauthorized: () => void;
}

export function AdminPanel({ token, onUnauthorized }: AdminPanelProps) {
  const { language, localize: l } = useI18n();
  const [tab, setTab] = useState<"requests" | "users">("requests");
  const [requests, setRequests] = useState<AdminAccessRequest[]>([]);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const [approvingId, setApprovingId] = useState<string | null>(null);
  const [approvePassword, setApprovePassword] = useState("");
  const [editingRequestId, setEditingRequestId] = useState<string | null>(null);
  const [editReqName, setEditReqName] = useState("");
  const [editReqOrg, setEditReqOrg] = useState("");
  const [editReqPhone, setEditReqPhone] = useState("");
  const [editReqInterest, setEditReqInterest] = useState("");
  const [confirmDeleteRequestId, setConfirmDeleteRequestId] = useState<string | null>(null);

  const [newName, setNewName] = useState("");
  const [newEmail, setNewEmail] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [newRole, setNewRole] = useState<"user" | "admin">("user");
  const [newLgpdConsent, setNewLgpdConsent] = useState(false);
  const [creatingUser, setCreatingUser] = useState(false);
  const [showCreateUser, setShowCreateUser] = useState(false);
  const [editingUserId, setEditingUserId] = useState<string | null>(null);
  const [editUserName, setEditUserName] = useState("");
  const [editUserEmail, setEditUserEmail] = useState("");
  const [editUserRole, setEditUserRole] = useState<"user" | "admin">("user");
  const [editUserPassword, setEditUserPassword] = useState("");
  const [confirmDeleteUserId, setConfirmDeleteUserId] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [reqs, usrs] = await Promise.all([
        listAdminAccessRequests(token),
        listAdminUsers(token),
      ]);
      setRequests(reqs);
      setUsers(usrs);
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setError(
        err instanceof Error
          ? err.message
          : l("Erro ao carregar dados administrativos.", "Failed to load administrative data."),
      );
    } finally {
      setLoading(false);
    }
  }, [token, onUnauthorized, language]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function handleApprove(requestId: string) {
    if (approvePassword.length < 8) {
      setError(l("A senha inicial deve ter no mínimo 8 caracteres.", "The initial password must be at least 8 characters."));
      return;
    }
    setError(null);
    setFeedback(null);
    try {
      await approveAccessRequest(token, requestId, approvePassword);
      setApprovingId(null);
      setApprovePassword("");
      setFeedback(l("Solicitação aprovada e usuário criado com sucesso.", "Request approved and user created successfully."));
      await loadData();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : l("Erro ao aprovar solicitação.", "Failed to approve request."));
    }
  }

  async function handleReject(requestId: string) {
    setError(null);
    setFeedback(null);
    try {
      await rejectAccessRequest(token, requestId);
      setFeedback(l("Solicitação marcada como rejeitada.", "Request marked as rejected."));
      await loadData();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : l("Erro ao rejeitar solicitação.", "Failed to reject request."));
    }
  }

  async function handleCreateUser(e: FormEvent) {
    e.preventDefault();
    if (!newLgpdConsent) {
      setError(l("É obrigatório confirmar o consentimento LGPD do titular.", "The user's data-protection consent must be confirmed."));
      return;
    }
    setError(null);
    setFeedback(null);
    setCreatingUser(true);
    try {
      await createAdminUser(token, {
        name: newName,
        email: newEmail,
        password: newPassword,
        role: newRole,
        lgpd_consent: newLgpdConsent,
      });
      setNewName("");
      setNewEmail("");
      setNewPassword("");
      setNewRole("user");
      setNewLgpdConsent(false);
      setShowCreateUser(false);
      setFeedback(l("Usuário cadastrado com sucesso.", "User created successfully."));
      await loadData();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : l("Erro ao cadastrar usuário.", "Failed to create user."));
    } finally {
      setCreatingUser(false);
    }
  }

  return (
    <section className="mx-auto w-full max-w-5xl rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
        <div>
          <h2 className="text-lg font-bold text-white">{l("Administração", "Administration")}</h2>
          <p className="text-xs text-slate-400">
            {l(
              "Gerencie solicitações de acesso e usuários da plataforma.",
              "Manage access requests and platform users.",
            )}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setTab("requests")}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold cursor-pointer ${
              tab === "requests"
                ? "bg-emerald-600 text-white"
                : "border border-slate-700 text-slate-300 hover:bg-slate-800"
            }`}
          >
            <InboxStackIcon className="h-4 w-4" aria-hidden="true" />
            {l("Solicitações", "Requests")} ({requests.filter((r) => r.status === "pending").length}{" "}
            {l("pendentes", "pending")})
          </button>
          <button
            type="button"
            onClick={() => setTab("users")}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold cursor-pointer ${
              tab === "users"
                ? "bg-emerald-600 text-white"
                : "border border-slate-700 text-slate-300 hover:bg-slate-800"
            }`}
          >
            <UsersIcon className="h-4 w-4" aria-hidden="true" />
            {l("Usuários", "Users")} ({users.length})
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
          {error}
        </div>
      )}
      {feedback && (
        <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-300">
          {feedback}
        </div>
      )}

      {loading ? (
        <p className="text-xs text-slate-400">{l("Carregando...", "Loading...")}</p>
      ) : tab === "requests" ? (
        requests.length === 0 ? (
          <p className="text-xs text-slate-400">
            {l("Nenhuma solicitação de acesso registrada.", "No access requests found.")}
          </p>
        ) : (
          <div className="space-y-3">
            {requests.map((req) => (
              <div
                key={req.id}
                title={
                  editingRequestId !== req.id
                    ? l("Clique duas vezes para editar", "Double-click to edit")
                    : undefined
                }
                onDoubleClick={() => {
                  if (editingRequestId === req.id) return;
                  setConfirmDeleteRequestId(null);
                  setEditingRequestId(req.id);
                  setEditReqName(req.name);
                  setEditReqOrg(req.organization ?? "");
                  setEditReqPhone(req.phone ?? "");
                  setEditReqInterest(req.interest);
                }}
                className={`rounded-xl border p-4 space-y-2 text-xs transition-colors ${
                  editingRequestId === req.id
                    ? "border-emerald-500/60 bg-slate-900/80"
                    : "border-slate-800 bg-slate-950/60 hover:border-emerald-500/60 hover:bg-slate-900/90 cursor-pointer"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="font-semibold text-white">{req.name}</span>
                    <span className="ml-2 text-slate-400">{req.email}</span>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${
                      req.status === "pending"
                        ? "bg-amber-500/15 text-amber-300"
                        : req.status === "approved"
                          ? "bg-emerald-500/15 text-emerald-300"
                          : "bg-rose-500/15 text-rose-300"
                    }`}
                  >
                    {req.status === "pending"
                      ? l("Pendente", "Pending")
                      : req.status === "approved"
                        ? l("Aprovada", "Approved")
                        : l("Rejeitada", "Rejected")}
                  </span>
                </div>
                <div className="text-slate-400 flex flex-wrap gap-4">
                  {req.organization && <span>{l("Empresa:", "Organization:")} {req.organization}</span>}
                  {req.phone && <span>{l("Telefone:", "Phone:")} {req.phone}</span>}
                </div>
                <p className="text-slate-300">{req.interest}</p>

                {editingRequestId === req.id ? (
                  <div className="pt-2 space-y-2 border-t border-slate-800">
                    <div className="grid gap-2 sm:grid-cols-3">
                      <input
                        type="text"
                        value={editReqName}
                        onChange={(e) => setEditReqName(e.target.value)}
                        placeholder={l("Nome", "Name")}
                        className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-white"
                      />
                      <input
                        type="text"
                        value={editReqOrg}
                        onChange={(e) => setEditReqOrg(e.target.value)}
                        placeholder={l("Empresa (opcional)", "Organization (optional)")}
                        className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-white"
                      />
                      <input
                        type="text"
                        value={editReqPhone}
                        onChange={(e) => setEditReqPhone(e.target.value)}
                        placeholder={l("Telefone (opcional)", "Phone (optional)")}
                        className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-white"
                      />
                    </div>
                    <textarea
                      rows={2}
                      value={editReqInterest}
                      onChange={(e) => setEditReqInterest(e.target.value)}
                      className="w-full rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-white"
                    />
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={async () => {
                          setError(null);
                          setFeedback(null);
                          try {
                            await updateAdminAccessRequest(token, req.id, {
                              name: editReqName,
                              organization: editReqOrg.trim() || null,
                              phone: editReqPhone.trim() || null,
                              interest: editReqInterest,
                            });
                            setEditingRequestId(null);
                            setFeedback(l("Solicitação atualizada com sucesso.", "Request updated successfully."));
                            await loadData();
                          } catch (err: unknown) {
                            setError(
                              err instanceof Error
                                ? err.message
                                : l("Erro ao atualizar solicitação.", "Failed to update request."),
                            );
                          }
                        }}
                        aria-label={l("Salvar solicitação", "Save request")}
                        title={l("Salvar", "Save")}
                        className="inline-flex items-center justify-center rounded bg-emerald-600 p-2 text-white hover:bg-emerald-500 transition-colors cursor-pointer"
                      >
                        <CheckIcon className="h-4 w-4" aria-hidden="true" />
                      </button>
                      <button
                        type="button"
                        aria-label={l("Cancelar edição", "Cancel editing")}
                        title={l("Cancelar", "Cancel")}
                        onClick={() => setEditingRequestId(null)}
                        className="inline-flex items-center justify-center rounded border border-slate-700 p-2 text-slate-300 hover:border-slate-500 hover:text-white transition-colors cursor-pointer"
                      >
                        <XMarkIcon className="h-4 w-4" aria-hidden="true" />
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="pt-2 flex flex-wrap items-center gap-2">
                    {req.status === "pending" &&
                      (approvingId === req.id ? (
                        <>
                          <input
                            type="password"
                            minLength={8}
                            value={approvePassword}
                            onChange={(e) => setApprovePassword(e.target.value)}
                            placeholder={l(
                              "Senha inicial (mín. 8 caracteres)",
                              "Initial password (at least 8 characters)",
                            )}
                            className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-white"
                          />
                          <button
                            type="button"
                            onClick={() => void handleApprove(req.id)}
                            className="rounded bg-emerald-600 px-3 py-1 font-semibold text-white hover:bg-emerald-500 cursor-pointer"
                          >
                            {l("Confirmar Aprovação", "Confirm Approval")}
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setApprovingId(null);
                              setApprovePassword("");
                            }}
                            className="rounded border border-slate-700 px-2.5 py-1 text-slate-300 cursor-pointer"
                          >
                            {l("Cancelar", "Cancel")}
                          </button>
                        </>
                      ) : (
                        <>
                          <button
                            type="button"
                            onClick={() => {
                              setApprovingId(req.id);
                              setApprovePassword("");
                            }}
                            className="inline-flex items-center gap-1 rounded bg-emerald-600 px-3 py-1 font-semibold text-white hover:bg-emerald-500 cursor-pointer"
                          >
                            <CheckIcon className="h-3.5 w-3.5" aria-hidden="true" />
                            {l("Aprovar", "Approve")}
                          </button>
                          <button
                            type="button"
                            onClick={() => void handleReject(req.id)}
                            className="inline-flex items-center gap-1 rounded border border-rose-500/40 px-3 py-1 text-rose-300 hover:bg-rose-500/10 cursor-pointer"
                          >
                            <XMarkIcon className="h-3.5 w-3.5" aria-hidden="true" />
                            {l("Rejeitar", "Reject")}
                          </button>
                        </>
                      ))}

                    <button
                      type="button"
                      aria-label={`${l("Editar solicitação de", "Edit request from")} ${req.name}`}
                      title={l("Editar", "Edit")}
                      onClick={() => {
                        setConfirmDeleteRequestId(null);
                        setEditingRequestId(req.id);
                        setEditReqName(req.name);
                        setEditReqOrg(req.organization ?? "");
                        setEditReqPhone(req.phone ?? "");
                        setEditReqInterest(req.interest);
                      }}
                      className="rounded border border-slate-700 p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white cursor-pointer"
                    >
                      <PencilSquareIcon className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>

                    {confirmDeleteRequestId === req.id ? (
                      <>
                        <button
                          type="button"
                          onClick={async () => {
                            setError(null);
                            setFeedback(null);
                            try {
                              await deleteAdminAccessRequest(token, req.id);
                              setConfirmDeleteRequestId(null);
                              setFeedback(l("Solicitação excluída.", "Request deleted."));
                              await loadData();
                            } catch (err: unknown) {
                              setError(
                                err instanceof Error
                                  ? err.message
                                  : l("Erro ao excluir solicitação.", "Failed to delete request."),
                              );
                            }
                          }}
                          className="rounded bg-rose-600 px-2.5 py-1 font-semibold text-white hover:bg-rose-500 cursor-pointer"
                        >
                          {l("Confirmar", "Confirm")}
                        </button>
                        <button
                          type="button"
                          onClick={() => setConfirmDeleteRequestId(null)}
                          className="rounded border border-slate-700 px-2.5 py-1 text-slate-300 cursor-pointer"
                        >
                          {l("Cancelar", "Cancel")}
                        </button>
                      </>
                    ) : (
                      <button
                        type="button"
                        aria-label={`${l("Excluir solicitação de", "Delete request from")} ${req.name}`}
                        title={l("Excluir", "Delete")}
                        onClick={() => {
                          setEditingRequestId(null);
                          setConfirmDeleteRequestId(req.id);
                        }}
                        className="rounded border border-rose-500/40 p-1.5 text-rose-300 hover:bg-rose-500/10 cursor-pointer"
                      >
                        <TrashIcon className="h-3.5 w-3.5" aria-hidden="true" />
                      </button>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )
      ) : (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              {l("Usuários cadastrados", "Registered users")}
            </h3>
            {!showCreateUser && (
              <button
                type="button"
                aria-label={l("Novo Usuário", "New User")}
                title={l("Novo Usuário", "New User")}
                onClick={() => setShowCreateUser(true)}
                className="inline-flex items-center justify-center rounded-lg bg-emerald-600 p-2 text-white hover:bg-emerald-500 transition-colors cursor-pointer"
              >
                <UserPlusIcon className="h-4 w-4" aria-hidden="true" />
              </button>
            )}
          </div>

          {showCreateUser && (
            <div className="relative rounded-xl border border-slate-800 bg-slate-950/60 p-4 pt-8">
              <button
                type="button"
                aria-label={l("Fechar formulário", "Close form")}
                title={l("Fechar", "Close")}
                onClick={() => setShowCreateUser(false)}
                className="absolute top-2.5 right-3 rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-white transition-colors cursor-pointer"
              >
                <XMarkIcon className="h-4 w-4" aria-hidden="true" />
              </button>
              <form
                onSubmit={handleCreateUser}
                autoComplete="off"
                className="grid gap-3 sm:grid-cols-5 items-end text-xs"
              >
              <div>
                <label className="block text-slate-400 mb-1">{l("Nome", "Name")}</label>
                <input
                  type="text"
                  required
                  minLength={2}
                  autoComplete="off"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  className="w-full rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">{l("E-mail", "Email")}</label>
                <input
                  type="email"
                  required
                  autoComplete="off"
                  value={newEmail}
                  onChange={(e) => setNewEmail(e.target.value)}
                  className="w-full rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">{l("Senha", "Password")}</label>
                <input
                  type="password"
                  required
                  minLength={8}
                  autoComplete="new-password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="w-full rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">{l("Papel", "Role")}</label>
                <select
                  value={newRole}
                  onChange={(e) => setNewRole(e.target.value as "user" | "admin")}
                  className="w-full rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                >
                  <option value="user">{l("Usuário", "User")}</option>
                  <option value="admin">{l("Admin", "Admin")}</option>
                </select>
              </div>
              <button
                type="submit"
                disabled={creatingUser}
                aria-label={l("Salvar Usuário", "Save User")}
                title={creatingUser ? l("Salvando...", "Saving...") : l("Salvar Usuário", "Save User")}
                className="inline-flex w-fit items-center justify-center rounded bg-emerald-600 p-2 text-white hover:bg-emerald-500 disabled:opacity-50 transition-colors cursor-pointer"
              >
                <CheckIcon className="h-4 w-4" aria-hidden="true" />
              </button>
              <label className="sm:col-span-5 flex items-center gap-2 text-xs text-slate-300 cursor-pointer pt-1">
                <input
                  type="checkbox"
                  checked={newLgpdConsent}
                  onChange={(e) => setNewLgpdConsent(e.target.checked)}
                  className="rounded border-slate-600 bg-slate-950 text-emerald-500 focus:ring-emerald-500"
                />
                <span>
                  {l(
                    "Titular ciente e de acordo com a Política de Privacidade (LGPD).",
                    "The user has read and agrees to the Privacy Policy (Brazilian General Data Protection Law).",
                  )}
                </span>
              </label>
              </form>
            </div>
          )}

          <div className="space-y-3">
            {users.map((u) => (
              <div
                key={u.id}
                title={
                  editingUserId !== u.id
                    ? l("Clique duas vezes para editar", "Double-click to edit")
                    : undefined
                }
                onDoubleClick={() => {
                  if (editingUserId === u.id) return;
                  setConfirmDeleteUserId(null);
                  setEditingUserId(u.id);
                  setEditUserName(u.name);
                  setEditUserEmail(u.email);
                  setEditUserRole(u.role === "admin" ? "admin" : "user");
                  setEditUserPassword("");
                }}
                className={`rounded-xl border px-4 py-3 text-xs space-y-2 transition-colors ${
                  editingUserId === u.id
                    ? "border-emerald-500/60 bg-slate-900/80"
                    : "border-slate-800 bg-slate-950/60 hover:border-emerald-500/60 hover:bg-slate-900/90 cursor-pointer"
                }`}
              >
                {editingUserId === u.id ? (
                  <div className="grid gap-2 sm:grid-cols-5 items-end">
                    <input
                      type="text"
                      value={editUserName}
                      onChange={(e) => setEditUserName(e.target.value)}
                      placeholder={l("Nome", "Name")}
                      className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                    />
                    <input
                      type="email"
                      value={editUserEmail}
                      onChange={(e) => setEditUserEmail(e.target.value)}
                      placeholder={l("E-mail", "Email")}
                      className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                    />
                    <input
                      type="password"
                      autoComplete="new-password"
                      value={editUserPassword}
                      onChange={(e) => setEditUserPassword(e.target.value)}
                      placeholder={l("Nova senha (opcional)", "New password (optional)")}
                      className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                    />
                    <select
                      value={editUserRole}
                      onChange={(e) => setEditUserRole(e.target.value as "user" | "admin")}
                      className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                    >
                      <option value="user">{l("Usuário", "User")}</option>
                      <option value="admin">{l("Admin", "Admin")}</option>
                    </select>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={async () => {
                          setError(null);
                          setFeedback(null);
                          try {
                            await updateAdminUser(token, u.id, {
                              name: editUserName,
                              email: editUserEmail,
                              role: editUserRole,
                              ...(editUserPassword.trim() ? { password: editUserPassword } : {}),
                            });
                            setEditingUserId(null);
                            setEditUserPassword("");
                            setFeedback(l("Usuário atualizado com sucesso.", "User updated successfully."));
                            await loadData();
                          } catch (err: unknown) {
                            setError(
                              err instanceof Error
                                ? err.message
                                : l("Erro ao atualizar usuário.", "Failed to update user."),
                            );
                          }
                        }}
                        aria-label={l("Salvar usuário", "Save user")}
                        title={l("Salvar", "Save")}
                        className="inline-flex items-center justify-center rounded bg-emerald-600 p-2 text-white hover:bg-emerald-500 transition-colors cursor-pointer"
                      >
                        <CheckIcon className="h-4 w-4" aria-hidden="true" />
                      </button>
                      <button
                        type="button"
                        aria-label={l("Cancelar edição", "Cancel editing")}
                        title={l("Cancelar", "Cancel")}
                        onClick={() => setEditingUserId(null)}
                        className="inline-flex items-center justify-center rounded border border-slate-700 p-2 text-slate-300 hover:border-slate-500 hover:text-white transition-colors cursor-pointer"
                      >
                        <XMarkIcon className="h-4 w-4" aria-hidden="true" />
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-white">{u.name}</span>
                      <span className="text-slate-400">{u.email}</span>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${
                          u.role === "admin"
                            ? "bg-sky-500/15 text-sky-300"
                            : "bg-slate-800 text-slate-300"
                        }`}
                      >
                        {u.role === "admin" ? l("Admin", "Admin") : l("Usuário", "User")}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        aria-label={`${l("Editar", "Edit")} ${u.name}`}
                        title={l("Editar", "Edit")}
                        onClick={() => {
                          setConfirmDeleteUserId(null);
                          setEditingUserId(u.id);
                          setEditUserName(u.name);
                          setEditUserEmail(u.email);
                          setEditUserRole(u.role === "admin" ? "admin" : "user");
                          setEditUserPassword("");
                        }}
                        className="rounded border border-slate-700 p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white cursor-pointer"
                      >
                        <PencilSquareIcon className="h-3.5 w-3.5" aria-hidden="true" />
                      </button>
                      {confirmDeleteUserId === u.id ? (
                        <>
                          <button
                            type="button"
                            onClick={async () => {
                              setError(null);
                              setFeedback(null);
                              try {
                                await deleteAdminUser(token, u.id);
                                setConfirmDeleteUserId(null);
                                setFeedback(l("Usuário excluído.", "User deleted."));
                                await loadData();
                              } catch (err: unknown) {
                                setError(
                                  err instanceof Error
                                    ? err.message
                                    : l("Erro ao excluir usuário.", "Failed to delete user."),
                                );
                              }
                            }}
                            className="rounded bg-rose-600 px-2.5 py-1 font-semibold text-white hover:bg-rose-500 cursor-pointer"
                          >
                            {l("Confirmar", "Confirm")}
                          </button>
                          <button
                            type="button"
                            onClick={() => setConfirmDeleteUserId(null)}
                            className="rounded border border-slate-700 px-2.5 py-1 text-slate-300 cursor-pointer"
                          >
                            {l("Cancelar", "Cancel")}
                          </button>
                        </>
                      ) : (
                        <button
                          type="button"
                          aria-label={`${l("Excluir", "Delete")} ${u.name}`}
                          title={l("Excluir", "Delete")}
                          onClick={() => {
                            setEditingUserId(null);
                            setConfirmDeleteUserId(u.id);
                          }}
                          className="rounded border border-rose-500/40 p-1.5 text-rose-300 hover:bg-rose-500/10 cursor-pointer"
                        >
                          <TrashIcon className="h-3.5 w-3.5" aria-hidden="true" />
                        </button>
                      )}
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
