# PRD draft template (F14)

The **PRD draft** button on a finding page turns one published finding into a starting product requirements document. You can copy it or download it as a Markdown file. The code is in `backend/lib/prd.py`.

## Rule: no new facts

The draft uses only what the radar already saved for that finding, and the other findings linked to the same problem ("Seen before", F13). Making a draft does not call the AI model or look anything up, and it costs nothing.

Every line is one of three kinds, and the reader can tell which:

| Kind | Marked | Comes from |
| --- | --- | --- |
| Fact | A **[source]** link after it | Fields that the claim check (F4.2) compares with the source page: title, summary, impact, who is affected, companies and dates. Also the editors' correction note, labelled as theirs. |
| Assumption | **Assumption:** | The AI model's suggestions that nobody checked: the product idea, who might pay, and existing solutions. The finding page labels these the same way. |
| To check | **To check:** | Questions the template asks for every finding of that kind. They are prompts, not statements about the finding. |

Text copied from a finding is escaped, so it can't add links, images, HTML, headings or table cells to the document. Only `http` and `https` addresses become links.

## Sections

| Section | What goes in it |
| --- | --- |
| Header | The product idea as the title, and a link back to the finding on the radar. Then a note on how to read the markers, and a table with the category, market, severity (the AI model's rating), source type and source. Demo findings say they are made-up samples. |
| 1. Problem | The summary and impact, the key date if there is one, and the editors' correction if there is one. |
| 2. Evidence | The source and any other publishers that covered the story, the companies named, and the "Seen before" findings with their markets and dates. Then a check on how many customers are affected, which the finding does not measure. |
| 3. Users | Who is affected (a fact), and who might pay (an assumption). |
| 4. Existing solutions | The AI model's suggestions, marked as assumptions, with a check on what each one misses. If there are none: a check to look before building. |
| 5. Idea | The product idea and its detail, marked as an assumption. |
| 6. Risks | A question for the finding's category, then licences or approval in its market, and customer money or data. Findings that come from user complaints get one more question: is the problem real at that scale? |
| 7. Open questions | Willingness to pay, and one success measure. Then what has to be ready before the key date (if there is one), and which market to start with (if the problem appears in more than one). |

## Risk question for each category

| Category | Question |
| --- | --- |
| Customer pain | Is this a common problem, or a few loud cases? |
| Regulation | Could the rule, its dates or who it covers change before it takes effect? |
| Outages & app failures | Will the companies named fix this themselves before a product could reach the market? |
| Industry | Will the companies affected still be able to buy after this change? |

## Who can make one

The same people who can open the finding: anyone for demo findings, and, for live findings, the board's rules (everyone while `PRO_GATE` is off, Pro members and admins when it is on). Only published findings have a draft.

## Analytics

Copying or downloading a draft records a `prd_exported` event (see [metrics.md](metrics.md)).
