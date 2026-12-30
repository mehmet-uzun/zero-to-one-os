# llms.txt: evidence, structure, maintenance

## Calibration (checked 2026-09-23)
- Google's AI optimization guide states that Google Search does not use llms.txt or other AI text files and that creating one neither helps nor harms Search visibility. Google representatives have said no AI system they know of consumes it.
- No major AI search system has confirmed reading third-party llms.txt files. Published studies of AI-cited domains and of bot logs found very few domains with the file and a tiny share of bot requests for it.
- It is consumed by AI coding agents loading library documentation, so it is a net win for developer-docs sites. For other sites the value is optionality only.
- Lighthouse's Agentic Browsing category does score it. That is a lab check, not a Search signal.
- Report presence and well-formedness, give it no citation weight, and say "experimental". Never present it as a ranking or citation lever.
- Separate two decisions: opting out of model training (training tokens) versus search visibility (search tokens). Ask the owner for the training policy; do not decide it.

## Structure (llmstxt.org)
Optional BOM; an H1 with the site name (the only required part); optional `>` blockquote summary; optional prose; H2 sections of `- [name](url): note` links; an `## Optional` section marks links an agent may skip. Lighthouse rules: 4xx is N/A, 5xx or fetch error fails, otherwise an H1, one Markdown link and 50+ characters. A soft 404 (HTML with 200) fails in practice.

## Maintenance procedure (`scripts/llms_from_repo.py`)
1. Detect the framework from its config and take the static output dir and content dirs (Astro, Nuxt, Next, SvelteKit, Hugo, Docusaurus, VitePress, Jekyll); otherwise ask.
2. Base URL from `--base-url`, environment, or package.json homepage; otherwise ask.
3. Scan user-facing content only: skip `_` private paths (except Jekyll `_posts`), `/api/`, `/admin/`, `/beta/`, test and story files, dynamic routes.
4. Title (max 70) and description (max 120) from front matter or the HTML head; these limits are house style, not spec.
5. Preserve hand-written `# BEGIN CUSTOM` to `# END CUSTOM` blocks, keep the existing name and summary.
6. Write atomically only when the content changed, only to the output path; otherwise report "No update needed".
7. `llms-full.txt` only on request or if it already exists. Above 500 entries ask which sections matter.
8. Never push. Staging or committing is the owner's call.

## Optional machine-readable pricing
A plain `/pricing.md` with consistent units, concrete limits and per-tier inclusions can help agents compare offers. Label it optional and unproven; keep it current or remove it, since stale pricing is worse than none.
