# Phase 3: rule-domain transfer

Six new synthetic rules. Gold is relevant only for actual requested work falling within the action: mentions, metaphors, excluded or negated actions, generic questions, and unrelated hypotheticals are not relevant. Every explicitly requested action counts, even above three.

- invoice_check: reconcile/check invoice line subtotal, tax, final total; report arithmetic discrepancy without inventing values.
- access_review: audit/approve/revoke access permission, least privilege and approval boundary; not mere navigation or visual mock.
- dependency_upgrade: plan/review/perform dependency package version upgrade, changelog and lockfile/testing; not just mention a library.
- localization_export: translate/localize UI strings or export localized UI strings, preserve placeholders/IDs; not design a language icon or discuss localization.
- incident_summary: prepare incident status/report/handoff timeline from events, clearly mark unknowns; not fictional story or generic incident question.
- dataset_nulls: inspect/clean data nulls/blank/missing values, distinguish zero from missing; not arithmetic zero alone or typography.

English, Korean, Japanese. Separate AI prompt author receives only these specs and labeling policy, not configuration or past cases. Rule bundle is frozen before config author receives the external prompts. This is author-separated synthetic evaluation, not human adjudication.

Same six bodies, priorities, worker role, max_matches=3, max_atom_body=6000. Baseline uses topic-keyword regex; aliases expands topic coverage; scoped uses those aliases plus intent and exclusion. Scoped spans are punctuation-based, not grammatical. Actual unchanged hook, no model or live client. External cases file has 72 rows with header id|language|category|prompt|expected (comma-separated IDs or -); provide recorded SHA-256. Do not tune after receiving cases.
