# Accessibility check (F6.4)

Two parts: an automated check you can rerun any time, and one manual pass with a screen reader.

## 1. Automated check with axe-core

axe-core is a free accessibility checker (MPL 2.0 licence). It is a dev dependency of the frontend, so it is
never sent to visitors.

1. Build the site and start the backend: `cd frontend && yarn build`, then run the backend on port 8001.
2. Copy the checker next to the built site for the check only:
   `copy frontend\node_modules\axe-core\axe.min.js frontend\dist\axe.min.js`
3. Open a page, for example `http://localhost:8001/live`, and open the browser's DevTools console (F12).
4. Paste this and press Enter:

   ```js
   await new Promise((ok) => { const s = document.createElement("script"); s.src = "/axe.min.js"; s.onload = ok; document.head.appendChild(s); });
   (await axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "best-practice"] } })).violations
   ```

   An empty list `[]` means no problems found. Otherwise each entry names the rule, the elements and how to fix them.
5. Delete `frontend\dist\axe.min.js` afterwards.

Result on 2026-12-24: no problems on the homepage, demo, live board, a finding page (with the "Report an error"
dialog open), trends, corrections, sign-in, account, admin and review pages. Every one of those pages also fits
a 360-pixel-wide screen without sideways scrolling.

## 2. Manual screen-reader pass (still to do)

An automated check finds only some problems. One pass with a real screen reader is part of F6.4c.

On Windows, NVDA is a free screen reader: <https://www.nvaccess.org/download/>.

With NVDA running, open the live site and try:

| Check | How | What should happen |
| --- | --- | --- |
| Skip link | Press Tab once on any page | "Skip to main content" is read and shown; Enter jumps past the menu |
| Headings | Press H repeatedly on the homepage and a finding page | Headings are read in a sensible order: page title first, then sections |
| Finding cards | On the live board, press H to move between cards | Each card's title is read as a heading |
| Filters | Tab through the filter bar | Each box is read with its name: search, minimum severity, region, brand, sort order |
| Finding page | Read the page top to bottom (NVDA+Down arrow) | Source, date, confidence, key date and the "AI-written" labels are all read |
| Report an error | Open the dialog from a finding page | The dialog title is read; the message and email boxes are read with their names; Escape closes it |
| Messages | Send a report | The "Thanks" message is read out |

Write down anything that is skipped, read in a confusing order, or read without a name. Then mark F6.4c Done in
`docs/backlog.xlsx`.
