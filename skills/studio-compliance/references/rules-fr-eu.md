# French / EU rules for websites and online shops

Verified against primary sources on **2026-10-01**. Re-check any rule older than six months, or before relying on it for a launch: laws and CNIL guidance change. Items marked *(unverified)* could not be confirmed on a primary source.

This is a checklist of facts, not legal advice. Interpretation for a specific business belongs to a lawyer or the relevant authority.

## Contents
1. Cookies and trackers (CNIL)
2. Mentions légales (LCEN)
3. GDPR essentials
4. B2C online sales (Code de la consommation)
5. Accessibility (EAA, loi 2005)
6. VAT (EU OSS)
7. Transfers to the US
8. Other recent obligations

## 1. Cookies and trackers (loi Informatique et Libertés art. 82; CNIL délibération 2020-091)
- Prior consent for any tracker that isn't strictly necessary to the service requested (authentication, cart, security, load balancing, UI preferences, exempt audience measurement). Closing the banner or doing nothing = refusal.
- Refusing must be as easy as accepting. CNIL's model is two buttons at the same level and in the same format. https://www.cnil.fr/fr/cookies-et-autres-traceurs/regles/cookies/comment-mettre-mon-site-web-en-conformite
- Keep the user's choice (consent *and* refusal) about **6 months** before asking again (CNIL: "generally appropriate", good practice). https://www.cnil.fr/fr/questions-reponses-lignes-directrices-modificatives-et-recommandation-cookies-traceurs
- Audience measurement exempt from consent only if **all** hold: publisher's own use only; anonymous statistics; no cross-site tracking or cross-referencing; no sharing of non-anonymised data; users informed; trackers live **13 months** max (not extended on revisit); data kept **25 months** max. Standard Google Analytics setups do not qualify; some configured tools do (CNIL lists them). https://www.cnil.fr/fr/cookies-solutions-pour-les-outils-de-mesure-daudience
- Cookie walls: case by case (Conseil d'État 19/06/2020, n° 433069). They need a real, fair alternative and, if paid, a reasonable price. https://www.cnil.fr/fr/cookie-walls-la-cnil-publie-des-premiers-criteres-devaluation
- **Tracking pixels in emails** (CNIL délibération 2026-042, 14/04/2026): consent required unless the pixel serves security or individual deliverability measurement. https://www.cnil.fr/fr/recommandation-pixel-suivi-courriels

## 2. Mentions légales (LCEN art. 1-1 since loi SREN 2024-449; sanctions art. 1-2: 1 year, €75,000)
- Individual (professional): name, first names, home address, phone, registration number if any.
- Company: company name, registered office, phone, registration number (RCS/RM), share capital.
- Both: publication director; host's name, address and phone.
- Non-professional individual: may stay anonymous by showing only the host's details, if they gave the host their identity.
- Selling online (LCEN art. 19): add email, RCS number and capital, intra-EU VAT number, the supervising authority if regulated.
- Note: the old numbering (art. 6) still appears on service-public.fr (page from 2023). https://www.legifrance.gouv.fr/loda/id/JORFTEXT000000801164

## 3. GDPR essentials
- Information at collection (art. 13): controller identity and contact (DPO if any); purposes and legal basis (and the legitimate interest when used); recipients; transfers outside the EU; retention period; rights (access, rectification, erasure, objection, portability, withdrawal of consent); right to complain to the CNIL; whether providing the data is mandatory; automated decisions.
- DPO mandatory (art. 37) only for public bodies, large-scale systematic monitoring as a core activity, or large-scale sensitive/criminal data.
- Record of processing (art. 30): the under-250-employees exemption covers only occasional processing; customer files and payroll must be recorded (CNIL). https://www.cnil.fr/fr/RGDP-le-registre-des-activites-de-traitement
- Personal data breach: notify the CNIL within **72 hours** unless unlikely to create a risk (art. 33); inform the people affected when the risk is high (art. 34).
- *(unverified, pending)* EU "Digital Omnibus" proposal (19/11/2025) would change breach delays and move cookie rules into the GDPR. Check its status before relying on current rules long-term.

## 4. B2C online sales (Code de la consommation)
- Pre-contractual information (L221-5 → L111-1, version from 19/06/2026): essential characteristics, total price, delivery, trader identity and contact, legal guarantees, mediation, withdrawal conditions + standard withdrawal form, return costs, cases where withdrawal is lost, and whether the price is personalised by automated decision. https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000044563141
- Order button (L221-14): "**commande avec obligation de paiement**" or an equally unambiguous wording; payment methods and delivery restrictions shown by the start of the order process. https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000032226854
- Withdrawal: **14 days** (L221-18), from contract conclusion for services and from receipt for goods. 13 exceptions (L221-28), notably custom-made goods, perishables, unsealed hygiene items/software/recordings, dated leisure/transport/accommodation services, digital content once started under the required conditions.
- **Online withdrawal function, mandatory since 19/06/2026** (Directive 2023/2673; Ordonnance 2026-2 and Décret 2026-3; L221-21, D221-5), for all distance contracts concluded through an online interface: free, labelled "**renoncer au contrat ici**" or equivalent, visible and available throughout the withdrawal period; the form asks for name, contract identification and the channel for the receipt; final button "**confirmer la rétractation**" or equivalent; acknowledgement sent on a durable medium. https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000053303365/2026-09-08
- Consumer mediator (L612-1, L616-1, R616-1): mandatory and free for the consumer; mediator's contact details and website on the site, in the CGV and on order forms. The EU ODR platform closed on 20/07/2025 (Regulation 2024/3228): remove links to it.
- Legal guarantees (D211-2, since 01/10/2022): the CGV include the standard framed notice on the legal guarantee of conformity; actions are time-barred 2 years after delivery. https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000043512878/
- Prices: total price including all taxes, in euros. Announced reductions (L112-1-1): the reference price is the lowest price of the previous 30 days.
- Subscriptions: online cancellation free and clearly labelled "résilier votre contrat" (since 01/06/2023) *(article number unverified)*.

## 5. Accessibility
- European Accessibility Act, French transposition: loi 2023-171 art. 16 → Code de la consommation L412-13; décret 2023-931 (D412-49 to D412-62). Applies to services provided after **28/06/2025**; e-commerce services are explicitly in scope (D412-50 5°).
- Microenterprise exemption for services: **fewer than 10 employees and turnover or balance sheet ≤ €2M**. https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000047284913
- In scope providers must explain in their CGV (or equivalent) how the service meets the requirements (annex to D412-57). Enforcing authority for e-commerce and sanction amounts: *(unverified)*.
- Accessibility statement (loi 2005-102 art. 47): private companies with average French turnover above **€250M**; enforced by Arcom (fines up to €50k). https://accessibilite.numerique.gouv.fr/obligations/champ-application/

## 6. VAT: EU One-Stop-Shop
Below **€10,000 excl. VAT per calendar year** of combined intra-EU B2C distance sales of goods and electronic services, French VAT applies; above it, the customer's country's VAT, declared through the OSS (CGI art. 258 A). https://entreprendre.service-public.gouv.fr/vosdroits/F33340

## 7. Transfers to the US
EU-US Data Privacy Framework adequacy decision (10/07/2023) valid for DPF-certified US organisations; the General Court dismissed the Latombe challenge on 03/09/2025 (T-553/23); appeal C-703/25 P lodged 31/10/2025, pending *(status unverified on curia)*. Check whether each US processor is DPF-certified; otherwise standard contractual clauses.

## 8. Other recent obligations
- E-invoicing: every company must be able to **receive** e-invoices from **01/09/2026**. Large companies and ETI must **issue** them from 01/09/2026, SMEs and micro-businesses from **01/09/2027**. E-reporting of B2C sales follows the same calendar. https://entreprendre.service-public.gouv.fr/actualites/A15683
- AGEC environmental product information: producers/importers above €10M turnover and 10,000 units (since 01/01/2025).
