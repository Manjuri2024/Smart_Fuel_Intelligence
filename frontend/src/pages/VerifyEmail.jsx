import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { CheckCircle2, AlertCircle, Loader2 } from "lucide-react";
import { verifyEmail } from "../services/authService.js";
import { getErrorMessage } from "../services/client.js";

export default function VerifyEmail() {
  const [params] = useSearchParams();
  const token = params.get("token") || "";

  const [status, setStatus] = useState(token ? "loading" : "error");
  const [message, setMessage] = useState(
    token ? "" : "The verification token is missing. Please open the link from your email."
  );

  // Prevent duplicate verification requests during React Strict Mode checks.
  const requestStarted = useRef(false);

  useEffect(() => {
    if (!token || requestStarted.current) return;

    requestStarted.current = true;

    verifyEmail(token)
      .then((data) => {
        setMessage(data.message || "Your email has been verified successfully.");
        setStatus("success");
      })
      .catch((error) => {
        setMessage(getErrorMessage(error));
        setStatus("error");
      });
  }, [token]);

  return (
    <div className="py-4 text-center">
      {status === "loading" && (
        <>
          <Loader2 className="mx-auto h-10 w-10 animate-spin text-forest" />
          <h1 className="mt-4 text-2xl font-extrabold">Verifying your email</h1>
          <p className="mt-2 text-sm text-sage">
            Please wait while we verify your email address.
          </p>
        </>
      )}

      {status === "success" && (
        <>
          <CheckCircle2 className="mx-auto h-10 w-10 text-forest" />
          <h1 className="mt-4 text-2xl font-extrabold">Email verified!</h1>
          <p className="mt-3 text-sm text-sage" role="status">
            {message}
          </p>
          <Link to="/login" className="btn-primary mt-5 block w-full">
            Go to Sign In
          </Link>
        </>
      )}

      {status === "error" && (
        <>
          <AlertCircle className="mx-auto h-10 w-10 text-red-500" />
          <h1 className="mt-4 text-2xl font-extrabold">Verification failed</h1>
          <p className="mt-3 text-sm text-sage" role="alert">
            {message}
          </p>
          <Link to="/login" className="btn-primary mt-5 block w-full">
            Go to Sign In
          </Link>
          <p className="mt-4 text-sm">
            Need another account?{" "}
            <Link to="/signup" className="font-semibold text-forest underline">
              Sign up again
            </Link>
          </p>
        </>
      )}
    </div>
  );
}