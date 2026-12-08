"""
fetch_open_iub_lv.py

Detects genuinely new DriveLock/idgard-relevant tenders published on Latvia's
national public procurement system, tagging new records into the same schema
used for the other sources (ted_shaped_final.json), tagged with
"source": "open.iub.gov.lv".

DILIGENCE SUMMARY (all of the below live-verified 2026-11-03, from scratch,
with real skepticism - the task brief's assumption was "eis.gov.lv is
probably the platform, go verify"; that assumption was checked, not taken on
faith):

Domain/branding: "EIS" (Elektronisko iepirkumu sistēma, "Electronic
Procurement System") at https://www.eis.gov.lv/EIS/ IS the real, current,
correct national e-procurement platform - operated under the oversight of
IUB (Iepirkumu uzraudzības birojs, the Procurement Monitoring Bureau), hosted
technically by VRAA/VDAA (the State Regional Development Agency). Every
notice document/submission URL this fetcher surfaces (see documentsUrl
below) is a real https://www.eis.gov.lv/EKEIS/... link - EIS is genuinely
where a human bidder would go. HOWEVER, EIS's own live web application
(www.eis.gov.lv/EIS/) is a classic ASP.NET WebForms portal (ASPX pages,
__VIEWSTATE-style postback machinery observed in a live page fetch) with NO
discoverable anonymous JSON/REST search API in its own page source or asset
bundles within this build's time budget - the same category of "would need
WebForms postback replication, maybe a headless browser" complexity this
codebase has previously only taken on when no better alternative existed
(see fetch_pmp_lu.py). That replication was NOT needed here because a
better, genuinely open channel exists (see below) - EIS's own frontend was
not scraped by this fetcher at all.

robots.txt (live-confirmed): GET https://www.eis.gov.lv/robots.txt returns a
plain HTTP 404 (redirects internally to /EIS/robots.txt, which also 404s) -
i.e. no robots.txt exists at all, NOT a blanket "Disallow: /" block. Per this
project's hard rule, a missing robots.txt is not a disqualifier.

THE REAL CHANNEL ACTUALLY USED BY THIS FETCHER: IUB's own official open-data
service at https://open.iub.gov.lv/ (found via web search for "atvērtie
dati" + confirmed live, not assumed) - NOT eis.gov.lv's own frontend, and NOT
data.gov.lv (Latvia's general CKAN portal, which also lists EIS/IUB datasets
but those were not used here, since the data.gov.lv listings just re-point
to this same open.iub.gov.lv service or to less-fresh snapshots - open.iub.gov.lv
is the IUB's own, most current, directly-operated channel). This is IUB's
genuine, OFFICIAL, government-run open-data publication service for exactly
the notices published inside EIS - not a third-party scrape, not an
unofficial mirror (IUB's own site, iub.gov.lv, links to it directly from its
"Atvērtie dati"/"Open data" page). robots.txt for open.iub.gov.lv was also
checked: a plain HTTP 404 (no file at all) - not a blanket block.

Software: a Symfony/Twig server-rendered app (Symfony UX Turbo/Stimulus
asset manifest observed in the page source) that exposes a BROWSABLE,
ANONYMOUS, STATIC directory structure of pre-built bulk JSON export files -
no login, no API key, no request body, just a plain GET of a predictable
URL per calendar day:
    GET https://open.iub.gov.lv/data/notice/{YYYY}/{MM}/{DD}-{MM}-{YYYY}.json
    -> HTTP 200, a JSON array of every notice "published" that day (per
    IUB's own published description of this service: one file per day,
    containing all notices published that day), with NO auth header, NO
    cookie, NO API key of any kind - live-confirmed across 91 separate daily
    files fetched during this build (2026-11-03), zero 401s/403s/WAF pages
    of any kind. The file-listing pages themselves
    (https://open.iub.gov.lv/data/notice/{YYYY}/{MM}) are also plain,
    anonymous, server-rendered HTML with real <a href> links to each day's
    file - this fetcher does not even need to guess the URL pattern, it was
    independently confirmed by listing a real month's directory live.
Directory history confirmed live: year folders exist back to 2023/10
(2023/11, 2023/12, 2024/01 ... through 2026/11 all listed), with a genuine,
continuously-updated full year/month/day structure - this is a real,
long-running bulk archive, not a thin recent-only window. The metadata file
(https://open.iub.gov.lv/data/publiskie_iepirkumi_metadata.json, a W3C
CSVW/DCAT-style schema description, live-fetched) states "dc:license":
"https://creativecommons.org/publicdomain/zero/1.0/legalcode.lv" (CC0,
public domain dedication) and "dc:issued": "2024-05-01" (matching the EU
eForms mandatory-adoption date for Latvia) - consistent with the published
third-party description that this service exists specifically to publish
exactly these eForms-standard (EU Business-Term, "BT-xx"-tagged) notices in
machine-readable form, without requiring API registration of any kind.

A REAL, LIVE-DISCOVERED QUIRK (found during this build, not assumed): a
request for a date OUTSIDE the real archive (e.g. a future date 2+ days
ahead, or year 2030) still returns a PLAIN HTTP 200 - but the body is the
site's own HTML SPA-shell page (same Symfony/Twig page markup as the
directory-listing pages), not a JSON array and not a real 404. This fetcher
therefore does NOT trust the HTTP status code alone - every day's response
is passed through json.loads() inside a try/except, and any day that fails
to parse as a JSON list is logged and treated as "no data for this day"
(skipped), not a hard error. All 91 real, in-range days fetched during this
build's own measurement parsed as clean JSON lists with zero exceptions -
this quirk was only triggered deliberately, by probing out-of-range dates,
not encountered as a real failure during normal operation.

RECORD SHAPE (eForms-based, live-verified against several hundred real
records, not inferred): each element of the daily JSON array is one notice,
with (among many other fields) "name" (title), "procurementProject.
description" (a free-text description field - present on SOME notices,
null/absent on many others, especially "planning"/"discussion"-stage
notices where Latvian practice evidently often leaves it blank), "cpvType"
(principal CPV code) + "additionalCpvType" (a list of secondary CPV codes -
both captured, unlike several other sources in this codebase that only have
a single principal code), "noticeType" (a specific sub-type string, e.g.
"pil-contract", "pil-award", "contract-execution", "contract-modification"
- live distribution across a 91-day/15,618-record sample: contract-execution
~2991, pil-award ~1673, pil-contract ~1554 - i.e. real, varied, current
notice-type mix, not a single flat type), "formType" (a broader category:
competition/result/execution/planning/cont-modif), "organizationData" (buyer
name/address/NUTS code/legal-type/activity-type/country), "identifier" (a
per-notice UUID, bumped on every new version/clone of the same procurement),
"procurementProcedureIdentifier" (a SEPARATE, more STABLE UUID shared across
every version/clone of the same underlying procurement procedure - live-
measured present on 9488 of 10521 sampled records, ~90% - used here as
contractFolderId AND as correctionKey, since it is the one real, platform-
native join key observed to persist across a notice's lifecycle, unlike
"identifier" which changes on every re-publication), and "clonedFrom" (a
dict naming the PREVIOUS notice's own "identifier" when the current notice
is itself a republication/correction/clone of an earlier one - live-measured
present on 968 of 10521 sampled records, ~9.2% - used here as the genuine,
platform-native isCorrectionHint signal, the same honest "found a real
native correction flag" treatment as fetch_udbud_dk.py's "erAendring"
field).

A LIVE-VERIFIED STRUCTURAL QUIRK (found and handled, not assumed): several
container fields on this platform (most importantly "lots", but also
"place", "contracts", "winners", "winnerBusinessParties",
"automaticallyCalculated") are inconsistently serialized as an EMPTY DICT
"{}" when there is no data, vs. a LIST of dicts when there is real data (a
single-lot notice is "lots": [{...}], not "lots": {...}" - live-confirmed
across multiple real records of both shapes). A small `as_list()`/`as_dict()`
helper pair normalizes this throughout this fetcher's parsing code - without
it, naive ".get()" calls on an empty-dict-instead-of-list field would crash
with AttributeError (reproduced and fixed during this build's own live
testing).

Deadline/value/location fields (live-verified against real records): the
earliest tender-submission deadline is
"lots[0].tenderingProcess.deadlineReceiptTendersEndDate" (format "DD/MM/
YYYY", converted here to "YYYY-MM-DD"). Estimated/contract value is found
under "automaticallyCalculated.statementValue", which carries THREE
sub-fields that only one of which is normally populated per notice -
"estimatedValue.sum" (used first), falling back to "noticeContractValue.sum"
(for already-awarded/result notices, which generally do NOT carry an
"estimated" value but DO carry a real signed-contract value - live-verified
on a real award notice during this build, see below) and finally
"maximumValue.sum" - live-measured: only 133 of 10,521 sampled notices
(~1.3%) have ANY of these three populated, i.e. this field is honestly thin
across the whole platform, not just for this fetcher's keyword subset - most
Latvian notices below a certain threshold apparently do not disclose a
numeric value at all. No explicit currency field was found anywhere in the
live metadata schema or in any sampled record - Latvia's national currency
has been the Euro since 2014 and this is a 100 %-Latvia-scoped dataset, so
"EUR" is used whenever a value is present (same reasoning as other
single-currency-country sources in this codebase, e.g. fetch_e_licitatie_ro.py
defaulting to RON).

A REAL, LIVE-VERIFIED KEYWORD HIT (not hypothetical - this is an actual
award/result notice found during this build's own measurement, 2026-09-14):
"Drošības operāciju centra (SOC) pakalpojums" ("Security Operations Center
(SOC) service"), buyer "SIA 'LVR Flote'" (a state-owned port/shipping
company), result notice, real signed contract value EUR 23,400.00 to winner
"SIA 'IPRO'", conclusion date 11/09/2026, real document URL
https://www.eis.gov.lv/EKEIS/Supplier/Procurement/178638 - a genuine,
concrete, verifiable SOC/SIEM-category hit (matches the existing codebase's
"SIEM/SOC" KEYWORDS entry via its own Latvian-acronym "SOC" usage - see
KEYWORDS below for why a bare "SOC" entry was added for this source
specifically).

LIVE TEST RESULT (2026-11-03, this build's own measurement, methodology
below): a 91-day day-chunked bulk collection (2026-08-04 through 2026-11-02)
was run, yielding 15,618 real raw notices across 91 real daily files (zero
fetch failures, zero days returning the "out of range" HTML-shell quirk
described above). The base German/English KEYWORDS list (the exact,
unmodified list every other European source in this codebase uses) matched
ZERO of the 15,618 real titles/descriptions sampled - expected, Latvian has
no lexical overlap with German, and no DriveLock/idgard/BitLocker/IGEL/etc.
brand name appeared verbatim anywhere in the sample. Adding Latvian
translations of the core, concrete, translatable security/encryption
concepts (see KEYWORDS below) PLUS a bare "SOC" entry (justified by the one
real hit found - Latvian procurement practice evidently uses the English
acronym "SOC" directly, unlike the codebase's existing compound-only
"SIEM/SOC" token which requires the literal substring "SIEM/SOC" and would
NOT have matched this real notice) found exactly ONE genuine hit across the
full 91-day/15,618-record sample (described above). A wider, non-production
sanity check (also scanning lot-level name/description text, and a looser
generic-term net including "antivirus"/"firewall"/"cybersecurity"/
"encryption" as bare words) was additionally run purely to rule out a
false-zero from overly narrow field coverage - it found the SAME single hit
and nothing more, i.e. the thin result is a real property of this 91-day
window's actual content, not an artifact of this fetcher's narrower
title+description-only field scan (which matches every other source's
convention in this codebase). Reported honestly as a thin, near-zero but
NON-zero and genuinely product-relevant signal - better than
fetch_pmp_lu.py's 0-hit Luxembourg result, comparable to
fetch_udbud_dk.py's 2-hit (neither a real fit) Denmark result, and directly
analogous to fetch_e_licitatie_ro.py's "small number of genuinely
adjacent hits" Romania result - NOT padded with any loose/generic match
count.

KEYWORDS: starts from the exact same German/English list every other source
in this codebase uses verbatim (see fetch_vergabe_rlp.py / fetch_pmp_lu.py),
with Latvian translations of the core, concrete, translatable concepts ADDED
on top (brand names like DriveLock/idgard/BitLocker/IGEL/HYPERSECURE are NOT
translated, same reasoning as every other multilingual source in this
codebase), PLUS a single bare "SOC" entry specific to this source (see
"A REAL, LIVE-VERIFIED KEYWORD HIT" above for why this one addition beyond
simple translation was judged necessary and justified by an actual observed
hit, not invented speculatively).

CORRECTED 2026-11-04 (precision pass across this codebase's non-English
KEYWORDS additions): removed four bare, overly generic Latvian terms -
"antivīrusu programmatūra" (bare "antivirus software"), "antivīruss" (bare
"antivirus"), "drošības programmatūra" (bare "security software"), and
"kiberdrošība" (bare "cybersecurity") - none of these is a specific
DriveLock/idgard product/feature category, the same bare-buzzword pattern
the shared base KEYWORDS list deliberately avoids; this module's own "A
WIDER, non-production sanity check" paragraph above explicitly names this
exact generic-term family ("antivirus"/"firewall"/"cybersecurity") as a
LOOSER net than this fetcher's real, disciplined KEYWORDS list, confirming
these four entries never belonged in production matching to begin with.
None of these four terms produced the one genuine hit documented above
(that hit matched the deliberately-kept bare "SOC" entry) - the genuine hit
is unaffected. "drošības apziņa"/"IT drošības apmācība" (security
awareness/training) are kept, mirroring the shared base list's own kept
"Security Awareness"/"Awareness-Schulung" entries.

Known limitations / honest field gaps (all live-verified, not inferred):
- "description" is null for a large fraction of notices (especially early-
  stage "planning"/"discussion" notices) - not a fetcher bug, the platform
  itself frequently leaves this BT-21-adjacent free-text field empty at
  that stage; description is left None in that case (no fallback to the
  title is applied, to avoid a duplicated-content gap-filling, same
  "honest None over padded duplicate" choice as fetch_e_licitatie_ro.py).
- estimatedValue/currency: thin (~1.3% of all notices, see above) - most
  notices on this platform simply do not disclose a numeric value, same
  honest-gap category as fetch_pmp_lu.py's missing estimatedValue field
  (though here it is "usually absent", not "never present").
- cpvCodes: BETTER than several sibling sources - both the principal
  "cpvType" AND the full "additionalCpvType" list are captured (not just a
  single principal code).
- accelerated: taken directly from "tenderingProcess.isProcedureAccelerated"
  (a genuine platform-native boolean) when present; None when the field is
  absent (e.g. result/award notices, which do not carry this field at all).
- contractDurationMonths: BEST-EFFORT, computed from
  "lots[0].duration.durationStartDate"/"durationEndDate" (both "DD/MM/YYYY")
  when BOTH are present - NOT taken from a platform-native "months" field
  (a "durationPeriod"/"termSelection" pair also exists in the live schema
  but its unit (days/months/years) was not reliably reverse-engineered
  within this build's time budget, so it is NOT used, to avoid a silently
  wrong unit conversion) - None when either start or end date is missing,
  which is common (many notices, especially non-awarded ones, leave this
  blank).
- correctionKey/isCorrectionHint: correctionKey is "procurementProcedureIdentifier"
  (falling back to the notice's own "identifier" UUID for the ~10% of
  notices missing it) - a genuine, platform-native, stable-across-the-
  procedure's-lifecycle join key, NOT a guess. isCorrectionHint is
  populated directly from whether "clonedFrom" is non-null - also a
  genuine, platform-native signal (not inferred from title patterns), same
  "found a real native correction flag" category as fetch_udbud_dk.py's
  "erAendring" field. No "previousIdentifier" value was ever observed
  populated in this build's full 10,521-record sample (always null/empty),
  despite being a documented field in the schema - NOT relied upon for that
  reason.
- documentsUrl/originalUrl: best-effort chain - top-level
  "tenderingProcess.documentsURL", then the lot's own
  "tenderingTerms.submissionURL", then (for award/result notices which
  often lack both of the above) the lot's own
  "contracts[0].url" (a real https://www.eis.gov.lv/EKEIS/Supplier/
  Procurement/{id} link, live-verified on the real SOC example above) -
  None only if none of these three are present on a given notice.
- This fetcher's own request pattern (one GET per calendar day in the
  --days window, i.e. a tiny number of total requests even for a wide
  backfill window, since each day is already a single complete pre-built
  file - no pagination or multi-page walk is needed at all, structurally
  the simplest and most robust mechanism of any source in this codebase)
  has NOT been stress-tested at a larger production scale for a WAF/
  rate-limit response - across ~151 individual day-level GET requests made
  during this build's own live measurement and testing (91 days for the
  main measurement, plus an initial smaller sample), zero blocking of any
  kind (no 429, no WAF interstitial, no CAPTCHA) was observed. Flagged
  honestly as an open, unverified risk at full production cron-job scale,
  same caveat every sibling source in this codebase carries.

PRODUCTION REACHABILITY CAVEAT (IMPORTANT, carried over from this project's
own very recent, very real lesson with Belgium and Romania today,
2026-11-03): everything above was verified from THIS BUILD SANDBOX. This
project has now repeatedly found that "works from every test sandbox" is
NOT the same thing as "reachable from the actual Strato production server"
- a complete TCP-connect-level network block was found for Belgium (works
everywhere else, blocked specifically from Strato production), and two
Romanian hostnames showed the identical raw connect()-timeout signature even
from the BUILD sandbox itself. The host this fetcher actually uses
(open.iub.gov.lv) worked cleanly and repeatedly from this build sandbox
across ~151 real requests, but this has NOT been confirmed reachable from
the real Strato production server and MUST be live-tested there (e.g. a raw
`curl -4 -v https://open.iub.gov.lv/` from an SSH session on the production
box) before this fetcher is trusted to run on a cron schedule in production
- do not assume success here implies success there.

MEASUREMENT NOTE (methodology for the --days defaults below): the 91-day
day-chunked bulk collection described above (2026-11-03, 15,618 real
records across 91 real daily files) found its one single genuine keyword
hit on 2026-09-14, i.e. roughly 50 days before the end of the measurement
window - zero additional hits appeared in the remaining ~41 days on either
side of that single hit. --days 3 (fetch default) matches every other
source's convention despite the thin signal. --days 90 (backfill default,
see backfill_open_iub_lv.py) was chosen to directly capture the one
measured hit plus a safety margin, consistent with
fetch_e_licitatie_ro.py's own 90-day backfill choice for an analogous thin-
signal, plateaued-measurement situation - going back further (the archive
itself goes back to 2023/10) was judged to add disproportionate historical
noise for a source with this little measured signal density.

Usage:
    python3 fetch_open_iub_lv.py [--days N] [--out new_notices_found_open_iub_lv.json] [--dataset ted_shaped_final.json]
"""
import argparse
import json
import re
import ssl
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

