---
name: studio-compliance
description: >
  Privacy (RGPD/CNIL), legal information and security basics for websites, apps and online shops operating in France/EU: cookies and trackers (analytics, pixels, embeds, consent banners), forms and accounts that collect personal data, newsletters and email tracking, privacy policy and mentions légales, CGV and French consumer law for online sales (pre-contractual information, order button, 14-day withdrawal and the online withdrawal button, mediator, legal guarantees), the European Accessibility Act, data transfers to US services, secrets and security headers. Use it whenever a task adds analytics or third-party scripts, collects or stores personal data, writes legal pages, prepares a site or shop for launch, or asks "RGPD", "cookies", "bandeau", "mentions légales", "CGV", "conforme ?", "données personnelles", "politique de confidentialité". Load it first when asked to draft or review legal pages (mentions légales, politique de confidentialité, CGV), before inspecting the project: it says which facts to look for. It produces checklists and drafts, never a compliance certificate.
metadata:
  domains: [privacy-security]
---

# Studio compliance

The goal is a site that respects the people using it and doesn't expose its owner, built in from the start rather than patched before launch. This skill gives checklists and drafts grounded in verified rules. It is not legal advice: say so when an interpretation matters, and recommend a professional for anything with real stakes (a business launch, health or children's data, disputes).

Verified rules, with sources and dates: `references/rules-fr-eu.md` (read the section you need). If a rule there is older than six months, or the stakes are high, re-check the primary source (cnil.fr, legifrance.gouv.fr, entreprendre.service-public.gouv.fr) before relying on it.

## 1. Start with a data map

Before writing banners or policies, list for the project:

| Data | Why (purpose) | Legal basis | Where stored / which processor | Retention | Who can access |
|---|---|---|---|---|---|

Collect only what the purpose needs. A phone number "just in case" doesn't qualify. Every processor (hosting, email, analytics, payment, CRM) is a recipient to declare, and needs a data processing agreement; check where it stores data and, for US services, whether it is DPF-certified.

This table feeds everything else: the privacy policy, the record of processing, the consent banner, and the database schema (retention → deletion jobs).

## 2. Checklists by feature

**Analytics, pixels, embeds (YouTube, Maps, social widgets, chat)**
- Nothing non-essential loads before consent. Verify in the browser's network panel on a fresh profile, not by reading the code.
- Refuse is as easy as accept (same level, same format); closing the banner = refusal; choice remembered ~6 months; a link to change it later.
- Prefer a consent-exempt audience-measurement setup when it meets every CNIL condition (see references). Otherwise analytics waits for consent.
- Third-party embeds: load a click-to-activate placeholder instead of the embed until consent.

**Forms, accounts, newsletters**
- Minimal fields; required fields marked; purpose stated next to the form, with a link to the privacy policy.
- Newsletter: separate, unticked opt-in; double opt-in recommended; unsubscribe in every email; email tracking pixels need consent (CNIL 2026).
- Accounts: export and deletion of the user's data must actually work (implement it, don't just promise it); retention of inactive accounts defined.
- Security of personal data: hashed passwords (argon2/bcrypt), TLS, least-privilege access, no personal data in logs or analytics events.

**Legal pages**
- Mentions légales and privacy policy are drafted from the real company information and the data map. Never invent a SIRET, address, mediator or host: ask, and leave clearly marked placeholders.
- Privacy policy covers every GDPR art. 13 item (references §3), in plain French.

**Online sales** (with studio-ecommerce)
- Pre-contractual information on the product page and before payment; CGV with the legal guarantee notice; order button "commande avec obligation de paiement"; confirmation on a durable medium.
- 14-day withdrawal, its exceptions, and the **online withdrawal function** ("renoncer au contrat ici" → form → "confirmer la rétractation" → acknowledgement), mandatory since 19/06/2026 for contracts concluded online.
- Consumer mediator named with contact details; links to the closed EU ODR platform removed.
- Prices TTC; reductions computed against the lowest price of the previous 30 days.
- Accessibility: check whether the European Accessibility Act applies (microenterprise exemption for services: <10 employees and ≤€2M). If it applies, meet WCAG-level requirements and state compliance in the CGV.
- VAT: French VAT below the €10k EU OSS threshold; above it, VAT of the customer's country.

**Security basics** (every project)
- No secrets in code or history (the studio guard and git hooks scan; `gitleaks git -v` for a full-history audit).
- HTTPS everywhere; security headers (CSP, HSTS, X-Content-Type-Options, frame-ancestors, Referrer-Policy); cookies `HttpOnly`/`Secure`/`SameSite`.
- Validation on the server; authorization checked on every route; rate limiting on login, signup, password reset and forms; dependency audit.
- Plan for a breach: who to contact, the 72-hour CNIL notification.

## 3. Verify, don't assume

- Open the site in a clean browser profile and record which requests and cookies appear **before** any click on the banner, after refusing, and after accepting.
- Submit each form and check what is stored, where, and for how long.
- Test the account deletion/export and the withdrawal function end to end.
- For substantial launches or changes, hand off to the **security-privacy-reviewer** agent for an independent review.

## 4. Report

List what was checked and how (requests observed, forms tested, pages reviewed), what was implemented, what remains to verify, and which points need a professional's interpretation. Never write "conforme RGPD" or "légal". Write what was verified against which rule, and the date of the rules used.
