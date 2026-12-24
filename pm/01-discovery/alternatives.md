# Alternatives: how someone tracks fintech problems today

All pages below were read on 2026-12-24. Each description comes from the tool's own page, quoted briefly. No tool
was tried hands-on.

## The job

Know each day which outages, complaints, rule changes and industry problems hit fintech in India, the US, the UK,
the EU and Singapore, with a source for each, to spot problems worth building for.

## The alternatives

| ID | Alternative | What it offers (from its page) | Cost stated | Alerts |
| --- | --- | --- | --- | --- |
| ALT-01 | [Google Alerts](https://support.google.com/websearch/answer/4815696) | Emails new results for a search, from news, blogs, the web and more, with region and language filters | No price stated | Email: as it happens, daily or weekly |
| ALT-02 | [CFPB Consumer Complaint Database](https://www.consumerfinance.gov/data-research/consumer-complaints/) (US) | Searchable public complaints about financial products, with company responses; it "generally updates daily" | Data is "freely available for anyone to use" | No email alerts mentioned. CSV download and an API |
| ALT-03 | [RBI RSS feeds](https://www.rbi.org.in/Scripts/rss.aspx) (India) | Feeds for press releases, notifications, speeches and publications | No price stated | RSS |
| ALT-04 | [FCA news](https://www.fca.org.uk/news) (UK) | News, statements and warnings, and a Warning List | No price stated | Daily and weekly email alerts; RSS |
| ALT-05 | [MAS news](https://www.mas.gov.sg/news) (Singapore) | Media releases, enforcement actions, speeches and policy statements | No price stated | Email ("Subscribe to Updates") |
| ALT-06 | [EBA press releases](https://www.eba.europa.eu/publications-and-media/press-releases) (EU) | Press releases with topic and date filters | No price stated | Email alerts; RSS |
| ALT-07 | Feedly | The page that loaded ([feedly.com](https://feedly.com/)) was Feedly Threat Intelligence, a cybersecurity product with alerts by email, Slack or Teams. Its news reader was not read | Free start and a 30-day trial named; no prices shown | Not read for the news reader |
| ALT-08 | Outage trackers such as Downdetector | Could not be read (the site refused automated reading) | Not read | Not read |

## Where the radar differs (claims to test, not findings)

| Claim | Against | How to test |
| --- | --- | --- |
| One place for five markets and four kinds of problem | Several regulator feeds plus alerts plus complaint data | Interview question 1 ([discovery-log.md](discovery-log.md)) |
| Each finding comes with a product idea, a likely buyer and a PRD draft | The alternatives give raw news or data | Count `prd_exported` events; interview question 2 |
| Findings are checked against their source, and sensitive claims are reviewed by a person | Raw search results and news | The labelled test set (F4.4a) |
| One short email a day instead of many feeds | Email alerts from each source | Unsubscribe rate and return rate ([metrics.md](../../docs/metrics.md)) |

## Not done

- No hands-on comparison, and no measure of how many real problems each alternative catches that the radar misses,
  or the other way round.
- Paid news and regulatory-intelligence services were not researched.
