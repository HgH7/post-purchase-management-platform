# Core development retrospective

**Record type:** Retrospective reconstructed from repository activity

**Meeting date, time, and attendanc: this meeting occurred on 10 December 2027 and was held by Hassan Elsayed, Omar Waleed, Obay Tamer, and Omar Mansour.**.

## Evidence reviewed

Repository history and pull requests show merchant administration, orders, returns/exchanges, refunds, support tickets, dashboard, and reporting being implemented during 15-16 December 2026, followed by CI and documentation updates.

## Progress

- Merchant administration and role checks were implemented.
- Merchant-scoped order CRUD and frontend screens were added.
- Returns/exchanges, refunds, support tickets, dashboard summaries, and reports were implemented across backend and frontend.
- Backend and frontend tests were added for the modules.
- CI was expanded to run backend and frontend checks.

## Responsibilities observed

- Hassan Elsayed/HgH7: orders, authentication-related fixes, integration, and merge activity.
- Mansour: merchant administration and refund work visible in commits.
- Omar Waleed: returns/exchanges and support work visible in commits.
- Obay Tamer: dashboard/reporting backend and frontend work visible in commits.

## Problems and blockers

- Cross-module relationships had to preserve merchant ownership and the same-merchant rule.
- Test fixtures and authentication needed consistent database setup.
- Frontend API and state code needed to track evolving backend schemas.
- Several module features were developed concurrently, making integration and merge coordination important.

## Decisions supported by evidence

- Each operational merchant record is scoped to the authenticated merchant.
- Refund support does not process payments.
- Support tickets can be assigned only to valid users in the same merchant.
- Merchant dashboard/reporting values come from database records rather than hardcoded data.

## Next steps

- Review the SRS against the implemented API and UI.
- Improve final delivery documentation.
- Verify CI and deployment end-to-end.
- Remove accidental repository artifacts.

## Retrospective

The feature modules generally followed the issue-driven workflow, and Git history provides a useful basis for the team's Scrum records. Formal meeting minutes and attendance were not stored, so reconstructed records should be labeled as such and should not be presented as quotations or verified decisions.
