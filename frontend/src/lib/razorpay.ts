import { apiPost } from "./api";
import type { StatusOut, SubscribeOut } from "./types";

interface RazorpayResponse {
  razorpay_payment_id: string;
  razorpay_subscription_id: string;
  razorpay_signature: string;
}

interface RazorpayOptions {
  key: string;
  subscription_id: string;
  name: string;
  description: string;
  prefill?: { email?: string };
  theme?: { color?: string };
  handler: (r: RazorpayResponse) => void;
  modal?: { ondismiss?: () => void };
}

declare global {
  interface Window {
    Razorpay?: new (options: RazorpayOptions) => { open: () => void; on: (e: string, cb: () => void) => void };
  }
}

let loader: Promise<void> | null = null;
function loadCheckout(): Promise<void> {
  if (window.Razorpay) return Promise.resolve();
  loader ??= new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = "https://checkout.razorpay.com/v1/checkout.js";
    s.onload = () => resolve();
    s.onerror = () => {
      loader = null;
      reject(new Error("Could not load Razorpay checkout"));
    };
    document.body.appendChild(s);
  });
  return loader;
}

/** Opens Razorpay's checkout for a Pro plan; resolves with the server-verified status, or null if closed. */
export async function startProCheckout(plan: "monthly" | "yearly", email?: string): Promise<StatusOut | null> {
  const [sub] = await Promise.all([apiPost<SubscribeOut>("/billing/subscribe", { plan }), loadCheckout()]);
  return new Promise((resolve, reject) => {
    const rzp = new window.Razorpay!({
      key: sub.key_id,
      subscription_id: sub.subscription_id,
      name: "Fintech Problem Radar",
      description: plan === "monthly" ? "Pro · ₹1 a month" : "Pro · ₹1 a year",
      prefill: { email },
      theme: { color: "#0284C7" },
      handler: (r) => {
        apiPost<StatusOut>("/billing/verify", {
          subscription_id: sub.subscription_id,
          razorpay_payment_id: r.razorpay_payment_id,
          razorpay_signature: r.razorpay_signature,
        }).then(resolve, reject);
      },
      modal: { ondismiss: () => resolve(null) },
    });
    rzp.on("payment.failed", () => reject(new Error("Payment failed")));
    rzp.open();
  });
}
