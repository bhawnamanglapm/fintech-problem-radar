import { Link, NavLink } from "react-router-dom";
import { Bookmark, CircleUser, LogOut, Menu, Radar as RadarIcon } from "lucide-react";
import { Show } from "@/components/auth/AuthProvider";
import { buttonVariants } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTrigger, SheetTitle } from "@/components/ui/sheet";
import { DropdownMenu, DropdownMenuContent, DropdownMenuGroup, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { RadarDot } from "@/components/Radar";
import { AnalyticsBanner, AnalyticsChoiceButton } from "@/components/AnalyticsConsent";
import { useAuth } from "@/lib/auth";
import { useMe, usePublicConfig, useReviewCount } from "@/lib/hooks";
import { cn } from "@/lib/utils";

const LINKS = [
  { to: "/demo", label: "Demo" },
  { to: "/live", label: "Live board" },
  { to: "/trends", label: "Trends" },
  { to: "/pricing", label: "Pricing" },
];

function NavItems({ isAdmin, onClick }: { isAdmin: boolean; onClick?: () => void }) {
  const counts = useReviewCount(isAdmin).data;
  const waiting = (counts?.pending ?? 0) + (counts?.reports ?? 0);
  const gate = !!usePublicConfig().data?.pro_gate;
  const links = gate ? LINKS : LINKS.filter((l) => l.to !== "/pricing");  // no pricing while the product is free
  const items = isAdmin ? [...links, { to: "/admin", label: "Admin" }, { to: "/admin/review", label: "Review" }] : links;
  return (
    <>
      {items.map((l) => (
        <NavLink
          key={l.to}
          to={l.to}
          end={l.to === "/admin"}
          onClick={onClick}
          data-testid={`nav-${l.label.toLowerCase().replace(/\s+/g, "-")}-link`}
          className={({ isActive }) =>
            cn("text-sm transition-colors duration-150 hover:text-white", isActive ? "text-white" : "text-slate-400")
          }
        >
          {l.label}
          {l.to === "/admin/review" && waiting > 0 && (
            <span className="ml-1.5 rounded-full bg-amber-500 px-1.5 py-0.5 text-[10px] font-semibold text-slate-950" data-testid="nav-review-count">{waiting}</span>
          )}
        </NavLink>
      ))}
    </>
  );
}

// Who is signed in, and a way out.
function UserMenu() {
  const { email, signOut } = useAuth();
  return (
    <DropdownMenu>
      <DropdownMenuTrigger className={buttonVariants({ variant: "ghost", size: "icon" })} aria-label="Account menu" data-testid="nav-user-button">
        <CircleUser className="size-5" />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="min-w-56">
        <DropdownMenuGroup>
          <DropdownMenuLabel className="truncate" data-testid="nav-user-email">{email}</DropdownMenuLabel>
        </DropdownMenuGroup>
        <DropdownMenuSeparator />
        <DropdownMenuItem render={<Link to="/account" />} data-testid="nav-user-account">
          <CircleUser className="size-4" /> Account
        </DropdownMenuItem>
        <DropdownMenuItem render={<Link to="/saved" />} data-testid="nav-user-saved">
          <Bookmark className="size-4" /> Saved findings
        </DropdownMenuItem>
        <DropdownMenuItem onClick={() => signOut()} data-testid="nav-sign-out">
          <LogOut className="size-4" /> Sign out
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

export function Navbar() {
  const me = useMe();
  const { signOut } = useAuth();
  const isAdmin = me.data?.role === "admin";
  return (
    <header className="sticky top-0 z-40 backdrop-blur-xl bg-[#0B0F17]/85 border-b border-slate-800/80">
      <div className="mx-auto flex h-16 max-w-7xl items-center gap-8 px-5 lg:px-8">
        <Link to="/" className="flex items-center gap-2.5" data-testid="nav-logo-link">
          <RadarIcon className="size-5 text-emerald-400" />
          <span className="font-heading text-[15px] font-semibold tracking-tight">Fintech Problem Radar</span>
          <RadarDot className="ml-0.5" />
        </Link>
        <nav className="hidden md:flex items-center gap-6">
          <NavItems isAdmin={isAdmin} />
        </nav>
        <div className="ml-auto flex items-center gap-3">
          <Show when="signed-out">
            <Link to="/sign-in" className={cn(buttonVariants({ variant: "ghost", size: "sm" }), "hidden sm:inline-flex")} data-testid="nav-sign-in-button">
              Sign in
            </Link>
            <Link to="/sign-up" className={buttonVariants({ size: "sm" })} data-testid="nav-sign-up-button">
              Create free account
            </Link>
          </Show>
          <Show when="signed-in">
            {me.data && (me.data.pro_gate || me.data.role === "admin") && (
              <span
                data-testid="nav-plan-badge"
                className={cn(
                  "hidden sm:inline font-mono text-[11px] uppercase tracking-widest rounded px-2 py-0.5",
                  me.data.is_pro ? "bg-emerald-500/15 text-emerald-300" : "bg-slate-800 text-slate-300",
                )}
              >
                {me.data.role === "admin" ? "Admin" : me.data.is_pro ? "Pro" : "Free"}
              </span>
            )}
            <Link to="/account" className={cn(buttonVariants({ variant: "ghost", size: "sm" }), "hidden sm:inline-flex")} data-testid="nav-account-link">
              Account
            </Link>
            <UserMenu />
          </Show>
          <Sheet>
            <SheetTrigger className={cn(buttonVariants({ variant: "ghost", size: "icon" }), "md:hidden")} data-testid="nav-mobile-menu-button">
              <Menu className="size-5" />
            </SheetTrigger>
            <SheetContent side="right" className="bg-[#0B0F17]">
              <SheetTitle className="px-4 pt-4">Menu</SheetTitle>
              <div className="flex flex-col gap-5 p-4">
                <NavItems isAdmin={isAdmin} />
                <Link to="/account" className="text-sm text-slate-400" data-testid="nav-mobile-account-link">Account</Link>
                <Show when="signed-in">
                  <Link to="/saved" className="text-sm text-slate-400" data-testid="nav-mobile-saved-link">Saved findings</Link>
                  <button onClick={() => signOut()} className="text-left text-sm text-slate-400" data-testid="nav-mobile-sign-out">Sign out</button>
                </Show>
                <Show when="signed-out">
                  <Link to="/sign-in" className="text-sm text-slate-400" data-testid="nav-mobile-sign-in-link">Sign in</Link>
                </Show>
              </div>
            </SheetContent>
          </Sheet>
        </div>
      </div>
    </header>
  );
}

export function Footer() {
  const gate = !!usePublicConfig().data?.pro_gate;
  return (
    <footer className="border-t border-slate-800/80 mt-24">
      <div className="mx-auto max-w-7xl px-5 lg:px-8 py-10 grid gap-6 md:grid-cols-[1.5fr_1fr_1fr] text-sm text-slate-400">
        <div>
          <p className="font-heading text-slate-200 font-semibold">Fintech Problem Radar</p>
          <p className="mt-2 max-w-sm">Findings are gathered by an AI model with web search and are not verified — check each source before you act.</p>
          <p className="mt-2 max-w-sm" data-testid="footer-not-advice">Nothing here is legal or investment advice.</p>
        </div>
        <div className="flex flex-col gap-2">
          <Link to="/demo" data-testid="footer-demo-link" className="hover:text-white">Sample demo</Link>
          <Link to="/live" data-testid="footer-live-link" className="hover:text-white">Live board</Link>
          <Link to="/trends" data-testid="footer-trends-link" className="hover:text-white">Trends</Link>
          <Link to="/corrections" data-testid="footer-corrections-link" className="hover:text-white">Corrections</Link>
        </div>
        <div className="flex flex-col gap-2">
          {gate && <Link to="/pricing" data-testid="footer-pricing-link" className="hover:text-white">Pricing</Link>}
          <Link to="/account" data-testid="footer-account-link" className="hover:text-white">Account</Link>
          <Link to="/privacy" data-testid="footer-privacy-link" className="hover:text-white">Privacy</Link>
          <Link to="/terms" data-testid="footer-terms-link" className="hover:text-white">Terms</Link>
          <Link to="/contact" data-testid="footer-contact-link" className="hover:text-white">Contact</Link>
          <AnalyticsChoiceButton />
        </div>
      </div>
    </footer>
  );
}

export function PageShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen flex flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-3 focus:z-[100] focus:rounded-md focus:bg-primary focus:px-4 focus:py-2 focus:text-sm focus:text-white" data-testid="skip-link">Skip to main content</a>
      <Navbar />
      <main id="main" tabIndex={-1} className="flex-1 focus:outline-none">{children}</main>
      <Footer />
      <AnalyticsBanner />
    </div>
  );
}
