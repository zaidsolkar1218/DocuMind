import { ArrowRight, Check, Eye, EyeOff, ShieldCheck, Sparkles } from "lucide-react";
import { FormEvent, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import { Brand } from "../components/Brand";
import { useAuth } from "../contexts/AuthContext";

export function AuthPage() {
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      if (mode === "login") await login(email, password);
      else await register(name, email, password);
      navigate(params.get("next") || "/dashboard", { replace: true });
    } catch (submissionError) {
      setError(submissionError instanceof Error ? submissionError.message : "Unable to complete authentication.");
    } finally { setSubmitting(false); }
  }

  return <div className="auth-page"><div className="auth-panel"><Link to="/" className="auth-brand"><Brand /></Link><div className="auth-copy"><div className="auth-kicker"><Sparkles size={14} /> Private intelligence, thoughtfully made.</div><h1>{mode === "login" ? "Welcome back." : "Start thinking with your documents."}</h1><p>{mode === "login" ? "Pick up your research exactly where you left it." : "Create a private workspace for the information that matters."}</p></div><form className="auth-form" onSubmit={submit}>{mode === "register" && <label>Full name<input value={name} onChange={(event) => setName(event.target.value)} placeholder="Jordan Davis" required /></label>}<label>Email address<input type="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@example.com" required /></label><label>Password<div className="password-field"><input type={showPassword ? "text" : "password"} value={password} onChange={(event) => setPassword(event.target.value)} placeholder="At least 8 characters" minLength={8} required /><button type="button" onClick={() => setShowPassword((current) => !current)} aria-label={showPassword ? "Hide password" : "Show password"}>{showPassword ? <EyeOff size={16} /> : <Eye size={16} />}</button></div></label>{error && <div className="auth-error" role="alert">{error}</div>}<button className="button auth-submit" disabled={submitting}>{submitting ? "Working…" : mode === "login" ? "Sign in" : "Create workspace"}<ArrowRight size={16} /></button></form><div className="auth-switch">{mode === "login" ? "New to DocuMind?" : "Already have a workspace?"}<button type="button" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>{mode === "login" ? "Create an account" : "Sign in"}</button></div><div className="auth-trust"><ShieldCheck size={15} /><span>Your password is hashed. Sessions use protected refresh cookies.</span></div></div><div className="auth-aside"><div className="auth-aside__orb" /><div className="auth-aside__content"><div className="auth-quote">“The value of a document is not just what it says. It is what it lets you see next.”</div><div className="auth-quote__meta"><span className="quote-line" />DocuMind research workspace</div><div className="auth-checks"><span><Check size={14} />Grounded answers</span><span><Check size={14} />Source-linked insights</span><span><Check size={14} />Private by design</span></div></div></div></div>;
}