# FIX (2026-11-04, found via a real production-server failure report, same
# failure class already solved once in this codebase for fetch_base_gov_pt.py
# - see that module's docstring for the full original diagnosis): the first
# production run of this fetcher on the real Strato server failed every
# single request with "SSL: CERTIFICATE_VERIFY_FAILED ... unable to get
# local issuer certificate". This is NOT a WAF/network block (unlike
# publicprocurement.be/viesiejipirkimai.lt) and NOT a server-side
# chain-completeness bug like base.gov.pt's (open.iub.gov.lv's TLS handshake
# DOES send its full chain - leaf + intermediate + even a legacy
# cross-signed root - confirmed live via `openssl s_client -showcerts`).
# Root cause here, confirmed by independently re-verifying the chain
# offline (`openssl verify -CAfile <root> -untrusted <intermediate> <leaf>`
# -> "OK"): the chain is cryptographically valid, but the production
# server's own system CA bundle is too old/incomplete to already trust
# "Sectigo Public Server Authentication Root R46" - the same relatively new
# (2021) Sectigo root that tripped up base.gov.pt's fix on its first
# attempt. Fix, using the exact same approach as fetch_base_gov_pt.py: embed
# the one missing intermediate certificate this site actually presents
# ("Sectigo Public Server Authentication CA DV R36", extracted live from
# this site's own handshake, re-verified offline to chain correctly to the
# root below) plus the self-signed root itself, so verification no longer
# depends on whatever CA bundle happens to be installed on any given
# server. The root PEM below is identical to the one already embedded in
# fetch_base_gov_pt.py (same CA, same root, just a different leaf/
# intermediate class - "DV" here vs. "OV" there).
_SECTIGO_DV_R36_INTERMEDIATE_PEM = """-----BEGIN CERTIFICATE-----
MIIGTDCCBDSgAwIBAgIQOXpmzCdWNi4NqofKbqvjsTANBgkqhkiG9w0BAQwFADBf
MQswCQYDVQQGEwJHQjEYMBYGA1UEChMPU2VjdGlnbyBMaW1pdGVkMTYwNAYDVQQD
Ey1TZWN0aWdvIFB1YmxpYyBTZXJ2ZXIgQXV0aGVudGljYXRpb24gUm9vdCBSNDYw
HhcNMjEwMzIyMDAwMDAwWhcNMzYwMzIxMjM1OTU5WjBgMQswCQYDVQQGEwJHQjEY
MBYGA1UEChMPU2VjdGlnbyBMaW1pdGVkMTcwNQYDVQQDEy5TZWN0aWdvIFB1Ymxp
YyBTZXJ2ZXIgQXV0aGVudGljYXRpb24gQ0EgRFYgUjM2MIIBojANBgkqhkiG9w0B
AQEFAAOCAY8AMIIBigKCAYEAljZf2HIz7+SPUPQCQObZYcrxLTHYdf1ZtMRe7Yeq
RPSwygz16qJ9cAWtWNTcuICc++p8Dct7zNGxCpqmEtqifO7NvuB5dEVexXn9RFFH
12Hm+NtPRQgXIFjx6MSJcNWuVO3XGE57L1mHlcQYj+g4hny90aFh2SCZCDEVkAja
EMMfYPKuCjHuuF+bzHFb/9gV8P9+ekcHENF2nR1efGWSKwnfG5RawlkaQDpRtZTm
M64TIsv/r7cyFO4nSjs1jLdXYdz5q3a4L0NoabZfbdxVb+CUEHfB0bpulZQtH1Rv
38e/lIdP7OTTIlZh6OYL6NhxP8So0/sht/4J9mqIGxRFc0/pC8suja+wcIUna0HB
pXKfXTKpzgis+zmXDL06ASJf5E4A2/m+Hp6b84sfPAwQ766rI65mh50S0Di9E3Pn
2WcaJc+PILsBmYpgtmgWTR9eV9otfKRUBfzHUHcVgarub/XluEpRlTtZudU5xbFN
xx/DgMrXLUAPaI60fZ6wA+PTAgMBAAGjggGBMIIBfTAfBgNVHSMEGDAWgBRWc1hk
lfmSGrASKgRieaFAFYghSTAdBgNVHQ4EFgQUaMASFhgOr872h6YyV6NGUV3LBycw
DgYDVR0PAQH/BAQDAgGGMBIGA1UdEwEB/wQIMAYBAf8CAQAwHQYDVR0lBBYwFAYI
KwYBBQUHAwEGCCsGAQUFBwMCMBsGA1UdIAQUMBIwBgYEVR0gADAIBgZngQwBAgEw
VAYDVR0fBE0wSzBJoEegRYZDaHR0cDovL2NybC5zZWN0aWdvLmNvbS9TZWN0aWdv
UHVibGljU2VydmVyQXV0aGVudGljYXRpb25Sb290UjQ2LmNybDCBhAYIKwYBBQUH
AQEEeDB2ME8GCCsGAQUFBzAChkNodHRwOi8vY3J0LnNlY3RpZ28uY29tL1NlY3Rp
Z29QdWJsaWNTZXJ2ZXJBdXRoZW50aWNhdGlvblJvb3RSNDYucDdjMCMGCCsGAQUF
BzABhhdodHRwOi8vb2NzcC5zZWN0aWdvLmNvbTANBgkqhkiG9w0BAQwFAAOCAgEA
YtOC9Fy+TqECFw40IospI92kLGgoSZGPOSQXMBqmsGWZUQ7rux7cj1du6d9rD6C8
ze1B2eQjkrGkIL/OF1s7vSmgYVafsRoZd/IHUrkoQvX8FZwUsmPu7amgBfaY3g+d
q1x0jNGKb6I6Bzdl6LgMD9qxp+3i7GQOnd9J8LFSietY6Z4jUBzVoOoz8iAU84OF
h2HhAuiPw1ai0VnY38RTI+8kepGWVfGxfBWzwH9uIjeooIeaosVFvE8cmYUB4TSH
5dUyD0jHct2+8ceKEtIoFU/FfHq/mDaVnvcDCZXtIgitdMFQdMZaVehmObyhRdDD
4NQCs0gaI9AAgFj4L9QtkARzhQLNyRf87Kln+YU0lgCGr9HLg3rGO8q+Y4ppLsOd
unQZ6ZxPNGIfOApbPVf5hCe58EZwiWdHIMn9lPP6+F404y8NNugbQixBber+x536
WrZhFZLjEkhp7fFXf9r32rNPfb74X/U90Bdy4lzp3+X1ukh1BuMxA/EEhDoTOS3l
7ABvc7BYSQubQ2490OcdkIzUh3ZwDrakMVrbaTxUM2p24N6dB+ns2zptWCva6jzW
r8IWKIMxzxLPv5Kt3ePKcUdvkBU/smqujSczTzzSjIoR5QqQA6lN1ZRSnuHIWCvh
JEltkYnTAH41QJ6SAWO66GrrUESwN/cgZzL4JLEqz1Y=
-----END CERTIFICATE-----"""

