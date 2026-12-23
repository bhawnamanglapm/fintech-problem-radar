import { useCallback, useEffect, useMemo, useState } from "react";
import { ApiError, apiGet } from "@/lib/api";
import { AuthContext, SIGNED_OUT, useAuth } from "@/lib/auth";
import type { AuthSession, AuthValue } from "@/lib/auth";
import { endSession } from "@/lib/session";

// Loads who is signed in once, and again whenever a page calls refresh().
export default function AuthProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<AuthSession | null>(null);

  const refresh = useCallback(async () => {
    // While the backend is still starting, the request fails outright: try again for a little while.
    for (let attempt = 0; ; attempt++) {
      try {
        const s = await apiGet<AuthSession>("/auth/session");
        setSession(s);
        return s;
      } catch (e) {
        if (e instanceof ApiError || attempt >= 8) {
          setSession(SIGNED_OUT);
          return SIGNED_OUT;
        }
        await new Promise((r) => setTimeout(r, 1500));
      }
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const value = useMemo<AuthValue>(
    () => ({
      isLoaded: session !== null,
      isSignedIn: !!session?.signed_in,
      email: session?.email ?? null,
      googleEnabled: !!session?.google_enabled,
      refresh,
      signOut: (redirectTo = "/") => endSession(redirectTo),
    }),
    [session, refresh],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// Shows its children only once the session is known and matches `when`.
export function Show({ when, children }: { when: "signed-in" | "signed-out"; children: React.ReactNode }) {
  const { isLoaded, isSignedIn } = useAuth();
  if (!isLoaded || isSignedIn !== (when === "signed-in")) return null;
  return <>{children}</>;
}
