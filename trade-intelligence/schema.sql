-- Private Caius pilot migration. Already applied to pilot database; do not rerun blindly.
create schema caius_trade_intelligence;
revoke all on schema caius_trade_intelligence from public, anon, authenticated;
create table caius_trade_intelligence.sources (
 source_id text primary key, title text not null, source_url text not null check(source_url like 'https://%'),
 license_url text, licensing_evidence_url text, release_status text not null default 'internal_only' check(release_status in ('internal_only','approved_for_distribution','blocked')),
 attribution text not null, reviewed_at timestamptz not null default now(), notes text not null
);
create table caius_trade_intelligence.observations (
 source_id text not null references caius_trade_intelligence.sources(source_id),
 market text not null check(market ~ '^[A-Z]{2}$'),company_name text not null check(length(btrim(company_name)) between 1 and 350),
 area text not null default '' check(length(area)<=12),commodity_code text not null check(commodity_code ~ '^[0-9]{6,10}$'),
 description text not null default '',direction text not null check(direction in ('import','export')),
 period_start date not null check(extract(day from period_start)=1),
 granularity text not null check(granularity in ('trader_month','importer_year')),
 first_seen_at timestamptz not null default now(),last_seen_at timestamptz not null default now(),
 primary key(source_id,market,company_name,area,commodity_code,direction,period_start,granularity),
 check(granularity<>'importer_year' or extract(month from period_start)=1)
);
create table caius_trade_intelligence.collection_runs (
 run_key text primary key, source_id text not null references caius_trade_intelligence.sources,
 search_term text not null, request_url text not null check(request_url like 'https://%'),
 raw_rows int not null check(raw_rows>=0), accepted_rows int not null check(accepted_rows between 0 and raw_rows),
 status text not null check(status in ('complete','partial','failed')), collected_at timestamptz not null default now()
);
create index caius_trade_observations_hs_direction_period_idx on caius_trade_intelligence.observations (commodity_code,direction,period_start desc);
alter table caius_trade_intelligence.sources enable row level security;
alter table caius_trade_intelligence.observations enable row level security;
alter table caius_trade_intelligence.collection_runs enable row level security;
revoke all on all tables in schema caius_trade_intelligence from public,anon,authenticated;
create view caius_trade_intelligence.distribution_candidates with (security_invoker=true) as select o.*,s.attribution,s.license_url,s.source_url from caius_trade_intelligence.observations o join caius_trade_intelligence.sources s using(source_id) where s.release_status='approved_for_distribution';
revoke all on caius_trade_intelligence.distribution_candidates from public,anon,authenticated;
insert into caius_trade_intelligence.sources(source_id,title,source_url,license_url,licensing_evidence_url,attribution,notes) values ('uk_hmrc','HMRC UK Trade Info trader directory','https://www.uktradeinfo.com/find-uk-traders/','https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/','https://www.data.gov.uk/dataset/b28086f6-e252-4ba7-9b98-bde66b94f197/monthly-overseas-trade-statistics-datasets-and-importers-details','Contains public sector information licensed under the Open Government Licence v3.0.','HMRC catalogue identifies OGL; specific live export dataset and third-party rights require clearance before customer-facing distribution. Coarse postcode area only; not shipment counts.');