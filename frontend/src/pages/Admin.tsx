import { Link, Navigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Mail } from "lucide-react";
import { toast } from "sonner";
import { Button, buttonVariants } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { PageShell } from "@/components/Layout";
import { MonoLabel } from "@/components/Radar";
import { RunSweepButton, useSweeps } from "@/components/RunSweep";
import { ApiError, apiGet, apiPatch, apiPost } from "@/lib/api";
import { useMe } from "@/lib/hooks";
import type { AdminUsers, EmailReport } from "@/lib/types";

const fmt = (iso: string | null) => (iso ? new Date(iso).toLocaleString() : "—");

export default function Admin() {
  const me = useMe();
  const qc = useQueryClient();
  const isAdmin = me.data?.role === "admin";
  const sweeps = useSweeps();
  const users = useQuery({ queryKey: ["admin-users"], queryFn: () => apiGet<AdminUsers>("/users"), enabled: isAdmin });
  const email = useQuery({ queryKey: ["admin-email-runs"], queryFn: () => apiGet<EmailReport>("/admin/email-runs"), enabled: isAdmin });
  const setRole = useMutation({
    mutationFn: ({ id, role }: { id: string; role: string }) => apiPatch(`/users/${id}/role`, { role }),
    onSuccess: () => {
      toast.success("Role updated");
      qc.invalidateQueries({ queryKey: ["admin-users"] });
    },
    onError: (e) => toast.error(e instanceof ApiError && e.status === 409 ? "Keep at least one admin" : "Could not change the role"),
  });
  const testDigest = useMutation({
    mutationFn: () => apiPost<{ sent: boolean; to: string }>("/admin/digest-test"),
    onSuccess: (r) => (r.sent ? toast.success(`Test email sent to ${r.to}`) : toast.info("Your account has no email address to send to")),
    onError: (e) => toast.error(e instanceof ApiError && e.status === 429 ? "Wait a minute before another test" : "Could not send the test email"),
  });

  if (me.data && !isAdmin) return <Navigate to="/" replace />;

  return (
    <PageShell>
      <div className="mx-auto max-w-6xl px-5 pt-10 lg:px-8">
        <MonoLabel>Admin</MonoLabel>
        <div className="mt-2 flex flex-wrap items-end justify-between gap-4">
          <h1 className="text-4xl font-bold tracking-tight">Radar control</h1>
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" className="gap-2" onClick={() => testDigest.mutate()} disabled={testDigest.isPending} data-testid="admin-test-digest-button">
              <Mail className="size-4" /> Email me today's email
            </Button>
            <Link to="/admin/review" className={buttonVariants({ variant: "outline" })} data-testid="admin-review-link">Review findings</Link>
            <RunSweepButton />
          </div>
        </div>
        <p className="mt-2 text-slate-400">The scheduled sweep runs once a day at 00:30 UTC. The daily email goes at 03:30 UTC, with a catch-up run at 05:30 UTC.</p>

        <section className="mt-8 rounded-lg border border-slate-800 bg-panel" data-testid="admin-sweeps-table">
          <p className="px-5 pt-5 font-mono text-xs uppercase tracking-[0.2em] text-slate-400">Sweep history</p>
          <Table>
            <TableHeader>
              <TableRow><TableHead>Started</TableHead><TableHead>Trigger</TableHead><TableHead>Status</TableHead><TableHead>Found</TableHead><TableHead>New</TableHead><TableHead>Note</TableHead></TableRow>
            </TableHeader>
            <TableBody>
              {sweeps.data?.map((s) => (
                <TableRow key={s.id} data-testid={`admin-sweep-row-${s.id}`}>
                  <TableCell className="font-mono text-xs">{fmt(s.started_at)}</TableCell>
                  <TableCell>{s.trigger}</TableCell>
                  <TableCell>
                    <Badge variant={s.status === "failed" ? "destructive" : s.status === "running" ? "secondary" : "outline"} data-testid="admin-sweep-status">{s.status}</Badge>
                  </TableCell>
                  <TableCell>{s.found}</TableCell>
                  <TableCell>{s.added}</TableCell>
                  <TableCell className="max-w-xs truncate text-xs text-slate-500">{s.error ?? ""}</TableCell>
                </TableRow>
              ))}
              {sweeps.data?.length === 0 && <TableRow><TableCell colSpan={6} className="text-slate-500">No sweeps yet.</TableCell></TableRow>}
            </TableBody>
          </Table>
        </section>

        <section className="mt-6 rounded-lg border border-slate-800 bg-panel" data-testid="admin-email-runs">
          <p className="px-5 pt-5 font-mono text-xs uppercase tracking-[0.2em] text-slate-400">Daily email</p>
          {email.data && email.data.blocked > 0 && (
            <p className="px-5 pt-2 text-sm text-amber-300" data-testid="admin-email-blocked">
              Email is stopped for {email.data.blocked} address{email.data.blocked === 1 ? "" : "es"} after a bounce or spam complaint.
            </p>
          )}
          <Table>
            <TableHeader>
              <TableRow><TableHead>Run</TableHead><TableHead>Day</TableHead><TableHead>Sent</TableHead><TableHead>Skipped</TableHead><TableHead>Failed</TableHead><TableHead>Already had it</TableHead><TableHead>Note</TableHead></TableRow>
            </TableHeader>
            <TableBody>
              {email.data?.runs.map((r) => (
                <TableRow key={r.at} data-testid="admin-email-run-row">
                  <TableCell className="font-mono text-xs">{fmt(r.at)}</TableCell>
                  <TableCell className="font-mono text-xs">{r.day}</TableCell>
                  <TableCell>{r.sent}</TableCell>
                  <TableCell>{r.skipped}</TableCell>
                  <TableCell>{r.failed > 0 ? <Badge variant="destructive">{r.failed}</Badge> : 0}</TableCell>
                  <TableCell>{r.already}</TableCell>
                  <TableCell className="max-w-xs truncate text-xs text-slate-500">{r.stopped ? `Stopped: ${r.stopped}` : r.sweep_fresh ? "" : "No recent sweep"}</TableCell>
                </TableRow>
              ))}
              {email.data?.runs.length === 0 && <TableRow><TableCell colSpan={7} className="text-slate-500">No email runs yet.</TableCell></TableRow>}
            </TableBody>
          </Table>
          {email.data && email.data.problems.length > 0 && (
            <div className="border-t border-slate-800 px-5 py-4" data-testid="admin-email-problems">
              <p className="text-sm text-slate-300">Not sent in the last week</p>
              <ul className="mt-2 space-y-1 text-xs text-slate-400">
                {email.data.problems.map((p) => (
                  <li key={`${p.email}-${p.day}`}><span className="font-mono">{p.day}</span> · {p.email} · {p.status}{p.reason ? `: ${p.reason}` : ""}{p.attempts > 1 ? ` (${p.attempts} tries)` : ""}</li>
                ))}
              </ul>
            </div>
          )}
        </section>

        <section className="mt-6 rounded-lg border border-slate-800 bg-panel" data-testid="admin-users-table">
          <p className="px-5 pt-5 font-mono text-xs uppercase tracking-[0.2em] text-slate-400">Members</p>
          <Table>
            <TableHeader><TableRow><TableHead>Email</TableHead><TableHead>Plan</TableHead><TableHead>Joined</TableHead><TableHead>Role</TableHead></TableRow></TableHeader>
            <TableBody>
              {users.data?.users.map((u) => (
                <TableRow key={u.user_id} data-testid={`admin-user-row-${u.user_id}`}>
                  <TableCell>{u.email || u.user_id}</TableCell>
                  <TableCell>{u.is_pro ? "Pro" : "Free"}</TableCell>
                  <TableCell className="font-mono text-xs">{fmt(u.created_at)}</TableCell>
                  <TableCell>
                    <Select value={u.role} onValueChange={(role: string) => setRole.mutate({ id: u.user_id, role })}>
                      <SelectTrigger size="sm" className="w-28" aria-label={`Role for ${u.email || u.user_id}`} data-testid={`admin-role-select-${u.user_id}`}><SelectValue>{(v) => String(v)}</SelectValue></SelectTrigger>
                      <SelectContent>
                        {users.data.roles.map((r) => <SelectItem key={r} value={r}>{r}</SelectItem>)}
                      </SelectContent>
                    </Select>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </section>
      </div>
    </PageShell>
  );
}
