import { Routes, Route } from "react-router-dom";
import AuthProvider from "@/components/auth/AuthProvider";
import { Toaster } from "@/components/ui/sonner";
import { PageViews } from "@/components/AnalyticsConsent";
import Landing from "@/pages/Landing";
import Demo from "@/pages/Demo";
import Live from "@/pages/Live";
import FindingDetail from "@/pages/FindingDetail";
import Trends from "@/pages/Trends";
import Corrections from "@/pages/Corrections";
import Saved from "@/pages/Saved";
import Pricing from "@/pages/Pricing";
import Account from "@/pages/Account";
import Admin from "@/pages/Admin";
import Review from "@/pages/Review";
import { NotFound, Unsubscribe } from "@/pages/Misc";
import { Contact, Privacy, Terms } from "@/pages/Legal";
import VotePage from "@/pages/Vote";
import ReviewLinkPage from "@/pages/ReviewLink";
import { SignInPage, SignUpPage, VerifyPage } from "@/pages/Auth";

// One <Route> per page in src/pages; BrowserRouter already wraps this in main.tsx.
export default function App() {
  return (
    <AuthProvider>
      <PageViews />
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/demo" element={<Demo />} />
        <Route path="/demo/finding/:id" element={<FindingDetail demo />} />
        <Route path="/live" element={<Live />} />
        <Route path="/finding/:id" element={<FindingDetail demo={false} />} />
        <Route path="/trends" element={<Trends />} />
        <Route path="/corrections" element={<Corrections />} />
        <Route path="/saved" element={<Saved />} />
        <Route path="/pricing" element={<Pricing />} />
        <Route path="/account" element={<Account />} />
        <Route path="/admin" element={<Admin />} />
        <Route path="/admin/review" element={<Review />} />
        <Route path="/unsubscribe" element={<Unsubscribe />} />
        <Route path="/privacy" element={<Privacy />} />
        <Route path="/terms" element={<Terms />} />
        <Route path="/contact" element={<Contact />} />
        <Route path="/vote" element={<VotePage />} />
        <Route path="/review-link" element={<ReviewLinkPage />} />
        <Route path="/sign-in" element={<SignInPage />} />
        <Route path="/sign-up" element={<SignUpPage />} />
        <Route path="/auth/verify" element={<VerifyPage />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
      <Toaster richColors />
    </AuthProvider>
  );
}
