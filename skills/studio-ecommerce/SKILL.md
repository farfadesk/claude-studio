---
name: studio-ecommerce
description: >
  Building or reworking an online shop end to end: choosing between a hosted platform (Shopify, headless Shopify), an open-source commerce engine (Medusa, Saleor, WooCommerce) or a light custom site with Stripe Checkout; catalog and product model (variants, stock), product pages, search and filters, cart, checkout, payments (Stripe, Mollie, PayPal; SCA/3-D Secure), taxes (TVA, EU OSS), shipping (Colissimo, Mondial Relay, Sendcloud/Boxtal), accounts and order history, transactional emails, returns and refunds, SEO for products, and the trust signals that make people buy. Use it when the user wants to sell something online, add a cart/checkout/payment, compare shop platforms, or improve conversion ("vendre en ligne", "boutique", "panier", "paiement", "Shopify ou sur mesure ?", "Stripe", "frais de port"). Pairs with studio-design for the storefront and studio-compliance for French/EU consumer law. Not for a single routine edit inside an established shop codebase.
metadata:
  domains: [ecommerce]
---

# Studio e-commerce

A shop is judged on whether people trust it enough to pay and whether orders get fulfilled without pain. The homepage matters less than the product page, the checkout, the confirmation email and the return process. Optimize for clarity and trust, not visual tricks.

## 1. Understand the business before choosing tech

Ask or infer:
- **What is sold**: physical / digital / services / bookings (e.g. pottery classes); number of products and variants; unique pieces vs. stock.
- **Volume and ambition**: a few orders a month or a real business? Who runs it day to day (and how technical are they)?
- **Where customers are**: France only, EU, worldwide (taxes, shipping, languages, currencies).
- **Operations**: who ships, from where, with which carrier; how returns work; existing tools (accounting, stock, a physical shop with a POS).
- **Budget**: monthly fees vs. transaction fees vs. development and maintenance time.

## 2. Choose the platform deliberately

Compare at least two options with the user's numbers. Pricing and fees change: check the providers' current pages before quoting figures.

| Option | Fits when | Watch out for |
|---|---|---|
| **Hosted platform** (Shopify, or a French/EU alternative) | Non-technical owner, standard catalog, wants apps for shipping/accounting, needs it to just work | Monthly + app fees, platform lock-in, theme sameness (studio-design must fight it) |
| **Headless** (Shopify Storefront API + custom front, or Medusa/Saleor) | Strong custom design or content needs, a developer maintains it | Two systems to run, more cost and complexity; only worth it when the design or integrations demand it |
| **Light custom + Stripe Checkout / Payment Links** | Few products, unique pieces, classes or bookings, simple shipping | Stock, taxes, invoices and emails become your job; keep it small or move to a platform |
| **WooCommerce** | Existing WordPress site and owner | Plugin sprawl, security updates, hosting quality |

Recommend one, with the trade-off stated, and let the user decide (brand/architecture choice).

## 3. Catalog and product pages

- Product model: base product + variants (size, color, glaze…), each with its own SKU, price, stock and images. Unique handmade pieces: stock of 1 and a sold state that stays visible (it builds desire and SEO).
- Product page essentials: real photos (scale, texture, in use), price TTC including any eco-participation, what's included, dimensions/materials/care, availability and **delivery time and cost before the cart**, returns in one line, reviews if genuine, a single clear add-to-cart.
- Search and filters only when the catalog is big enough to need them; otherwise good categories and collections (see the Søstrene Grene reference for story-led collections).

## 4. Cart and checkout

- Guest checkout by default; account optional after purchase.
- Show the full cost early (shipping, taxes) — surprise costs at the last step are the top cause of abandonment.
- Few fields, correct autocomplete attributes, address autocompletion if available, clear inline errors.
- Payment: use the provider's hosted or embedded components (Stripe Checkout/Payment Element, Mollie Components) rather than handling card data, so card data never touches your server and PCI scope stays minimal. Enable SCA/3-D Secure flows (mandatory in the EU) and the local methods people use (cards, Apple Pay/Google Pay, PayPal; Bancontact/iDEAL for neighbors).
- Server side: compute totals on the server, never trust prices from the browser; verify webhooks by signature; make order creation idempotent (webhook retries happen); decrement stock atomically.
- The legal steps of a French B2C checkout (pre-contractual information, terms acceptance, the wording of the final order button, withdrawal information) are in **studio-compliance**: apply them here.

## 5. After the order

- Transactional emails: order confirmation (with the legally required details), shipping with tracking, delivery, refund. Send them from an authenticated domain (SPF, DKIM, DMARC) through a transactional provider.
- Returns and refunds: a written process, a simple return request, refunds through the original payment method.
- Invoices and accounting export; VAT handled correctly (EU One-Stop-Shop for cross-border B2C above the EU threshold — see studio-compliance).
- Shipping: carrier labels and tracking (Colissimo, Mondial Relay point relais, or an aggregator like Sendcloud/Boxtal); packaging weight and size drive cost.

## 6. Performance, SEO, accessibility

- Product and category pages server-rendered, fast on mobile, images responsive and compressed.
- Structured data (`Product`, `Offer`, `AggregateRating` only if reviews are real), unique titles and descriptions, canonical URLs for variants and filters.
- Accessibility is a legal requirement for many e-commerce services in the EU (European Accessibility Act; see studio-compliance for scope) and a conversion factor anyway: keyboard checkout, labels, contrast, error messages.

## 7. Trust checklist before launch

Contact details and a real address, legal pages, clear delivery and return policy, secure payment badges only from the actual provider, honest stock and delivery times, a working order flow tested end to end in the provider's test mode (including a refund and a failed payment). Then run studio-qa and, for anything with payments or personal data, the **security-privacy-reviewer** agent.
