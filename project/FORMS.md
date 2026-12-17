# Leads, delivery and visitor tracking

**All six forms validate locally. Nothing is submitted, emailed or saved by the reconstruction.** The original browser code reveals how requests were constructed. No live submission was made to check the destination, its response or its effects.

[Field inventory in both languages](contracts/forms.json) · [Local interaction code](runtime/forms.js) · [Recheck the field inventory](audit/forms.py)

## Three workflows

| Form and captured client | English / French | Expected fields and behaviour |
| --- | --- | --- |
| [`hero-quick-quote`](../archive/original/_next/static/chunks/dd0002ad3a0d61ad.js) | [Home](source/pages/en/main.html) / [Accueil](source/pages/fr/main.html) | Required `type` select with seven values and `office` initially selected. Required `washrooms` and `sites` numeric inputs with minimum 1 and the browser's default step of 1. Required `email` of type email. The result promises follow-up in one business day. There is no automatic price calculator. |
| [`full-quote`](../archive/original/_next/static/chunks/61d4b70b2520f0ba.js) | [Get a quote](source/pages/en/get-a-quote/main.html) / [Demander une soumission](source/pages/fr/demander-une-soumission/main.html) | Required `facilityType` select with eight options. The value is the localized option text. Required `washrooms` and `sites` as above, plus required text `cityProvince`, `name` and required email `email`. Five optional `services` checkboxes and optional `notes`. The result promises a response within two business days. |
| [`contact`](../archive/original/_next/static/chunks/9af88a708365c4ff.js) | [Contact](source/pages/en/contact/main.html) / [Contact](source/pages/fr/contact/main.html) | Required `name`, `email`, `message`. Contact bypasses native form validation. JavaScript rejects empty values after trimming, checks the email pattern and focuses the first invalid field. The result promises a reply within one business day. |

The [field inventory](contracts/forms.json) records 38 controls across the six forms, excluding submit buttons from the count. It contains the translated labels, options, checked and selected defaults, actual values, input types, minima, placeholders, textarea rows, submit labels and source chunk paths. The quote forms rely on native validation. They specify no email-domain policy or upper limit on site counts. Contact uses `/^[^\s@]+@[^\s@]+\.[^\s@]+$/` after trimming for validation. Editing a contact field clears its alert, `aria-invalid` and `aria-describedby`. The outgoing FormData itself uses field values as entered.

## Recovered request contract

The common browser helper reads `NEXT_PUBLIC_FORM_ENDPOINT` with fallback `/api/quote`. Its request is a JSON POST with `Content-Type` and `Accept` set to `application/json`. No alternate destination was visible in the capture. The original sends the form name and language (`en` or `fr`), followed by all successful FormData entries and the metadata below. The client uses the Fetch response's `ok` flag, so any 2xx response triggers its success state without inspecting a response body. Network errors and non-2xx responses trigger an error. Actual server validation, storage, status codes, mail routing and delivery remain unverified.

- **Repeated fields.** Browser numbers are serialized as strings. No checked services means the `services` key is absent. One selection yields a string, multiple selections an array in DOM order. The five service values remain English on both forms. The initial choice is `Sanitary disposal`. In contrast, the full quote's `facilityType` string uses the current language. An empty notes field becomes an empty string.
- **Attribution.** The [shared client](../archive/original/_next/static/chunks/e1644530c211a6bf.js) uses local storage key `lh_attr`. It retains the first touch and may replace an unattributed touch with a later attributed one. Its `referrer` is an external referring URL or null. Its `landing_page` contains path and query. Each is capped at 2,000 characters when captured. The `utm` object contains nonempty values up to 500 characters each for `utm_source`, `utm_medium`, `utm_campaign`, `utm_term`, `utm_content`, `gclid`, `msclkid`, `fbclid`, `ref`, or is null.
- **Context.** The optional `xp_vid` cookie supplies `visitor_id` or null. The `page` field contains the current pathname and query. The client adds `_site` and a UTC ISO timestamp `_ts`. A replacement backend should treat these fields as untrusted input.
- **Results.** The live scripts disable the active button while sending and display “Sending…” or “Envoi…”. Success replaces the form or full quote section. Failure leaves inputs intact. The [independent preview](runtime/forms.js) displays the original success copy inside an explicit offline simulation with a failure-message disclosure and a return button. It does not simulate a network delay, read visitor identifiers, create a request object, or persist form data. A non-submitting form method and the page's content security policy provide further safeguards.

