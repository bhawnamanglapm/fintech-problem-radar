// The app's own sign-in (F1.6). The session is an httpOnly cookie the browser sends with every
// same-origin /api request, so the frontend never sees a token: it only asks who is signed in.
import { createContext, useContext } from "react";
import { endSession } from "./session";

// Mirrors AuthSession in backend/models/schemas.py.
export interface AuthSession {
  signed_in: boolean;
  email: string | null;
  google_enabled: boolean;
}

export interface AuthValue {
  isLoaded: boolean;
  isSignedIn: boolean;
  email: string | null;
  googleEnabled: boolean;
  // Asks the backend again, e.g. right after a sign-in sets the cookie.
  refresh: () => Promise<AuthSession>;
  signOut: (redirectTo?: string) => Promise<void>;
}

export const SIGNED_OUT: AuthSession = { signed_in: false, email: null, google_enabled: false };

export const AuthContext = createContext<AuthValue>({
  isLoaded: false,
  isSignedIn: false,
  email: null,
  googleEnabled: false,
  refresh: async () => SIGNED_OUT,
  signOut: (redirectTo = "/") => endSession(redirectTo),
});

export function useAuth(): AuthValue {
  return useContext(AuthContext);
}

// FastAPI sends {detail: "..."} for errors it raises on purpose; show that text when there is one.
export function errorDetail(error: unknown, fallback: string): string {
  const body = (error as { body?: { detail?: unknown } } | null)?.body;
  return typeof body?.detail === "string" ? body.detail : fallback;
}
