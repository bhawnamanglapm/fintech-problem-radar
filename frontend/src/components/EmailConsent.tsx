import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { apiPut } from "@/lib/api";
import { errorDetail } from "@/lib/auth";
import { useMe } from "@/lib/hooks";
import type { Me } from "@/lib/types";
import { track } from "@/lib/analytics";

/** The first screen after sign-up asks once about the daily email (F9.1b). The box starts unticked; the
 * wording comes from the server, which records it with the choice. Shown until the person answers. */
export function EmailConsentPrompt() {
  const me = useMe();
  const qc = useQueryClient();
  const [agree, setAgree] = useState(false);
  const save = useMutation({
    mutationFn: (m: Me) =>
      apiPut<Me>("/me/prefs", {
        ...m.prefs,
        email_on: agree,
        consent_version: agree ? m.consent_version : null,
        consent_source: "first screen",
      }),
    onSuccess: (data) => {
      qc.setQueryData(["me"], data);
      track("preferences_saved");
      toast.success(agree ? "Done. The daily email starts with the next send, at 03:30 UTC." : "No email. You can turn it on from your account page.");
    },
    onError: (e) => toast.error(errorDetail(e, "Could not save your choice")),
  });
  const m = me.data;
  if (!m || m.email_consent) return null;
  return (
    <section className="mt-6 rounded-lg border border-emerald-500/30 bg-emerald-500/5 p-5" aria-labelledby="consent-title" data-testid="email-consent-prompt">
      <h2 id="consent-title" className="font-heading text-lg font-semibold text-slate-100">Want the daily email?</h2>
      <label className="mt-3 flex items-start gap-3">
        <Checkbox checked={agree} onCheckedChange={(v: boolean) => setAgree(!!v)} className="mt-0.5" data-testid="email-consent-checkbox" />
        <span className="text-sm text-slate-200">{m.consent_text}</span>
      </label>
      <p className="mt-2 text-xs text-slate-400">Leave the box empty if you don't want it. You can change this any time on your account page.</p>
      <Button className="mt-4" onClick={() => save.mutate(m)} disabled={save.isPending} data-testid="email-consent-save-button">
        {save.isPending && <Loader2 className="size-4 animate-spin" />} Save my choice
      </Button>
    </section>
  );
}
