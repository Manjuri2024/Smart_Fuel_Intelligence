
import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowRight, Mail } from "lucide-react";
import { useAuth } from "../components/AuthContext.jsx";
import PasswordField, { GoogleMark } from "../components/PasswordField.jsx";
import { ErrorBox, Field } from "../components/ui.jsx";
import { getErrorMessage } from "../services/client.js";
import {
  googleLoginUrl,
  resendVerification,
} from "../services/authService.js";

export const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export const GOOGLE_ERRORS = {
  google_not_configured: "Google sign-in is not set up on this server yet. Use your email and password, or ask the administrator to add the Google credentials (see the README).",
  google_cancelled: "Google sign-in was cancelled. You can try again or use your email and password.",
  google_failed: "Google sign-in failed. Please try again.",
  google_email_exists: "An account with this email already exists. Please sign in with your email and password.",
  account_disabled: "This account has been disabled. Please contact the administrator.",
  registration_closed: "New registrations are currently closed.",
};

export default function Login() {
  const { signIn, continueAsGuest, notice, bootError } = useAuth();

  const navigate = useNavigate();
  const location = useLocation();
  const [params] = useSearchParams();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(false);

  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState("");
  const [busy, setBusy] = useState(false);

  // Resend verification states
  const [resendBusy, setResendBusy] = useState(false);
  const [resendMessage, setResendMessage] = useState("");
  const [resendError, setResendError] = useState("");
  const [resendCooldown, setResendCooldown] = useState(0);

  const urlError = GOOGLE_ERRORS[params.get("error")] || "";

  // Cooldown countdown
  useEffect(() => {
    if (resendCooldown <= 0) return;

    const timer = setTimeout(() => {
      setResendCooldown((current) => Math.max(0, current - 1));
    }, 1000);

    return () => clearTimeout(timer);
  }, [resendCooldown]);

  const submit = async (e) => {
    e.preventDefault();

    setApiError("");
    setResendMessage("");
    setResendError("");

    const v = {};

    if (!email.trim()) {
      v.email = "Email is required.";
    } else if (!EMAIL_RE.test(email.trim())) {
      v.email = "Enter a valid email address.";
    }

    if (!password) {
      v.password = "Password is required.";
    }

    setErrors(v);

    if (Object.keys(v).length) return;

    setBusy(true);

    try {
      await signIn(email.trim(), password, remember);
      navigate(location.state?.from || "/dashboard", {
        replace: true,
      });
    } catch (err) {
      setApiError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleResendVerification = async () => {
    setResendMessage("");
    setResendError("");

    const normalizedEmail = email.trim();

    if (!normalizedEmail) {
      setResendError("Please enter your email address first.");
      return;
    }

    if (!EMAIL_RE.test(normalizedEmail)) {
      setResendError("Please enter a valid email address.");
      return;
    }

    if (resendCooldown > 0) return;

    setResendBusy(true);

    try {
      const response = await resendVerification(normalizedEmail);

      setResendMessage(
        response.message ||
          "If an unverified account exists for that email, a verification link will be sent shortly."
      );

      setResendCooldown(60);
    } catch (err) {
      setResendError(getErrorMessage(err));
    } finally {
      setResendBusy(false);
    }
  };

  const guest = () => {
    continueAsGuest();
    navigate("/", { replace: true });
  };

  return (
    <div>
      <h1 className="text-2xl font-extrabold">Welcome Back!</h1>

      <p className="mt-1 text-sm text-sage">
        Sign in to manage your vehicle expenses.
      </p>

      <div className="mt-4 space-y-3">
        <ErrorBox message={urlError || notice || bootError} />
      </div>

      <form onSubmit={submit} noValidate className="mt-4 space-y-4">
        <Field
          label="Email address"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          error={errors.email}
          placeholder="you@example.com"
        />

        <PasswordField
          label="Password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={errors.password}
        />

        <div className="flex items-center justify-between text-sm">
          <label className="flex cursor-pointer items-center gap-2">
            <input
              type="checkbox"
              className="h-4 w-4 accent-[#545E56]"
              checked={remember}
              onChange={(e) => setRemember(e.target.checked)}
            />
            Remember me
          </label>

          <Link
            to="/forgot-password"
            className="font-semibold text-forest underline"
          >
            Forgot password?
          </Link>
        </div>

        <ErrorBox message={apiError} />

        <button className="btn-primary w-full" disabled={busy}>
          {busy ? (
            "Signing in..."
          ) : (
            <>
              Sign In <ArrowRight className="h-4 w-4" />
            </>
          )}
        </button>
      </form>

      {/* Resend verification email */}
      <div className="mt-5 rounded-xl border border-line p-4">
        <div className="flex items-center gap-2">
          <Mail className="h-5 w-5 text-forest" />

          <h3 className="text-sm font-bold">
            Haven't verified your email?
          </h3>
        </div>

        <p className="mt-2 text-xs text-sage">
          Enter your registered email address above and request a new
          verification link.
        </p>

        <button
          type="button"
          onClick={handleResendVerification}
          disabled={resendBusy || resendCooldown > 0}
          className="mt-3 w-full rounded-lg border border-forest px-4 py-2 text-sm font-semibold text-forest transition hover:bg-forest hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
        >
          {resendBusy
            ? "Sending..."
            : resendCooldown > 0
              ? `Try again in ${resendCooldown}s`
              : "Resend verification email"}
        </button>

        {resendMessage && (
          <p className="mt-3 text-sm text-green-700" role="status">
            {resendMessage}
          </p>
        )}

        {resendError && (
          <p className="mt-3 text-sm text-red-600" role="alert">
            {resendError}
          </p>
        )}
      </div>

      <div className="my-5 flex items-center gap-3 text-xs text-sage">
        <span className="h-px flex-1 bg-line" />
        or
        <span className="h-px flex-1 bg-line" />
      </div>

      <div className="space-y-3">
        <a href={googleLoginUrl} className="btn-outline w-full">
          <GoogleMark /> Sign in with Google
        </a>

        <button
          type="button"
          onClick={guest}
          className="btn-outline w-full"
        >
          Continue as Guest
        </button>
      </div>

      <p className="mt-5 text-center text-sm text-sage">
        New to FuelWise?{" "}
        <Link
          to="/signup"
          className="font-semibold text-forest underline"
        >
          Create Account
        </Link>
      </p>
    </div>
  );
}
