import { Link } from "react-router-dom";
import { PageShell } from "@/components/Layout";
import { MonoLabel } from "@/components/Radar";
import { usePublicConfig } from "@/lib/hooks";

/* Privacy, terms and contact (F9.4). Each statement describes what the code does today; when the code changes
 * (for example analytics in F10), change these pages in the same commit. They are drafts until a lawyer has
 * reviewed them: remove DraftNote then. */

const UPDATED = "24 December 2026";

function DraftNote() {
  return (
    <p className="mt-6 rounded-md border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-sm text-amber-200" data-testid="legal-draft-note">
      Draft: this page has not been legally reviewed yet. It describes what the service does today.
    </p>
  );
}

function ContactLine() {
  const email = usePublicConfig().data?.contact_email;
  return email ? (
    <a href={`mailto:${email}`} className="text-sky-400 underline underline-offset-2" data-testid="legal-contact-email">{email}</a>
  ) : (
    <span data-testid="legal-contact-missing">the contact address, which will be added here before launch</span>
  );
}

function Doc({ label, title, testId, children }: { label: string; title: string; testId: string; children: React.ReactNode }) {
  return (
    <PageShell>
      <article className="mx-auto max-w-3xl px-5 pt-10 lg:px-8" data-testid={testId}>
        <MonoLabel>{label}</MonoLabel>
        <h1 className="mt-2 text-4xl font-bold tracking-tight">{title}</h1>
        <p className="mt-2 text-sm text-slate-500">Last updated {UPDATED}</p>
        <DraftNote />
        <div className="legal mt-8 space-y-4 text-[15px] leading-7 text-slate-300 [&_h2]:mt-10 [&_h2]:font-heading [&_h2]:text-xl [&_h2]:font-semibold [&_h2]:text-slate-100 [&_li]:ml-5 [&_li]:list-disc [&_ul]:space-y-2">
          {children}
        </div>
      </article>
    </PageShell>
  );
}