Synthetic example of the full quote JSON, for contract tests in an isolated environment only.

```json
{
  "form": "full-quote",
  "lang": "fr",
  "facilityType": "Immeuble de bureaux",
  "washrooms": "12",
  "sites": "2",
  "cityProvince": "Montréal, QC",
  "services": ["Sanitary disposal", "Restocking"],
  "name": "Test",
  "email": "test@example.invalid",
  "notes": "",
  "attribution": {"referrer": null, "landing_page": "/fr", "utm": null},
  "visitor_id": null,
  "page": "/fr/demander-une-soumission",
  "_site": "tampons.ca",
  "_ts": "2026-12-17T12:00:00.000Z"
}
```

## Analytics and third parties

These observations come from the captured script code. The live browser reference blocked third-party execution and writes. Original service-side configuration, actual visitor identities, active experiments, variant copy, stored replays and reporting history cannot be recovered from these files.

| Client | Observable dependencies |
| --- | --- |
| [Heatmap script](../archive/third-party/app.wtf.ca/hm.js) and [replay recorder](../archive/third-party/app.wtf.ca/hm-record.js) | The async embed uses `app.wtf.ca/hm.js?p=tampons` with project key `tampons`. It can load the recorder, track movement, clicks, scrolling, focus, selections, errors and DOM snapshots. Under `/api/hm` it posts to `/sessions/start`, `/events/batch`, `/rr/batch` and `/sessions/end`. It uses `xp_vid` and session keys `hm_sid`, `hm_sampled`, `hm_start`. Input masking defaults on. Server configuration can change it. |
| [Experiment script](../archive/third-party/uhnwi.ai/xp.js) | The blocking embed names site `tampons` and hub `https://uhnwi.ai`. Client logic includes visit and engagement probes, consent mode, a visitor cookie, sticky assignments, possible pre-paint DOM changes and conversion events. POST paths include `/api/visit`, `/api/xp/assign`, `/api/xp/event`. The client references `conv_consent`, `xp_vid`, `xp_landing`, `xp_visited`, `xp_probed`, `xp_consent` and route-specific assignment storage. |
| Public search verification | The English head metadata contains a Google site verification tag. Separate access to the account and property must be retained. |
| Citation links | The [external link register](../docs/external-links.csv) records regulatory destinations. These require the visitor to follow an external link. No remote resources are needed for page rendering. |

## Work before relaunch

1. Recover existing leads, attachments if any, delivery history and account access from the owner or service provider. Confirm the intended recipient or CRM, routing per form and language, mailbox access, sending domain and reply handling. No public address proves which inbox received submissions.
2. Build a replacement server endpoint with field and size checks, spam controls, safe handling of repeated values, duplicate prevention, durable recording, retry monitoring and a retention policy. Keep service credentials on the server. Prepare approved bilingual email templates and verify sender authorization, forwarding, authentication and bounce handling.
3. In a separate staging build, adapt the offline handler, non-submitting form method and connection restrictions together. Use an isolated test inbox, synthetic records and a replacement backend. Verify all six forms, repeated and absent services, both languages, error recovery and delivery through to the receiving system. Confirm the response-time promises with the team.
4. Review the privacy notice, collection purpose, consent settings, retention and masking before enabling any measurement or replay. Transfer historical analytics and experiment reports independently. Check conversion accuracy against accepted leads. A submit event alone does not demonstrate delivery.
