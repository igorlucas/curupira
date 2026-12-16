import {
  ArrowRightEndOnRectangleIcon,
  GlobeAltIcon,
  PaperAirplaneIcon,
} from "@heroicons/react/24/outline";
import { type FormEvent, useState } from "react";
import { loginUser, submitAccessRequest } from "../../services/apiClient";
import { useI18n } from "../../i18n/I18nContext";

interface AuthPanelProps {
  onAuthenticated: (token: string) => void;
}

export function AuthPanel({ onAuthenticated }: AuthPanelProps) {
  const { localize: l } = useI18n();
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
          setError(
            l(
              "É necessário concordar com a Política de Privacidade para solicitar acesso.",
              "You must agree to the Privacy Policy to request access.",
            ),
          );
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
      setError(
        err instanceof Error
          ? err.message
          : l("Falha ao processar solicitação.", "Failed to process the request."),
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="w-full max-w-md rounded-2xl border border-emerald-900/50 bg-slate-900/80 p-8 shadow-2xl">
      <div className="mb-6">
        <p className="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-400">
          <GlobeAltIcon className="h-4 w-4" aria-hidden="true" />
          {l("Silvicultura Inteligente", "Intelligent Forestry")}
        </p>
        <h1 className="mt-3 text-2xl font-bold text-white">
          {mode === "login" ? l("Acessar Plataforma", "Sign in") : l("Solicitar Acesso", "Request access")}
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          {mode === "login"
            ? l(
                "Entre com suas credenciais para gerenciar propriedades e talhões.",
                "Sign in to manage your properties and plots.",
              )
            : l(
                "Informe seus dados e interesse de uso. O administrador entrará em contato para liberar suas credenciais.",
                "Provide your details and intended use. An administrator will contact you to provide access.",
              )}
        </p>
      </div>

      {mode === "request" && requestSent ? (
        <div className="space-y-4">
          <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-4 text-sm text-emerald-200">
            {l(
              "Solicitação enviada! O administrador entrará em contato para liberar suas credenciais de acesso.",
              "Request sent! An administrator will contact you to provide your access credentials.",
            )}
          </div>
          <button
            type="button"
            onClick={() => {
              setRequestSent(false);
              setMode("login");
            }}
            className="w-full rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-500 cursor-pointer"
          >
            {l("Voltar para o login", "Back to sign in")}
          </button>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "request" && (
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                {l("Nome completo", "Full name")}
              </label>
              <input
                type="text"
                required
                minLength={2}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder={l("Ex.: Igor Silva", "e.g. Alex Smith")}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
              />
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              {l("E-mail", "Email")}
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder={l("voce@empresa.com.br", "you@company.com")}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
            />
          </div>

          {mode === "login" ? (
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                {l("Senha", "Password")}
              </label>
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={l("Mínimo 8 caracteres", "At least 8 characters")}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
              />
            </div>
          ) : (
            <>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  {l("Empresa (opcional)", "Organization (optional)")}
                </label>
                <input
                  type="text"
                  maxLength={180}
                  value={organization}
                  onChange={(e) => setOrganization(e.target.value)}
                  placeholder={l("Ex.: Fazenda Cassol", "e.g. Example Forest")}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  {l("Telefone / WhatsApp (opcional)", "Phone / WhatsApp (optional)")}
                </label>
                <input
                  type="tel"
                  maxLength={40}
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder={l("Ex.: (69) 99999-9999", "e.g. +1 555 123 4567")}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  {l("Interesse de uso", "Intended use")}
                </label>
                <textarea
                  required
                  minLength={5}
                  maxLength={1000}
                  rows={3}
                  value={interest}
                  onChange={(e) => setInterest(e.target.value)}
                  placeholder={l(
                    "Conte brevemente sobre sua área florestal e como pretende usar a plataforma.",
                    "Briefly describe your forest area and how you plan to use the platform.",
                  )}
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
                  {l(
                    "Concordo com a Política de Privacidade e tratamento dos meus dados conforme a",
                    "I agree to the Privacy Policy and the processing of my data under the",
                  )}{" "}
                  <strong>{l("LGPD", "Brazilian General Data Protection Law")}</strong>.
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
              ? l("Enviando...", "Sending...")
              : mode === "login"
                ? l("Entrar", "Sign in")
                : l("Enviar Solicitação", "Submit request")}
          </button>
        </form>
      )}

      <div className="mt-5 text-center text-xs text-slate-400">
        {mode === "login" ? (
          <>
            {l("Não tem acesso?", "Don't have access?")}{" "}
            <button
              type="button"
              onClick={() => {
                setError(null);
                setRequestSent(false);
                setMode("request");
              }}
              className="font-semibold text-emerald-400 hover:underline cursor-pointer"
            >
              {l("Solicitar acesso", "Request access")}
            </button>
          </>
        ) : (
          <>
            {l("Já possui credenciais?", "Already have an account?")}{" "}
            <button
              type="button"
              onClick={() => {
                setError(null);
                setMode("login");
              }}
              className="font-semibold text-emerald-400 hover:underline cursor-pointer"
            >
              {l("Fazer login", "Sign in")}
            </button>
          </>
        )}
      </div>
    </div>
  );
}
