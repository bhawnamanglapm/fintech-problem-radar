// Session boundary: the sign-in cookie is httpOnly, so the frontend's one duty here is wiping the
// react-query cache, so one account's data never renders for the next.
import { queryClient } from "./queryClient";
import { apiPost } from "./api";

// Call after every successful sign-in.
export function beginSession(): void {
  queryClient.clear();
}

// Call from every sign-out control; ends the session on the server, then reloads on `redirectTo`.
export async function endSession(redirectTo: string = "/"): Promise<void> {
  try {
    await apiPost("/auth/logout");
  } catch {
    // Already signed out, or the server is down: the page reload below still leaves a clean state.
  } finally {
    queryClient.clear();
    window.location.assign(redirectTo);
  }
}
