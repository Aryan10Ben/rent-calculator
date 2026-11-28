# Phase 4 — reference implementation review

Source review (not a pixel-for-pixel clone):
- [SplitPro balances page](https://github.com/oss-apps/split-pro/blob/7a7e0795bafc7cc8189ed2934514273f6279a670/src/pages/balances.tsx): separate cumulative payables and receivables, then detailed records.
- [SplitPro groups page](https://github.com/oss-apps/split-pro/blob/7a7e0795bafc7cc8189ed2934514273f6279a670/src/pages/groups.tsx): group navigation and create action.
- [Spliit expense card](https://github.com/spliit-app/spliit/blob/f293974bb3f0da063c1ced76a4abeb48eddee1e3/src/app/groups/%5BgroupId%5D/expenses/expense-card.tsx): category, payer, participants, amount and date hierarchy.
- [Spliit expense list](https://github.com/spliit-app/spliit/blob/f293974bb3f0da063c1ced76a4abeb48eddee1e3/src/app/groups/%5BgroupId%5D/expenses/expense-list.tsx): search, loading, empty states and pagination.

Adapted independently in Flask, local CSS and JavaScript. Original green/neutral design, no copied components or assets. Search/month/category filters are client-side over the existing bounded household payload; server pagination remains future work. Personal perspective uses net balances, not per-counterparty gross amounts. All-time financial balances are deliberately not filtered with monthly spending. Mobile navigation wraps, transaction tables scroll independently. Collaborative login, expense editing, attachments, recurring expenses and group archives are not implemented by this phase.