export function Privacy() {
  return (
    <Doc label="Privacy" title="What we keep about you" testId="privacy-page">
      <p>
        Fintech Problem Radar collects as little about you as it can. Reading the sample demo needs no account. You need an account for the
        live board and the daily email.
      </p>

      <h2>What we keep</h2>
      <ul>
        <li><strong>Your email address.</strong> It is your account. We use it to sign you in and, only if you ask, to send the daily email.</li>
        <li><strong>A password, if you add one.</strong> We keep only a scrambled form of it (a scrypt hash), never the password itself.</li>
        <li><strong>Google sign-in, if you use it.</strong> We keep only your verified email address from Google: not your name, picture or Google account id.</li>
        <li><strong>Your choices.</strong> The categories and markets you pick, saved views of the board and whether each has an alert on, the findings you save, and whether you want the daily email. Alerts only change what your daily email holds; they never send an email of their own.</li>
        <li><strong>Your consent to the daily email.</strong> When you tick or untick the box, or unsubscribe, we record the choice, the time, the wording you saw and where you made it, so we can show that you asked for it.</li>
        <li><strong>Daily email records.</strong> Which findings each email held, so you never get the same one twice, and whether each day's email was sent, skipped or failed. If our email provider tells us an email bounced or was marked as spam, we stop the email and note why.</li>
        <li><strong>Your "useful" votes.</strong> Which findings you said were useful or not, and whether you voted on the site or from an email.</li>
        <li>
          <strong>Visits.</strong> We count pages opened and a few actions (starting sign-up, saving preferences, opening a finding, voting,
          unsubscribing) to learn whether the service is useful. We store the page's path but never what you searched for, and never your email
          address. Unless you allow analytics, these counts carry nothing that identifies you or your browser. If you allow it, they also carry a
          random id kept in your browser and, when you're signed in, your account, so we can count how many people come back each week.
        </li>
        <li><strong>Error reports you send.</strong> The message, the finding it is about and the email address if you give one.</li>
        <li><strong>Payments, if you buy Pro.</strong> Razorpay handles your card or bank details; we never see them. We keep the plan, its status and Razorpay's reference numbers.</li>
        <li><strong>Abuse protection.</strong> To stop people guessing sign-in links and passwords or flooding the site, we count sign-in attempts per email address and per internet (IP) address, and visit counts sent per IP address. Each count is deleted within an hour.</li>
      </ul>

      <h2>Cookies and browser storage</h2>
      <p>
        One cookie, <code>radar_session</code>, keeps you signed in for up to 30 days, or until you sign out. While you sign in with Google, a
        second cookie lasts up to 10 minutes. There are no advertising cookies. The site loads nothing from other companies, except Razorpay's
        payment window when you choose to buy Pro.
      </p>
      <p>
        Your browser's storage keeps your answer to "May we count your visits?" and, only if you said yes, the random id described above. You can
        change your answer with "Analytics choice" at the bottom of every page; saying no deletes the id. If your browser sends a Global Privacy
        Control signal, we treat it as no and don't ask.
      </p>
      <p>
        Our emails contain no tracking images or tracking links. The Yes and No links under each finding are personal, so a vote counts as yours;
        opening one records nothing until you press Confirm.
      </p>

      <h2>Who else handles your data</h2>
      <ul>
        <li><strong>Render</strong> runs the website and server, in Singapore. Like most hosts, it keeps logs of requests, which include IP addresses.</li>
        <li><strong>MongoDB Atlas</strong> stores the database.</li>
        <li><strong>Resend</strong> sends sign-in links and the daily email, so it receives your email address and the email's contents.</li>
        <li><strong>Google</strong>, only if you choose "Continue with Google".</li>
        <li><strong>Razorpay</strong>, only if you buy Pro.</li>
      </ul>
      <p>
        The AI model that finds fintech problems (Anthropic's Claude) reads public web pages. We never send it anything about you. We don't
        sell your data or use it for advertising.
      </p>

      <h2>How long we keep it</h2>
      <ul>
        <li>Sign-in links work once and expire after 15 minutes.</li>
        <li>Visit counts are deleted after about 13 months.</li>
        <li>Everything else about you stays until you delete your account.</li>
      </ul>

      <h2>Your choices</h2>
      <ul>
        <li><strong>Stop the email</strong> with the unsubscribe link in any email (no sign-in needed), or untick the box on your <Link to="/account" className="text-sky-400 underline underline-offset-2">account page</Link>.</li>
        <li>
          <strong>Delete your account</strong> on your account page. It removes your account, choices, consent history, password, saved views and alerts, saved findings, email
          records, votes, the visit counts tied to your account and sign-in records at once, and signs you out on every device. We keep: error reports you sent, with your email and account
          removed; editors' records of changes to findings; and payment records, which may have to be kept for accounting. If you have Pro, cancel
          it first so it can't renew.
        </li>
        <li><strong>Ask us</strong> for a copy of your data, or anything else about it, at <ContactLine />.</li>
      </ul>
    </Doc>
  );
}

export function Terms() {
  return (
    <Doc label="Terms" title="Terms of use" testId="terms-page">
      <h2>What the service is</h2>
      <p>
        Fintech Problem Radar uses an AI model with web search to find problems in financial services: customer complaints, new rules from
        regulators, outages and shifts in the industry. Each finding summarises public sources and links to them, and suggests a product idea.
      </p>

      <h2>Not advice</h2>
      <p data-testid="terms-not-advice">
        Nothing on this site or in our emails is legal, financial or investment advice. Findings are written by an AI model and can be wrong,
        out of date or incomplete, even after our automatic checks and editors' review. Check the original source, and take professional advice,
        before you act on anything you read here.
      </p>

      <h2>Sources and corrections</h2>
      <p>
        Sources belong to their publishers. We link to them and summarise them; we don't copy them. If a finding is wrong, use "Report an error"
        on it. Changes we make are listed on the <Link to="/corrections" className="text-sky-400 underline underline-offset-2">corrections page</Link>.
      </p>

      <h2>Your account</h2>
      <ul>
        <li>Your email address is your account. Keep access to it and any password you set to yourself.</li>
        <li>Don't try to break, overload or scrape the service, or use it to harm others. We may close accounts that do.</li>
        <li>You can delete your account at any time on your account page.</li>
      </ul>

      <h2>Pro</h2>
      <p>
        When Pro is offered, the price and billing period are shown on the pricing page before you pay. Payment is handled by Razorpay. Pro
        renews until you cancel it on your account page. Cancelling stops further renewals and you keep Pro until the end of the period you
        have already paid for. If a renewal payment fails, Pro stays on while Razorpay retries it and stops if the retries fail.
      </p>

      <h2>Changes</h2>
      <p>We may change the service or these terms. We will show the date of the last change at the top of this page.</p>

      <h2>Contact</h2>
      <p>Questions about these terms: <ContactLine />.</p>
    </Doc>
  );
}

export function Contact() {
  return (
    <Doc label="Contact" title="Contact us" testId="contact-page">
      <p>
        Email us at <ContactLine />: questions about the service, your account or your data, or anything else.
      </p>
      <p>
        If a finding is wrong, the quickest way is "Report an error" on that finding. It goes straight to the editors, and corrections are listed
        on the <Link to="/corrections" className="text-sky-400 underline underline-offset-2">corrections page</Link>.
      </p>
      <p>
        To stop the daily email, use the unsubscribe link in any email. To delete your account, use your{" "}
        <Link to="/account" className="text-sky-400 underline underline-offset-2">account page</Link>.
      </p>
    </Doc>
  );
}