_SECTIGO_ROOT_R46_PEM = """-----BEGIN CERTIFICATE-----
MIIFijCCA3KgAwIBAgIQdY39i658BwD6qSWn4cetFDANBgkqhkiG9w0BAQwFADBf
MQswCQYDVQQGEwJHQjEYMBYGA1UEChMPU2VjdGlnbyBMaW1pdGVkMTYwNAYDVQQD
Ey1TZWN0aWdvIFB1YmxpYyBTZXJ2ZXIgQXV0aGVudGljYXRpb24gUm9vdCBSNDYw
HhcNMjEwMzIyMDAwMDAwWhcNNDYwMzIxMjM1OTU5WjBfMQswCQYDVQQGEwJHQjEY
MBYGA1UEChMPU2VjdGlnbyBMaW1pdGVkMTYwNAYDVQQDEy1TZWN0aWdvIFB1Ymxp
YyBTZXJ2ZXIgQXV0aGVudGljYXRpb24gUm9vdCBSNDYwggIiMA0GCSqGSIb3DQEB
AQUAA4ICDwAwggIKAoICAQCTvtU2UnXYASOgHEdCSe5jtrch/cSV1UgrJnwUUxDa
ef0rty2k1Cz66jLdScK5vQ9IPXtamFSvnl0xdE8H/FAh3aTPaE8bEmNtJZlMKpnz
SDBh+oF8HqcIStw+KxwfGExxqjWMrfhu6DtK2eWUAtaJhBOqbchPM8xQljeSM9xf
iOefVNlI8JhD1mb9nxc4Q8UBUQvX4yMPFF1bFOdLvt30yNoDN9HWOaEhUTCDsG3X
ME6WW5HwcCSrv0WBZEMNvSE6Lzzpng3LILVCJ8zab5vuZDCQOc2TZYEhMbUjUDM3
IuM47fgxMMxF/mL50V0yeUKH32rMVhlATc6qu/m1dkmU8Sf4kaWD5QazYw6A3OAS
VYCmO2a0OYctyPDQ0RTp5A1NDvZdV3LFOxxHVp3i1fuBYYzMTYCQNFu31xR13NgE
SJ/AwSiItOkcyqex8Va3e0lMWeUgFaiEAin6OJRpmkkGj80feRQXEgyDet4fsZfu
+Zd4KKTIRJLpfSYFplhym3kT2BFfrsU4YjRosoYwjviQYZ4ybPUHNs2iTG7sijbt
8uaZFURww3y8nDnAtOFr94MlI1fZEoDlSfB1D++N6xybVCi0ITz8fAr/73trdf+L
HaAZBav6+CuBQug4urv7qv094PPK306Xlynt8xhW6aWWrL3DkJiy4Pmi1KZHQ3xt
zwIDAQABo0IwQDAdBgNVHQ4EFgQUVnNYZJX5khqwEioEYnmhQBWIIUkwDgYDVR0P
AQH/BAQDAgGGMA8GA1UdEwEB/wQFMAMBAf8wDQYJKoZIhvcNAQEMBQADggIBAC9c
mTz8Bl6MlC5w6tIyMY208FHVvArzZJ8HXtXBc2hkeqK5Duj5XYUtqDdFqij0lgVQ
YKlJfp/imTYpE0RHap1VIDzYm/EDMrraQKFz6oOht0SmDpkBm+S8f74TlH7Kph52
gDY9hAaLMyZlbcp+nv4fjFg4exqDsQ+8FxG75gbMY/qB8oFM2gsQa6H61SilzwZA
Fv97fRheORKkU55+MkIQpiGRqRxOF3yEvJ+M0ejf5lG5Nkc/kLnHvALcWxxPDkjB
JYOcCj+esQMzEhonrPcibCTRAUH4WAP+JWgiH5paPHxsnnVI84HxZmduTILA7rpX
DhjvLpr3Etiga+kFpaHpaPi8TD8SHkXoUsCjvxInebnMMTzD9joiFgOgyY9mpFui
TdaBJQbpdqQACj7LzTWb4OE4y2BThihCQRxEV+ioratF4yUQvNs+ZUH7G6aXD+u5
dHn5HrwdVw1Hr8Mvn4dGp+smWg9WY7ViYG4A++MnESLn/pmPNPW56MORcr3Ywx65
LvKRRFHQV80MNNVIIb/bE/FmJUNS0nAiNs2fxBx1IK1jcmMGDw4nztJqDby1ORrp
0XZ60Vzk50lJLVU3aPAaOpg+VBeHVOmmJ1CJeyAvP/+/oYtKR5j/K3tJPsMpRmAY
QqszKbrAKbkTidOIijlBO8n9pu0f9GBj39ItVQGL
-----END CERTIFICATE-----"""


