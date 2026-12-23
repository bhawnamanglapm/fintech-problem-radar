# Finding fields

Every field a finding stores. Tasks F2.2 and F6.3 refer to this list.

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

| Field | Type | Required | Code | Shown to readers | Rule |
| --- | --- | --- | --- | --- | --- |
| `title` | Text | Required | Existing | Yes | Short, specific headline; up to 110 characters |
| `summary` | Text | Required | Existing | Yes | The problem in two or three factual sentences |
| `category` | Choice | Required | Change | Yes | customer_pain, regulation, outage or industry |
| `market` | Choice | Required | New | Yes | India, US, UK, EU, Singapore or Global; replaces region |
| `severity` | Number | Required | Existing | Yes | 1 to 5: 5 is widespread harm, 1 is minor or local |
| `companies` | List | Optional | Existing | Yes | Only companies named in the source |
| `who_affected` | Text | Required | Existing | Yes | Who has the problem |
| `impact` | Text | Required | Existing | Yes | How badly it affects them |
| `source_url` | Link | Required | Existing | Yes | Exact page; official regulator page for regulation |
| `source_name` | Text | Required | Change | Yes | Publisher name; optional today |
| `extra_sources` | List | Optional | New | Yes | Other publishers covering the same story |
| `published_date` | Date | Required to publish | Change | Yes | Date on the source page; never guessed |
| `confidence` | Choice | Required | New | Yes | official, reported or user_complaint |
| `key_date` | Date | Optional | New | Yes | Date a rule takes effect or comments close; empty if the source gives none |
| `key_date_label` | Choice | With key_date | New | Yes | takes_effect, comments_close or other |
| `product_idea` | Text | Required | Existing | Yes | One-line idea; labelled AI-generated |
| `product_idea_detail` | Text | Required | Change | Yes | Product, first feature and reason; labelled AI-generated |
| `buyer` | Text | Required | New | Yes | Who might pay; labelled as a suggestion |
| `existing_solutions` | List | Optional | New | Yes | Name and link; say "not checked" when empty |
| `status` | Choice | Required | New | No | pending, published, rejected or withdrawn |
| `check_result` | Text | Required | New | No | Result and reason from the automatic checks |
| `published_at` | Date and time | When published | New | No | Used to choose email findings |
| `reviewed_by` | Text | When reviewed | New | No | Admin who made the decision |
| `review_reason` | Text | Reject or withdraw | New | No | Reason for the decision |
| `correction_note` | Text | When corrected | New | Yes | What changed and when |
| `found_at` | Date and time | Required | Existing | No | When the sweep found it |
| `sweep_id` | Text | Required | Existing | No | Sweep that found it |
| `is_demo` | Yes or no | Required | Existing | Yes | Sample items must be labelled |
| `dedupe_key` | Text | Required | Existing | No | Used to remove duplicates |
