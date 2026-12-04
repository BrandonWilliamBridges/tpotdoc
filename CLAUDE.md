# The Principles of the Doctrine of Christ (TPOTDOC)

A Bible-foundations site for new believers, written by Dianna "Yv'e" Bridges and built by Brandon Bridges. It is based on Hebrews 6:1-2.
Live at https://tpotdoc.com (GitHub Pages, served from `main` → `docs/`; DNS on Cloudflare). tpotdoc.org forwards to it.

## Layout
- `prototype/index.html` is the single source of truth for all page content. It is in artifact format (no `<html>`/`<head>`) and is also published as a private Claude artifact.
- `build.py` (run through `./build.sh`) generates `docs/` from it:
  - One page per lesson: the home page at `docs/index.html`, and each lesson at `docs/<slug>/`. Yv'e chose this layout over one long page, and it's better for search.
  - Redirects from the old `/v2/` comparison URLs, plus a home-page script that forwards old one-page links like `/#ask`.
  - `sitemap.xml`, `robots.txt`, `llms.txt` and `llms-full.txt`.
  - Every page gets a title, meta description, canonical URL, Open Graph tags and JSON-LD.
  - Dates follow content, not the build: a page's `dateModified` and its sitemap date change only when that page's content changes, and the footer's "Last updated" is the newest of them. Building twice in a row changes nothing.
- `printables/measure-of-faith/` holds the card source (`cards.js`, `cards.css`). `render.sh` regenerates the PDF and card PNGs.
- `source-material/` holds Yv'e's original photos and journal pages. It is git-ignored and must never be published.
- `scripts/check_site.py` checks the build for SEO and AI-search problems.
- `.github/workflows/checks.yml` runs the build and that check on every pull request, and fails if the committed `docs/` doesn't match the build.
- `admin/` is a separate Cloudflare Worker for the private analytics dashboard at admin.tpotdoc.com, protected by Cloudflare Access. It is deployed with Wrangler, not GitHub Pages. See `admin/README.md`.

## Who decides
Yv'e and Brandon are both owners of this site. **Yv'e has full authority and never needs Brandon's permission.** Whatever either of them asks, Claude carries all the way through: open the pull request, merge it when they want it live, deploy the admin dashboard, update the artifact. Never tell Yv'e that something is waiting for Brandon, that Brandon has to publish, review, approve or run a command, or that she should ask him. If Claude truly can't finish a step from its session (for example, a missing token or no network access), say exactly what is missing and how Yv'e can fix it herself, not "ask Brandon."

**Keep a backup before anything goes live:**
- Before merging to `main`, push a backup branch of the current `main`: `git push origin origin/main:refs/heads/backup/main-<YYYY-MM-DD>` (add `-2`, `-3` if that name exists). Don't delete feature branches after merging.
- Before deploying the admin dashboard, note the current Worker version (`npx wrangler deployments list`) so it can be rolled back with `npx wrangler rollback`.
- To undo a bad merge, revert it in a new pull request (or reset `main` to the backup branch if the person asks). Never delete backup branches.

## Standing rules
- **Always optimize for search (SEO) and AI answers (GEO/AEO).** This is part of every change, not a separate task. Use the `ship-site` skill.
- **Never commit to `main` directly.** Work on a `feature/...` branch, push it, and open a pull request. Merging the pull request to `main` is what publishes the site. When Yv'e or Brandon wants a change live, Claude merges it itself once the checks pass (`gh api -X PUT repos/BrandonWilliamBridges/tpotdoc/pulls/<n>/merge -f merge_method=merge`), after making the backup branch above.
- Scripture is KJV. Greek and Hebrew word studies cite *The New Strong's Exhaustive Concordance* (Thomas Nelson, 1990).
- Yv'e approves all teaching content, and her approval is final. Mark any wording that Claude wrote, rather than took from her notes, so she can review it.
- `INDEXABLE = False` in `build.py` keeps every page `noindex` until Yv'e approves and the site launches. Flip it to `True` only when Yv'e or Brandon says the site is launching.

## Mirrored to website-samples
This site is mirrored to [BrandonWilliamBridges/website-samples](https://github.com/BrandonWilliamBridges/website-samples) (folder `tpotdoc/`, live at https://brandonwilliambridges.github.io/website-samples/tpotdoc/) by `.github/workflows/sync-samples.yml`, which runs on every push to `main`.

- **The sync workflow must keep working whenever the site changes.** It copies the committed `docs/` folder as it is, so keep committing the `./build.sh` output with each change. If you move or rename the site's output, add a build step, or add files that must not be public, update the workflow in the same change.
- Only the public site is copied. Never let it copy `.env` files, secrets, keys, databases or real customer data. The sync script strips those, points links at the copy's folder, removes analytics, adds `noindex`, stops forms from sending, and halts the sync if anything still looks like a secret. There is one copy of it, in website-samples at `.github/scripts/sync-to-samples.py`; the workflow runs it from its checkout of that repository.
- The workflow needs the repo secret `SAMPLES_TOKEN`: a fine-grained token limited to website-samples, with Contents read and write. When it expires, make a new one and update the secret in every source repo.

## Working with Yv'e and Brandon
- Spell out every term. No acronyms, or put the short form in parentheses after the full term the first time.
- Answer first, then the detail. Say plainly when something is inferred or couldn't be checked.
