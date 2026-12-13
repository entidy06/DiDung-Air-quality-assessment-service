create table public.flood_sites (
  site_id text not null,
  revision integer not null check (revision > 0),
  location_id uuid references public.locations(id),
  street_name text not null check (btrim(street_name) <> ''),
  display_name text not null,
  from_name text, to_name text,
  geometry jsonb,
  anchor_lon numeric(10,7) check (anchor_lon between -180 and 180),
  anchor_lat numeric(9,7) check (anchor_lat between -90 and 90),
  zone_id text, rain_sensitive boolean, tide_sensitive boolean,
  station_links jsonb not null default '[]'::jsonb,
  evidence jsonb not null,
  reviewed_at timestamptz,
  active boolean not null default false,
  primary key (site_id, revision),
  check (jsonb_typeof(station_links) = 'array'),
  check (not active or (reviewed_at is not null
    and anchor_lon is not null and anchor_lat is not null
    and geometry is not null and coalesce(geometry->>'type','') in ('Point','LineString')
    and coalesce(jsonb_typeof(geometry->'coordinates'),'') = 'array'))
);
create unique index flood_sites_active on public.flood_sites(site_id) where active;

create table public.flood_inputs (
  id uuid primary key default gen_random_uuid(),
  kind text not null check (kind in ('ifs','bulletin','advisory','threshold')),
  source_key text not null,
  issued_at timestamptz not null,
  received_at timestamptz not null default now(),
  valid_from timestamptz not null,
  valid_to timestamptz not null,
  source_url text, sha256 text not null,
  payload jsonb not null,
  unique (kind, source_key, issued_at, sha256),
  check (valid_from < valid_to)
);
create index flood_inputs_lookup on public.flood_inputs(kind, source_key, issued_at desc);

create table public.flood_runs (
  id uuid primary key default gen_random_uuid(),
  horizon text not null check (horizon in ('3h','day')),
  decision_at timestamptz not null,
  valid_from timestamptz not null, valid_to timestamptz not null,
  rules_version text not null, model_sha256 text,
  site_manifest jsonb not null,
  state text not null default 'building'
    check (state in ('building','published','failed','withdrawn')),
  published_at timestamptz,
  unique (decision_at, horizon, valid_from, rules_version),
  check (decision_at <= valid_from),
  check (valid_to - valid_from =
    case when horizon='3h' then interval '3 hours' else interval '24 hours' end),
  check (state <> 'published' or published_at is not null)
);
create index flood_runs_lookup on public.flood_runs(horizon, valid_from, decision_at desc)
  where state = 'published';

create table public.flood_assessments (
  run_id uuid not null references public.flood_runs(id),
  site_id text not null, revision integer not null,
  rain_flag boolean, tide_flag boolean,
  result text not null check (result in ('rain','tide','both','below','unknown','advisory')),
  tide_basis text not null check (tide_basis in ('none','official_peak','ridge_only')),
  detail jsonb not null,
  primary key (run_id, site_id),
  foreign key (site_id, revision) references public.flood_sites(site_id, revision)
);

create table public.flood_assessment_inputs (
  run_id uuid not null, site_id text not null,
  input_id uuid not null references public.flood_inputs(id),
  primary key (run_id, site_id, input_id),
  foreign key (run_id, site_id) references public.flood_assessments(run_id, site_id)
);
alter table public.flood_sites enable row level security;
alter table public.flood_inputs enable row level security;
alter table public.flood_runs enable row level security;
alter table public.flood_assessments enable row level security;
alter table public.flood_assessment_inputs enable row level security;
revoke all on public.flood_sites, public.flood_inputs, public.flood_runs,
  public.flood_assessments, public.flood_assessment_inputs from public, anon, authenticated, service_role;
grant select, insert on public.flood_sites, public.flood_inputs, public.flood_runs,
  public.flood_assessments, public.flood_assessment_inputs to service_role;
grant update (active) on public.flood_sites to service_role;
grant update (state, published_at) on public.flood_runs to service_role;
