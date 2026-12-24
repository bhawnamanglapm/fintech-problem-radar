# Fintech Problem Radar

*An AI radar that finds recent, sourced fintech problems in five markets and turns each one into a product idea.
Product owner: Bhawna Mangla. Built with Claude Code, December 2026.*

### The problem

Fintech problems surface everywhere: outages, customer complaints, new rules from 15 regulators across India, the
US, the UK, the EU and Singapore, and industry trouble. Each regulator and complaint database has its own feed; none
covers them all, and none suggests what to build ([alternatives](01-discovery/alternatives.md)).

### The solution

A daily sweep searches four categories across five markets.
- **Checks.** Each finding is checked against its source page and by a second AI call.
- **Review.** Anything weak, or any sensitive claim about a named company, waits for an editor.
- **Delivery.** Readers get a board and one email a day, with a product idea and a starting PRD for each finding.
- **Corrections.** These are public, and a wrong finding can be withdrawn everywhere in seconds.

### How I approached it: 8 stages

| Stage | Highlight |
| --- | --- |
| Discovery | Seven assumptions, all marked untested; an interview plan ready for the beta |
| Product definition | 52 requirements traced to tests; 20 KPIs, with targets only where the repo sets one |
| Design | One daily journey: sweep, review, email, read, correct |
| Planning | Roadmap of the 27 open subtasks, all owner steps; 13 risks; 11 revised decisions |
| Business case | A cost floor of about $13 a month before AI tokens, $37 at most with the default AI limit; no revenue claimed |
| Executive review | Seven decisions for the owner; two this week |
| Data | What each collection holds and for how long; no email tracking by design |
| Testing | 20 components, 66 checks; every automated one passes |

### Decisions worth discussing

1. **AI finds; code, a second AI and an editor check.**
2. **Respect regulators' terms**, even when it means linking news instead.
3. **Open board while free.**
4. **One email a day**, with alerts inside it.
5. **Charge only after people return.**
6. **Build without spending.**

Reasons and trade-offs: [README](README.md#decisions-worth-discussing).

### Business case (a cost floor, not a forecast)

| Item | Per month |
| --- | --- |
| Render, always on | $7 |
| Web searches, one sweep a day | up to about $6 |
| AI tokens | Not measured |
| AI ceiling (default) | $30 |

At the ₹1 placeholder price no number of members covers it. The real price is the owner's decision once readers
return ([business case](05-business-case-and-launch/business-case.md)).

### Known gaps and next steps

- **No readers, no real sweep, no price yet.**
- **Next:** go online, run the first sweep under a spending limit, label 50 findings, then a beta
  ([roadmap](04-planning-and-governance/roadmap.md)).

### The documents

[pm/README.md](README.md) lists every file by stage.
