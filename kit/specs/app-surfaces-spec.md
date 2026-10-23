# App Surfaces Spec

Consolidated reference for **composing** application screens. The UI/UX spec
defines atomic rules (a button's hit area, a form field's label, a nav item's
active state); this spec defines the **archetypes** those rules compose into
— the recurring whole-screen shapes you see across Kibana, Grafana, YouTube,
Claude, Google Workspace, and most other multi-purpose web apps. Different
purposes within the same app (viewing data vs. configuring it vs.
administering other users vs. signing in) call for different compositions,
not one layout stretched to fit everything.

Each archetype names when to use it, what it borrows from the UI/UX spec by
rule ID, a worked layout (ASCII + JSX), and the mistake of using the wrong
archetype for the job. Archetypes are illustrative starting shapes, not a
closed taxonomy — a real screen is often one archetype with a secondary
pattern borrowed from another (e.g. a management table with a settings-style
detail drawer).

Code illustrations target Next.js App Router, React 19 and Tailwind CSS 4.1,
matching **ui-ux-spec.md**. Read that spec first; this one assumes its tokens
(`surface`, `action`, `focus`, …), the `dense:` variant and its size classes
(compact / medium / expanded).

**Source:** agent-kit · 19 October 2026 · @r.

---

## How to apply this spec

1. Before building a screen, name its archetype out loud: "this is a
   settings page," "this is an admin table," etc. If two archetypes seem to
   fit equally, the screen is probably trying to do two jobs and may be
   better split into two screens or two tabs.
2. Use the archetype's layout as the starting composition, then apply
   `ui-ux-spec.md` rules for the actual components inside it (forms use
   FRM-01–06, tables use DAT-01–03, navigation uses NAV-01–04, etc.).
3. Don't let one archetype's conventions leak into another by habit — e.g.
   a dashboard's auto-refreshing tiles pattern does not belong on a settings
   form, and a settings form's "save on blur" pattern does not belong on a
   destructive admin action.
4. New archetypes get added here when a project repeatedly reinvents the
   same composition; don't pre-build an archetype no project has needed yet.

### Choosing an archetype

