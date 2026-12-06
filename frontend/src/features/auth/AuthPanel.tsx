import { type FormEvent, useState } from "react";
import { loginUser, registerUser } from "../../services/apiClient";

interface AuthPanelProps {
  onAuthenticated: (token: string) => void;
}

export function AuthPanel({ onAuthenticated }: AuthPanelProps) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [lgpdConsent, setLgpdConsent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (mode === "register") {
        await registerUser({ name, email, password, lgpd_consent: lgpdConsent });
      }
      const tokenRes = await loginUser({ email, password });
      onAuthenticated(tokenRes.access_token);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Falha na autenticação.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="max-w-md w-full rounded-2xl border border-emerald-800/60 bg-slate-900/90 p-8 shadow-xl">
      <span className="inline-flex items-center rounded-full bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-300 ring-1 ring-emerald-500/30">
        Curupira • Silvicultura Inteligente
      </span>
      <h1 className="mt-4 text-2xl font-bold text-white">
        {mode === "login" ? "Acessar Plataforma" : "Criar Conta"}
      </h1>
      <p className="mt-1 text-sm text-slate-400">
        {mode === "login"
          ? "Entre com suas credenciais para gerenciar propriedades e talhões."
          : "Cadastre-se com aceite explícito da política de privacidade (LGPD)."}
      </p>

      <form onSubmit={handleSubmit} className="mt-6 space-y-4">
        {mode === "register" && (
          <div>
            <label htmlFor="auth-name" className="block text-xs font-medium text-slate-300">
              Nome completo
            </label>
            <input
              id="auth-name"
              type="text"
              required
              minLength={2}
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
              placeholder="Ex.: Igor Silva"
            />
          </div>
        )}

        <div>
          <label htmlFor="auth-email" className="block text-xs font-medium text-slate-300">
            E-mail
          </label>
          <input
            id="auth-email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
            placeholder="gestor@propriedade.com"
          />
        </div>

        <div>
          <label htmlFor="auth-password" className="block text-xs font-medium text-slate-300">
            Senha
          </label>
          <input
            id="auth-password"
            type="password"
            required
            minLength={8}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
            placeholder="Mínimo 8 caracteres"
          />
        </div>

        {mode === "register" && (
          <label className="flex items-start gap-2 text-xs text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={lgpdConsent}
              onChange={(e) => setLgpdConsent(e.target.checked)}
              className="mt-0.5 rounded border-slate-700 bg-slate-950 text-emerald-500"
            />
            <span>
              Concordo com a Política de Privacidade e tratamento dos meus dados conforme a{" "}
              <strong>LGPD</strong>.
            </span>
          </label>
        )}

        {error && (
          <p className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-500 disabled:opacity-50 transition-colors cursor-pointer"
        >
          {loading ? "Processando..." : mode === "login" ? "Entrar" : "Cadastrar e Entrar"}
        </button>
      </form>

      <div className="mt-5 text-center text-xs text-slate-400">
        {mode === "login" ? (
          <>
            Não tem conta?{" "}
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError(null);
              }}
              className="font-semibold text-emerald-400 hover:underline cursor-pointer"
            >
              Criar conta
            </button>
          </>
        ) : (
          <>
            Já possui conta?{" "}
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
              }}
              className="font-semibold text-emerald-400 hover:underline cursor-pointer"
            >
              Fazer login
            </button>
          </>
        )}
      </div>
    </section>
  );
}
