# Repository Rules: PoE 2 Build Guides

- **Mandatory Standard:** Before creating, editing, or reviewing ANY build guide in this repository (HTML or Markdown), you **MUST** read [`BUILD_GUIDE_STANDARD.md`](./BUILD_GUIDE_STANDARD.md) in full and verify all **Acceptance Criteria (Section 7)**.
- **Game Version:** Targets **Path of Exile 2 Patch 1.0 (`Conquerors of Wraeclast`)** only.
- **Trade Links:** All PoE2 Trade2 links **MUST** use `Instant Buyout` only (`"status":{"option":"securable"}`) and pass `gzip.decompress` / `zlib.gunzipSync` verification.
- **Self-Contained Assets:** All guide pages (`*/index.html`) must embed item icons and proof screenshots cleanly (zero external `<img>` dependencies) and work comfortably at desktop full-width, half-screen second-monitor width, and mobile viewports.
- **Visual template:** Generate every new or updated `<build>/index.html` with `template/guide_template.py` using `render_page`, `action_card` and `equipment_card`. Keep the one-step view, embedded labeled images, visible warnings and full-guide option. Preserve existing storage keys and task IDs. Add the build to the root hub. Run `python template/check_guides.py` before submitting. When changing shared reader code, update all published builds together.
