-- Fictional demo data only. Run this entire script once in Supabase SQL Editor.
create extension if not exists pgcrypto;

-- Never load real employee PII into this competition demo without proper authorization.

create table if not exists public.employees (
    employee_id text primary key check (employee_id ~ '^E[0-9]{3,6}$'),
    display_name text not null,
    department text not null,
    job_title text not null,
    demo_passcode_hash text not null
);

create table if not exists public.leave_balances (
    employee_id text primary key references public.employees(employee_id) on delete cascade,
    annual_leave_total integer not null default 20 check (annual_leave_total >= 0),
    annual_leave_used integer not null default 0 check (annual_leave_used >= 0),
    sick_leave_total integer not null default 10 check (sick_leave_total >= 0),
    sick_leave_used integer not null default 0 check (sick_leave_used >= 0),
    check (annual_leave_used <= annual_leave_total),
    check (sick_leave_used <= sick_leave_total)
);

create table if not exists public.support_tickets (
    ticket_id text primary key,
    employee_id text not null references public.employees(employee_id),
    category text not null check (category in ('HR', 'IT')),
    title text not null,
    description text not null,
    status text not null default 'OPEN' check (status in ('OPEN', 'IN_PROGRESS', 'CLOSED')),
    created_at timestamptz not null default now()
);

insert into public.employees (employee_id, display_name, department, job_title, demo_passcode_hash) values
    ('E101', 'Aarav Sharma', 'Engineering', 'Software Engineer', crypt('AaravDemo101!', gen_salt('bf'))),
    ('E102', 'Diya Patel', 'Human Resources', 'HR Associate', crypt('DiyaDemo102!', gen_salt('bf'))),
    ('E103', 'Kabir Verma', 'Finance', 'Financial Analyst', crypt('KabirDemo103!', gen_salt('bf')))
on conflict (employee_id) do update set
    display_name = excluded.display_name,
    department = excluded.department,
    job_title = excluded.job_title,
    demo_passcode_hash = excluded.demo_passcode_hash;

insert into public.leave_balances (employee_id, annual_leave_total, annual_leave_used, sick_leave_total, sick_leave_used) values
    ('E101', 20, 6, 10, 1),
    ('E102', 20, 9, 10, 2),
    ('E103', 20, 3, 10, 0)
on conflict (employee_id) do update set
    annual_leave_total = excluded.annual_leave_total,
    annual_leave_used = excluded.annual_leave_used,
    sick_leave_total = excluded.sick_leave_total,
    sick_leave_used = excluded.sick_leave_used;

-- The MCP service uses a restricted set of parameterized, read/write queries.
-- Do not grant public/anon access to these tables. The backend uses the Supabase
-- server-side connection string and demo JWT; production should use Supabase Auth + RLS.
