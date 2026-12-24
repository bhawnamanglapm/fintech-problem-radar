# Link permission requests (task F3.3e)

RBI's, MAS's and NPCI's website policies ask for permission before other sites link to their inner pages. RBI and MAS ask for written notice of links to their home page; NPCI asks for notice and approval. SEBI needs no permission but asks to be told about links. The FCA's legal terms don't allow scrapers or bots without written consent, which the app's link check would need. See [official-sources.md](official-sources.md).

Fill in the parts in [brackets] and send each one through the contact route given on that body's policy page. When a regulator says yes, change its `linking` from `"permission_needed"` to `"allowed"` in `backend/lib/sources.py` and update the table in `official-sources.md`.

---

## 1. Reserve Bank of India

Policy page: https://www.rbi.org.in/Scripts/Disclaimer.aspx

> **Subject:** Request for permission to link to RBI web pages
>
> Dear Sir or Madam,
>
> I run Fintech Problem Radar ([site address]), a website that lists recent problems in financial services, such as new rules, outages and customer complaints, for people building fintech products.
>
> When a finding is about an RBI circular, notification or press release, we would like to link directly to that page on rbi.org.in, so that readers can read the official text. We would show only a short summary in our own words with RBI named as the source. We would not copy RBI content, frame RBI pages or suggest any endorsement by RBI.
>
> Under your Hyper Linking Policy, may we have your permission to link to inner pages of www.rbi.org.in and rbidocs.rbi.org.in in this way? Please also take this as our written notice of links to your home page.
>
> Yours faithfully,
> Bhawna Mangla
> [Email address]

---

## 2. Monetary Authority of Singapore

Policy page: https://www.mas.gov.sg/terms-of-use

> **Subject:** Request for permission to link to MAS web pages
>
> Dear Sir or Madam,
>
> I run Fintech Problem Radar ([site address]), a website that lists recent problems in financial services, such as new rules, outages and customer complaints, for people building fintech products.
>
> When a finding is about a MAS media release, consultation or notice, we would like to link directly to that page on mas.gov.sg, so that readers can read the official text. We would show only a short summary in our own words with MAS named as the source. We would not copy MAS content, frame MAS pages or suggest any endorsement by MAS.
>
> Under your Terms of Use, may we have your permission to link to inner pages of www.mas.gov.sg in this way? Please also take this as our written notice of links to your home page.
>
> Yours faithfully,
> Bhawna Mangla
> [Email address]

---

## 3. SEBI (notice only, no permission needed)

Policy page: https://www.sebi.gov.in/website-policy.html

> **Subject:** Notice of links to SEBI web pages
>
> Dear Sir or Madam,
>
> As your website policy asks, I am writing to let you know that Fintech Problem Radar ([site address]) links to pages on www.sebi.gov.in when a finding is about a SEBI circular, order or press release. We show a short summary in our own words with SEBI named as the source, and pages open in a new window, not in a frame.
>
> Yours faithfully,
> Bhawna Mangla
> [Email address]

---

## 4. Financial Conduct Authority (consent for an automated link check)

Policy page: https://www.fca.org.uk/legal

When the FCA agrees, change its `automated` from `"not_allowed"` to `"allowed"` in `backend/lib/sources.py` and update the table in `official-sources.md`. Until then, FCA findings are still saved, but an editor checks each link by hand.

> **Subject:** Request for consent to an automated link check on fca.org.uk pages
>
> Dear Sir or Madam,
>
> I run Fintech Problem Radar ([site address]), a website that lists recent problems in financial services, such as new rules, outages and customer complaints, for people building fintech products. When a finding is about an FCA publication, we link to that page on www.fca.org.uk, with a short summary in our own words.
>
> Before a finding is published, our system would like to open the linked page once, to confirm that the link works and to read its publication date. It would request only the pages our findings link to, once each, identify itself as "source-link-check" in its user agent, obey your robots.txt, and copy or store no FCA content beyond the date.
>
> Your legal terms say that scrapers and bots need written consent. May we have your consent to run this link check on www.fca.org.uk?
>
> Yours faithfully,
> Bhawna Mangla
> [Email address]

---

## 5. National Payments Corporation of India

Policy page: https://www.npci.org.in/terms-and-condition (clauses 7 and 8)

> **Subject:** Request for permission to link to NPCI web pages
>
> Dear Sir or Madam,
>
> I run Fintech Problem Radar ([site address]), a website that lists recent problems in financial services, such as new rules, outages and customer complaints, for people building fintech products.
>
> When a finding is about an NPCI circular or press release, we would like to link directly to that page on npci.org.in, so that readers can read the official text. We would show only a short summary in our own words with NPCI named as the source. We would not copy or cache NPCI content, frame NPCI pages or suggest any endorsement by NPCI.
>
> Under clause 8 of your Terms and Conditions of Use, may we have your permission to link to inner pages of www.npci.org.in in this way? Please also take this as our written notice of, and request for approval of, links to your home page.
>
> Yours faithfully,
> Bhawna Mangla
> [Email address]

---

## Where to send each one

Checked 24 December 2026. None of the policy pages names an address for link requests, so these are the closest routes they give, not confirmed ones. Send them once the site is live, so the address in the letter opens.

| Body | Route |
| --- | --- |
| RBI | helpdoc@rbi.org.in (the website contact on the policy page), or the [Contact Us page](https://www.rbi.org.in/Scripts/contactus.aspx) |
| MAS | [Contact page](https://www.mas.gov.sg/contact-us) |
| SEBI | No route is named on the policy page; use the contact page on sebi.gov.in |
| FCA | [Contact page](https://www.fca.org.uk/contact), or by post: 12 Endeavour Square, London E20 1JN |
| NPCI | [Get in touch](https://www.npci.org.in/get-in-touch) |