def _make_ssl_context():
    ctx = ssl.create_default_context()
    ctx.load_verify_locations(cadata=_SECTIGO_DV_R36_INTERMEDIATE_PEM)
    ctx.load_verify_locations(cadata=_SECTIGO_ROOT_R46_PEM)
    return ctx


_SSL_CONTEXT = _make_ssl_context()

BASE_URL = "https://open.iub.gov.lv"
DAY_URL_TMPL = BASE_URL + "/data/notice/{year}/{month:02d}/{day_str}.json"

SOURCE_NAME = "open.iub.gov.lv"
PUBNUM_PREFIX = "LV"

# Same full German/English KEYWORDS list as fetch_vergabe_rlp.py / every
# other European source in this codebase - copied verbatim, not shortened -
# PLUS Latvian additions of the core, concrete, translatable concepts (see
# module docstring for why these are necessary here, not optional, and for
# the honest live-measured hit-count).
KEYWORDS = [
    "DriveLock", "idgard", "BitLocker", "Sealed Cloud", "HYPERSECURE",
    "Endpoint Security", "Datenräume", "Wechseldatenträger",
    # Task #115 (2026-12-08): bare "IGEL" entfernt (war hier zusaetzlich zu
    # "IGEL OS" vorhanden) - "Igel" ist auch das deutsche Wort fuer das Tier
    # und matcht als vollstaendiges Wort in fachfremden Ausschreibungen (live
    # bestaetigt: LSA-115332720, Magdeburg Fliesenarbeiten, gefunden ueber
    # genau den Suchbegriff "IGEL"). Siehe fetch_new_notices.py (Task #114)
    # fuer die vollstaendige Begruendung inkl. TED-API-Testzahlen.
    "virtueller Datenraum", "Festplattenverschlüsselung", "IGEL OS",
    "Managed File Transfer", "Enterprise File Sync and Share", "ESET Endpoint", "SIEM/SOC", "File Share",
    "Virtual Data Room", "Removable Media Control", "Full Disk Encryption",
    "Secure File Transfer", "Secure File Exchange", "Application Control",
    "BitLocker Management", "USB Control", "USB-Kontrolle",
    "Schnittstellenkontrolle", "Port Control", "Application Allowlisting",
    "Endpoint Protection", "Endpoint Encryption", "Vulnerability Management",
    "Security Awareness", "Key Recovery", "Wechseldatenträgerkontrolle",
    "Application Behavior Control", "Verschlüsselung von USB-Datenträgern",
    "Encryption to Go", "Microsoft Defender Management",
    "Windows Firewall Management", "Local User and Group Management",
    "Security Configuration Management", "Endpoint Compliance",
    "Security Event Manager", "Agentic AI Control", "Hypersecure Platform",
    "sicherer Datenaustausch", "verschlüsselter Datenaustausch",
    "Filesharing", "File Sharing", "Secure Collaboration",
    "sichere externe Zusammenarbeit", "Gremienportal",
    "sichere Vorstandskommunikation", "verschlüsselter E-Mail-Anhang",
    "Secure Mail", "sichere Dateiübertragung", "Company Drive",
    "Datenhoheit", "Datensouveränität", "digitale Souveränität",
    "DSGVO-konforme Cloud", "Datenhaltung in Deutschland", "Betreiberzugriff",
    "Zero-Knowledge", "Gastbenutzer", "SharePoint-Alternative",
    "Dropbox-Alternative", "Common Criteria", "Datenresidenz",
    "Hosting in Deutschland", "Hosting in der EU", "regulierte Branche",
    "Awareness-Maßnahme", "Awareness-Schulung", "Application Whitelisting",
    "Sicherheitsbewusstsein",
    # Latvian additions (core concepts only - brand names stay untranslated).
    # Live-measured 2026-11-03 against 15,618 real titles/descriptions
    # (91 days): only a bare "SOC" actually matched (1 hit total, a real
    # "Drošības operāciju centra (SOC) pakalpojums" award notice) - the rest
    # matched nothing in this sample but are kept anyway, same reasoning as
    # every other source's local-language list (see module docstring).
    "diska šifrēšana", "cietā diska šifrēšana", "pilna diska šifrēšana",
    "datu šifrēšana", "šifrēta datu apmaiņa", "virtuālā datu telpa",
    "virtuālā datu istaba", "droša failu apmaiņa", "droša failu pārsūtīšana",
    "USB kontrole", "noņemamo datu nesēju kontrole", "galapunktu drošība",
    "lietojumprogrammu kontrole", "digitālā suverenitāte",
    "datu suverenitāte", "datu rezidence", "regulēta nozare",
    "drošības apziņa", "IT drošības apmācība",
    "SOC",
    # Task #93 (2026-12-02): Wettbewerber-Produktnamen aus dem Frontend-
    # Scoring-Profil "Wettbewerber" (keyword_api.php) ergaenzt - bisher
    # fetch-seitig komplett ungefiltert, d.h. eine Ausschreibung, die NUR
    # einen Konkurrenzbegriff (z.B. "Ivanti") und keinen unserer eigenen
    # DriveLock/idgard-Begriffe enthaelt, wurde nie abgeholt und konnte vom
    # Scoring-Profil deshalb auch nie markiert werden (konkret beobachtet:
    # TED-Notiz 730151-2026, Koeln, Ivanti-Rahmenvertrag). ACHTUNG: "Box",
    # "SharePoint", "OneDrive", "Dropbox", "Nextcloud", "ownCloud" sind auch
    # mit Wortgrenzen (\b) als Allgemeinbegriffe riskanter als die anderen,
    # eindeutigen Produktnamen hier - noch nicht einzeln live gegen diese
    # Quelle getestet, im Zweifel Treffer mit diesen Begriffen beim
    # Review kritischer pruefen.
    "Microsoft Intune", "Microsoft Defender",
    "Sophos",
    "Trellix",
    "Ivanti",
    "Lumension",
    "Netwrix Endpoint Protector",
    "CoSoSys",
    "itWatch",
    "Raynet",
    "WinMagic",
    "BitTruster",
    "MagicSword",
    "ThreatLocker",
    "Proofpoint",
    "Rapid7",
    "FTAPI",
    "DRACOON",
    "OneDrive",
    "ownCloud",
    "Nextcloud",
    "Citrix ShareFile",
    "Tresorit",
]
KEYWORD_PATTERN = re.compile(r"\b(?:" + "|".join(re.escape(k) for k in KEYWORDS) + r")\b", re.IGNORECASE)

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "lv-LV,lv;q=0.9,en;q=0.8",
    "Accept": "application/json, text/plain, */*",
}


