import { Routes, Route } from "react-router-dom";
import ClerkAuthProvider from "@/components/auth/ClerkAuthProvider";
import { Toaster } from "@/components/ui/sonner";
import Landing from "@/pages/Landing";
import Demo from "@/pages/Demo";
import Live from "@/pages/Live";
import FindingDetail from "@/pages/FindingDetail";
import Trends from "@/pages/Trends";
import Pricing from "@/pages/Pricing";
import Account from "@/pages/Account";
import Admin from "@/pages/Admin";
import { NotFound, SignInPage, SignUpPage, Unsubscribe } from "@/pages/Misc";

// One <Route> per page in src/pages; BrowserRouter already wraps this in main.tsx.
export default function App() {
  return (
    <ClerkAuthProvider>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/demo" element={<Demo />} />
        <Route path="/demo/finding/:id" element={<FindingDetail demo />} />
        <Route path="/live" element={<Live />} />
        <Route path="/finding/:id" element={<FindingDetail demo={false} />} />
        <Route path="/trends" element={<Trends />} />
        <Route path="/pricing" element={<Pricing />} />
        <Route path="/account" element={<Account />} />
        <Route path="/admin" element={<Admin />} />
        <Route path="/unsubscribe" element={<Unsubscribe />} />
        <Route path="/sign-in/*" element={<SignInPage />} />
        <Route path="/sign-up/*" element={<SignUpPage />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
      <Toaster richColors />
    </ClerkAuthProvider>
  );
}
