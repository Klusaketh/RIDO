import { motion } from "framer-motion";
import { FormEvent, ReactNode, useState } from "react";
import { Link } from "react-router-dom";
import { errorMessage } from "../api";
import { useApp } from "../App";
import { Busy, EASE, Field, Logo, RoadScene } from "../components/ui";

export default function Login() {
  const { login } = useApp();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(email.trim(), password);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthShell>
      <form className="auth-card" onSubmit={submit}>
        <h2>Sign in</h2>
        {error && <div className="alert alert-error" role="alert">{error}</div>}
        <Field label="Email"><input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="username" required autoFocus /></Field>
        <Field label="Password"><input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required /></Field>
        <button className="btn btn-primary btn-block" disabled={busy}><Busy on={busy} label="Signing in…">Sign in</Busy></button>
        <p className="muted">New customer? <Link className="link" to="/register">Create an account</Link></p>
      </form>
    </AuthShell>
  );
}

/** Sign-in and sign-up share the night-highway scene. */
export function AuthShell({ children }: { children: ReactNode }) {
  return (
    <div className="auth">
      <section className="auth-scene">
        <RoadScene />
        <div className="brand"><Logo size={46} /><div><div className="brand-name">RIDO</div><div className="brand-sub">Vehicle rentals</div></div></div>
        <motion.div className="auth-pitch" initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7, ease: EASE }}>
          <h1>The road is open. Pick your ride.</h1>
          <p>Cars, bikes and scooters by the day. You see what's really free, and the full price before you book.</p>
        </motion.div>
      </section>
      <main className="auth-form">{children}</main>
    </div>
  );
}