def as_dict(x):
    """Normalizes this platform's "empty container is {} instead of []/None"
    quirk (see module docstring) - returns x unchanged if it is already a
    dict, otherwise {}."""
    return x if isinstance(x, dict) else {}


def as_list(x):
    """Same normalization as as_dict(), for fields that are sometimes a
    list of dicts, sometimes a single bare dict, sometimes an empty dict,
    sometimes missing/None entirely."""
    if isinstance(x, list):
        return x
    if isinstance(x, dict) and x:
        return [x]
    return []


def http_get(url, retries=3, timeout=30):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=_HEADERS, method="GET")
            with urllib.request.urlopen(req, timeout=timeout, context=_SSL_CONTEXT) as r:
                return r.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None  # genuinely no file for this day - not an error
            print(f"  HTTP error {e.code} for {url} (attempt {attempt+1}/{retries})")
            time.sleep(2)
        except Exception as e:
            print(f"  error {e} for {url} (attempt {attempt+1}/{retries})")
            time.sleep(2)
    return None


def fetch_day(date_obj):
    """Fetches one day's pre-built bulk JSON export. Returns a list of raw
    notice dicts, or [] if the day has no data / failed to fetch / returned
    the platform's "out of range date" HTML-shell quirk (see module
    docstring) instead of real JSON."""
    day_str = date_obj.strftime("%d-%m-%Y")
    url = DAY_URL_TMPL.format(year=date_obj.year, month=date_obj.month, day_str=day_str)
    body = http_get(url)
    if body is None:
        return []
    try:
        data = json.loads(body)
    except ValueError:
        print(f"  {date_obj.isoformat()}: response was not valid JSON (likely the platform's "
              f"out-of-range-date HTML shell - see module docstring) - treating as no data.")
        return []
    if not isinstance(data, list):
        print(f"  {date_obj.isoformat()}: unexpected JSON shape ({type(data).__name__}, not a list) - skipping.")
        return []
    return data


