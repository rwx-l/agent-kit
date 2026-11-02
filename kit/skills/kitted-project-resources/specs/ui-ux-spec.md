# UI/UX Spec

Consolidated reference for responsive web application UI/UX — foundations,
layout, navigation, input, density, forms, feedback, overlays and data
display. Organized by concern; each section is self-contained and keyed to a
stable rule ID (`FND-01`, `LAY-01`, …).

Covers responsive applications with navigation, forms, collections and task
workflows. Marketing sites, editorial pages, games, canvas editors and
specialised workflows may need different layout patterns.

Code illustrations target Next.js App Router, React 19 and Tailwind CSS 4.1 or
later; for Next.js framework and tooling patterns themselves, see
**nextjs-frontend-spec.md**. The project's installed versions and supported
browsers decide what can actually be used — do not migrate a project's stack
merely to copy an example here.

For how these atomic rules compose into whole-screen archetypes — a
dashboard, a settings page, an admin table, a login screen, and others — see
**app-surfaces-spec.md**, kept as a sibling file since archetypes are a
different unit of reuse than rules.

**Source:** agent-kit UI/UX profile v1.2 · 18 October 2026.

---

## Versions

- Version 1.2 consolidates the profile into this single file; rule IDs and
  levels carry over unchanged from 1.1 (§Appendix B).
- All 42 rule IDs across §1–9 remain stable across revisions; cite them
  (`FND-01`, `NAV-02`, …) rather than section numbers when referring to a rule
  from another document, since numbering can shift.

---

## How to apply this spec

