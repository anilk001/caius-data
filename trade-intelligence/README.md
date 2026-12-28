# Caius Data — independent trade intelligence pilot

This is staging software, not a public subscription service. It collects official company-level observations, **not bill-of-lading or individual shipment data**. No real records, credentials, customer data or other venture data are committed.

## Run locally

Requires Python 3.12+; no paid AI or third-party Python packages.

```sh
python3 -m unittest -v
python3 collector.py --term beer --output private/beer.json
python3 collector.py --term bicycles --output private/bicycles.json
```

Open explorer.html locally and load the JSON files. It does not transmit files, contact external services or provide customer-facing export. Files are created mode 0600; keep their directory private. Never load other ventures' data.

## Source and controls

- Official directory: https://www.uktradeinfo.com/find-uk-traders/
- HMRC catalogue: https://www.data.gov.uk/dataset/b28086f6-e252-4ba7-9b98-bde66b94f197/monthly-overseas-trade-statistics-datasets-and-importers-details
- UK Open Government Licence: https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/
- The catalogue identifies OGL; obtain dataset-specific clearance including third-party and personal data exclusions before distribution.
- Fail closed on bad headers, malformed CSV, missing valid records, oversized files, HTTP failures and unexpected redirect destination. Preserve source, commodity, direction and period. Corporate-name filter and outward postcode only; never retain street addresses.
- Deduplicate using company, coarse area, commodity, direction and month; production ingestion separately enforces a composite primary key. Do not equate observations with shipments or transaction volume.
- Existing independently scoped daily collection is separate from this standalone local implementation. Do not run competing scheduled importers until one is designated authoritative.
- Public distribution, billing, subscriptions, web deployment, and paid usage require a separate release decision; no commercial claim or pricing is enacted by this branch.

## Release tests

Run unit tests, verify direct HTTP on the actual deployment environment, compare counts against independently fetched source records, verify repeat runs add no duplicate observations, verify blocked customer-facing access while release_status is internal_only, and review licensing with attribution. A successful local parser test is not a production deployment test.
