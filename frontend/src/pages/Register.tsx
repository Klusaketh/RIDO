import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { errorMessage, fieldErrors } from "../api";
import { useApp } from "../App";
import { Busy, Field } from "../components/ui";
import { AuthShell } from "./Login";

const EMPTY = { name: "", email: "", phone: "+91 ", driver_license: "", address: "", password: "" };

export default function Register() {
  const { register } = useApp();
  const [f, setF] = useState(EMPTY);
  const [errs, setErrs] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const bind = (k: keyof typeof EMPTY) => ({
    value: f[k], onChange: (e: { target: { value: string } }) => setF((p) => ({ ...p, [k]: e.target.value })),
  });

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setErrs({});
    setError(null);
    try {
      await register({ ...f, email: f.email.trim(), address: f.address.trim() || null });
    } catch (err) {
      const fe = fieldErrors(err);
      setErrs(fe);
      if (!Object.keys(fe).length) setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthShell>
      <form className="auth-card" onSubmit={submit}>
        <h2>Create your account</h2>
        {error && <div className="alert alert-error" role="alert">{error}</div>}
        <Field label="Full name" error={errs.name}><input {...bind("name")} autoComplete="name" required minLength={2} autoFocus /></Field>
        <Field label="Email" error={errs.email}><input type="email" {...bind("email")} autoComplete="username" required /></Field>
        <Field label="Phone" error={errs.phone && "Enter a valid phone number, e.g. +91 9876543210"}>
          <input type="tel" {...bind("phone")} autoComplete="tel" required />
        </Field>
        <Field label="Driving licence no." error={errs.driver_license}><input {...bind("driver_license")} required minLength={6} /></Field>
        <Field label="Address (optional)" error={errs.address}><input {...bind("address")} autoComplete="street-address" /></Field>
        <Field label="Password" error={errs.password} hint="At least 8 characters">
          <input type="password" {...bind("password")} autoComplete="new-password" required minLength={8} maxLength={72} />
        </Field>
        <button className="btn btn-primary btn-block" disabled={busy}><Busy on={busy} label="Creating…">Create account</Busy></button>
        <p className="muted">Already have an account? <Link className="link" to="/login">Sign in</Link></p>
      </form>
    </AuthShell>
  );
}