1. Read this entry point and only the sections relevant to the task. Read
   [§10 Implementation adapter](#10-implementation-adapter) when using the
   code patterns.
2. Preserve the user's requested behaviour, existing architecture and
   established components. Use this spec to fill gaps, not to silently
   redesign an unrelated feature.
3. Apply the rule level below. Required accessibility outcomes remain
   required even when an implementation differs. Explain concrete conflicts
   and choose an accessible implementation consistent with the task.
4. Record meaningful departures from defaults in implementation notes or the
   PR using the rule ID and a short reason. Routine justified choices do not
   require a separate permission step.
5. Use the [§11 Validation checklist](#11-validation-checklist). Report what
   was actually checked and what remains unverified.

### Rule levels

| Level | Meaning |
| --- | --- |
| **Required** | An outcome such as accessible naming, visible focus or truthful feedback. The exact implementation can vary. |
| **Default** | A starting design choice. Adapt when content, user needs or the existing product provides a better reason. |
| **Context-dependent** | Use only when the named workflow or product structure fits. |

"Required" identifies a kit requirement; it does not claim every sentence is a
WCAG success criterion. Distinguish WCAG requirements, stricter kit policies
and design heuristics. Sources support specific principles, not every numeric
choice in this spec.

Examples throughout are **illustrative fragments** unless explicitly labelled
and verified otherwise. A check mark means "recommended direction", not
"production-ready". Fragments may omit imports, handlers and surrounding
components. Do not copy ellipses into source. Evaluate combinations of
patterns as well as individual components. `Button`, `Field`, `IconButton`,
`OverflowMenu`, `EmptyState`, `ErrorState`, icons and data handlers are
placeholders for the project's implementations, not APIs supplied by this
spec.

### Layout width and input capability are separate

These viewport classes assume default Tailwind breakpoints. Rem values are
authoritative; pixel equivalents assume a 16px initial font size.

| Class | Viewport | Common starting layout |
| --- | --- | --- |
| Compact | below 48rem (768px) | One pane; optional bottom navigation |
| Medium | 48rem to below 64rem (768–1023px) | Rail if appropriate; in-flow actions |
| Expanded | 64rem and above (1024px+) | Sidebar or multiple panes when useful |

| Pattern | Compact | Medium | Expanded |
| --- | --- | --- | --- |
| Frequent-destination app navigation | Labelled bottom bar | Labelled rail | Labelled sidebar |
| Page action | In flow; optional shared bottom slot | Header/in flow | Header/in flow |
| Form submit | End of form; optional shared bottom slot | End of form | End of form |
| Short modal task | Sheet when appropriate | Centred dialog | Centred dialog |
| Hierarchical navigation | Parent link | Parent link | Breadcrumbs when useful |
| Record scanning | Summary list | Summary list by default | Table if helpful |
| List-detail browsing | Separate views | Separate views by default | Two panes if space allows |

These are explicit defaults, not rules inferred from device names. Component
container thresholds such as `@md:` differ from viewport size classes.

Use touch-friendly targets by default. `pointer: fine` describes the primary
pointer, not the current interaction or all available inputs; hover is a
separate capability. On hybrid devices retain comfortable targets. The custom
`dense:` variant in the adapter ([§10](#10-implementation-adapter)) permits
compact controls only with a fine hovering primary pointer and no reported
coarse pointer. `data-density="comfortable"` disables that refinement.
Keyboard functionality never depends on width or pointer media queries.

### Sections and rule IDs

| Section | Rules | Coverage |
| --- | --- | --- |
| [1 · Foundations](#1-foundations) | FND-01–05 | Tokens, spacing, type, contrast, motion |
| [2 · Layout](#2-layout) | LAY-01–06 | Responsive layout, zoom, safe areas, panes, containers |
| [3 · Navigation](#3-navigation) | NAV-01–04 | Navigation choice, active routes, hierarchy, actions |
| [4 · Input](#4-input) | INP-01–06 | Targets, hybrid input, keyboard, gestures, feedback |
| [5 · Density](#5-density) | DEN-01–03 | Comfortable controls, truncation, disclosure |
| [6 · Forms](#6-forms) | FRM-01–06 | Labels, input hints, validation, submission |
| [7 · Feedback and states](#7-feedback-and-states) | FBK-01–05 | Data states, progress, undo, announcements, errors |
| [8 · Overlays](#8-overlays) | OVL-01–04 | Sheets, dialogs, focus, menus |
| [9 · Data display](#9-data-display) | DAT-01–03 | Representations, formatting, selection |
| [10 · Implementation adapter](#10-implementation-adapter) | — | Stack adapter, theme, shared shell, integration |
| [11 · Validation checklist](#11-validation-checklist) | — | Acceptance checks and verification reporting |
| [Appendix A · Colour reference](#appendix-a-colour-reference-example-palette) | — | Snapshot of agent-kit's example palette |
| [Appendix B · Changelog](#appendix-b-changelog) | — | Revision notes and package verification |

### Adopting a project design system

The consuming project's adopted design system is the palette authority. The
bundled [colour reference](#appendix-a-colour-reference-example-palette) is the
fallback for a project adopting this spec without another selected theme. Its
values are self-contained; no external local file is required. The adapter
([§10](#10-implementation-adapter)) adds accessible interaction roles without
replacing the base palette. Other projects may map those roles to their own
tokens while retaining the UX rules.

For a vendored copy, record the source kit revision and refresh the file
deliberately when updating.

### Primary references

- [WCAG 2.2](https://www.w3.org/TR/WCAG22/)
- [WAI ARIA Authoring Practices](https://www.w3.org/WAI/ARIA/apg/)
- [CSS interaction media features](https://www.w3.org/TR/mediaqueries-4/#mf-interaction)
- [Tailwind responsive design](https://tailwindcss.com/docs/responsive-design)
- [Tailwind theme variables](https://tailwindcss.com/docs/theme)

---

## 1. Foundations

Tokens and basics shared by every size class. Most of these don't change between mobile and desktop, which is exactly why they live in one place.

---

### FND-01 · Use the project’s semantic tokens

**Level:** Required.

**Rule:** Use the adopted project tokens for colours, typography, radii and repeated dimensions. Put raw brand values in the theme definition, not individual components. Preserve the existing visual identity unless the task changes it.
**Why:** Semantic names express purpose and let themes change consistently. A new UI rule should not silently replace the project palette.

When no project theme has been selected, the profile’s fallback is the [bundled colour reference](#appendix-a-colour-reference-example-palette). An existing adopted design system takes precedence. The [stack adapter](#10-implementation-adapter) defines its theme behaviour and accessible interaction aliases. `surface`, `text`, `subtitle`, `divider` and `brand` retain their existing meanings. Use `action` / `on-action` for filled controls, `link` for links, `control-border` for necessary input boundaries and `focus` for focus outlines. These are deliberate additions, not aliases to unverified light coral.

```jsx
// Illustrative: project tokens, no component-specific palette.
<p className="text-subtitle">Updated 2 hours ago</p>
<div className="rounded-control border border-divider bg-surface" />
<button className="min-h-11 rounded-control bg-action px-4 text-on-action">Save</button>
```

Arbitrary expressions are allowed for safe-area insets, container sizing, grid tracks and measured shell geometry. Document a new reusable design value as a token. Do not require an exception for every `calc()` or `env()`.

❌ Copying a blue demo palette over the project theme.
❌ Choosing unrelated grey shades in individual components.

---

### FND-02 · Space on the 4px scale; group with proximity

**Level:** Default.

**Rule:** Prefer the 4px rhythm: `1 2 3 4 6 8 12 16` (4, 8, 12, 16, 24, 32, 48, 64px). Larger multiples such as `20` and `24` are allowed for layout. Control dimensions, borders, safe areas and measured content are separate constraints. Space *inside* a group must be smaller than space *between* groups.
**Why:** People read things that are close together as related (Law of Proximity). A fixed scale keeps rhythm consistent; Carbon builds on an 8px unit and Shopify's admin on a 4px grid.

```jsx
// ✅ tight inside groups, loose between them
<section className="space-y-8">
  <div className="space-y-1">
    <h3 className="font-semibold">Notifications</h3>
    <p className="text-sm text-subtitle">Choose what we email you about.</p>
  </div>
  <div className="space-y-1">
    <h3 className="font-semibold">Privacy</h3>
    <p className="text-sm text-subtitle">Control who can see your profile.</p>
  </div>
</section>

// ❌ equal spacing everywhere: headings float between sections
<section className="space-y-4">
  <h3>Notifications</h3><p>…</p><h3>Privacy</h3><p>…</p>
</section>
```

| Use | Compact | Expanded |
|---|---|---|
| Page side padding | `px-4` | `lg:px-8` |
| Between sections | `space-y-8` | `lg:space-y-12` |
| Inside a card | `p-4` | `lg:p-6` |
| Label → field | `gap-2` | same |

**Source:** [Laws of UX: Law of Proximity](https://lawsofux.com/law-of-proximity/) · [Carbon 2x Grid](https://carbondesignsystem.com/elements/2x-grid/overview/) · [Shopify layout](https://shopify.dev/docs/apps/design/layout)

---

### FND-03 · Type scale: 16px body everywhere, headings shrink on compact

**Level:** Default.

**Rule:** Body text is `text-base` (16px) on every size class. `text-sm` (14px) only for secondary text and dense desktop tables. `text-xs` (12px) only for badges and labels, never sentences. Headings step down one size on compact.
**Why:** Phones are held closer but screens are small, so readable body text doesn't shrink; Spectrum's mobile scale is *larger* than desktop, not smaller. Big headings on a 375px screen push content below the fold and wrap awkwardly.

| Role | Compact | Expanded |
|---|---|---|
| Page title (`h1`) | `text-2xl font-semibold` | `lg:text-3xl` |
| Section (`h2`) | `text-lg font-semibold` | `lg:text-xl` |
| Body | `text-base` | `text-base` |
| Secondary / meta | `text-sm text-subtitle` | `text-sm text-subtitle` |
| Badge / overline | `text-xs font-medium` | `text-xs font-medium` |

```jsx
// ✅
<h1 className="text-2xl font-semibold text-balance lg:text-3xl">Monthly spending</h1>
<p className="text-base">You spent less on dining this month.</p>

// ❌ shrinking body text on mobile to "fit more"
<p className="text-sm lg:text-base">You spent less on dining this month.</p>
```

**Source:** [Spectrum platform scale](https://spectrum.adobe.com/page/platform-scale)

---

### FND-04 · Contrast 4.5:1 for text, 3:1 for UI; never color alone

**Level:** Required.

**Rule:** Normal text needs 4.5:1 contrast (3:1 for large text: at least 24 CSS px, or 18⅔ CSS px bold). Visual information necessary to identify controls and states needs 3:1 against adjacent colours. Decorative dividers need not meet that requirement. Status must also be communicated by text, shape or another non-colour cue. Check the actual rendered pairs in both themes, including interaction states.
**Why:** WCAG 2.2 AA (1.4.3, 1.4.11, 1.4.1). Phones are used outdoors in glare, where low contrast fails first.

```jsx
// Illustrative: use the checked project secondary-text token
<p className="text-subtitle">…</p>

// ❌ an unverified pale grey for body text
<p className="text-zinc-400">…</p>

// ✅ status = icon + text + color
<span className="inline-flex items-center gap-1 text-danger">
  <AlertIcon aria-hidden className="size-4" /> Overdue
</span>

// ❌ status = red dot only
<span className="size-2 rounded-full bg-red-500" />
```

**Source:** [WCAG 2.2 quick reference](https://www.w3.org/WAI/WCAG22/quickref/)

---

### FND-05 · Respect reduced motion; keep transitions short

**Level:** Required reduced-motion outcome; duration is a default.

**Rule:** Non-essential animation goes behind `motion-safe:`. UI transitions run ≤ 300ms.
**Why:** Some people get dizzy from motion and turn it off at the OS level. Long transitions push the response past the ~400ms point where interactions start to feel slow (Doherty Threshold).

```jsx
// ✅
<div className="motion-safe:transition-transform motion-safe:duration-200 ..." />

// ❌ always animates, and slowly
<div className="transition-all duration-700 ..." />
```

**Source:** [Laws of UX: Doherty Threshold](https://lawsofux.com/doherty-threshold/) · [WCAG 2.2 quick reference](https://www.w3.org/WAI/WCAG22/quickref/)

---

## 2. Layout

How the page is structured at each size class. Page structure responds to the **viewport** (`md:` / `lg:`); component internals respond to their **container** (`@md:`), see LAY-06.

---

### LAY-01 · Mobile-first: unprefixed classes are compact

**Level:** Default.

**Rule:** Write the compact layout with no prefix, then layer `md:` and `lg:` on top. Don't use `sm:` to mean "phone", and don't build desktop-first with `max-*` overrides.
**Why:** Tailwind's breakpoints are min-width: `md:flex` applies at 768px *and up*. Starting with the smallest screen also forces the question "what actually matters here?" before there's room to add everything.

```jsx
// ✅ stacked on compact, side by side on expanded
<div className="flex flex-col gap-4 lg:flex-row lg:gap-8">

// ❌ desktop-first, patched down
<div className="flex flex-row gap-8 max-lg:flex-col max-lg:gap-4">

// ❌ sm: does NOT target phones; it starts at 640px
<div className="sm:flex-col">
```

`max-*` is fine for a one-off range (`md:max-lg:grid-cols-2`), not as the default way to write layouts.

**Source:** [Tailwind: Responsive design](https://tailwindcss.com/docs/responsive-design)

---

### LAY-02 · Viewport: preserve zoom; handle edge-to-edge safe areas

**Level:** Required zoom access; edge-to-edge layout is context-dependent.

**Rule:** Preserve browser zoom. For an edge-to-edge app, opt into `viewport-fit=cover` and handle all relevant safe-area insets. In Next.js use the root viewport export shown below; other stacks use their equivalent viewport metadata.
**Why:** Blocking pinch-zoom fails WCAG 1.4.4 (Resize text) for people who need it. `viewport-fit=cover` lets the page use the full screen on notched phones; handle the exposed safe-area insets rather than assuming a particular device or notch.

```js
// ✅ app/layout.js
export const viewport = {
  width: 'device-width',
  initialScale: 1,
  viewportFit: 'cover',
};

// ❌ "fixing" iOS input zoom by disabling zoom for everyone (use FRM-03 instead)
export const viewport = { width: 'device-width', initialScale: 1, maximumScale: 1 };
```

**Source:** [WCAG 2.2 quick reference](https://www.w3.org/WAI/WCAG22/quickref/)

---

### LAY-03 · Use `dvh`, not `vh`; pad for safe areas

**Level:** Default.

**Rule:** Prefer `min-h-dvh` for pages that follow the dynamic viewport; use `svh` where a stable height is more appropriate. Avoid fixed page heights that clip content. An app shell with its own scroll region may use `h-dvh` after keyboard and zoom checks. Account for safe areas at every occupied screen edge, including landscape left/right insets.
**Why:** On mobile browsers `100vh` is the height *with the toolbar hidden*, so bottom content sits under the toolbar. `dvh` responds to browser chrome changes; it does not by itself guarantee that content clears an on-screen keyboard. Without safe-area padding, bottom bars end up under the iPhone home indicator.

```jsx
// ✅ app shell
<body className="min-h-dvh bg-paper text-text">

// Illustrative: shell dock owns safe-area padding once (see implementation guide).
<div className="pb-[env(safe-area-inset-bottom)]">{bottomRegions}</div>

// ✅ at least 16px, more if the device needs it
<footer className="sticky bottom-0 px-4 pt-3 pb-[max(1rem,env(safe-area-inset-bottom))]">

// ❌
<body className="h-screen">
<nav className="fixed bottom-0 h-14">
```

---

### LAY-04 · Panes by size class (list-detail)

**Level:** Context-dependent.

**Rule:** Use list-detail when users repeatedly browse a collection and inspect one item. Compact and medium default to separate list/detail views; expanded may show two panes if both remain useful. Other collections may use a grid, table or full-page detail. Navigable detail views have stable URLs.
**Why:** This is Material's canonical list-detail layout and Apple's split view. Separate URLs mean the back button, deep links and refresh all work on compact. Carbon keeps side panels fixed and content fluid so the detail gets the extra space.

```
compact /items          compact /items/42        expanded /items/42
┌───────────┐           ┌───────────┐            ┌────────┬──────────────────┐
│ Item 41   │   tap →   │ ← Item 42 │            │ Item 41│ Item 42          │
│ Item 42   │           │           │            │▌Item 42│                  │
│ Item 43   │           │ detail…   │            │ Item 43│ detail…          │
└───────────┘           └───────────┘            └────────┴──────────────────┘
```

```jsx
// ✅ app/items/layout.js (server)
import { ListDetail } from './list-detail';
import { ItemList } from './item-list';

export default function Layout({ children }) {
  return <ListDetail list={<ItemList />}>{children}</ListDetail>;
}
```

```jsx
// ✅ app/items/list-detail.js
'use client';
import { useSelectedLayoutSegment } from 'next/navigation';

export function ListDetail({ list, children }) {
  const hasDetail = useSelectedLayoutSegment() !== null; // Assumes only detail routes nest here.

  return (
    <div className="lg:grid lg:grid-cols-[20rem_minmax(0,1fr)] lg:divide-x lg:divide-divider">
      <aside className={hasDetail ? 'hidden lg:block' : 'block'}>{list}</aside>
      <section aria-label="Item detail" className={hasDetail ? 'block' : 'hidden lg:block'}>{children}</section>
    </div>
  );
}
```

```jsx
// ✅ app/items/page.js: what the detail pane shows on expanded before anything is picked
export default function Page() {
  return <EmptyState title="Select an item" />; // see FBK-01
}
```

❌ Detail that users need to share or revisit has no addressable URL. Route-backed dialogs are valid when their history and focus behaviour are intentionally implemented.
❌ Both panes squeezed side by side on a 375px screen

**Source:** [Material adaptive layouts](https://developer.android.com/codelabs/adaptive-material-guidance) · [Apple HIG: Layout](https://developer.apple.com/design/human-interface-guidelines/layout) · [Carbon 2x Grid](https://carbondesignsystem.com/elements/2x-grid/overview/)

---

### LAY-05 · Cap line length at ~65 characters

**Level:** Default.

**Rule:** Paragraphs and forms get `max-w-prose` (65ch) or narrower. Dashboards and tables can use the full width; their text blocks still can't.
**Why:** Butterick recommends 45–90 characters per line; past that the eye loses its place jumping back to the next line. On wide desktop screens this is the most common readability failure.

```jsx
// ✅
<article className="mx-auto max-w-prose px-4">…</article>

// ✅ wide dashboard, narrow description
<header className="space-y-1">
  <h1 className="text-2xl font-semibold">Overview</h1>
  <p className="max-w-prose text-subtitle">…</p>
</header>

// ❌ a paragraph spanning a 1440px screen
<p className="w-full">…</p>
```

**Source:** [Butterick's Practical Typography: Line length](https://practicaltypography.com/line-length.html)

---

### LAY-06 · Components respond to their container, pages to the viewport

**Level:** Default.

**Rule:** Prefer viewport queries for page structure and container queries for reusable components whose layout depends on available space. `@md:` is a container threshold, not the viewport `md:` size class. Simple components may need no query at all.
**Why:** The same card sits in a 20rem list pane and a 60rem main area on the same screen. Viewport breakpoints can't tell those apart; container queries can.

```jsx
// ✅ horizontal when the card has room, wherever it's placed
<article className="@container rounded-control border border-divider p-4">
  <div className="flex flex-col gap-3 @md:flex-row @md:items-center">
    <img className="aspect-video w-full rounded-control object-cover @md:w-40" alt="" src={src} />
    <div className="min-w-0">
      <h3 className="truncate font-semibold">{title}</h3>
      <p className="line-clamp-2 text-sm text-subtitle">{summary}</p>
    </div>
  </div>
</article>

// ❌ breaks when placed in the narrow list pane on a wide screen
<div className="flex flex-col lg:flex-row">
```

**Source:** [Tailwind: Responsive design (container queries)](https://tailwindcss.com/docs/responsive-design)

---

## 3. Navigation

---

### NAV-01 · Choose navigation for the product

**Level:** Context-dependent.

**Rule:** For an app with a small set of frequent destinations, default to a labelled bottom bar on compact, a labelled rail on medium, and a sidebar on expanded. Prefer three to five visible bottom destinations. Keep identity and relative order stable across layouts.
**Why:** Persistent navigation makes common destinations easier to discover. A content site, editor, checkout or application with deep hierarchy may need a different structure.

Use one navigation data model. More destinations can live in a labelled More control, grouped sidebar or searchable navigation. Five is a bottom-bar design limit, not a product-wide information architecture limit. Do not add a bottom bar just to satisfy this profile.

```jsx
// Illustrative: app with four frequent destinations.
const items = [
  { href: '/', label: 'Home', icon: HomeIcon },
  { href: '/today', label: 'Today', icon: ClockIcon },
  { href: '/lists', label: 'Lists', icon: ListIcon },
  { href: '/settings', label: 'Settings', icon: GearIcon },
];

// Render each item through NavLink (NAV-02).
// Compact: normal-flow bottom navigation in the shared shell dock.
<nav aria-label="Primary" className="grid grid-cols-4 gap-2 border-t border-divider bg-surface md:hidden">
  {items.map(({ href, label, icon: Icon }) => (
    <NavLink key={href} href={href}
      className="flex min-h-14 flex-col items-center justify-center gap-1 px-1 py-2 text-xs">
      <Icon aria-hidden="true" className="size-6" />{label}
    </NavLink>
  ))}
</nav>
```

Use `md:flex lg:hidden` for the rail and `hidden lg:flex` for the sidebar. Prefer grid columns that reserve their space. If positioning them independently, the content must reserve the same width. Use `display:none` for inactive presentations so they leave the tab order. The shell owns safe-area padding; see [composition](#shared-shell-and-bottom-regions).

❌ Icon-only primary navigation without visible labels.
❌ Reordering destinations between pages without a user-controlled reason.

---

### NAV-02 · Distinguish the current page from its section

**Level:** Required.

**Rule:** Show the current location with a visible cue beyond colour. Set `aria-current="page"` only on an exact page link. A parent section may be visually selected without claiming to be the current page. Use consistent destination names; detail headings identify the actual item.
**Why:** Users need to distinguish “Lists” from “Shopping list” and from unrelated paths such as `/lists-archive`.

```jsx
// Illustrative Next.js client component; adapt base paths/locales to the route model.
'use client';
import Link from 'next/link';
import { usePathname } from 'next/navigation';

function normalizePath(path) {
  return path.replace(/\/+$/, '') || '/';
}

export function NavLink({ href, className = '', children }) {
  const pathname = usePathname();
  const target = normalizePath(href); // Internal pathname only; no query/hash.
  const current = pathname === null ? null : normalizePath(pathname);
  const exact = current === target;
  const inSection = exact || (target !== '/' && current?.startsWith(`${target}/`));
  return (
    <Link href={href} aria-current={exact ? 'page' : undefined}
      data-active={inSection ? 'true' : undefined}
      className={`${className} text-subtitle data-[active=true]:font-semibold data-[active=true]:underline data-[active=true]:text-link`}>
      {children}
    </Link>
  );
}
```

❌ Matching `/lists-archive` as a child of `/lists`.
❌ Requiring every detail page heading to repeat its top-level navigation label.

---

### NAV-03 · Back link on compact, breadcrumbs on expanded

**Level:** Context-dependent.

**Rule:** For hierarchical content, compact and medium default to a labelled parent link; expanded may show breadcrumbs. Preserve list filters and search context where appropriate. Treat a parent link as “up”; a true history-back control needs a safe direct-entry fallback.
**Why:** On compact the tab bar only covers the top level, so detail screens need a way up. Link to the parent rather than calling `router.back()`: someone who arrived from a shared link has no history to go back to.

```jsx
// ✅
<header className="sticky top-0 z-30 flex h-14 items-center gap-1 border-b border-divider bg-surface px-1 lg:hidden">
  <Link href="/lists" aria-label="Back to Lists"
        className="inline-flex size-11 items-center justify-center rounded-control active:bg-inset">
    <ChevronLeftIcon aria-hidden className="size-6" />
  </Link>
  <h1 className="truncate text-base font-semibold">{list.name}</h1>
</header>

<nav aria-label="Breadcrumb" className="hidden px-8 pt-6 text-sm text-subtitle lg:block">
  <ol className="flex items-center gap-2">
    <li><Link href="/lists" className="hover:text-text">Lists</Link></li>
    <li aria-hidden>/</li>
    <li aria-current="page" className="text-text">{list.name}</li>
  </ol>
</nav>
```

❌ `onClick={() => router.back()}` as the only way up
❌ Breadcrumbs that overflow or become unusable on compact. A short, accessible breadcrumb can remain when it helps the task.

---

### NAV-04 · Give the main action clear priority

**Level:** Default.

**Rule:** Give the current task one visually dominant action where possible. Put it near the relevant content: in the page header for page actions or at the end of a form for submission. On compact, an action may occupy the shared bottom action slot when frequent access justifies it.
**Why:** Clear priority helps users choose. Position depends on the task, keyboard, available height and surrounding navigation, not thumb reach alone.

```jsx
// Illustrative default: in-flow action works without fixed-position coordination.
<header className="flex flex-wrap items-center justify-between gap-4 px-4 pt-4 lg:px-8 lg:pt-6">
  <h1 className="text-2xl font-semibold lg:text-3xl">Lists</h1>
  <Link href="/lists/new"
    className="inline-flex min-h-11 w-full items-center justify-center rounded-control bg-action px-4 py-2 font-medium text-on-action active:opacity-90 md:w-auto dense:min-h-9">
    New list
  </Link>
</header>
```

If compact uses the bottom action slot, medium and expanded default to the header. Move one logical control using layout or a responsive slot; do not expose duplicate actions to focus or assistive technology. On form screens the submit action owns the slot. During bulk selection the bulk actions own it. See the [shared-shell contract](#shared-shell-and-bottom-regions).

❌ Independently fixing page actions, form actions and toasts to the same bottom offset.
❌ Giving every secondary action the same visual weight as the main action.

---

## 4. Input

Sizing follows available input capabilities, independently of width. Default to touch-friendly controls. The custom `dense:` variant permits smaller controls only when a fine primary pointer can hover and no coarse pointer is reported; see the [adapter](#10-implementation-adapter).

---

### INP-01 · Comfortable targets, with conservative density refinement

**Level:** Default.

**Rule:** Prefer at least 44×44 CSS px targets. In the conservative `dense:` mode, 36px controls and 32px toolbar targets are allowed. The kit default floor is 24×24px; smaller targets require a documented applicable exception or equivalent accessible control. Small icons retain a larger hit area. Keyboard access is independent of pointer capability.
**Why:** Apple recommends 44pt, Material 48dp, and NN/g about 1cm, because fingers are imprecise and cover what they tap. WCAG 2.2 AA 2.5.8 uses 24×24 CSS px with spacing, equivalent-control, inline, user-agent and essential exceptions; the kit’s preferred sizes are a stricter design policy. Apple points and Material dp are platform units, not interchangeable measurements of web CSS pixels. Spectrum makes touch components 25% larger than their desktop versions.

```jsx
// ✅ button: touch size by default, tighter with a mouse
<button className="inline-flex h-11 min-w-11 items-center justify-center gap-2 rounded-control px-4
                   dense:h-9 dense:min-w-9 dense:px-3">
  Save
</button>

// ✅ icon button: 20px glyph, 44px hit area
<button aria-label="Delete entry"
        className="inline-flex size-11 items-center justify-center rounded-control dense:size-8">
  <TrashIcon aria-hidden className="size-5" />
</button>

// ❌ the hit area is the glyph
<button aria-label="Delete entry"><TrashIcon className="size-4" /></button>

// ❌ sized by width: an iPad in landscape is lg AND touch
<button className="h-11 lg:h-8">Save</button>
```

| Element | Touch (default) | `dense:` |
|---|---|---|
| Button | `h-11` (44) | `h-9` (36) |
| Icon button | `size-11` | `size-8` (32) |
| List row | `min-h-14` (56) | `min-h-10` (40) |
| Checkbox / radio row | `min-h-11` (whole row is the label) | `min-h-8` |

**Exception:** links inside a sentence are exempt (WCAG 2.5.8).

**Source:** [NN/g: Touch Target Size](https://www.nngroup.com/articles/touch-target-size/) · [WCAG 2.5.8 Target Size (Minimum)](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html) · [Spectrum platform scale](https://spectrum.adobe.com/page/platform-scale)

---

### INP-02 · Hover enhances; it never hides what's needed

**Level:** Required.

**Rule:** Anything that appears on hover must also be visible on touch, and must appear on keyboard focus. Never put required information only in a tooltip.
**Why:** Touch screens have no hover. In Tailwind 4, `hover:` only fires on devices that can hover, so hover-only UI simply doesn't exist on phones. web.dev: don't use hover to hide important information or UI.

```jsx
// Illustrative: keep essential row actions visible for every input mode.
<li className="group flex items-center justify-between gap-2">
  <span className="min-w-0 truncate">{entry.title}</span>
  <div className="flex gap-2 dense:gap-1">
    <IconButton label="Edit" icon={PencilIcon} />
    <IconButton label="Delete" icon={TrashIcon} />
  </div>
</li>

// ❌ actions only exist on hover
<div className="hidden group-hover:flex">…</div>

// ❌ the only place the full date appears
<time title="17 Oct 2026, 14:32">2h ago</time>
```

✅ A tooltip may *repeat* a visible label or show a keyboard shortcut. It may not be the only source.

**Source:** [web.dev: Interaction](https://web.dev/learn/design/interaction)

---

### INP-03 · Space adjacent touch targets ≥ 8px apart

**Level:** Default.

**Rule:** Prefer `gap-2` (8px) between adjacent touch controls, especially destructive and frequent actions. Contiguous full-width list rows or segmented controls may share edges when each has a sufficient target, clear boundary and low error risk. This is a design default, not a blanket WCAG spacing requirement.
**Why:** A miss should land on nothing, not on the neighbour. NN/g pairs its 1cm target size with roughly 2mm of spacing. The cost of hitting "Delete" instead of "Edit" is much higher than the reverse.

```jsx
// ✅
<div className="flex items-center gap-2">
  <IconButton label="Edit" icon={PencilIcon} />
  <IconButton label="Share" icon={ShareIcon} />
</div>

// ❌ touching targets, delete next to edit
<div className="flex">
  <IconButton label="Edit" icon={PencilIcon} />
  <IconButton label="Delete" icon={TrashIcon} />
</div>
```

**Source:** [NN/g: Touch Target Size](https://www.nngroup.com/articles/touch-target-size/)

---

### INP-04 · Visible focus and full keyboard support

**Level:** Required.

**Rule:** Use native interactive elements for their purpose: buttons, links, inputs and summaries. Provide keyboard access and visible focus. Composite widgets may use arrow-key navigation with one Tab entry point. Esc dismisses dismissible overlays. Optional shortcuts must work independently of viewport width, avoid text-entry fields, and respect browser/assistive-technology shortcuts. Single-character shortcuts must be disableable, remappable or active only when the relevant component has focus (WCAG 2.1.4).
**Why:** Keyboard users, switch users, and power users on desktop all depend on it (WCAG 2.1.1, 2.4.7). A `<div onClick>` can't be focused or activated with Enter/Space.

```jsx
// ✅ focus ring on keyboard focus only, 3:1 contrast
<button className="... focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus">

// Illustrative: show the configured shortcut independently of pointer mode.
<button className="...">
  Search <kbd className="ml-2 rounded border border-divider px-2 text-xs text-subtitle">{searchShortcutLabel}</kbd>
</button>

// ❌
<div onClick={save} className="cursor-pointer">Save</div>
<button className="outline-none focus:outline-none">Save</button>
```

| Key | Action |
|---|---|
| `Tab` / `Shift+Tab` | move focus |
| `Enter` / `Space` | activate buttons; Enter activates links; follow native control behaviour |
| `Esc` | close dialog, sheet, menu |
| Optional search shortcut | documented, remappable/disableable or component-focus scoped; never intercept typing |

**Source:** [WCAG 2.2 quick reference](https://www.w3.org/WAI/WCAG22/quickref/)

---

### INP-05 · Gestures are shortcuts, never the only way

**Level:** Required.

**Rule:** Swipe-to-delete, long-press, pull-to-refresh and drag-to-reorder are allowed only if a visible button does the same thing.
**Why:** Gestures are invisible: nothing on screen says they exist. WCAG 2.5.1 covers multipoint/path-based gestures; 2.5.7 covers dragging alternatives. A visible alternative also helps people who cannot discover or perform the gesture, regardless of device.

```jsx
// ✅ swipe reveals delete, AND the row menu has Delete
<SwipeableRow onSwipeLeft={remove}>
  <span>{entry.title}</span>
  <RowMenu items={[{ label: 'Delete', onSelect: remove }]} />
</SwipeableRow>

// ✅ drag to reorder, AND "Move up / Move down" in the row menu

// ❌ long-press is the only way to select multiple items (see DAT-03)
```

**Source:** [WCAG 2.2 quick reference](https://www.w3.org/WAI/WCAG22/quickref/)

---

### INP-06 · Every pressable shows a pressed state

**Level:** Default.

**Rule:** Buttons, rows and links get an `active:` style.
**Why:** On touch there's no hover, so the pressed state is the only instant sign that a tap registered. Feedback needs to land well inside the 400ms Doherty Threshold, or people tap again.

```jsx
// ✅
<button className="bg-action active:bg-action/85 ...">Save</button>
<Link className="block px-4 py-3 active:bg-inset ...">…</Link>

// ❌ no feedback until the network request returns
<button className="bg-action">Save</button>
```

**Source:** [Laws of UX: Doherty Threshold](https://lawsofux.com/doherty-threshold/)

---

## 5. Density

How much fits on screen. Density depends on input capabilities and user preference; width determines available layout space.

---

### DEN-01 · Density follows input, not width

**Level:** Default.

**Rule:** Row heights, control heights and toolbar gaps use touch sizes by default. The custom `dense:` variant may tighten them only under the adapter’s conservative input policy. A user-selected comfortable mode must override automatic density. Width determines available columns, not the person’s ability to hit a target.
**Why:** Spectrum keeps two scales (touch 25% larger) and Shopify shows both low- and high-density patterns. A 13" iPad in landscape is as wide as a laptop, but it's still a finger doing the tapping.

```jsx
// ✅ list row
<li>
  <Link href={`/entries/${e.id}`}
        className="flex min-h-14 items-center gap-3 px-4 active:bg-inset
                   dense:min-h-10 dense:hover:bg-inset/50">
    <Avatar className="size-8 dense:size-6" />
    <span className="min-w-0 flex-1 truncate">{e.title}</span>
    <span className="text-sm text-subtitle tabular-nums">{e.date}</span>
  </Link>
</li>

// ✅ toolbar
<div className="flex gap-2 dense:gap-1">…</div>

// ❌ dense because the screen is wide
<li className="min-h-14 lg:min-h-8">
```

| | Touch (default) | `dense:` |
|---|---|---|
| List row | `min-h-14` | `min-h-10` |
| Control | `h-11` | `h-9` |
| Toolbar gap | `gap-2` | `gap-1` |
| Card padding | `p-4` | `p-4` (padding follows width: `lg:p-6`) |

**Source:** [Spectrum platform scale](https://spectrum.adobe.com/page/platform-scale) · [Shopify layout](https://shopify.dev/docs/apps/design/layout)

---

### DEN-02 · Truncate deliberately

**Level:** Default.

**Rule:** In flex rows, give the text a `min-w-0` wrapper and `truncate` (one line) or `line-clamp-2` (two lines). Long unbroken strings get `wrap-break-word`. Never truncate the part that tells items apart, and make the full text reachable (detail view or expanded row).
**Why:** Flex items default to `min-width: auto`, so long text pushes everything off screen instead of truncating. Truncating "Invoice 2026-10-…" across ten rows makes them all look the same.

```jsx
// ✅
<div className="flex items-center gap-3">
  <Icon className="size-5 shrink-0" />
  <div className="min-w-0 flex-1">
    <p className="truncate font-medium">{file.name}</p>
    <p className="line-clamp-2 text-sm text-subtitle">{file.description}</p>
  </div>
  <span className="shrink-0 text-sm tabular-nums">{file.size}</span>
</div>

// ✅ a pasted URL can't break the layout
<p className="wrap-break-word">{url}</p>

// ❌ no min-w-0: the row overflows horizontally on compact
<div className="flex"><p className="truncate">{file.name}</p><span>{file.size}</span></div>

// ❌ cuts off the distinguishing part
"Quarterly report – Q…"  "Quarterly report – Q…"  "Quarterly report – Q…"
```

---

### DEN-03 · Fewer choices on compact: progressive disclosure

**Level:** Context-dependent.

**Rule:** On compact, show the one to three things people came for. Move secondary actions into an overflow menu and secondary details into collapsible sections. Expanded can show more at once.
**Why:** Every visible option adds decision time (Hick's Law) and mental load. Progressive disclosure keeps advanced options available without making everyone wade through them.

```jsx
// ✅ actions: primary always visible; secondary inline on expanded, in "More" on compact
<div className="flex items-center gap-2">
  <Button>Save</Button>
  <Button variant="secondary" className="hidden lg:inline-flex">Duplicate</Button>
  <Button variant="secondary" className="hidden lg:inline-flex">Export</Button>
  <OverflowMenu className="lg:hidden"
                items={[{ label: 'Duplicate', onSelect: duplicate }, { label: 'Export', onSelect: exportEntry }]} />
</div>

// ✅ details: collapsed until asked for
<details className="group border-t border-divider">
  <summary className="flex min-h-11 cursor-pointer items-center justify-between">
    Advanced settings
    <ChevronDownIcon aria-hidden className="size-5 group-open:rotate-180" />
  </summary>
  …
</details>
```

> Keep one stateful content tree. If a disclosure needs breakpoint-dependent defaults, apply the initial preference after mounting without overwriting a user’s choice; provide a stable server-rendered state. Duplicate presentation is acceptable only for simple read-only content with unique IDs and exactly one exposed copy. Do not duplicate forms, editors or fetched widgets just to change layout.

❌ Six equal-weight buttons in a row on a 375px screen
❌ Hiding the primary action in the overflow menu

**Source:** [Laws of UX: Hick's Law](https://lawsofux.com/hicks-law/) · [Laws of UX: Cognitive Load](https://lawsofux.com/cognitive-load/) · [NN/g: Progressive Disclosure](https://www.nngroup.com/videos/progressive-disclosure/)

---

## 6. Forms

---

### FRM-01 · Visible label above every field; placeholder is never the label

**Level:** Required.

**Rule:** Every field has an accessible name and a persistent visible label, normally above text fields. Checkbox/radio labels may sit beside the control. Use fieldset/legend for grouped choices. Hints go in visible text under the label, linked with `aria-describedby`. Placeholders are optional and only show an example format.
**Why:** NN/g: placeholder text disappears when you type, so people forget what the field was for and can't check their answers; it also looks pre-filled, so fields get skipped. Placeholder gray usually fails contrast (FND-04).

```jsx
// ✅
const id = useId();
<div className="grid gap-2">
  <label htmlFor={id} className="text-sm font-medium">Email</label>
  <p id={`${id}-hint`} className="text-sm text-subtitle">We'll send the receipt here.</p>
  <input id={id} type="email" autoComplete="email" aria-describedby={`${id}-hint`}
         className="min-h-11 rounded-control border border-control-border bg-surface px-3 py-2 text-base
                    dense:min-h-9" />
</div>

// ❌
<input placeholder="Email" />
<input aria-label="Email" placeholder="Email" />   // still invisible once typing starts
```

**Source:** [NN/g: Placeholders in Form Fields Are Harmful](https://www.nngroup.com/articles/form-design-placeholders/)

---

### FRM-02 · Summon the right keyboard

**Level:** Default.

**Rule:** Choose an appropriate `type`; add `inputMode`, `autoComplete` and `enterKeyHint` where they convey useful, accurate hints. Omit redundant attributes. Match the field’s expected format and locale.
**Why:** On a phone, the keyboard *is* the input device. The right one removes a whole class of typos, and `autoComplete` lets the browser fill the field in one tap.

| Data | `type` | `inputMode` | `autoComplete` | `enterKeyHint` |
|---|---|---|---|---|
| Email | `email` | | `email` | `next` |
| Phone | `tel` | | `tel` | `next` |
| Full name | `text` | | `name` | `next` |
| Address | `text` | | `street-address` | `next` |
| One-time code | `text` | `numeric` | `one-time-code` | `done` |
| Amount | `text` | `decimal` | `off` | `done` |
| Search | `search` | | `off` | `search` |
| New password | `password` | | `new-password` | `done` |

```jsx
// ✅ OTP: numeric keypad, SMS autofill on iOS/Android
<input type="text" inputMode="numeric" autoComplete="one-time-code" enterKeyHint="done"
       pattern="[0-9]*" maxLength={6} />

// ❌ numeric spinboxes for identifiers or codes whose leading zeros matter.
// type="number" remains appropriate for quantities where numeric stepping is useful.
<input type="number" />
```

**Source:** [web.dev: Interaction](https://web.dev/learn/design/interaction)

---

### FRM-03 · Input text ≥ 16px on touch

**Level:** Default.

**Rule:** Editable text defaults to `text-base` (normally 16px) for every input mode. Reduce container padding before reducing field text. Respect user font settings and never disable zoom to compensate for field sizing.
**Why:** Small field text can trigger focus zoom in iOS Safari; behaviour varies with browser and configuration. Never "fix" this by disabling zoom (LAY-02).

```jsx
// ✅
<input className="text-base ..." />

// ❌ small text that depends on disabling browser zoom
<input className="text-sm ..." />
```

**Source:** [specification.website: Mobile-friendly form inputs](https://specification.website/spec/accessibility/mobile-form-inputs/)

---

### FRM-04 · One column; full-width fields on compact

**Level:** Default.

**Rule:** Forms are a single column, capped at `max-w-lg` on expanded. Fields are full width on compact. Short related pairs (city / postcode, expiry / CVC) may share a row from `md:` up. Group related fields in a `<fieldset>` with a `<legend>`.
**Why:** One column gives one reading path, top to bottom. Side-by-side fields get skipped, and on compact they're too narrow to show what was typed.

```jsx
// ✅
<form className="mx-auto grid max-w-lg gap-6 px-4">
  <fieldset className="grid gap-4">
    <legend className="text-lg font-semibold">Delivery</legend>
    <Field label="Street address" autoComplete="street-address" />
    <div className="grid gap-4 md:grid-cols-[1fr_8rem]">
      <Field label="City" autoComplete="address-level2" />
      {/* Postcodes may include letters. */}
      <Field label="Postcode" autoComplete="postal-code" />
    </div>
  </fieldset>
</form>

// ❌ two unrelated fields per row, at every width
<form className="grid grid-cols-2 gap-4">
```

---

### FRM-05 · Associate and announce errors; validate at useful moments

**Level:** Required error accessibility; blur timing is a default.

**Rule:** Check a field when the user leaves it, not on every keystroke. Once a field shows an error, re-check it as they type so the error clears as soon as it's fixed. Errors sit under the field, are linked with `aria-describedby`, and set `aria-invalid`. On failed submit, focus the first invalid field or a linked error summary for a long form. `aria-describedby` associates text but does not guarantee announcement of an error inserted while focus is elsewhere: use a persistent polite live region for validation updates, avoid duplicate announcements, and verify with a screen reader.
**Why:** Shouting "invalid email" after one character punishes people mid-typing. Errors placed next to the field are found and fixed fastest; `aria-invalid` and `aria-describedby` expose the error state and associated message; verify announcements during the actual interaction (WCAG 3.3.1).

```jsx
// ✅
<input id={id} aria-invalid={error ? true : undefined}
       aria-describedby={[`${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ')}
       onBlur={validate} onChange={error ? validate : undefined}
       className="... aria-[invalid=true]:border-danger" />
{error && (
  <p id={`${id}-error`} className="flex items-center gap-1 text-sm text-danger">
    <AlertIcon aria-hidden className="size-4" />{error}
  </p>
)}

// ❌ error only shown as a red border
// ❌ all errors listed at the top, nothing next to the fields
```

✅ Tailwind 4.1 `user-invalid:` styles native validation only after the user has interacted: `user-invalid:border-danger`.

**Source:** [WCAG 2.2 quick reference](https://www.w3.org/WAI/WCAG22/quickref/)

---

### FRM-06 · Keep submission reachable and explain its state

**Level:** Default.

**Rule:** Put submit after the fields. Long compact forms may use the shared bottom action slot only after keyboard and zoom checks. Do not disable submit merely because fields are incomplete: explain validation failures. Disable while submitting when needed to prevent duplicate requests; other unavailable states must explain why.
**Why:** Submission should be discoverable without hiding fields or trapping focus. A disabled control alone cannot explain missing information.

```jsx
// Illustrative React 19 component; it must be rendered inside its owning form.
'use client';
import { useFormStatus } from 'react-dom';

function SubmitButton() {
  const { pending } = useFormStatus();
  return (
    <button type="submit" disabled={pending} aria-busy={pending}
      className="min-h-11 w-full rounded-control bg-action px-4 py-2 font-medium text-on-action disabled:opacity-70 md:w-auto dense:min-h-9">
      {pending ? 'Saving…' : 'Save'}
    </button>
  );
}

<form action={save} className="mx-auto grid max-w-lg gap-6 px-4">
  {/* fields, inline errors, and a persistent result/status region */}
  <SubmitButton />
</form>
```

If moving submit to a shell slot outside the form, use an explicit `form` ID and pass pending state from the owning form/controller. `useFormStatus` does not discover a different form merely from a button’s `form` attribute. The shell action slot replaces the page action; no second fixed footer. Preserve user input on request failure and offer retry without duplicate side effects.

---

## 7. Feedback and states

---

### FBK-01 · Every data view handles loading, empty, error, ready

**Level:** Required.

**Rule:** Every data view has intentional loading, empty, error and ready behaviour. Place loading and error boundaries at useful recovery scopes; not every fetching component needs its own files. Distinguish an empty collection from no search results, missing permissions and offline/unavailable content. Offer the relevant next step when one exists; do not invent a create action for read-only data.
**Why:** Visibility of system status is NN/g's first usability heuristic. A blank screen is ambiguous: still loading, broken, or genuinely empty? Each needs a different response from the user.

```
loading            empty                    error                       ready
┌────────────┐     ┌────────────────────┐   ┌────────────────────────┐  ┌────────────┐
│ ▓▓▓▓▓░░░   │     │   No entries yet   │   │ Couldn't load entries. │  │ Entry 1    │
│ ▓▓▓░░░░░   │     │ Entries you add    │   │ Check your connection. │  │ Entry 2    │
│ ▓▓▓▓░░░░   │     │ show up here.      │   │      [Try again]       │  │ Entry 3    │
│            │     │   [Add entry]      │   │                        │  │            │
└────────────┘     └────────────────────┘   └────────────────────────┘  └────────────┘
```

```jsx
// ✅ client component
if (status === 'loading') return <EntryListSkeleton rows={6} />;
if (status === 'error')   return <ErrorState message="Couldn't load entries." onRetry={retry} />;
if (entries.length === 0) return (
  <EmptyState title="No entries yet" body="Entries you add show up here."
              action={<Button href="/entries/new">Add entry</Button>} />
);
return <EntryList entries={entries} />;
```

```
// Illustrative App Router boundary placement; see stack adapter for scope limits.
app/entries/page.js
app/entries/loading.js   → <EntryListSkeleton />
app/entries/error.js     → 'use client'; use the installed Next.js version’s recovery callback
```

❌ Rendering an empty list while data is still loading ("No entries" flashes, then entries appear)
❌ An ambiguous empty message that gives no explanation or relevant next step.

**Source:** [NN/g: 10 usability heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/)

---

### FBK-02 · Immediate feedback and appropriate loading indicators

**Level:** Default.

**Rule:** Acknowledge input immediately with local feedback. Use skeletons when the expected layout is known; use a labelled spinner or progress indicator when it better explains the work. Keep existing content during background refresh where possible. Action progress belongs near its trigger. Avoid full-page blocking indicators for local operations.
**Why:** Fast feedback reduces repeated input; placeholders can preserve layout and explain what is loading. The 400ms figure is a design heuristic, not a network completion promise or a performance acceptance threshold. Avoid flashing skeletons for near-instant responses; use measured loading behaviour.

```jsx
// ✅ skeleton matches the real row's height and structure
function EntryListSkeleton({ rows = 6 }) {
  return (
    <ul aria-busy="true" aria-label="Loading entries" className="divide-y divide-divider">
      {Array.from({ length: rows }, (_, i) => (
        <li key={i} className="flex min-h-14 items-center gap-3 px-4 dense:min-h-10">
          <div className="size-8 rounded-full bg-inset motion-safe:animate-pulse" />
          <div className="h-4 flex-1 rounded bg-inset motion-safe:animate-pulse" />
        </li>
      ))}
    </ul>
  );
}

// ✅ action progress stays on the button (FRM-06)
<button aria-busy={pending} disabled={pending}>{pending ? 'Saving…' : 'Save'}</button>

// ❌
<div className="fixed inset-0 grid place-items-center"><Spinner /></div>
```

**Source:** [NN/g: Skeleton Screens 101](https://www.nngroup.com/articles/skeleton-screens/) · [Laws of UX: Doherty Threshold](https://lawsofux.com/doherty-threshold/)

---

### FBK-03 · Undo over confirm for reversible actions

**Level:** Default.

**Rule:** Prefer immediate action plus Undo for low-risk reversible changes. Confirm irreversible or high-impact actions when reversal would not adequately contain their consequences. Undo must actually restore the intended state and report failures. Provide a persistent recovery path such as Trash where a transient Undo would otherwise be the only opportunity. The confirm button names the action and the object; nothing destructive is focused by default.
**Why:** Confirmation dialogs lose their power when they're everywhere: people learn to click through them without reading (Nielsen, *Confirmation Dialogs Can Prevent User Errors — If Not Overused*). Undo protects without interrupting.

```jsx
// ✅ reversible
async function archive(entry) {
  await archiveEntry(entry.id);
  toast({ message: `Archived "${entry.title}"`, action: { label: 'Undo', onSelect: () => restore(entry.id) } });
}

// ✅ irreversible: specific, no default on the destructive button
<Dialog title={`Delete ${count} entries permanently?`}>
  <p>This can't be undone.</p>
  <div className="flex flex-col-reverse gap-2 md:flex-row md:justify-end">
    <Button variant="secondary" autoFocus>Cancel</Button>
    <Button variant="danger">Delete {count} entries</Button>
  </div>
</Dialog>

// ❌
confirm('Are you sure?');
<Button variant="danger" autoFocus>OK</Button>
```

**Source:** [LogRocket: Confirmation dialogs and undo](https://blog.logrocket.com/ux-design/double-check-user-actions-confirmation-dialog)

---

### FBK-04 · Announce feedback without covering the task

**Level:** Required outcome; placement is a default.

**Rule:** Announce non-urgent status updates through a persistent `role="status"` region without moving focus. Keep actionable errors beside their context. Compact notifications occupy the shared notification slot above the action and navigation regions; medium and expanded may use a non-obstructing corner region.
**Why:** Independently positioned notifications can cover Save, Undo or navigation. Fleeting feedback must not be the only way to understand or recover from an action.

```jsx
// Illustrative: keep this region mounted before messages arrive.
// The shell places it; this component does not choose a fixed bottom offset.
<div role="status" aria-live="polite" aria-atomic="true">
  {message && <p className="rounded-control bg-text px-4 py-3 text-surface">{message}</p>}
</div>
```

Put optional action buttons next to the message in the notification slot and give them normal keyboard access. Wire the actual Undo handler and its failure state. Avoid announcing the entire history on each update. Show one compact notification at a time or use a bounded queue.

Five seconds is a starting duration for non-actionable feedback, not an accessibility guarantee. Pause dismissal during hover/focus. Keep an action available until dismissed or provide persistent equivalent recovery. Do not expire an action while someone is reading or using it. On modal screens, place related feedback inside the modal’s accessible subtree; the background is inert.

❌ A toast covering the primary action or relying on an unverified `bottom` offset.
❌ A payment error that disappears before the user can act.

---

### FBK-05 · Error messages say what happened and what to do

**Level:** Required.

**Rule:** Every error message answers: what went wrong, in plain words; why, if known; and what the user can do next. Keep what they typed. Never show only a code.
**Why:** NN/g: good error messages are visible, use human language, explain the problem precisely, and offer a fix. A code means nothing to the person who has to fix it.

```
✅ Couldn't save your entry. Your changes are still in this form. Check your connection and try again.
Only promise offline storage or automatic retry when those features exist and have been verified.
✅ That email is already registered. Sign in instead, or use a different email.

❌ Error 500
❌ Something went wrong.
❌ Invalid input.
```

```jsx
// Illustrative reusable error UI; the route boundary supplies its recovery callback.
'use client';
export function ErrorState({ onRetry }) {
  return (
    <div className="mx-auto max-w-prose space-y-4 px-4 py-12 text-center">
      <h2 className="text-lg font-semibold">Couldn't load your entries</h2>
      <p className="text-subtitle">Try again. If the problem continues, return to the entries page.</p>
      <Button onClick={onRetry}>Try again</Button>
    </div>
  );
}
```

**Source:** [NN/g: Error Messages Scoring Rubric](https://www.nngroup.com/articles/error-messages-scoring-rubric/) · [NN/g: Error Messages 101](https://www.nngroup.com/videos/error-messages-101/)

---

## 8. Overlays

Dialogs, sheets and menus.

---

### OVL-01 · Sheet on compact; dialog on medium and expanded when appropriate

**Level:** Context-dependent.

**Rule:** For short focused tasks, a bottom sheet on compact and a centred modal on medium/expanded are useful defaults. Use one component. Inline editing or a full route may be more appropriate; long tasks generally deserve a route. A sheet needs an explicit close/cancel control and must remain usable with the keyboard open.
**Why:** On a phone, a centered modal puts its buttons mid-screen and its close button top-right, the hardest spots to reach; a sheet keeps actions near the thumb. On desktop, a centered modal keeps the page visible for context. Material uses the same pairing (bottom sheet / dialog).

```
compact                    expanded
┌──────────────────┐       ┌──────────────────────────────────┐
│ ░░░░░░░░░░░░░░░░ │       │ ░░░░░░░░┌──────────────┐░░░░░░░░ │
│ ░░░░░░░░░░░░░░░░ │       │ ░░░░░░░░│ Rename list  │░░░░░░░░ │
│┌────────────────┐│       │ ░░░░░░░░│ [__________] │░░░░░░░░ │
││  ───           ││       │ ░░░░░░░░│ Cancel  Save │░░░░░░░░ │
││ Rename list    ││       │ ░░░░░░░░└──────────────┘░░░░░░░░ │
││ [____________] ││       └──────────────────────────────────┘
││ [    Save    ] ││
│└────────────────┘│
└──────────────────┘
```

```jsx
// ✅ components/sheet.js
'use client';
import { useEffect, useId, useRef } from 'react';

export function Sheet({ open, onClose, title, children }) {
  const ref = useRef(null);
  const titleId = useId();

  useEffect(() => {
    const d = ref.current;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);

  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      onClose={onClose}
      className="m-0 mt-auto max-h-[85dvh] overflow-y-auto w-full max-w-none overscroll-contain rounded-t-2xl bg-surface
                 pb-[env(safe-area-inset-bottom)] backdrop:bg-black/40
                 md:m-auto md:max-w-lg md:rounded-2xl md:pb-0"
    >
      <div className="mx-auto mt-2 h-1 w-10 rounded-full bg-inset md:hidden" aria-hidden />
      <div className="space-y-4 p-4 md:p-6">
        <h2 id={titleId} className="text-lg font-semibold">{title}</h2>
        <button type="button" onClick={onClose} className="min-h-11 px-4">Close</button>
        {children}
      </div>
    </dialog>
  );
}
```

The owner must make `onClose` idempotently set `open` to false. Esc and programmatic closing both emit a close event. Backdrop dismissal is intentionally omitted; if added, do not treat clicks on the dialog’s own padding as outside clicks. Choose initial focus for the task and verify focus return, including when the trigger no longer exists.

❌ A full desktop-style modal with a tiny ✕ in the top-right corner on compact
❌ A 6-step wizard inside a modal

**Source:** [Material adaptive layouts](https://developer.android.com/codelabs/adaptive-material-guidance) · [Hoober: How Do Users Really Hold Mobile Devices?](https://www.uxmatters.com/mt/archives/2013/02/how-do-users-really-hold-mobile-devices.php)

---

### OVL-02 · Use native `<dialog>`: focus, Esc, backdrop, scroll lock

**Level:** Required.

**Rule:** Prefer native `<dialog>` opened with `showModal()` or an established accessible dialog library. A library need not use a native dialog if it correctly implements the required semantics and behaviour. It must: move focus inside, close on `Esc`, label itself with `aria-labelledby`, return focus to the trigger on close, and stop the page behind it from scrolling.
**Why:** Native modal behaviour supplies a top layer, inert background and default focus/dismissal behaviour. Application code must still choose sensible initial focus, handle trigger removal and focus restoration, lock background scrolling, and verify supported browser/screen-reader combinations. For irreversible actions focus a safe choice, not the destructive button.

```css
/* ✅ app/globals.css: lock page scroll while a modal is open */
html:has(dialog[open]:modal) {
  overflow: hidden;
}
/* If the app scrolls an inner main region, lock that scroller too. */
html:has(dialog[open]:modal) #main-content {
  overflow: hidden;
}
```

```jsx
// ✅ first field gets focus when the dialog opens
<input autoFocus … />

// ❌
<div className="fixed inset-0 z-50 bg-black/40">
  <div className="m-auto …">…</div>     // no focus trap, no Esc, page still scrolls
</div>
```

**Source:** [WCAG 2.2 quick reference](https://www.w3.org/WAI/WCAG22/quickref/)

---

### OVL-03 · One overlay at a time

**Level:** Default.

**Rule:** Prefer one modal task at a time. Avoid opening a second modal from the first; nested modal workflows require a justified design and explicit focus/dismissal verification. If a sheet needs a second step, replace its content (with a back control) or navigate to a route.
**Why:** Stacked overlays multiply focus traps and `Esc` behaviour, hide context, and on compact leave the user several layers deep with no visible way out.

```jsx
// ✅ step inside the same sheet
<Sheet open={open} onClose={close} title={step === 'pick' ? 'Move to list' : 'New list'}>
  {step === 'pick' ? <ListPicker onNew={() => setStep('new')} /> : <NewListForm onBack={() => setStep('pick')} />}
</Sheet>

// ❌ "New list" opens a second modal on top of "Move to list"
```

---

### OVL-04 · Choose a disclosure, menu or sheet deliberately

**Level:** Context-dependent; keyboard semantics are required.

**Rule:** A short set of actions may use a popover at any width if it fits and meets target sizing. Long or descriptive choices may use a sheet on compact and a popover on medium/expanded. Five items is a starting heuristic, not an accessibility limit.
**Why:** A visually positioned box does not supply keyboard interaction or menu semantics. Responsive replacement can also lose focus or duplicate state.

Prefer the project’s established accessible component. For a simple disclosure, use a button with `aria-expanded` and `aria-controls`, then ordinary links/buttons in normal Tab order. Do not attach `role="menuitem"` unless implementing the complete menu pattern.

For an ARIA menu, implement the labelled menu container, trigger state (`aria-haspopup="menu"`, `aria-expanded`), initial item focus, arrow-key movement and Home/End where applicable. Escape closes and returns focus to the trigger; Tab/Shift+Tab closes and continues the appropriate page tab order. Follow the [WAI menu button](https://www.w3.org/WAI/ARIA/apg/patterns/menu-button/) and [menu](https://www.w3.org/WAI/ARIA/apg/patterns/menubar/) patterns.

Prefer CSS for presentation changes. If client JS must select an implementation, keep server and initial client output identical. On a breakpoint change preserve state and move focus intentionally, or close and return focus to the trigger. Do not render two independently active menu trees.

❌ A lone `<button role="menuitem">` with no menu or keyboard implementation.
❌ Replacing an open sheet with a popover and losing keyboard focus.

---

## 9. Data display

---

### DAT-01 · Table on expanded → list on compact

**Level:** Context-dependent.

**Rule:** Choose representation by the task. A record-scanning view may use a table on expanded and summaries on compact/medium. Each compact row shows the 2–3 fields people scan for (name + the key number + status); everything else is in the detail view. Keep a table on compact when preserving column relationships supports comparison or editing. Use a labelled horizontal scroll region and a sticky first column where helpful; do not hide essential fields solely to fit a summary layout.
**Why:** A 6-column table doesn't fit 375px; shrinking it makes text unreadable and targets tiny. Carbon lets data tables flex with their content; Shopify reserves dense multi-column layouts for complex pages like analytics.

```
compact                         expanded
┌──────────────────────────┐    ┌─────────────┬────────────┬──────────┬─────────┬────────┐
│ Taxi              $14.20 │    │ Merchant    │ Date       │ Category │ Card    │ Amount │
│ 17 Oct · Transport       │    ├─────────────┼────────────┼──────────┼─────────┼────────┤
├──────────────────────────┤    │ Taxi        │ 17 Oct     │ Transport│ •• 1234 │  14.20 │
│ Supermarket       $86.05 │    │ Supermarket │ 16 Oct     │ Groceries│ •• 1234 │  86.05 │
│ 16 Oct · Groceries       │    └─────────────┴────────────┴──────────┴─────────┴────────┘
└──────────────────────────┘
```

```jsx
// Illustrative read-only presentations. Measure performance; there is no universal safe row count.
// One exposed presentation, unique IDs, shared data and state; see DAT-03 for interactive rows.
<ul className="divide-y divide-divider lg:hidden">
  {rows.map(r => (
    <li key={r.id}>
      <Link href={`/transactions/${r.id}`} className="flex min-h-14 items-center gap-3 px-4 py-2 active:bg-inset">
        <div className="min-w-0 flex-1">
          <p className="truncate font-medium">{r.merchant}</p>
          <p className="text-sm text-subtitle">{r.date} · {r.category}</p>
        </div>
        <span className="tabular-nums">{fmt(r.amount)}</span>
      </Link>
    </li>
  ))}
</ul>

<table className="hidden w-full text-sm lg:table">
  <thead className="sticky top-0 bg-surface text-left text-subtitle">
    <tr><th className="py-2 font-medium">Merchant</th>…<th className="text-right font-medium">Amount (USD)</th></tr>
  </thead>
  <tbody className="divide-y divide-divider">…</tbody>
</table>

// ✅ comparison data that must stay tabular on compact
<div role="region" aria-label="Plan comparison" tabIndex={0} className="overflow-x-auto">
  <table className="min-w-[40rem]">
    <tbody><tr><th scope="row" className="sticky left-0 bg-surface">Storage</th><td>10 GB</td></tr></tbody>
  </table>
</div>

// ❌ the desktop table at 375px with text-xs to make it fit
```

**Source:** [Carbon 2x Grid](https://carbondesignsystem.com/elements/2x-grid/overview/) · [Shopify layout](https://shopify.dev/docs/apps/design/layout) · [NN/g: Designing Tables for Desktop Apps](https://www.nngroup.com/videos/designing-tables-desktop-apps/)

---

### DAT-02 · Numbers: tabular, right-aligned, formatted by locale

**Level:** Default.

**Rule:** Align comparable numeric columns and use `tabular-nums`. Format with an explicit application/user locale and explicit currency; use an explicit time zone for dates when the domain needs one. Use consistent precision appropriate to the value. A single-currency table may put its currency in the header and format decimal cells; standalone summaries and mixed-currency rows need their currency shown.
**Why:** Digits of equal width line up by place value, so people can compare magnitudes at a glance. Locale formatting gets separators and currency symbols right without per-country code.

```jsx
// ✅
// locale is a serializable preference shared by server and client.
const usdColumn = new Intl.NumberFormat(locale, {
  minimumFractionDigits: 2, maximumFractionDigits: 2,
});
// Header: Amount (USD); this dataset contains USD only.
<td className="text-right tabular-nums">{usdColumn.format(r.amount)}</td>

// Standalone or mixed-currency amount: currency controls default minor-unit precision.
const amountLabel = new Intl.NumberFormat(locale, {
  style: 'currency', currency: r.currency,
}).format(r.amount);

// ❌
<td>{'$' + r.amount}</td>          // "$14.2", "$86.05", "$1000": ragged and unaligned
```

---

### DAT-03 · Selection and bulk actions by size class

**Level:** Context-dependent.

**Rule:** Expanded: a checkbox column; selecting rows shows a toolbar with the count and actions ("3 selected · Archive · Delete"). Compact: a **Select** button enters selection mode, rows show checkboxes, and bulk actions own the shared bottom action slot while ordinary bottom navigation is hidden. Medium may use an in-flow toolbar. Selection mode is explicit state, including when zero rows are selected. Long-press can enter selection mode, but only as a shortcut (INP-05).
**Why:** People know this pattern from mail and file apps (Jakob's Law). On compact, a visible Select button is discoverable; long-press alone isn't.

```
compact (selection mode)         expanded
┌──────────────────────────┐     ┌──────────────────────────────────────────────┐
│ Cancel    2 selected     │     │ ☑ 2 selected   [Archive] [Delete]            │
├──────────────────────────┤     ├──────────────────────────────────────────────┤
│ ☑ Taxi            $14.20 │     │ ☑ Taxi          17 Oct  Transport     14.20  │
│ ☐ Supermarket     $86.05 │     │ ☐ Supermarket   16 Oct  Groceries     86.05  │
│ ☑ Streaming       $19.98 │     │ ☑ Streaming     15 Oct  Subscriptions 19.98  │
├──────────────────────────┤     └──────────────────────────────────────────────┘
│ [Archive]     [Delete]   │
└──────────────────────────┘
```

```jsx
// ✅ the whole row is the checkbox's label on compact (INP-01)
<label className="flex min-h-14 items-center gap-3 px-4 dense:min-h-10">
  <input type="checkbox" checked={selected.has(r.id)} onChange={() => toggle(r.id)}
         className="size-5 accent-action" />
  <span className="min-w-0 flex-1 truncate">{r.merchant}</span>
</label>

// Illustrative: shell-owned action region; render for the entire selection mode.
{selectionMode && (
  <div role="group" aria-label="Bulk actions"
       className="flex flex-wrap items-center gap-2 border-t border-divider bg-surface p-4">
    <span className="mr-auto self-center text-sm">{selected.size} selected</span>
    <Button variant="secondary" onClick={exitSelection}>Cancel selection</Button>
    <Button variant="secondary" disabled={selected.size === 0} onClick={archiveSelected}>Archive</Button>
    <Button variant="danger" disabled={selected.size === 0} onClick={deleteSelected}>Delete</Button>
    {/* Explain zero selection; confirm if irreversible/high impact, FBK-03. */}
  </div>
)}

```

Keep selection in one shared controller across presentation changes. Define whether Select all means the page or all filtered results; announce the count and handle removed or unavailable records.

❌ Long-press as the only way to start selecting.
❌ Per-row delete buttons as the only way to delete 30 items.

**Source:** [Laws of UX: Jakob's Law](https://lawsofux.com/jakobs-law/)

---

## 10. Implementation adapter

This file supplies the stack-specific adapter for the portable UX rules. All JSX fragments are illustrative. `Button`, `Field`, `IconButton`, `OverflowMenu`, `EmptyState`, `ErrorState`, icons and data handlers are placeholders for the project's implementations, not APIs supplied by this package.

### Stack boundaries

- Keep installed dependency versions and verify the APIs used against them. Next.js examples assume App Router. Client hooks and event handlers belong in client components; keep server data access on its appropriate side of that boundary.
- Choose loading/error boundaries around meaningful recovery scopes. A segment's error boundary does not catch errors in its own layout; use a parent boundary where required. Handle submission failures and client event-handler errors separately.
- Route matching needs consistent normalisation for navigation targets and current URLs. Account for base paths, locale prefixes, rewrites, trailing slashes and dynamic segments. NAV-02 accepts internal pathnames, not external URLs or query/hash destinations.
- `useFormStatus` reads a parent form's submission state. A form-associated control outside that React form context needs state passed from its owner.
- Share locale and relevant time-zone settings between server and client. Avoid rendering server HTML with one locale and hydrating with a different browser locale.
- Keep one application `<main>` landmark. Inner list/detail panes use labelled sections. Add a skip link and give its destination an ID and suitable focus behaviour.

References: [Next.js error handling](https://nextjs.org/docs/app/getting-started/error-handling), [React useFormStatus](https://react.dev/reference/react-dom/hooks/useFormStatus), [WAI landmarks](https://www.w3.org/WAI/ARIA/apg/practices/landmark-regions/).

### Theme adapter

Start from the [bundled reference](#appendix-a-colour-reference-example-palette). These additions preserve the base palette while providing contrasting text, controls and focus indicators. Light coral `brand` remains a brand accent; it is not automatically safe as text or a white-text button fill.

| Role | Light | Dark | Use |
| --- | --- | --- | --- |
| `action`, `link`, `focus` | `#9B442F` | `#FFB49A` | Filled actions, underlined links, outlines |
| `on-action` | `#FFFFFF` | `#0E1319` | Foreground on action fills |
| `control-border` | `#8C7C72` | `#8595A6` | Necessary control outlines |
| `danger` | `#B42318` | `#FF8C82` | Error text/icons accompanied by words |

These additions do not change canonical `brand`, `brand-hover`, category colours or `white-text`. A danger-filled button needs its own verified foreground/fill pair; `danger` here is for text/icons. Decorative `border`/`divider` values are not substitutes for necessary input boundaries.

The CSS below covers the subset used by this profile. Merge with the existing theme instead of adding conflicting definitions; retain other project tokens. Internal `--ui-*` values map to Tailwind semantic utilities. Use the utilities in components.

```css
/* Illustrative Tailwind 4.1+ adapter. */
@import "tailwindcss";

@theme inline {
  --color-paper: var(--ui-paper);
  --color-surface: var(--ui-surface);
  --color-inset: var(--ui-inset);
  --color-text: var(--ui-text);
  --color-subtitle: var(--ui-subtitle);
  --color-divider: var(--ui-divider);
  --color-brand: var(--ui-brand);
  --color-action: var(--ui-action);
  --color-on-action: var(--ui-on-action);
  --color-link: var(--ui-action);
  --color-focus: var(--ui-action);
  --color-control-border: var(--ui-control-border);
  --color-danger: var(--ui-danger);
  --radius-control: 0.5rem;
}

:root {
  color-scheme: light;
  --ui-paper: #FFF8F3;
  --ui-surface: #FFFFFF;
  --ui-inset: #FDF3EC;
  --ui-text: #3A302B;
  --ui-subtitle: #5C4F48;
  --ui-divider: #F4C9BA;
  --ui-brand: #E8836A;
  --ui-action: #9B442F;
  --ui-on-action: #FFFFFF;
  --ui-control-border: #8C7C72;
  --ui-danger: #B42318;
}

:root[data-theme="dark"] {
  color-scheme: dark;
  --ui-paper: #0E1319;
  --ui-surface: #161D26;
  --ui-inset: #1B2430;
  --ui-text: #D5DFE9;
  --ui-subtitle: #C3CEDA;
  --ui-divider: #3A4654;
  --ui-brand: #FFB49A;
  --ui-action: #FFB49A;
  --ui-on-action: #0E1319;
  --ui-control-border: #8595A6;
  --ui-danger: #FF8C82;
}

/* Missing data-theme means system; explicit light must win. */
@media (prefers-color-scheme: dark) {
  :root:not([data-theme]) {
    color-scheme: dark;
    --ui-paper: #0E1319;
    --ui-surface: #161D26;
    --ui-inset: #1B2430;
    --ui-text: #D5DFE9;
    --ui-subtitle: #C3CEDA;
    --ui-divider: #3A4654;
    --ui-brand: #FFB49A;
    --ui-action: #FFB49A;
    --ui-on-action: #0E1319;
    --ui-control-border: #8595A6;
    --ui-danger: #FF8C82;
  }
}

/* Optional dark: utilities follow explicit/system selection too. */
@custom-variant dark {
  &:where([data-theme="dark"], [data-theme="dark"] *) { @slot; }
  @media (prefers-color-scheme: dark) {
    &:where(:root:not([data-theme]), :root:not([data-theme]) *) { @slot; }
  }
}

/* Custom, conservative hybrid-input policy. */
@custom-variant dense {
  @media (pointer: fine) and (hover: hover) and (not (any-pointer: coarse)) {
    &:where(:root:not([data-density="comfortable"]), :root:not([data-density="comfortable"]) *) {
      @slot;
    }
  }
}

@layer base {
  :where(a, button, input, select, textarea, summary, [tabindex]):focus-visible {
    outline: 2px solid var(--ui-action);
    outline-offset: 2px;
  }
}
```

Set `data-theme="light"` or `data-theme="dark"` on the document root for an explicit choice; remove it for system mode. Do not persist literal `system` as an attribute under these selectors. Use the host application's pre-paint/persisted-theme mechanism to avoid a theme flash. Maintain one root theme state without server/client disagreement.

The density query detects capabilities conservatively, not the last input event. If a browser cannot evaluate it, comfortable base controls remain usable. Test hybrid input and the comfortable override. Never hide required actions behind density or hover rules.

References: [theme aliases](https://tailwindcss.com/docs/theme), [custom variants](https://tailwindcss.com/docs/hover-focus-and-other-states), [theme selection](https://tailwindcss.com/docs/dark-mode), [CSS interaction capabilities](https://www.w3.org/TR/mediaqueries-4/#mf-interaction).

### Shared shell and bottom regions

Use ordinary document flow unless persistent controls are needed. A screen that needs bottom navigation or actions has **one shell owner** for these regions:

1. A bounded notification region.
2. At most one action region: page action, form submit, or bulk actions.
3. Optional compact navigation, hidden during compact bulk-selection mode.

The regions stack without overlap. The shell applies safe-area padding once and reserves their actual combined height. Toast, form and page-action components must not choose unrelated fixed bottom offsets. Select the active action region from explicit screen state, including selection mode with zero selected rows.

A shell with its own scrolling main region can reserve space through grid layout:

```jsx
// Illustrative structure; slots are application-owned implementations.
// Use this scrolling model only after keyboard, short-height and zoom checks.
<div className="grid h-dvh grid-rows-[auto_minmax(0,1fr)_auto] overflow-hidden bg-paper text-text">
  <header>{header}</header>
  <main id="main-content" tabIndex={-1} className="min-h-0 overflow-y-auto">
    {children}
  </main>
  <div className="grid gap-2 border-t border-divider bg-surface
                  pb-[env(safe-area-inset-bottom)]
                  pl-[env(safe-area-inset-left)] pr-[env(safe-area-inset-right)]">
    {notificationSlot}
    {actionSlot}
    {compactNavigationSlot}
  </div>
</div>
```

Slots are semantic responsibilities, not exported components. Integrate rail/sidebar grid columns without creating a second main landmark. Apply top and landscape insets to header/content as needed. Cap queued notifications and let labels wrap. Ensure the dock leaves usable content space at large text sizes or short heights; fall back to document flow if needed.

For a truly fixed dock, measure its actual rendered height, reserve that height in content, and update on wrapping, resize, text scaling, content changes and safe areas. Use scroll padding/margins to keep focused content clear of sticky regions. A hard-coded `pb-20` is not a general solution.

`dvh` and safe-area insets alone do not solve virtual-keyboard occlusion. Test supported mobile browsers while focusing first/last fields. Prefer in-flow submission if persistent controls cannot remain usable. A browser-specific Visual Viewport or virtual-keyboard integration must handle cleanup, zoom and orientation; do not infer keyboard state from one height threshold.

Native modals occupy the browser top layer. Keep related status feedback inside the modal; a high z-index background toast is not a substitute. Use named project layer tokens for ordinary overlapping surfaces rather than independent z-index guesses.

### Focus, announcements and data ownership

- Keep live regions mounted before updates. Associate hints/errors with fields and add controlled live announcements where focus stays elsewhere. Avoid duplicate or per-keystroke announcements.
- Expose one interactive presentation across responsive alternatives. Share selection, drafts, expansion and request state. Hidden copies must not duplicate IDs, effects, fetching or editable state.
- Opening/closing overlays, navigation, selection mode and removing the focused row need intentional focus destinations. Use a sensible remaining control if the original trigger was removed.
- Native dialog is a primitive, not a complete application component. Verify focus, scroll locking, cancellation, unsaved changes and dismissal. Do not mistake dialog padding for an outside click.

---

## 11. Validation checklist

Select checks relevant to the change and record evidence. Documentation review does not establish that an application passes these checks. Use the target project's supported browsers and installed dependency versions.

### Layout and content

- Check 320, 375, 768, 1024 and 1440 CSS px, plus immediately below/above changed breakpoints. These are samples, not a list of supported devices.
- Check reflow at 320 CSS px or its zoom equivalent, such as 400% zoom in a 1280px viewport. Avoid two-dimensional page scrolling except where intrinsically needed, such as a data table or map.
- Check 200% text enlargement, user text spacing, long labels, large numbers, empty values, translations and unbroken URLs. No clipped labels or inaccessible actions.
- Check landscape/short-height windows and safe areas. Fixed/sticky regions must leave usable content space.
- Exercise coexisting patterns: navigation + action + notification; form + validation + keyboard; bulk selection + zero selected + notification; modal + error feedback.
- Confirm the last row and focused fields are reachable and visible. Check scroll restoration and direct entry into detail routes.

### Input and accessibility

- Operate the changed flow with keyboard only: forward/backward Tab, native activation, menu arrows where applicable, Escape, focus return and visible focus. Verify a skip link and sensible landmarks/headings.
- Check narrow + fine pointer, wide + coarse pointer, and hybrid input. Confirm comfortable sizes when coarse input is available and when the comfortable-density override is selected.
- No required action may depend solely on hover, dragging, long-press or a shortcut. Shortcuts must not intercept typing or assistive-technology/browser commands.
- Test labels, hint/error association, validation announcements and submission feedback with a representative screen reader. Association alone does not prove dynamic announcements work.
- Test dialog/menu initial focus, dismissal and trigger removal with the supported browser/assistive-technology combination. Check feedback inside modals.
- Measure actual target boxes and contrast for text, controls, focus and interaction states. Check light, dark, system preference and forced-colours mode. Decorative separators and required control boundaries have different obligations.
- Verify reduced motion and text-spacing overrides. Use an automated checker when available, then manually check behaviour it cannot establish.

### Forms, feedback and recovery

- On a real supported mobile browser, focus first/last fields and submit with the keyboard open. Check autofill/password managers and keyboard hints. Desktop touch emulation does not replace this.
- Exercise loading, empty collection, no results, missing permission, request failure and ready states where relevant. Do not fabricate a create action for a read-only empty state.
- Exercise double activation, slow requests, failure and retry. Preserve drafts where promised. Verify undo/recovery and prevent feedback expiring while being used.
- Only claim “saved”, “your data is safe”, “stored offline” or “we'll retry” when established by implementation evidence.
- Resize with an open menu, a partially completed form and selected rows. State and focus must remain coherent.

### Code and reporting

- Run relevant project build/type/lint checks. Use focused tests for nontrivial behaviour such as route boundaries, shared selection and failure/retry when appropriate; avoid tests that merely repeat styling declarations.
- Verify dependencies/imports behind snippets. Check that custom variants and semantic utilities compile under the installed Tailwind version.
- Record browsers, widths, input modes and states checked. List limitations precisely; do not report browser, screen-reader or mobile checks as passed after source inspection alone.
- These checks cover common risks; they are not a standalone WCAG conformance certification.

References: [reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html), [text spacing](https://www.w3.org/WAI/WCAG22/Understanding/text-spacing.html), [focus not obscured](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html), [target size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html), [character key shortcuts](https://www.w3.org/WAI/WCAG22/Understanding/character-key-shortcuts.html).

---

## Appendix A · Colour reference (example palette)

This profile's fallback colour scheme is the example palette: warm peach and cream surfaces, brown text, and coral accents in light mode; deep blue-black surfaces, cool pale text, and soft peach accents in dark mode.

Source: `web/app/globals.css` in the supplied design reference, captured on 17 October 2026. The values below are self-contained; the original local checkout is not required. Values below are copied from the stylesheet, with aliases resolved. Usage guidance describes how to apply the palette in future designs.

### Core palette

Use semantic tokens so that components adapt to both themes. All token names below have the `--color-` prefix in CSS.

| Token | Light | Dark | Intended use |
| --- | --- | --- | --- |
| `paper` | `#FFF8F3` | `#0E1319` | Page background |
| `surface` | `#FFFFFF` | `#161D26` | Raised surfaces and cards |
| `inset` | `#FDF3EC` | `#1B2430` | Inset areas and secondary surfaces |
| `border` | `#FBEEE5` | `#2A3441` | Subtle boundaries |
| `divider` | `#F4C9BA` | `#3A4654` | Separators |
| `title` | `#2B2421` | `#E3EAF2` | Headings and default body colour in the source |
| `text` | `#3A302B` | `#D5DFE9` | Body text token |
| `subtitle` | `#5C4F48` | `#C3CEDA` | Secondary text |
| `caption` | `#8C7C72` | `#8595A6` | Muted supporting text |
| `brand` | `#E8836A` | `#FFB49A` | Primary accents, links, and focus outlines |
| `brand-hover` | `#D06A51` | `#FFD0BF` | Hovered brand interactions |
| `brand-dark` | `#E8836A` | `#FFB49A` | Alias matching the brand colour, despite its name |
| `brand-light` | `#FFF8F3` | `#0E1319` | Brand background; also the source body background |
| `white-text` | `#FFFFFF` | `#0E1319` | Theme-aware foreground for filled accents; check contrast for the chosen fill |
| `panel-light` | `#FFF8F3` | `#0E1319` | Alias of `paper` |
| `panel-dark` | `#FDF3EC` | `#1B2430` | Alias of `inset` |

### Peach primitives

These base colours remain constant across themes. Prefer the semantic tokens above for components that change with the theme.

| Token | Colour |
| --- | --- |
| `peach-light` | `#FFF8F3` |
| `peach-pale` | `#FDF3EC` |
| `peach` | `#FBEEE5` |
| `peach-divider` | `#F4C9BA` |
| `peach-dark` | `#E8836A` |
| `peach-hover` | `#D06A51` |
| `white` | `#FFFFFF` |

### Supporting colours

The source groups these accents as five elements. Use them sparingly for categories, badges, charts, and highlights. Pair each accent with its corresponding tint for a coordinated background. These are category colours; the source does not define success, warning, or error roles.

| Element / token | Light accent | Light tint | Dark accent | Dark tint |
| --- | --- | --- | --- | --- |
| Wood / `wood` | `#2FB47A` | `#E2F5EB` | `#3DF0A6` | `#163630` |
| Fire / `fire` | `#F25A50` | `#FDE9E7` | `#FE7878` | `#342328` |
| Earth / `earth` | `#F7A01C` | `#FEF1DC` | `#FCC618` | `#343019` |
| Metal / `metal` | `#6B7AA3` | `#ECEFF6` | `#BFBFBF` | `#2A2F34` |
| Water / `water` | `#3DB4F0` | `#E1F2FC` | `#71A3FF` | `#1E2A3E` |

Tint token names append `-tint`, for example `--color-wood-tint`.

### Application guidance

- Let neutral surfaces dominate. Use peach/coral to guide attention to primary actions and selected details.
- Keep light-mode text warm brown and dark-mode text cool pale blue to preserve the character of each theme.
- Use the existing surface, inset, border, and divider steps for hierarchy rather than introducing additional greys.
- Keep category accents secondary to the brand accent and accompany colour distinctions with text or icons.
- Match the source interaction styling: links use `brand`, hover uses `brand-hover`, and keyboard focus uses a 2px brand outline with a 2px offset.
- The source uses a warm ink shadow: `0 10px 28px -10px rgb(43 36 33 / 0.16), 0 2px 6px -2px rgb(43 36 33 / 0.06)`.

### Theme behaviour and contrast

The source supports explicit light/dark selection through `data-theme` and otherwise follows the system colour preference.

The stylesheet comments describe only dark mode as WCAG AA compliant. That statement is inherited from the source, not independently verified by this spec. Check actual foreground/background pairs before use, especially light-mode brand text, muted captions, and text on accent fills; a palette alone does not establish accessibility compliance.

---

## Appendix B · Changelog

### Agent-kit integration · 17 October 2026

- Placed the complete profile beside the existing root stack specifications.
- Added discovery links to the kit README and Next.js frontend spec, and conditional adoption guidance to the project instruction template.
- Preserved APM’s existing skills-only packaging convention; consuming projects explicitly adopt reference specs.
- Removed reliance on a workspace-only colour-spec path and clarified that the bundled palette is a fallback when a project has no selected theme.
- Retained the existing checkout changes; no unrelated files were replaced.

### 1.1 · 17 October 2026

Revised the supplied ten-file UI/UX specification for use as an agent-kit responsive application profile. All 42 original rule IDs remain available.

- Added required/default/context-dependent levels and scoped the profile to relevant application work. Existing product decisions and accessible alternatives can override design defaults without treating every deviation as an approval request.
- Made medium-width behaviour explicit and reconciled spacing examples with the scale.
- Preserved the example base palette through a portable reference snapshot and a documented token adapter. Added contrasting action/link/focus, control-border and error roles; explicit theme choices take precedence over system preference.
- Replaced fine-pointer-only density refinements with a conservative custom variant that accounts for hover, coarse secondary inputs and a comfortable-density preference.
- Corrected navigation route boundaries, exact-page ARIA semantics and detail-heading guidance.
- Replaced competing fixed action/footer/toast examples with a shared shell ownership and space-reservation contract, with in-flow defaults and mobile-keyboard/zoom fallback guidance.
- Corrected WCAG target-size wording and distinguished standards from stricter kit defaults. Clarified keyboard shortcuts, gesture alternatives, focus, native control behaviour and menu keyboard semantics.
- Clarified form labels, locale-sensitive input hints, validation announcements, submit ownership and pending state. Removed universal numeric-postcode and small-field-text assumptions.
- Made loading, empty-state and confirmation choices task-dependent. Removed unsupported claims about data safety, offline persistence and automatic retry. Added persistent recovery expectations for transient Undo feedback.
- Clarified dialog focus, scroll locking, dismissal, keyboard usability and implementation limits. Removed the incomplete standalone menuitem example.
- Corrected locale/currency formatting and made selection mode independent of the selected count. Added shared responsive state and zero-selection behaviour.
- Marked examples as illustrative, documented stack prerequisites, and added a practical acceptance checklist covering reflow, keyboard/screen-reader use, hybrid input, themes, long content and recovery.

### Verification of this revision

- Compared rule IDs against the original archive: all 42 retained once, each with a rule level.
- Checked Markdown fence balance and local document links/anchors.
- Executed the navigation example's matching logic against nine cases, including root, exact, descendant, trailing slash, unavailable pathname and misleading prefixes.
- Calculated opaque sRGB contrast for text/subtitle/action/danger on paper/surface/inset, control-border/focus on those surfaces, and on-action against action. Minimum text contrast was 5.89:1 in light and 6.95:1 in dark; minimum control/focus contrast was 3.66:1 and 5.10:1. Action-label pairs were 6.44:1 and 10.88:1.
- Confirmed explicit-dark and system-dark adapter values match. The base colour values match the supplied workspace colour spec; integration changes only its scope/provenance wording.
- Checked the resulting ZIP against the revised files.

These are documentation, logic and token checks. JSX fragments were not built as a running application; Tailwind compilation, real-browser layout, mobile keyboard and screen-reader behaviour remain application-level validation tasks. Contrast calculations cover the listed opaque pairs, not every opacity/hover/focus combination or category colour. Current primary documentation was consulted for the changed framework, media-query and accessibility guidance; external links were not exhaustively audited.

### Files added (historical — superseded by 1.2)

- `10-implementation.md`: stack prerequisites, theme adapter and shared-shell composition.
- `11-validation.md`: acceptance checklist.
- `reference/colour-system.md`: portable snapshot of the project's palette authority.
- `CHANGELOG.md`: revision and verification record.

### 1.2 · 18 October 2026

- Consolidated the ten topic files, README, CHANGELOG and colour reference from
  `ui-ux-spec/` into this single `ui-ux-spec.md`, matching the one-file layout
  of the other root stack specs. Rule IDs, levels and content are unchanged;
  only file boundaries, heading depth and cross-file links (now in-page
  anchors) moved.
- Standardized the metadata header (scope paragraph, cross-references, source
  line) and numbered-section layout to match the other `*-spec.md` files.
- Agents that previously loaded individual topic files now load the relevant
  `##` sections of this one file instead; rule IDs and section numbers are
  stable anchors for that purpose.
