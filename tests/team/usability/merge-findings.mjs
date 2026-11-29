#!/usr/bin/env node
/**
 * Merge axe-core and Lighthouse findings of one audit run into a de-duplicated issue list.
 *
 *   node usability/merge-findings.mjs <run-folder>          e.g. ../../docs/sqe/evidence/area3/usability/before
 *   node usability/merge-findings.mjs --compare <before> <after>   -> <after>/../before-vs-after.{json,md}
 *
 * De-duplication rule: Lighthouse's accessibility audits ARE axe-core rules (same rule id, e.g.
 * "color-contrast", "label"). An issue = one rule id; it is counted ONCE even if both tools report it
 * and even if it appears on several screens. "tools" says who found it; "screens" lists where.
 * Lighthouse-only audits (best-practices / SEO, e.g. "is-crawlable") are added as their own issues.
 * Only real tool output is read; the knowledge table below adds the human analysis (impact, fix, priority).
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const WCAG_NAMES = {
  '1.1.1': 'Non-text Content (A)',
  '1.3.1': 'Info and Relationships (A)',
  '1.4.3': 'Contrast (Minimum) (AA)',
  '2.4.1': 'Bypass Blocks (A)',
  '2.4.4': 'Link Purpose (In Context) (A)',
  '2.4.6': 'Headings and Labels (AA)',
  '2.5.3': 'Label in Name (A)',
  '3.3.2': 'Labels or Instructions (A)',
  '4.1.2': 'Name, Role, Value (A)',
};

// Human analysis per rule: user impact, WCAG (for rules axe tags only as best-practice), priority, proposed fix.
const KNOWLEDGE = {
  label: {
    impact: 'Screen-reader users hear "edit text" with no name for the Product / Store / Location / Due date / Recipe fields of the purchase and consume forms, so they cannot tell which field they are in.',
    wcag: ['1.3.1', '4.1.2', '3.3.2'], priority: 'P1',
    fix: 'The visible <label for="product_id"> points at the hidden <select>; the combobox plugin creates the visible #product_id_text_input without a name. Add aria-labelledby (label id) to the generated input, or point the label\'s for= at the text input; give the date input an id matching its label.',
  },
  'select-name': {
    impact: 'Selects without a name (e.g. #specific_stock_entry on /consume, filter selects on journal/overview) are announced as "combo box" only.',
    wcag: ['4.1.2', '1.3.1'], priority: 'P1',
    fix: 'Add a <label for> or aria-label to each select (e.g. aria-label="Stock entry", "Filter by product").',
  },
  'image-alt': {
    impact: 'The Grocy logo (home link) has no alt text; screen readers read the file name or nothing.',
    wcag: ['1.1.1'], priority: 'P2',
    fix: 'Add alt="Grocy" to the logo <img> in layout/default.blade.php.',
  },
  'link-name': {
    impact: 'Icon-only links (logo/home link, settings dropdowns, product-card buttons, table options) are announced as "link" with no purpose; keyboard users tab onto unnamed stops.',
    wcag: ['2.4.4', '4.1.2'], priority: 'P1',
    fix: 'Give each icon-only link an aria-label (e.g. "Grocy home", "Edit product", "Add to shopping list"); mark the <i> icons aria-hidden="true".',
  },
  'button-name': {
    impact: 'Icon-only buttons (clear filter, row context menu) have no accessible name.',
    wcag: ['4.1.2'], priority: 'P1',
    fix: 'Add aria-label to the icon buttons (e.g. "Clear filter", "More actions").',
  },
  'color-contrast': {
    impact: 'The green OK (submit) button of the purchase/consume forms is white on #28a745 = 3.13:1, and greyed sidebar entries are #838587 on #e5e5e5 = 2.94:1; low-vision users struggle to read them (AA needs 4.5:1).',
    wcag: ['1.4.3'], priority: 'P2',
    fix: 'CSS: OK button background #1e7e34 (5.14:1). Greyed sidebar entries are features the user has no permission for: mark them aria-disabled="true" + tabindex="-1" (inactive components are exempt from 1.4.3) or darken the text to >= 4.5:1.',
  },
  list: {
    impact: 'The sidebar <ul> contains <div> separators, so assistive tech mis-counts the list items.',
    wcag: ['1.3.1'], priority: 'P3',
    fix: 'Replace the <div class="nav-separator"> children by <li role="separator"> (or move them out of the <ul>).',
  },
  'heading-order': {
    impact: 'Heading levels jump (h3 -> h5 in the product card), so heading navigation skips a level.',
    wcag: ['1.3.1'], priority: 'P3',
    fix: 'Use sequential levels (product card: h3 -> h4), or aria-level on the existing heading.',
  },
  'empty-heading': {
    impact: 'The product-card <h3> is empty until a product is picked; screen readers announce an empty heading.',
    wcag: ['1.3.1'], priority: 'P3',
    fix: 'Hide the empty heading (aria-hidden / d-none) until it has text.',
  },
  'page-has-heading-one': {
    impact: 'No level-1 heading; screen-reader users cannot jump to the page title.',
    wcag: ['1.3.1', '2.4.6'], priority: 'P3',
    fix: 'Make the page title (<h2 class="title">) a level-1 heading (h1 or aria-level="1").',
  },
  'landmark-one-main': {
    impact: 'No <main> landmark: users of landmark navigation cannot skip the 20-item sidebar to the form.',
    wcag: ['2.4.1', '1.3.1'], priority: 'P2',
    fix: 'Wrap the page content (#page-content) in <main> or add role="main".',
  },
  region: {
    impact: 'Page content outside any landmark; same root cause as landmark-one-main.',
    wcag: ['2.4.1', '1.3.1'], priority: 'P3',
    fix: 'Fixed together with landmark-one-main (role="main" on the content container).',
  },
  'empty-table-header': {
    impact: 'The first column header of the stock tables is empty (it only holds an icon button).',
    wcag: ['1.3.1'], priority: 'P3',
    fix: 'Add visually-hidden header text, e.g. <span class="sr-only">Actions</span>.',
  },
  'td-has-header': {
    impact: 'Lighthouse: data cells of the DataTables stock tables are not associated with a header (the scroll-body copy of the table has hidden headers), so screen-reader table navigation reads values without column names.',
    wcag: ['1.3.1'], priority: 'P3',
    fix: 'Configure DataTables scrolling so the body table keeps a real <thead> (or add headers/aria-describedby), e.g. scrollX off on desktop.',
  },
  'label-content-name-mismatch': {
    impact: 'Visible label text is not part of the accessible name (speech-input users say the visible text and nothing happens).',
    wcag: ['2.5.3'], priority: 'P3', fix: 'Start the accessible name with the visible text.',
  },
  'is-crawlable': {
    impact: 'Lighthouse SEO: pages send <meta name="robots" content="noindex">. Intentional for a private household/shop ERP behind a login — not a user-facing defect.',
    wcag: [], priority: 'P3 (accepted)', fix: 'None — keep noindex (private application). Documented as accepted deviation.',
  },
  'errors-in-console': {
    impact: 'Lighthouse best-practices: JavaScript errors logged in the console while the page loads — may indicate broken widgets.',
    wcag: [], priority: 'P3', fix: 'Inspect the logged errors in the Lighthouse report (details) and fix their source.',
  },
  'inspector-issues': {
    impact: 'Lighthouse best-practices: Chrome DevTools issues (e.g. form fields without id/name, cookie flags).',
    wcag: [], priority: 'P3', fix: 'See the issue list in the Lighthouse report; e.g. add autocomplete/name attributes.',
  },
  'meta-description': {
    impact: 'Lighthouse SEO: no meta description. Irrelevant for a login-protected app.',
    wcag: [], priority: 'P3 (accepted)', fix: 'Optional: add a generic <meta name="description">.',
  },
  'robots-txt': {
    impact: 'Lighthouse SEO: robots.txt missing/invalid. Irrelevant for a private app.', wcag: [], priority: 'P3 (accepted)', fix: 'Optional.',
  },
};

const wcagFromTags = (tags = []) =>
  tags
    .map((t) => /^wcag(\d)(\d)(\d+)$/.exec(t))
    .filter(Boolean)
    .map((m) => `${m[1]}.${m[2]}.${m[3]}`);

function readJson(p) {
  return JSON.parse(fs.readFileSync(p, 'utf8'));
}

export function mergeFindings(runDir) {
  const summary = readJson(path.join(runDir, 'summary.json'));
  const issues = new Map();
  const get = (id, title) => {
    if (!issues.has(id)) issues.set(id, { id, title, impact: null, wcagTags: new Set(), tools: new Set(), screens: {}, selectors: new Set(), axeNodes: 0, lhNodes: 0 });
    return issues.get(id);
  };

  for (const s of summary.screens) {
    const axe = readJson(path.join(runDir, 'axe', `${s.slug}.json`));
    for (const v of axe.violations) {
      const it = get(v.id, v.help);
      it.impact = it.impact ?? v.impact;
      it.tools.add('axe');
      wcagFromTags(v.tags).forEach((w) => it.wcagTags.add(w));
      it.screens[s.slug] = it.screens[s.slug] ?? { axe: 0, lighthouse: 0 };
      it.screens[s.slug].axe += v.nodes.length;
      it.axeNodes += v.nodes.length;
      v.nodes.forEach((n) => it.selectors.add(n.target.join(' ')));
    }
    const lhr = readJson(path.join(runDir, 'lighthouse', `${s.slug}.report.json`));
    const seen = new Set(); // an audit can belong to two categories (e.g. image-alt: accessibility + seo)
    for (const [cat, c] of Object.entries(lhr.categories)) {
      for (const ref of c.auditRefs) {
        const a = lhr.audits[ref.id];
        if (!a || a.score === null || a.score >= 1 || !['binary', 'numeric'].includes(a.scoreDisplayMode)) continue;
        if (seen.has(a.id)) continue;
        seen.add(a.id);
        const it = get(a.id, a.title);
        it.tools.add('Lighthouse');
        it.lhCategory = cat;
        it.lhWeight = ref.weight;
        it.screens[s.slug] = it.screens[s.slug] ?? { axe: 0, lighthouse: 0 };
        const items = a.details?.items ?? [];
        it.screens[s.slug].lighthouse += items.length || 1;
        it.lhNodes += items.length || 1;
        items.forEach((i) => i.node?.selector && it.selectors.add(i.node.selector));
      }
    }
  }

  const screensAudited = summary.screens.length;
  const list = [...issues.values()]
    .map((it) => {
      const k = KNOWLEDGE[it.id] ?? {};
      const wcag = it.wcagTags.size ? [...it.wcagTags] : k.wcag ?? [];
      const nScreens = Object.keys(it.screens).length;
      return {
        id: it.id,
        title: it.title,
        impact: it.impact ?? (it.lhCategory === 'accessibility' ? 'n/a' : it.lhCategory),
        wcag: wcag.map((w) => `${w} ${WCAG_NAMES[w] ?? ''}`.trim()),
        wcagSource: it.wcagTags.size ? 'axe tags' : k.wcag?.length ? 'analysis (best-practice rule)' : 'none',
        tools: [...it.tools].sort(),
        foundBy: it.tools.size === 2 ? 'both' : [...it.tools][0],
        scope: nScreens === screensAudited ? 'all audited screens (layout)' : Object.keys(it.screens).join(', '),
        screens: it.screens,
        axeNodes: it.axeNodes,
        lighthouseItems: it.lhNodes,
        lighthouseCategory: it.lhCategory ?? null,
        selectors: [...it.selectors].slice(0, 8),
        userImpact: k.impact ?? 'See rule help.',
        priority: k.priority ?? 'P3',
        proposedFix: k.fix ?? 'See rule help.',
      };
    })
    .sort((a, b) => a.priority.localeCompare(b.priority) || b.axeNodes - a.axeNodes);

  const counts = {
    distinctIssues: list.length,
    both: list.filter((i) => i.foundBy === 'both').length,
    axeOnly: list.filter((i) => i.foundBy === 'axe').length,
    lighthouseOnly: list.filter((i) => i.foundBy === 'Lighthouse').length,
  };
  const out = { label: summary.label, generatedAt: new Date().toISOString(), counts, issues: list };
  fs.writeFileSync(path.join(runDir, 'merged-findings.json'), JSON.stringify(out, null, 2) + '\n');

  const esc = (s) => String(s).replace(/\|/g, '\\|').replace(/\n/g, ' ');
  const md = [
    `# Merged findings — ${summary.label} (${counts.distinctIssues} distinct issues; both tools ${counts.both}, axe only ${counts.axeOnly}, Lighthouse only ${counts.lighthouseOnly})`,
    '',
    '| # | Rule / audit | Element (selector, examples) | Screens | axe nodes | LH items | Tool(s) | WCAG | Priority |',
    '|---|---|---|---|---|---|---|---|---|',
    ...list.map((i, n) =>
      `| ${n + 1} | \`${i.id}\` | ${esc(i.selectors.slice(0, 3).map((s) => '`' + s + '`').join('<br>'))} | ${esc(i.scope)} | ${i.axeNodes} | ${i.lighthouseItems} | ${i.tools.join(' + ')} | ${esc(i.wcag.join('; ') || '—')} | ${i.priority} |`,
    ),
    '',
  ].join('\n');
  fs.writeFileSync(path.join(runDir, 'merged-findings.md'), md);
  return out;
}

export function compareRuns(beforeDir, afterDir, focusSlug = 'consume') {
  const b = readJson(path.join(beforeDir, 'summary.json'));
  const a = readJson(path.join(afterDir, 'summary.json'));
  const rows = b.screens.map((s) => {
    const t = a.screens.find((x) => x.slug === s.slug);
    const bAxe = readJson(path.join(beforeDir, 'axe', `${s.slug}.json`)).violations;
    const aAxe = readJson(path.join(afterDir, 'axe', `${s.slug}.json`)).violations;
    const bIds = new Set(bAxe.map((v) => v.id));
    const aIds = new Set(aAxe.map((v) => v.id));
    return {
      slug: s.slug,
      lighthouseBefore: s.lighthouse,
      lighthouseAfter: t.lighthouse,
      axeRulesBefore: s.axe.violatedRules,
      axeRulesAfter: t.axe.violatedRules,
      axeNodesBefore: s.axe.violationNodes,
      axeNodesAfter: t.axe.violationNodes,
      lhFailedBefore: s.lighthouseFailedAudits,
      lhFailedAfter: t.lighthouseFailedAudits,
      resolvedRules: [...bIds].filter((x) => !aIds.has(x)),
      remainingRules: aAxe.map((v) => `${v.id}(${v.nodes.length})`),
      newRules: [...aIds].filter((x) => !bIds.has(x)),
      resolvedLighthouseAudits: s.lighthouseFailedAudits.filter((x) => !t.lighthouseFailedAudits.includes(x)),
    };
  });
  const stateRows = b.screens.flatMap((s) =>
    (s.axe.states ?? []).map((st) => {
      const t = a.screens.find((x) => x.slug === s.slug).axe.states.find((x) => x.state === st.state);
      return { slug: `${s.slug} (${st.state}, axe only)`, before: st, after: t };
    }),
  );
  const out = { before: b.startedAt, after: a.startedAt, fixedScreen: focusSlug, rows, stateRows };
  const dir = path.dirname(afterDir);
  fs.writeFileSync(path.join(dir, 'before-vs-after.json'), JSON.stringify(out, null, 2) + '\n');
  const md = [
    '| Screen | LH a11y before → after | LH best-practices | LH SEO | axe rules before → after | axe nodes before → after | Resolved axe rules | Remaining axe rules (nodes) |',
    '|---|---|---|---|---|---|---|---|',
    ...rows.map((r) =>
      `| ${r.slug === focusSlug ? '**' + r.slug + '** (fixed)' : r.slug} | ${r.lighthouseBefore.accessibility} → ${r.lighthouseAfter.accessibility} | ${r.lighthouseBefore['best-practices']} → ${r.lighthouseAfter['best-practices']} | ${r.lighthouseBefore.seo} → ${r.lighthouseAfter.seo} | ${r.axeRulesBefore} → ${r.axeRulesAfter} | ${r.axeNodesBefore} → ${r.axeNodesAfter} | ${r.resolvedRules.join(', ') || '—'} | ${r.remainingRules.join(', ') || '—'} |`,
    ),
    ...stateRows.map(
      (r) => `| ${r.slug} | — | — | — | ${r.before.violatedRules} → ${r.after.violatedRules} | ${r.before.violationNodes} → ${r.after.violationNodes} | ${r.before.rules.map((x) => x.replace(/\(.*/, '')).filter((x) => !r.after.rules.some((y) => y.startsWith(x + '('))).join(', ') || '—'} | ${r.after.rules.join(', ') || '—'} |`,
    ),
    '',
  ].join('\n');
  fs.writeFileSync(path.join(dir, 'before-vs-after.md'), md);
  return out;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  if (process.argv[2] === '--compare') {
    const r = compareRuns(path.resolve(process.argv[3]), path.resolve(process.argv[4]), process.argv[5] ?? 'consume');
    console.log(JSON.stringify(r.rows.map(({ slug, lighthouseBefore, lighthouseAfter, axeRulesBefore, axeRulesAfter, axeNodesBefore, axeNodesAfter }) => ({ slug, lighthouseBefore, lighthouseAfter, axeRulesBefore, axeRulesAfter, axeNodesBefore, axeNodesAfter })), null, 2));
  } else {
    const r = mergeFindings(path.resolve(process.argv[2]));
    console.log(JSON.stringify(r.counts));
  }
}
