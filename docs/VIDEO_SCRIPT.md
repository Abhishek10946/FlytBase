# Walkthrough Video Script (~5:00, ~650 words)
Record on FlytBase's platform. Speak naturally; the bracketed cues tell you what to show.

**[0:00 — The problem in one breath]**
Hi, I'm Abhishek. When a lead like Rodrigo from SQM fills the contact form, a human inbound BDR does six things: screens it, qualifies it, researches the account, drafts outreach, finds the right case study, and hands it to an AE. That's hours per lead, and it doesn't scale. So instead of writing those answers by hand, I built the thing that writes the answers — and I modeled it on how your own inbound team actually works.

**[0:30 — How the system thinks]**
[Show the sidebar "How it works" panel.] I watched your AI in Action session, so two choices came straight from your real motion. First, a gatekeeper: Stage 0 doesn't just parse the email, it classifies the persona — buyer, partner, or junk — and junk stops the pipeline, exactly like the screening your team automates. Second, qualification runs on SCUBA — Scale, Clarity, Urgency, Budget, Authority — your team's own framework, not a generic one, so the output plugs directly into your existing process. The rest is a pod of specialist agents sharing one lead-context object, each with a small focused job. [Flip the "Inspect agent prompts" toggle.] Every agent's exact instructions are one click away — nothing hidden, nothing hard-coded.

**[1:30 — Live demo, stage by stage]**
[Point at the text area.] The only input is the raw email — and it's editable. Swap in a different company and everything adapts, because company and referral are extracted at runtime. Swap in a student inquiry and the gatekeeper stops the run. [Click Run live pipeline.]

Stage 1 applies SCUBA and separates what we actually know — with evidence quotes from the email, like the three 24/7 sites for Scale — from what's missing, each gap paired with a ready discovery question. [Open Stage 1.]

Stage 2 is live research: four real-time searches — filings and capex, investor letters, news, org structure — and every claim ends with its source URL. [Open the sources list.] Where public data doesn't exist, it says "No public data found" instead of inventing something.

Stage 3 turns the SCUBA gaps into a three-email sequence — the same move your team makes when data is missing. Each email names the unknowns it's probing, cites a concrete research finding, and explains the progression.

Stage 4 crawls flytbase.com's live sitemap and always runs a site search on the referral source — so the Anglo American connection is discovered, not hard-coded. [Open the crawl evidence list.] It ranks the top three and explains why the winner fits SQM's industry and 24/7 desert operations.

Stage 5 reads your partner pages and recommends the motion for the region — direct AE or partner-led — which mirrors your one-click partner routing.

Stage 6 compiles the AE dossier: buyer context, SCUBA status, top research highlights, the case study, and the next step. [Click Download ae_handoff.md.] An AE reads this in sixty seconds and knows exactly what to do.

**[4:00 — Three design choices]**
One: SCUBA and gatekeeping because they're *your* system — I built for your motion, not a generic one. Two: real-time research with citations — every claim carries its source. Three: modular, replaceable agents over one perfect mega-prompt — outcomes over process, the same 80%-efficiency philosophy your team described. Swap any agent's prompt and the pipeline keeps running.

**[4:45 — Limitations and close]**
Candidly: the crawl is shallow, each agent is a single pass without self-critique, and free-tier APIs can rate-limit. Next step would be persisting runs to Supabase and pushing dossiers to Slack — into the stack you already run. But it works end-to-end today on any inbound lead, with every output traced to real, cited data. Thanks for watching.
