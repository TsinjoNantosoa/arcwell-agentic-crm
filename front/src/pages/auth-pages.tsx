import { zodResolver } from "@hookform/resolvers/zod";
import {
  ArrowRight,
  Eye,
  EyeOff,
  LockKeyhole,
  ShieldCheck,
  Sparkles,
  Workflow,
  Zap,
} from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Navigate, useNavigate } from "react-router-dom";
import { z } from "zod";
import { useApp } from "../app/app-context";
import { Button, Input } from "../components/ui";

const loginSchema = z.object({
  email: z.email("Enter a valid work email"),
  password: z.string().min(6, "Password must contain at least 6 characters"),
  remember: z.boolean(),
});
type LoginForm = z.infer<typeof loginSchema>;

export function LoginPage() {
  const { user, login } = useApp();
  const navigate = useNavigate();
  const [show, setShow] = useState(false);
  const [serverError, setServerError] = useState("");
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: "manager@arcwell.demo",
      password: "demo123",
      remember: true,
    },
  });
  if (user) return <Navigate to="/dashboard" replace />;
  const submit = async (data: LoginForm) => {
    try {
      setServerError("");
      await login(data.email, data.password);
      navigate("/dashboard");
    } catch {
      setServerError("Unable to sign in. Please try again.");
    }
  };
  return (
    <main className="login-page">
      <section className="login-showcase">
        <div className="login-brand">
          <span>
            <Zap />
          </span>
          <strong>arcwell</strong>
        </div>
        <div className="login-copy">
          <span className="eyebrow light">
            REVENUE INTELLIGENCE, CONTROLLED
          </span>
          <h1>
            Turn every customer signal into the <em>right next move.</em>
          </h1>
          <p>
            One trusted workspace for CRM context, AI recommendations, human
            approvals, and automation observability.
          </p>
          <div className="login-features">
            <div>
              <Sparkles />
              <span>
                <strong>AI that works in context</strong>
                <small>
                  Recommendations grounded in your CRM and policies.
                </small>
              </span>
            </div>
            <div>
              <ShieldCheck />
              <span>
                <strong>Humans stay in control</strong>
                <small>
                  Sensitive actions always require explicit approval.
                </small>
              </span>
            </div>
            <div>
              <Workflow />
              <span>
                <strong>Every action, fully traceable</strong>
                <small>Monitor workflows from event to audited outcome.</small>
              </span>
            </div>
          </div>
        </div>
        <div className="login-proof">
          <div className="proof-avatars">
            <i>AM</i>
            <i>SJ</i>
            <i>JC</i>
          </div>
          <span>
            <strong>Trusted workflow</strong>
            <small>Built for modern revenue teams</small>
          </span>
        </div>
      </section>
      <section className="login-panel">
        <div className="login-form-wrap">
          <div className="login-mobile-brand">
            <Zap />
            <strong>arcwell</strong>
          </div>
          <span className="login-icon">
            <LockKeyhole />
          </span>
          <h2>Welcome back</h2>
          <p>Sign in to your revenue intelligence workspace.</p>
          <form onSubmit={handleSubmit(submit)} noValidate>
            <label>
              Work email
              <Input type="email" autoComplete="email" {...register("email")} />
              {errors.email && (
                <small className="field-error">{errors.email.message}</small>
              )}
            </label>
            <label>
              Password
              <div className="password-field">
                <Input
                  type={show ? "text" : "password"}
                  autoComplete="current-password"
                  {...register("password")}
                />
                <button
                  type="button"
                  onClick={() => setShow(!show)}
                  aria-label={show ? "Hide password" : "Show password"}
                >
                  {show ? <EyeOff /> : <Eye />}
                </button>
              </div>
              {errors.password && (
                <small className="field-error">{errors.password.message}</small>
              )}
            </label>
            <div className="form-row">
              <label className="checkbox">
                <input type="checkbox" {...register("remember")} />
                <span />
                Remember me
              </label>
              <button type="button" className="text-button">
                Forgot password?
              </button>
            </div>
            {serverError && <div className="form-error">{serverError}</div>}
            <Button type="submit" loading={isSubmitting}>
              Sign in to Arcwell
              <ArrowRight />
            </Button>
          </form>
          <div className="demo-hint">
            <span>DEMO ACCESS</span>
            <p>
              Credentials are pre-filled. Any valid email and 6+ character
              password works.
            </p>
          </div>
          <footer>
            Demo workspace · Production authentication is enforced by the future
            backend security layer.
          </footer>
        </div>
      </section>
    </main>
  );
}

export function UnauthorizedPage() {
  return (
    <div className="status-page">
      <span>403</span>
      <h1>Access restricted</h1>
      <p>Your current role does not have permission to view this workspace.</p>
      <Button onClick={() => history.back()}>Go back</Button>
    </div>
  );
}
export function NotFoundPage() {
  return (
    <div className="status-page">
      <span>404</span>
      <h1>That page slipped away</h1>
      <p>The page you’re looking for doesn’t exist or was moved.</p>
      <Button onClick={() => location.assign("/dashboard")}>
        Back to dashboard
      </Button>
    </div>
  );
}