| Signal in the request | Likely archetype |
| --- | --- |
| "At a glance," summary numbers, status, recent activity | [§1 Dashboard](#1-dashboard--overview) |
| "Change/configure/manage my X," toggles, preferences | [§2 Settings](#2-settings--configuration) |
| Operating on *other people's* records: users, billing, permissions | [§3 Admin / management](#3-admin--management) |
| Getting in or getting started: sign in, sign up, invite, first run | [§4 Auth & onboarding](#4-auth--onboarding) |
| Querying, filtering and scanning a large result set before picking one | [§5 Search & explore](#5-search--explore) |
| One entity's full story: a document, a ticket, a video, a run | [§6 Detail / record](#6-detail--record) |
| Public, pre-login page selling the product before a sign-in/sign-up CTA | [§7 Marketing landing](#7-marketing-landing) |
| Multi-step, resumable, state-heavy production (a dashboard builder, a document editor) | Out of scope — see **ui-ux-spec.md**'s canvas-editor exclusion |

### Sections

| Section | Archetype | Typical examples |
| --- | --- | --- |
| [1 · Dashboard / overview](#1-dashboard--overview) | Status at a glance | Grafana home, Kibana overview, Google Workspace admin home |
| [2 · Settings / configuration](#2-settings--configuration) | Change how something behaves | Kibana Stack Management, YouTube Studio settings, Claude settings |
| [3 · Admin / management](#3-admin--management) | Operate on many records of other users/entities | Grafana user management, Google Workspace user console, YouTube Studio content manager |
| [4 · Auth & onboarding](#4-auth--onboarding) | Get in, get set up | Login, SSO, invite acceptance, first-run wizard |
| [5 · Search / explore](#5-search--explore) | Query and scan before committing to one result | Kibana Discover, Grafana Explore, YouTube search |
| [6 · Detail / record](#6-detail--record) | One entity's complete view | A video watch page, a document, a single alert |
| [7 · Marketing landing](#7-marketing-landing) | Sell it, then hand off to sign-in | Product marketing site, YouTube's logged-out homepage, Grafana Cloud's homepage |
| [Appendix · Changelog](#appendix-changelog) | — | Revision notes |

---

## 1. Dashboard / overview

**When:** The screen's job is "tell me the current state fast," usually as
the landing page after login. Not for data entry.

**Composition:**

```text
┌──────────────────────────────────────────────┐
│ Header: title, date range / scope picker       │
├───────────┬───────────┬───────────┬──────────┤
│  KPI tile │  KPI tile │  KPI tile │ KPI tile │  ← DAT-02 formatting
├───────────┴───────────┴───────────┴──────────┤
│  Primary chart / status panel (wide)          │
├───────────────────────┬────────────────────────┤
│  Secondary panel       │  Recent activity list  │
└───────────────────────┴────────────────────────┘
```

- Tiles reflow to 2 columns on compact, 4 on expanded (`grid-cols-2
  lg:grid-cols-4`), never a single scrolling column of tiles — that defeats
  "at a glance."
- Every tile and panel needs an explicit loading, empty, and error state
  (FBK-01); a dashboard that silently shows stale or zeroed data on failure
  is worse than one that says so.
- No destructive actions live here. Dashboards are read surfaces; link out
  to the admin/management or settings archetype for anything mutating.
- A scope/date picker at the header, not per-tile, keeps the whole screen
  answering the same question.

```jsx
// ✅ illustrative overview grid
<div className="grid gap-4 px-4 py-6 lg:px-8">
  <header className="flex flex-wrap items-center justify-between gap-4">
    <h1 className="text-2xl font-semibold lg:text-3xl">Overview</h1>
    <DateRangePicker />
  </header>
  <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
    {kpis.map((k) => <KpiTile key={k.id} {...k} />)}
  </div>
  <div className="grid gap-4 lg:grid-cols-[2fr_1fr]">
    <ChartPanel title="Requests over time" />
    <ActivityList title="Recent activity" />
  </div>
</div>
```

❌ A dashboard that doubles as the only way to edit a value — users end up
hunting a KPI tile for an edit affordance that was never meant to be there.
❌ Infinite-scrolling KPI tiles instead of picking the handful that matter.

**Draws on:** DAT-01–03 (formatting, representations), FBK-01 (states),
LAY-06 (container queries for tiles reused at different widths).

---

## 2. Settings / configuration

**When:** The user is changing how *their own* account, workspace or
feature behaves. Not for touching other people's data (that's §3).

**Composition:**

```text
compact: stacked sections, each a <details> or its own route
┌───────────────┐
│ ← Settings     │
│ Profile      › │
│ Notifications› │
│ Billing      › │
└───────────────┘

expanded: persistent side nav, no page reload between sections
┌─────────────┬──────────────────────────────┐
│ Profile      │  Notifications                │
│▌Notifications│  Email me about:              │
│ Billing      │  [x] Weekly summary            │
│ Advanced     │  [ ] Product updates           │
│              │                      [Save]    │
└─────────────┴──────────────────────────────┘
```

- Settings sections are a **list of independent forms**, not one giant form
  — losing changes in "Billing" should not risk losing changes in
  "Notifications." Each section saves independently (FRM-06) or shows one
  shared save bar only if the sections are genuinely one record.
- The side nav here is *within-feature* navigation, distinct from the app's
  primary NAV-01 navigation — don't reuse the primary nav component for it;
  a settings sub-nav is usually a plain vertical link list, not a rail.
- Prefer explicit Save over autosave for anything with cost, billing or
  destructive consequences; autosave-on-blur is fine for low-stakes toggles
  (a notification preference) but confusing for anything the user expects to
  review before committing (a plan change).
- State what changed and when it takes effect ("Changes apply next billing
  cycle") — settings are often not instantaneous, unlike admin actions.
- Sign out lives here, or behind an account menu off the primary nav
  (NAV-01) — either is fine as long as it is reachable from every
  authenticated screen in one or two steps, not buried past an unrelated
  section. Never put it only on §4's entry screen; that screen is for
  getting in, not out.

```jsx
// ✅ illustrative settings shell (expanded)
<div className="lg:grid lg:grid-cols-[14rem_minmax(0,1fr)] lg:gap-8">
  <nav aria-label="Settings" className="hidden lg:block">
    <ul className="space-y-1">
      {sections.map((s) => (
        <li key={s.href}>
          <SettingsNavLink href={s.href}>{s.label}</SettingsNavLink>
        </li>
      ))}
    </ul>
  </nav>
  <section aria-labelledby="settings-heading" className="max-w-lg space-y-6">
    <h1 id="settings-heading" className="text-xl font-semibold">Notifications</h1>
    <form action={saveNotifications} className="grid gap-4">
      <Field type="checkbox" label="Weekly summary email" defaultChecked />
      <Field type="checkbox" label="Product updates" />
      <SubmitButton>Save</SubmitButton>
    </form>
  </section>
</div>
```

❌ One monolithic `<form>` spanning every settings section, so a validation
error in "Advanced" blocks saving "Profile."
❌ Silent autosave on a billing-affecting toggle with no confirmation of
when it takes effect.

**Draws on:** FRM-01–06 (forms), NAV-02 (current section), DEN-03
(progressive disclosure for "Advanced" sections).

---

## 3. Admin / management

**When:** Operating on *many records belonging to other people or entities*
— users, permissions, billing seats, content moderation. The defining trait
is bulk operations and consequences that land on someone other than the
operator.

**Composition:**

```text
┌───────────────────────────────────────────────┐
│ Filters / search            [Bulk action ▾]     │ ← owns the bottom/top
├───────────────────────────────────────────────┤  action slot (NAV-04)
│ [ ] Name          Role      Status     Actions │
│ [ ] Alice Chen    Admin     Active      ⋯      │
│ [x] Bo Martins    Member    Suspended   ⋯      │
│ [ ] ...                                         │
├───────────────────────────────────────────────┤
│ Pagination                           25/page ▾ │
└───────────────────────────────────────────────┘
```

- Table on expanded, summary-card list on compact (the pattern table in
  `ui-ux-spec.md`'s "Layout width and input capability" section already
  covers this swap — reuse it rather than inventing a new one).
- Row selection drives a bulk-action toolbar (DAT-03); the toolbar appears
  only once ≥1 row is selected and disappears at 0, never permanently
  reserving space for actions nobody is using.
- Every destructive or hard-to-reverse bulk action gets an explicit
  confirmation naming the count and target ("Suspend 3 users?"), not just a
  disabled-until-confirmed button — see FBK-03's undo/confirm guidance.
  Irreversible actions (delete, not suspend) should default to confirm
  rather than undo.
- A detail drawer or route for one record is fine (borrow §6 for it), but
  the index itself stays a scannable table — don't collapse it into
  list-detail (LAY-04) purely because that's this kit's default for
  collections; management tables benefit from seeing many rows' key columns
  at once more than they benefit from a persistent detail pane.
- Audit visibility matters here specifically: show who changed what and
  when, even minimally (a "Last modified" column), because admin actions are
  usually accountable to someone other than the actor.

```jsx
// ✅ illustrative bulk toolbar, present only while rows are selected
{selected.length > 0 && (
  <div role="toolbar" aria-label="Bulk actions"
       className="sticky top-14 z-20 flex items-center gap-3 border-b border-divider bg-surface px-4 py-2">
    <span className="text-sm">{selected.length} selected</span>
    <Button variant="secondary" onClick={() => confirmSuspend(selected)}>Suspend</Button>
    <Button variant="danger" onClick={() => confirmDelete(selected)}>Delete</Button>
  </div>
)}
```

❌ A single "Delete" button with no count or target named in the
confirmation ("Are you sure?" deleting *what*, exactly?).
❌ Forcing every admin list into list-detail navigation when scanning many
rows side by side is the actual task.

**Draws on:** DAT-01–03 (table/selection/formatting), FBK-03 (undo vs.
confirm), NAV-04 (action slot ownership).

---

## 4. Auth & onboarding

**When:** Getting the user *into* the product or through a one-time setup
flow (sign in, sign up, SSO, invite acceptance, first-run wizard). Not a
place for the app's primary navigation. The most common entry point is a
"Sign in" / "Get started" button on a [§7 marketing landing page](#7-marketing-landing),
not a direct link — don't skip straight to this screen's design and forget
what has to link to it.

**Composition:**

```text
┌───────────────────────────┐
│          (logo)             │
│    Sign in to Acme          │
│  ┌───────────────────────┐  │
│  │ Email                  │  │
│  └───────────────────────┘  │
│  ┌───────────────────────┐  │
│  │ Password                │  │
│  └───────────────────────┘  │
│  [        Sign in        ]  │
│   Forgot password?          │
└───────────────────────────┘
```

- No primary app navigation (NAV-01) is visible before the user is
  authenticated — there is nothing to navigate to yet. A link back to
  marketing/home is fine; the app shell is not.
- Single column, centered, `max-w-sm`–`max-w-md` — tighter than the general
  FRM-04 form cap, because there's nothing else competing for attention.
  One primary action per screen in a multi-step flow (don't combine sign-up
  and plan selection on one screen).
- Autocomplete and keyboard types matter disproportionately here (FRM-02):
  `autoComplete="email"`, `"current-password"` / `"new-password"`, so
  password managers and autofill work on the very first screen a user sees.
- Multi-step onboarding needs a visible step indicator and a way to resume
  (don't lose progress on refresh); each step is independently reachable by
  URL when the flow supports going back.
- Errors here are higher-stakes for trust than elsewhere: a failed sign-in
  must say *what* failed (bad credentials vs. account locked vs. network)
  without leaking whether an email exists, per the project's security
  posture.

```jsx
// ✅ illustrative sign-in screen, no app shell
<main className="flex min-h-dvh items-center justify-center px-4">
  <form action={signIn} className="w-full max-w-sm space-y-4">
    <h1 className="text-xl font-semibold text-center">Sign in to Acme</h1>
    <Field type="email" label="Email" autoComplete="email" required />
    <Field type="password" label="Password" autoComplete="current-password" required />
    <SubmitButton className="w-full">Sign in</SubmitButton>
    <Link href="/forgot-password" className="block text-center text-sm text-link">Forgot password?</Link>
  </form>
</main>
```

❌ Reusing the authenticated app shell (sidebar, top bar) around a login
form "for consistency" — it just shows broken/empty nav destinations.
❌ A multi-step signup wizard with no visible progress and no way to resume
after a refresh.

**Draws on:** FRM-01–06 (forms, errors), LAY-02 (viewport), FBK-04/05
(error announcements).

---

## 5. Search / explore

**When:** The user is querying or filtering a large result set and scanning
results before committing to one — distinct from admin/management because
there's no bulk mutation, and distinct from a dashboard because the content
is user-driven, not a fixed set of KPIs.

**Composition:**

```text
┌────────────────────────────────────────────┐
│ [ query box                          ] [Run] │
├───────────┬──────────────────────────────┤
│ Filters    │ Result 1                     │
│ [ ] Type A │ Result 2                     │
│ [ ] Type B │ Result 3  ← picking one opens │
│ Date range │ Result 4    §6 Detail/record  │
└───────────┴──────────────────────────────┘
```

- Filters collapse to a sheet/drawer on compact, persistent sidebar on
  expanded (same pane logic as LAY-04, but the left pane is filters, not a
  list of records to select between).
- The query and active filters are reflected in the URL so results are
  shareable and survive a refresh — this is the search/explore analogue of
  LAY-04's "stable detail URL" requirement.
- Show result count and active filter count explicitly; an empty result set
  needs a specific empty state suggesting what to loosen (FBK-01), not a
  generic "no results."
- Debounce live-as-you-type search; don't debounce a submit-triggered query
  that the user expects to run once on an explicit action.

```jsx
// ✅ illustrative explore layout
<div className="lg:grid lg:grid-cols-[16rem_minmax(0,1fr)] lg:gap-6">
  <aside className="hidden lg:block"><FilterPanel /></aside>
  <section>
    <SearchBar />
    <p className="text-sm text-subtitle">{resultCount} results</p>
    <ResultList items={results} onSelect={openDetail} />
  </section>
</div>
```

❌ Losing the query and filters on navigation so the back button returns to
an empty search box.
❌ A single debounce strategy applied to both live-typing search and an
explicit "Run query" action, making the explicit action feel laggy.

**Draws on:** LAY-04 (panes), FBK-01 (empty states), DEN-02 (truncating
result rows without losing the distinguishing field).

---

## 6. Detail / record

**When:** One entity's complete view — everything about this one video,
document, ticket, alert or run. Often the destination from §3's row action
or §5's result click.

**Composition:**

```text
┌────────────────────────────────────────────┐
│ ← Back to list       Record title    [⋯]    │
├──────────────────────────┬──────────────────┤
│ Primary content            │ Metadata panel   │
│ (body, player, chart...)   │ Status: Active   │
│                             │ Owner: ...       │
│                             │ Created: ...     │
├──────────────────────────┴──────────────────┤
│ Related: activity log / comments              │
└────────────────────────────────────────────┘
```

- Always has a stable, shareable URL (LAY-04) — a record view that only
  exists as a modal over a list fails as soon as someone shares the link or
  refreshes.
- A back link to where the user came from (NAV-03), not just a generic
  "close" — the user may have arrived from §3's table, §5's results, or a
  direct link, and "back" should go to that context when known, falling
  back to the natural parent collection.
- Secondary metadata goes in a side panel on expanded and below the primary
  content on compact, not interleaved with it — this keeps the primary
  content (the thing the user actually came to see) first in reading order.
- Destructive or bulk-adjacent actions on a single record (delete, suspend)
  follow §3's confirmation rule even though this isn't a table — one record
  selected is still a target that needs naming in the confirmation.

```jsx
// ✅ illustrative record detail
<div className="grid gap-6 px-4 py-6 lg:grid-cols-[minmax(0,1fr)_20rem] lg:px-8">
  <header className="col-span-full flex items-center gap-2">
    <BackLink fallback="/records" />
    <h1 className="truncate text-xl font-semibold">{record.title}</h1>
    <RowMenu items={recordActions} className="ml-auto" />
  </header>
  <main>{/* primary content */}</main>
  <aside className="space-y-4"><MetadataPanel record={record} /></aside>
</div>
```

❌ A record view that exists only as a route-less modal, breaking share
links and the back button.
❌ Metadata panel placed above the primary content on compact, pushing the
actual thing the user came for below the fold.

**Draws on:** LAY-04 (stable URLs, panes), NAV-03 (back navigation), DAT-01
(representations for metadata).

---

## 7. Marketing landing

**When:** The public, pre-login page whose job is to sell the product and
hand off to sign-in — the page a logged-out visitor lands on, distinct from
every other archetype because there's no authenticated app shell at all yet.
Shows the product's actual capabilities (real screenshots or short
recordings of the dashboard/admin/detail screens the signed-in app actually
has) rather than abstract marketing copy alone, then funnels to §4.

**Composition:**

```text
┌──────────────────────────────────────────────┐
│ (logo)   Features  Pricing  Docs   [Log in] [Get started] │ ← marketing
├──────────────────────────────────────────────┤   nav, not NAV-01
│         Headline: the one thing this does      │
│         Subhead, one sentence                  │
│         [        Get started        ]           │ ← primary CTA
├──────────────────────────────────────────────┤
│   Screenshot/recording of the real dashboard    │ ← §1 archetype,
│   "See everything at a glance"                  │   shown as a preview
├───────────────────┬────────────────────────────┤
│ Screenshot: admin  │ Screenshot: detail view     │ ← §3 / §6 previews
│ "Manage your team" │ "Drill into any record"     │
├──────────────────────────────────────────────┤
│         Final CTA band: [ Get started ]          │
├──────────────────────────────────────────────┤
│ Footer: links, legal                            │
└──────────────────────────────────────────────┘
```

- The header is a **separate, marketing-only nav** (Features, Pricing, Docs,
  Log in) — never the authenticated app's NAV-01 sidebar/rail/bottom-bar
  rendered in a logged-out state with dead links. "Log in" and "Get
  started" both lead to [§4 Auth & onboarding](#4-auth--onboarding); "Log
  in" to the sign-in step, "Get started" to sign-up.
- Capability previews should be genuine screenshots or short recordings of
  the real §1/§3/§5/§6 screens, lightly cropped/framed — not fabricated UI
  mockups that the shipped product doesn't actually look like. Trust breaks
  fast when the marketing page shows a feature the app doesn't have yet.
- Never embed a live, unauthenticated preview that queries real backend data
  — a public page rendering another tenant's actual rows is a data exposure,
  not a demo. Use a fixed illustrative dataset or a static image/recording.
- One primary CTA repeated at most 2–3 times (header, hero, closing band);
  everything else is secondary. This is NAV-04's "one dominant action" rule
  applied to a page that has no logged-in task to compete with it.
- Keep marketing copy within LAY-05's line-length cap; this is prose, not a
  dashboard.
- The "Log in" transition should land the user in the real app shell as soon
  as they're authenticated — don't round-trip back through the landing page
  after a successful sign-in.

```jsx
// ✅ illustrative landing page, no app shell, no live data
<div>
  <header className="flex items-center justify-between gap-4 px-4 py-4 lg:px-8">
    <Logo />
    <nav aria-label="Marketing" className="hidden gap-6 lg:flex">
      <Link href="/features">Features</Link>
      <Link href="/pricing">Pricing</Link>
      <Link href="/docs">Docs</Link>
    </nav>
    <div className="flex gap-2">
      <Link href="/login" className="rounded-control px-4 py-2">Log in</Link>
      <Link href="/signup" className="rounded-control bg-action px-4 py-2 text-on-action">Get started</Link>
    </div>
  </header>

  <main className="mx-auto max-w-5xl space-y-16 px-4 py-16 text-center lg:px-8">
    <section className="space-y-6">
      <h1 className="text-3xl font-semibold lg:text-5xl">See everything, in one place</h1>
      <p className="mx-auto max-w-prose text-subtitle">One sentence on what this actually does.</p>
      <Link href="/signup" className="inline-flex rounded-control bg-action px-6 py-3 text-on-action">
        Get started
      </Link>
    </section>

    {/* Real screenshot/recording of the signed-in dashboard (§1) */}
    <FeaturePreview
      image="/marketing/dashboard-preview.png"
      caption="See everything at a glance"
    />

    <div className="grid gap-8 text-left lg:grid-cols-2">
      <FeaturePreview image="/marketing/admin-preview.png" caption="Manage your team" />
      <FeaturePreview image="/marketing/detail-preview.png" caption="Drill into any record" />
    </div>
  </main>
</div>
```

❌ Reusing the authenticated app's sidebar/nav component on the landing page,
pointed at routes that redirect to login anyway.
❌ A "live demo" dashboard on the public page that's actually querying
production data with no auth check.
❌ Screenshots of a redesign that hasn't shipped, or a feature on the
roadmap — the first thing a new sign-up sees is the gap.

**Draws on:** NAV-04 (one dominant action), LAY-05 (line length), FND-05
(hero motion stays `motion-safe:`). Hands off to §4 for the actual sign-in.

---

## Appendix · Changelog

### 1.1 · 19 October 2026

- Added §7 Marketing landing: the public, pre-login page that previews the
  signed-in app's real capabilities (dashboard/admin/detail screenshots) and
  hands off to §4 Auth & onboarding via a login/sign-up CTA. Cross-linked
  from §4's "When" note.

### 1.0 · 19 October 2026

- Initial version. Added after noticing `ui-ux-spec.md`'s layout defaults
  (list-detail, bottom nav, single-column forms) read as dashboard/content-app
  flavored and don't distinguish the composed archetypes a real multi-purpose
  app needs (settings, admin/management, auth/onboarding, search/explore,
  detail/record), the way Kibana, Grafana, YouTube, Claude and Google
  Workspace each visibly separate those flows.
- Deliberately kept as a sibling spec rather than a new section in
  `ui-ux-spec.md`: archetypes are compositions of that spec's atomic rules,
  a different unit of reuse, and citing rule IDs inline keeps the two in
  sync without duplicating rule text.
- Archetypes are illustrative and not exhaustive; add more here as projects
  repeatedly need a composition this file doesn't yet cover.
