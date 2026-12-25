# Design Review

Resume checkpoints. Standard: one reviewer covers both lenses. Dual: two independent reviewers, one per lens, only when explicitly requested by user or project. Replace, never stack. On upgrade retain counts and credit valid independent coverage per lens.

Reserve one call/reviewer plus at most one fix recheck each (same session). Audits without fixes: initial calls only. Protect engineering budget. Apply §§2,4–6 per call, including quota at kickoff and before dispatch. Pause on insufficient budget or independence. Standalone/L0: minimal design plan and gates. Plan-only: never dispatch.

Use review_roles.review in fresh read-only nonauthor sessions without inherited history, separate from engineering. Preflight evidence/access. Supply explicit Design Review assignment, lens, safe access, this file's absolute path, stage, goals, criteria, approved sources, relevant history and benchmarks. Share evidence, never verdicts, peer analysis or author opinions. Give only neutral excerpts from mixed records. Isolate mutable fixtures or serialize. Collect all returns before grouped fixes.

Each reviewer reports start/end candidate comparisons (stable version/digest outside Git). Inspect actual rendering or artwork tied to that build. Use synthetic/redacted data. Never change live data. Exercise interactions only in authorized safe test environments or report the interaction gap. Static images cannot verify interaction or motion. Drift, stale or missing evidence means no verdict for affected scope.

Choose evidence independently by risk. Prioritize concept value, prototype flows, polished fidelity or final builds. Check accessibility, brand, copy, platform conventions and related regressions.

- Visual: Measurements cannot establish visual quality. Judge hierarchy, typography, spacing, contrast, density and balance at actual size. Magnify suspect internal geometry and alignment. Inspect relevant controls expanded. Sample default, focus, motion, cross-page consistency and risky locale/window combinations. Compare locked assets and approved designs in use.
- Experience: Compare functions, first-view information and efficiency against goals without cloning flaws. Distinguish justified departures from omissions. Challenge redundancy and long-term findability. Check feedback, empty/error recovery and continuity of input, focus and position across returns, interruptions and refreshes. Check consequential claims against sources, separating plans, inference and missing data from facts.

Challenge overlooked states before passing. Report observed screens/states/actions, reuse, inference and gaps briefly. Cite location, observation, impact and remedy. P0 (severe harm) and P1 (material visual, task, accessibility, factual or cumulative failures or violations of locked requirements) block even when functional. Record P2 only. Taste is not a defect.

Main: retain separate verdicts. Merge by cause and remedy, preserving sources, impacts and supported blockers. Keep required decisions, unresolved material conflicts and evidence gaps open. Recheck only affected scopes in original sessions. Reuse only under §6: in dual mode both recheck any changed shared candidate. Verify final coverage separately from engineering and owner approval.
