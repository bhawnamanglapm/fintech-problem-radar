import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { analyticsChoice, onAnalyticsChange, setAnalyticsChoice, track } from "@/lib/analytics";

/** Asks once whether we may count this browser's visits (F10.2c). Both answers are equally easy; until the
 * person answers, events carry nothing that identifies them. */
export function AnalyticsBanner() {
  const [choice, setChoice] = useState(analyticsChoice);
  useEffect(() => onAnalyticsChange(() => setChoice(analyticsChoice())), []);
  if (choice !== null) return null;
  return (
    <section
      aria-label="Analytics choice"
      className="fixed inset-x-3 bottom-3 z-50 mx-auto max-w-2xl rounded-lg border border-slate-700 bg-[#0f1624] p-4 shadow-2xl sm:inset-x-6"
      data-testid="analytics-banner"
    >
      <p className="text-sm text-slate-200">
        May we count your visits? It tells us whether people come back. We keep a random id in your browser and nothing
        else about you, and share it with no one. <Link to="/privacy" className="text-sky-400 underline underline-offset-2">Privacy</Link>
      </p>
      <div className="mt-3 flex flex-wrap gap-2">
        <Button size="sm" variant="outline" onClick={() => setAnalyticsChoice("yes")} data-testid="analytics-allow-button">Allow</Button>
        <Button size="sm" variant="outline" onClick={() => setAnalyticsChoice("no")} data-testid="analytics-decline-button">No thanks</Button>
      </div>
    </section>
  );
}

/** Footer button that asks again. */
export function AnalyticsChoiceButton() {
  return (
    <button type="button" onClick={() => setAnalyticsChoice(null)} className="text-left hover:text-white" data-testid="footer-analytics-button">
      Analytics choice
    </button>
  );
}

/** One page_viewed per route change. */
export function PageViews() {
  const { pathname } = useLocation();
  useEffect(() => {
    track("page_viewed");
  }, [pathname]);
  return null;
}