def daterange(start_date, end_date):
    n_days = (end_date - start_date).days
    for n in range(n_days + 1):
        yield start_date + timedelta(days=n)


def fetch_window(start_date, end_date):
    """Walks the real open.iub.gov.lv daily bulk export ONE CALENDAR DAY AT
    A TIME (each day is already a single, complete, pre-built file - no
    pagination or result-count cap exists on this platform at all, unlike
    several sibling sources in this codebase). Returns a list of (day_str,
    raw_notice_dict) tuples - the day string is kept alongside each notice
    since it IS this platform's own publication-date signal (see module
    docstring), not something carried inside the notice payload itself."""
    rows = []
    for day in daterange(start_date, end_date):
        day_iso = day.strftime("%Y-%m-%d")
        notices = fetch_day(day)
        if notices:
            print(f"  {day_iso}: {len(notices)} notice(s)")
        for n in notices:
            rows.append((day_iso, n))
        time.sleep(0.15)
    return rows


def parse_lv_date(s):
    """Converts an open.iub.gov.lv "DD/MM/YYYY" date string to
    "YYYY-MM-DD"."""
    if not s:
        return None
    try:
        return datetime.strptime(s.strip(), "%d/%m/%Y").strftime("%Y-%m-%d")
    except ValueError:
        return None


