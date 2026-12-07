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

interface AdminPanelProps {
  token: string;
  onUnauthorized: () => void;
}

export function AdminPanel({ token, onUnauthorized }: AdminPanelProps) {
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
      setError(err instanceof Error ? err.message : "Erro ao carregar dados administrativos.");
    } finally {
      setLoading(false);
    }
  }, [token, onUnauthorized]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function handleApprove(requestId: string) {
    if (approvePassword.length < 8) {
      setError("A senha inicial deve ter no mínimo 8 caracteres.");
      return;
    }
    setError(null);
    setFeedback(null);
    try {
      await approveAccessRequest(token, requestId, approvePassword);
      setApprovingId(null);
      setApprovePassword("");
      setFeedback("Solicitação aprovada e usuário criado com sucesso.");
      await loadData();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Erro ao aprovar solicitação.");
    }
  }

  async function handleReject(requestId: string) {
    setError(null);
    setFeedback(null);
    try {
      await rejectAccessRequest(token, requestId);
      setFeedback("Solicitação marcada como rejeitada.");
      await loadData();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Erro ao rejeitar solicitação.");
    }
  }

  async function handleCreateUser(e: FormEvent) {
    e.preventDefault();
    if (!newLgpdConsent) {
      setError("É obrigatório confirmar o consentimento LGPD do titular.");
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
      setFeedback("Usuário cadastrado com sucesso.");
      await loadData();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Erro ao cadastrar usuário.");
    } finally {
      setCreatingUser(false);
    }
  }

  return (
    <section className="mx-auto w-full max-w-5xl rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
        <div>
          <h2 className="text-lg font-bold text-white">Administração</h2>
          <p className="text-xs text-slate-400">
            Gerencie solicitações de acesso e usuários da plataforma.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setTab("requests")}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold cursor-pointer ${
              tab === "requests"
                ? "bg-emerald-600 text-white"
                : "border border-slate-700 text-slate-300 hover:bg-slate-800"
            }`}
          >
            Solicitações ({requests.filter((r) => r.status === "pending").length} pendentes)
          </button>
          <button
            type="button"
            onClick={() => setTab("users")}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold cursor-pointer ${
              tab === "users"
                ? "bg-emerald-600 text-white"
                : "border border-slate-700 text-slate-300 hover:bg-slate-800"
            }`}
          >
            Usuários ({users.length})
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
        <p className="text-xs text-slate-400">Carregando...</p>
      ) : tab === "requests" ? (
        requests.length === 0 ? (
          <p className="text-xs text-slate-400">Nenhuma solicitação de acesso registrada.</p>
        ) : (
          <div className="space-y-3">
            {requests.map((req) => (
              <div
                key={req.id}
                className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-2 text-xs"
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
                    {req.status}
                  </span>
                </div>
                <div className="text-slate-400 flex flex-wrap gap-4">
                  {req.organization && <span>Empresa: {req.organization}</span>}
                  {req.phone && <span>Telefone: {req.phone}</span>}
                </div>
                <p className="text-slate-300">{req.interest}</p>

                {editingRequestId === req.id ? (
                  <div className="pt-2 space-y-2 border-t border-slate-800">
                    <div className="grid gap-2 sm:grid-cols-3">
                      <input
                        type="text"
                        value={editReqName}
                        onChange={(e) => setEditReqName(e.target.value)}
                        placeholder="Nome"
                        className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-white"
                      />
                      <input
                        type="text"
                        value={editReqOrg}
                        onChange={(e) => setEditReqOrg(e.target.value)}
                        placeholder="Empresa (opcional)"
                        className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-white"
                      />
                      <input
                        type="text"
                        value={editReqPhone}
                        onChange={(e) => setEditReqPhone(e.target.value)}
                        placeholder="Telefone (opcional)"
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
                            setFeedback("Solicitação atualizada com sucesso.");
                            await loadData();
                          } catch (err: unknown) {
                            setError(
                              err instanceof Error
                                ? err.message
                                : "Erro ao atualizar solicitação.",
                            );
                          }
                        }}
                        className="rounded bg-emerald-600 px-3 py-1 font-semibold text-white hover:bg-emerald-500 cursor-pointer"
                      >
                        Salvar
                      </button>
                      <button
                        type="button"
                        onClick={() => setEditingRequestId(null)}
                        className="rounded border border-slate-700 px-2.5 py-1 text-slate-300 cursor-pointer"
                      >
                        Cancelar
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
                            placeholder="Senha inicial (mín. 8 caracteres)"
                            className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-white"
                          />
                          <button
                            type="button"
                            onClick={() => void handleApprove(req.id)}
                            className="rounded bg-emerald-600 px-3 py-1 font-semibold text-white hover:bg-emerald-500 cursor-pointer"
                          >
                            Confirmar Aprovação
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setApprovingId(null);
                              setApprovePassword("");
                            }}
                            className="rounded border border-slate-700 px-2.5 py-1 text-slate-300 cursor-pointer"
                          >
                            Cancelar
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
                            className="rounded bg-emerald-600 px-3 py-1 font-semibold text-white hover:bg-emerald-500 cursor-pointer"
                          >
                            Aprovar
                          </button>
                          <button
                            type="button"
                            onClick={() => void handleReject(req.id)}
                            className="rounded border border-rose-500/40 px-3 py-1 text-rose-300 hover:bg-rose-500/10 cursor-pointer"
                          >
                            Rejeitar
                          </button>
                        </>
                      ))}

                    <button
                      type="button"
                      onClick={() => {
                        setConfirmDeleteRequestId(null);
                        setEditingRequestId(req.id);
                        setEditReqName(req.name);
                        setEditReqOrg(req.organization ?? "");
                        setEditReqPhone(req.phone ?? "");
                        setEditReqInterest(req.interest);
                      }}
                      className="rounded border border-slate-700 px-2.5 py-1 text-slate-300 hover:bg-slate-800 cursor-pointer"
                    >
                      Editar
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
                              setFeedback("Solicitação excluída.");
                              await loadData();
                            } catch (err: unknown) {
                              setError(
                                err instanceof Error
                                  ? err.message
                                  : "Erro ao excluir solicitação.",
                              );
                            }
                          }}
                          className="rounded bg-rose-600 px-2.5 py-1 font-semibold text-white hover:bg-rose-500 cursor-pointer"
                        >
                          Confirmar
                        </button>
                        <button
                          type="button"
                          onClick={() => setConfirmDeleteRequestId(null)}
                          className="rounded border border-slate-700 px-2.5 py-1 text-slate-300 cursor-pointer"
                        >
                          Cancelar
                        </button>
                      </>
                    ) : (
                      <button
                        type="button"
                        onClick={() => {
                          setEditingRequestId(null);
                          setConfirmDeleteRequestId(req.id);
                        }}
                        className="rounded border border-rose-500/40 px-2.5 py-1 text-rose-300 hover:bg-rose-500/10 cursor-pointer"
                      >
                        Excluir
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
              Usuários cadastrados
            </h3>
            {!showCreateUser && (
              <button
                type="button"
                onClick={() => setShowCreateUser(true)}
                className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500 cursor-pointer"
              >
                + Novo Usuário
              </button>
            )}
          </div>

          {showCreateUser && (
            <div className="relative rounded-xl border border-slate-800 bg-slate-950/60 p-4 pt-8">
              <button
                type="button"
                aria-label="Fechar formulário"
                onClick={() => setShowCreateUser(false)}
                className="absolute top-2.5 right-3 rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-white cursor-pointer"
              >
                ✕
              </button>
              <form
                onSubmit={handleCreateUser}
                autoComplete="off"
                className="grid gap-3 sm:grid-cols-5 items-end text-xs"
              >
              <div>
                <label className="block text-slate-400 mb-1">Nome</label>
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
                <label className="block text-slate-400 mb-1">E-mail</label>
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
                <label className="block text-slate-400 mb-1">Senha</label>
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
                <label className="block text-slate-400 mb-1">Papel</label>
                <select
                  value={newRole}
                  onChange={(e) => setNewRole(e.target.value as "user" | "admin")}
                  className="w-full rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                >
                  <option value="user">Usuário</option>
                  <option value="admin">Admin</option>
                </select>
              </div>
              <button
                type="submit"
                disabled={creatingUser}
                className="rounded bg-emerald-600 px-3 py-1.5 font-semibold text-white hover:bg-emerald-500 disabled:opacity-50 cursor-pointer"
              >
                {creatingUser ? "Salvando..." : "Salvar Usuário"}
              </button>
              <label className="sm:col-span-5 flex items-center gap-2 text-xs text-slate-300 cursor-pointer pt-1">
                <input
                  type="checkbox"
                  checked={newLgpdConsent}
                  onChange={(e) => setNewLgpdConsent(e.target.checked)}
                  className="rounded border-slate-600 bg-slate-950 text-emerald-500 focus:ring-emerald-500"
                />
                <span>Titular ciente e de acordo com a Política de Privacidade (LGPD).</span>
              </label>
              </form>
            </div>
          )}

          <ul className="divide-y divide-slate-800 rounded-xl border border-slate-800 bg-slate-950/60">
            {users.map((u) => (
              <li key={u.id} className="px-4 py-3 text-xs space-y-2">
                {editingUserId === u.id ? (
                  <div className="grid gap-2 sm:grid-cols-5 items-end">
                    <input
                      type="text"
                      value={editUserName}
                      onChange={(e) => setEditUserName(e.target.value)}
                      placeholder="Nome"
                      className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                    />
                    <input
                      type="email"
                      value={editUserEmail}
                      onChange={(e) => setEditUserEmail(e.target.value)}
                      placeholder="E-mail"
                      className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                    />
                    <input
                      type="password"
                      autoComplete="new-password"
                      value={editUserPassword}
                      onChange={(e) => setEditUserPassword(e.target.value)}
                      placeholder="Nova senha (opcional)"
                      className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                    />
                    <select
                      value={editUserRole}
                      onChange={(e) => setEditUserRole(e.target.value as "user" | "admin")}
                      className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                    >
                      <option value="user">Usuário</option>
                      <option value="admin">Admin</option>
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
                            setFeedback("Usuário atualizado com sucesso.");
                            await loadData();
                          } catch (err: unknown) {
                            setError(
                              err instanceof Error ? err.message : "Erro ao atualizar usuário.",
                            );
                          }
                        }}
                        className="rounded bg-emerald-600 px-2.5 py-1.5 font-semibold text-white hover:bg-emerald-500 cursor-pointer"
                      >
                        Salvar
                      </button>
                      <button
                        type="button"
                        onClick={() => setEditingUserId(null)}
                        className="rounded border border-slate-700 px-2.5 py-1.5 text-slate-300 cursor-pointer"
                      >
                        Cancelar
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
                        {u.role}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => {
                          setConfirmDeleteUserId(null);
                          setEditingUserId(u.id);
                          setEditUserName(u.name);
                          setEditUserEmail(u.email);
                          setEditUserRole(u.role === "admin" ? "admin" : "user");
                          setEditUserPassword("");
                        }}
                        className="rounded border border-slate-700 px-2.5 py-1 text-slate-300 hover:bg-slate-800 cursor-pointer"
                      >
                        Editar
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
                                setFeedback("Usuário excluído.");
                                await loadData();
                              } catch (err: unknown) {
                                setError(
                                  err instanceof Error ? err.message : "Erro ao excluir usuário.",
                                );
                              }
                            }}
                            className="rounded bg-rose-600 px-2.5 py-1 font-semibold text-white hover:bg-rose-500 cursor-pointer"
                          >
                            Confirmar
                          </button>
                          <button
                            type="button"
                            onClick={() => setConfirmDeleteUserId(null)}
                            className="rounded border border-slate-700 px-2.5 py-1 text-slate-300 cursor-pointer"
                          >
                            Cancelar
                          </button>
                        </>
                      ) : (
                        <button
                          type="button"
                          onClick={() => {
                            setEditingUserId(null);
                            setConfirmDeleteUserId(u.id);
                          }}
                          className="rounded border border-rose-500/40 px-2.5 py-1 text-rose-300 hover:bg-rose-500/10 cursor-pointer"
                        >
                          Excluir
                        </button>
                      )}
                    </div>
                  </div>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
