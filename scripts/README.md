# Profile maintenance

The README references only repository-owned SVG artwork. Each uses a fixed viewBox, accessible title and description, built-in CSS motion and a reduced-motion rule. The native README text retains the key content when images or animation do not load.

- `python3 scripts/validate_profile.py`: validate all referenced local SVG assets.
- `python3 scripts/render_activity.py AdityaSrivastavDS assets/animations/activity.svg`: refresh the public contribution calendar. The HTML parser fails closed if tooltips, counts or date coverage are unavailable; the previous valid asset is preserved.
- The daily calendar workflow uses the repository-scoped GitHub Actions token only for committing a changed calendar. No PAT or third-party widget services are required. The profile validation workflow is read-only.
- The old snake workflow was replaced with asset validation; legacy assets remain untouched for rollback.

Design colors: #101014, #E88CA7, #D4AF37, #F8F6F0. Keep critical content in native Markdown. Do not claim project outcomes or skill ratings without evidence.

Rollback: the branch `backup/profile-before-2026-12-16` retains the old repository state.