def get_first_lot(notice):
    lots = as_list(notice.get("lots"))
    return as_dict(lots[0]) if lots else {}


def parse_cpv_codes(notice):
    codes = []
    primary = notice.get("cpvType")
    if primary:
        codes.append(primary)
    extra = notice.get("additionalCpvType")
    if isinstance(extra, list):
        for c in extra:
            if c and c not in codes:
                codes.append(c)
    return codes


def extract_estimated_value_and_currency(notice):
    ac = as_dict(notice.get("automaticallyCalculated"))
    sv = as_dict(ac.get("statementValue"))
    for key in ("estimatedValue", "noticeContractValue", "maximumValue"):
        v = as_dict(sv.get(key))
        s = v.get("sum")
        if s:
            try:
                return float(s), "EUR"
            except (TypeError, ValueError):
                continue
    return None, None


def extract_documents_url(notice, lot):
    top_tp = as_dict(notice.get("tenderingProcess"))
    if top_tp.get("documentsURL"):
        return top_tp["documentsURL"]
    lot_tt = as_dict(lot.get("tenderingTerms"))
    if lot_tt.get("submissionURL"):
        return lot_tt["submissionURL"]
    top_tt = as_dict(notice.get("tenderingTerms"))
    if top_tt.get("submissionURL"):
        return top_tt["submissionURL"]
    contracts = as_list(lot.get("contracts"))
    for c in contracts:
        cd = as_dict(c)
        if cd.get("url"):
            return cd["url"]
    return None


def extract_performance_location(lot):
    places = as_list(lot.get("place"))
    if not places:
        return None
    p = as_dict(places[0])
    street = p.get("placePerformanceStreet") or None
    city = p.get("placePerformanceCity") or None
    postal = p.get("placePerformancePostalCode") or None
    nuts = p.get("placePerformanceCountrySubCode") or None
    country = p.get("placePerformanceCountryCode") or None
    if not any([street, city, postal, nuts, country]):
        return None
    return {"street": street, "city": city, "postalZone": postal, "nuts": nuts, "country": country}


def extract_awarded_to(lot):
    for c in as_list(lot.get("contracts")):
        cd = as_dict(c)
        for w in as_list(cd.get("winners")):
            wd = as_dict(w)
            for p in as_list(wd.get("winnerBusinessParties")):
                pd = as_dict(p)
                if pd.get("name"):
                    return pd["name"]
    return None


