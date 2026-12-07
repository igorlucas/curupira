import {
  ArrowRightEndOnRectangleIcon,
  GlobeAltIcon,
  PaperAirplaneIcon,
} from "@heroicons/react/24/outline";
import { type FormEvent, useState } from "react";
import { loginUser, submitAccessRequest } from "../../services/apiClient";

interface AuthPanelProps {
  onAuthenticated: (token: string) => void;
}

export function AuthPanel({ onAuthenticated }: AuthPanelProps) {
  const [mode, setMode] = useState<"login" | "request">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [organization, setOrganization] = useState("");
  const [phone, setPhone] = useState("");
  const [interest, setInterest] = useState("");
  const [lgpdConsent, setLgpdConsent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [requestSent, setRequestSent] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (mode === "request") {
        if (!lgpdConsent) {
          setError("É necessário concordar com a Política de Privacidade para solicitar acesso.");
          setSubmitting(false);
          return;
        }
        await submitAccessRequest({
          name,
          email,
          organization: organization.trim() || undefined,
          phone: phone.trim() || undefined,
          interest,
          lgpd_consent: lgpdConsent,
        });
        setRequestSent(true);
        setLgpdConsent(false);
        setName("");
        setOrganization("");
        setPhone("");
        setInterest("");
        return;
      }

      const auth = await loginUser({ email, password });
      onAuthenticated(auth.access_token);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Falha ao processar solicitação.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="w-full max-w-md rounded-2xl border border-emerald-900/50 bg-slate-900/80 p-8 shadow-2xl">
      <div className="mb-6">
        <p className="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-400">
          <GlobeAltIcon className="h-4 w-4" aria-hidden="true" />
          Curupira - Silvicultura Inteligente
        </p>
        <h1 className="mt-3 text-2xl font-bold text-white">
          {mode === "login" ? "Acessar Plataforma" : "Solicitar Acesso"}
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          {mode === "login"
            ? "Entre com suas credenciais para gerenciar propriedades e talhões."
            : "Informe seus dados e interesse de uso. O administrador entrará em contato para liberar suas credenciais."}
        </p>
      </div>

      {mode === "request" && requestSent ? (
        <div className="space-y-4">
          <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-4 text-sm text-emerald-200">
            Solicitação enviada! O administrador entrará em contato para liberar suas credenciais de
            acesso.
          </div>
          <button
            type="button"
            onClick={() => {
              setRequestSent(false);
              setMode("login");
            }}
            className="w-full rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-500 cursor-pointer"
          >
            Voltar para o login
          </button>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "request" && (
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Nome completo</label>
              <input
                type="text"
                required
                minLength={2}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Ex.: Igor Silva"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
              />
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">E-mail</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="voce@empresa.com.br"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
            />
          </div>

          {mode === "login" ? (
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Senha</label>
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Mínimo 8 caracteres"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
              />
            </div>
          ) : (
            <>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Empresa (opcional)
                </label>
                <input
                  type="text"
                  maxLength={180}
                  value={organization}
                  onChange={(e) => setOrganization(e.target.value)}
                  placeholder="Ex.: Fazenda Cassol"
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Telefone / WhatsApp (opcional)
                </label>
                <input
                  type="tel"
                  maxLength={40}
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="Ex.: (69) 99999-9999"
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Interesse de uso
                </label>
                <textarea
                  required
                  minLength={5}
                  maxLength={1000}
                  rows={3}
                  value={interest}
                  onChange={(e) => setInterest(e.target.value)}
                  placeholder="Conte brevemente sobre sua área florestal e como pretende usar o Curupira."
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                />
              </div>
              <label className="flex items-start gap-2 text-xs text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={lgpdConsent}
                  onChange={(e) => setLgpdConsent(e.target.checked)}
                  className="mt-0.5 rounded border-slate-600 bg-slate-950 text-emerald-500 focus:ring-emerald-500"
                />
                <span>
                  Concordo com a Política de Privacidade e tratamento dos meus dados conforme a{" "}
                  <strong>LGPD</strong>.
                </span>
              </label>
            </>
          )}

          {error && (
            <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-2.5 text-xs text-rose-300">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-500 disabled:opacity-50 cursor-pointer"
          >
            {mode === "login" ? (
              <ArrowRightEndOnRectangleIcon className="h-4 w-4" aria-hidden="true" />
            ) : (
              <PaperAirplaneIcon className="h-4 w-4" aria-hidden="true" />
            )}
            {submitting
              ? "Enviando..."
              : mode === "login"
                ? "Entrar"
                : "Enviar Solicitação"}
          </button>
        </form>
      )}

      <div className="mt-5 text-center text-xs text-slate-400">
        {mode === "login" ? (
          <>
            Não tem acesso?{" "}
            <button
              type="button"
              onClick={() => {
                setError(null);
                setRequestSent(false);
                setMode("request");
              }}
              className="font-semibold text-emerald-400 hover:underline cursor-pointer"
            >
              Solicitar acesso
            </button>
          </>
        ) : (
          <>
            Já possui credenciais?{" "}
            <button
              type="button"
              onClick={() => {
                setError(null);
                setMode("login");
              }}
              className="font-semibold text-emerald-400 hover:underline cursor-pointer"
            >
              Fazer login
            </button>
          </>
        )}
      </div>
    </div>
  );
}