def extract_contract_duration_months(lot):
    dur = as_dict(lot.get("duration"))
    start, end = dur.get("durationStartDate"), dur.get("durationEndDate")
    if not start or not end:
        return None
    try:
        d1 = datetime.strptime(start.strip(), "%d/%m/%Y")
        d2 = datetime.strptime(end.strip(), "%d/%m/%Y")
    except ValueError:
        return None
    months = (d2.year - d1.year) * 12 + (d2.month - d1.month)
    if d2.day < d1.day:
        months -= 1
    return months if months > 0 else None


def extract_deadline(lot):
    lot_tp = as_dict(lot.get("tenderingProcess"))
    return parse_lv_date(lot_tp.get("deadlineReceiptTendersEndDate"))


def extract_procedure_type(notice):
    top_tp = as_dict(notice.get("tenderingProcess"))
    return top_tp.get("procedureType")


def extract_accelerated(notice):
    top_tp = as_dict(notice.get("tenderingProcess"))
    v = top_tp.get("isProcedureAccelerated")
    return v if isinstance(v, bool) else None


def extract_buyer_fields(notice):
    org = as_dict(notice.get("organizationData"))
    contact = as_dict(notice.get("contactPoint"))
    default_contact = as_dict(org.get("defaultContactPoint"))
    email = org.get("electronicMail") or contact.get("electronicMail") or default_contact.get("electronicMail")
    legal_type = org.get("buyerLegalType")
    activity = org.get("authorityActivity") or org.get("entityActivity")
    return org.get("name"), email, legal_type, activity


def normalize_title(title):
    if not title:
        return ""
    t = title.lower().strip()
    parts = [p.strip() for p in t.split("–") if p.strip()]
    tail = parts[-1] if parts else t
    tail = re.sub(r"\s+", " ", tail)
    return tail if len(tail) >= 8 else ""


def looks_like_cross_source_duplicate(rec, existing):
    new_tail = normalize_title(rec.get("title"))
    if not new_tail:
        return None
    new_buyer = (rec.get("buyerName") or "").lower().strip()
    for ex in existing:
        ex_tail = normalize_title(ex.get("title"))
        if not ex_tail:
            continue
        if new_tail == ex_tail or new_tail in ex_tail or ex_tail in new_tail:
            ex_buyer = (ex.get("buyerName") or "").lower().strip()
            if new_buyer and ex_buyer and new_buyer[:15] not in ex_buyer and ex_buyer[:15] not in new_buyer:
                continue
            return ex.get("publicationNumber")
    return None


def main():
    parser = argparse.ArgumentParser(description="Detect new DriveLock/idgard-relevant tenders on open.iub.gov.lv (Latvia, EIS/IUB).")
    parser.add_argument("--days", type=int, default=3, help="Lookback window in days (default: 3)")
    parser.add_argument("--out", type=str, default="new_notices_found_open_iub_lv.json", help="Output JSON path")
    parser.add_argument("--dataset", type=str, default="ted_shaped_final.json", help="Existing dataset path for dedup")
    args = parser.parse_args()

    with open(args.dataset, "r", encoding="utf-8") as f:
        existing = json.load(f)
    existing_ids = {r["publicationNumber"] for r in existing}
    print(f"Existing dataset: {len(existing)} records")

    now_utc = datetime.now(timezone.utc)
    end_date = now_utc.date()
    start_date = end_date - timedelta(days=args.days)

    print(f"Querying open.iub.gov.lv (day-chunked bulk export walk, {start_date} .. {end_date})...")
    rows = fetch_window(start_date, end_date)
    print(f"{len(rows)} raw row(s) collected across the window.")

    keyword_hits = []
    for day_iso, n in rows:
        proc = as_dict(n.get("procurementProject"))
        blob = " ".join(filter(None, [n.get("name"), proc.get("description")]))
        if KEYWORD_PATTERN.search(blob):
            keyword_hits.append((day_iso, n))
    print(f"{len(keyword_hits)} keyword hit(s) across title+description.")

    new_records = []
    seen_ids = set()
    for day_iso, n in keyword_hits:
        identifier = n.get("identifier")
        if not identifier:
            continue
        pn = f"{PUBNUM_PREFIX}-{identifier}"
        if pn in existing_ids or pn in seen_ids:
            continue

        lot = get_first_lot(n)
        proc = as_dict(n.get("procurementProject"))
        buyer_name, buyer_email, buyer_legal_type, buyer_activity = extract_buyer_fields(n)
        est_value, currency = extract_estimated_value_and_currency(n)
        contract_folder_id = n.get("procurementProcedureIdentifier") or identifier
        internal_id = proc.get("procurementIdentifier") or identifier
        docs_url = extract_documents_url(n, lot)

        rec = {
            "publicationNumber": pn,
            "title": n.get("name"),
            "buyerName": buyer_name,
            "country": "LVA",
            "publicationDate": day_iso,
            "deadline": extract_deadline(lot),
            "noticeType": f"lv-{n.get('noticeType') or 'unknown'}",
            "procedureType": extract_procedure_type(n),
            "cpvCodes": parse_cpv_codes(n),
            "estimatedValue": est_value,
            "currency": currency,
            "description": proc.get("description"),
            "originalUrl": docs_url,
            "lotName": lot.get("name"),
            "awardedTo": extract_awarded_to(lot),
            "documentsUrl": docs_url,
            "contractDurationMonths": extract_contract_duration_months(lot),
            "buyerEmail": buyer_email,
            "buyerLegalType": buyer_legal_type,
            "buyerActivity": buyer_activity,
            "contractFolderId": contract_folder_id,
            "internalId": internal_id,
            "procedureCode": n.get("formType"),
            "accelerated": extract_accelerated(n),
            "performanceLocation": extract_performance_location(lot),
            "source": SOURCE_NAME,
            "correctionKey": contract_folder_id,
            "isCorrectionHint": bool(n.get("clonedFrom")),
        }
        dup_of = looks_like_cross_source_duplicate(rec, existing)
        if dup_of:
            print(f"  SKIP (likely same tender already in dataset as {dup_of} via another source): {pn} -> {rec['title']!r}")
            continue
        seen_ids.add(pn)
        new_records.append(rec)
        print(f"  NEW: {pn} -> {rec['title']!r} (Pasūtītājs: {rec['buyerName']})")

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(new_records, f, ensure_ascii=False, indent=2)
    print(f"\nDone. {len(new_records)} genuinely new record(s) written to {args.out}")


if __name__ == "__main__":
    main()
