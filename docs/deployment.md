# Temporary Vercel demo

The temporary demo was deployed manually from `108adc97ab2d03f406750db8807eb18b654781e5` on `deploy/issue-32-vercel-demo`. Team approval and a verified CI-gated deployment are pending under [issue #32](https://github.com/HgH7/post-purchase-management-platform/issues/32).

| Verified public URL | Result |
| --- | --- |
| [Web app](https://post-purchase-demo-web.vercel.app) | HTTP `200`. The sign-in screen rendered and loaded its JavaScript and stylesheet in Chrome. |
| [API health](https://post-purchase-demo-api.vercel.app/health) | HTTP `200` with `{"status":"ok"}`. Chrome fetched this endpoint from the frontend origin. |

The API's CORS preflight accepted the web origin. An invalid sign-in returned the app's expected `401` after a user lookup in PostgreSQL. Signed-in verification is pending an approved demo account.

Vercel's **Post Purchase Demo** Hobby workspace contains `post-purchase-demo-api` and `post-purchase-demo-web`. The API uses FastAPI with the pooled Production connection to Neon Free resource `post-purchase-demo-db`. The web project uses Vite with Node.js 22. Both projects receive self-contained source directories and have Git disconnected. The demo database was initialized separately with reviewed Alembic SQL and verified at revision `0001`. [Vite on Vercel](https://vercel.com/docs/frameworks/frontend/vite) · [FastAPI on Vercel](https://vercel.com/docs/frameworks/backend/fastapi) · [Neon connection pooling](https://neon.com/docs/connect/connection-pooling)

## Cost and limits

- **Vercel Hobby costs $0** for personal, non-commercial use. Use an individual Hobby workspace for the demo and confirm signup stays on Hobby without requesting a card. Allowances include 1 million function invocations, 4 active CPU hours, and 100 GB of fast data transfer. Hobby functions using Fluid Compute have a 300-second maximum duration, and Python function bundles have a 500 MB uncompressed limit. Review the workspace's usage before sharing the demo. [Vercel Hobby](https://vercel.com/docs/plans/hobby) · [Function limits](https://vercel.com/docs/functions/limitations)
- **Neon Free costs $0 and explicitly requires no card.** The current plan includes 1 GB of storage, 100 compute unit-hours per project per month, and 5 GB of monthly public transfer per project. Idle compute can suspend and resume on connection. Quota exhaustion can make the database unavailable until allowances reset. Choose a Neon region close to the Vercel API's function region. Use synthetic data. [Neon pricing](https://neon.com/pricing) · [Neon plan limits](https://neon.com/docs/introduction/plans) · [Scale to zero](https://neon.com/docs/introduction/scale-to-zero)
- GitHub Actions uses standard hosted runners, which are free for this public repository. [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)

## Existing CI gate

The [workflow on this branch](../.github/workflows/ci.yml) runs **Backend checks** and **Frontend checks** on GitHub. The deploy job requires both jobs to succeed in the same run, a `push` event on `refs/heads/main`, and `VERCEL_DEPLOYMENT_ENABLED=true`. It checks out `github.sha`, verifies that SHA is still the tip of `main` immediately before migrations, and archives `backend` and `frontend` from that same SHA. It submits the API first, then the web app, with `ciCommitSha` set on each Vercel deployment. The tip check happens before migration. The uploaded source stays pinned to the tested SHA even if `main` advances later in the job. [Vercel CLI deployment](https://vercel.com/docs/cli/deploy)

The workflow currently accepts one `VERCEL_TOKEN` for both projects and reads its secrets from repository scope because the deploy job has no GitHub environment. A single project-scoped token cannot serve both targets. The narrowest scope for the existing one-token design is the **Post Purchase Demo** workspace, and that token would also reach other resources in the workspace. [Vercel access token scopes](https://vercel.com/docs/accounts/access-tokens#token-scoping-levels)

## Least-access activation plan for review

1. **GitHub approval.** Have `HgH7`, the repository owner, approve the workflow and configure a `vercel-demo-production` GitHub environment with a branch rule for `main` only. Require an independent reviewer for production approval. Protect `main` with the **Backend checks** and **Frontend checks** required checks and review changes to `.github/workflows/ci.yml`. The workflow's built-in GitHub token needs only `contents: read` for checkout and reading the `main` ref. GitHub repository ownership is needed to configure an environment on this personal repository. The deploy job needs neither a GitHub PAT nor a Vercel GitHub App installation. [GitHub environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) · [GitHub branch protection](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
2. **Workflow adjustment before activation.** In a separately reviewed change, attach only the deploy job to `vercel-demo-production` and replace the shared `VERCEL_TOKEN` with two secrets. Split the Vercel calls into sequential API and web steps. Each step should receive only its own project token, explicitly target its own project ID, and preserve the exact-SHA archive, `ciCommitSha` metadata, and API-before-web ordering. Keep the direct database secret exclusive to the migration step and remove secret values from preflight steps that do not use them. Leave the current enable flag off until the reviewed workflow is on `main`.
3. **Vercel and Neon prerequisites.** The Hobby workspace owner needs permission to issue expiring tokens that can deploy to Production, scoped to each of the two existing Vercel projects. Confirm project scope is available for this workspace and supported by the pinned CLI path before activation. If unavailable, keep the gate disabled while the team reviews the broader workspace-token option. Keep Git disconnected in Vercel and confirm the API's existing Production `DATABASE_URL` and `JWT_SECRET_KEY` remain in Vercel. Verify `CORS_ORIGINS` is the web origin and `VITE_API_BASE_URL` is the API origin. The Neon operator should provide a direct TLS connection for the existing demo database and branch. The connected role needs `CONNECT`, `USAGE` and `CREATE` on `public`, access to `alembic_version`, and ownership or equivalent rights for any objects future migrations alter. Keep that role scoped to this demo database. [Vercel access tokens](https://vercel.com/docs/accounts/access-tokens#project-scoped-access-token) · [Vercel environment variables](https://vercel.com/docs/environment-variables) · [Neon connection pooling](https://neon.com/docs/connect/connection-pooling)

| GitHub setting | Value or scope after approval |
| --- | --- |
| Repository variable `VERCEL_ORG_ID` | ID of the **Post Purchase Demo** workspace |
| Repository variable `VERCEL_BACKEND_PROJECT_ID` | ID of `post-purchase-demo-api` |
| Repository variable `VERCEL_FRONTEND_PROJECT_ID` | ID of `post-purchase-demo-web` |
| Repository variable `VERCEL_DEPLOYMENT_ENABLED` | `true` only after review, configuration, and a successful checks-only run |
| Environment secret `VERCEL_API_TOKEN` | Expiring token scoped to `post-purchase-demo-api` |
| Environment secret `VERCEL_WEB_TOKEN` | Expiring token scoped to `post-purchase-demo-web` |
| Environment secret `NEON_MIGRATION_DATABASE_URL` | Direct TLS URL for the authorized migration role on the existing demo database |

### Verify the first CI-gated release

1. Run the reviewed workflow with deployment disabled. Confirm both check jobs pass and the deployment job is skipped. Confirm a pull request or feature-branch run also skips deployment.
2. After the owner enables the repository variable, use a new, approved `main` push. Record the full Actions run SHA. Confirm both check jobs succeeded before the deploy job began, the environment approval cleared, and the `main` tip check allowed deployment. A failed check must leave the deploy job skipped. If the tip check skips a stale run, expect no migration or Vercel uploads from that run.
3. Inspect both Vercel releases. They must be **Ready**, target **Production**, and carry `ciCommitSha` equal to the full SHA from that Actions run. Confirm the API and web stable origins point to those releases. The existing manual deployments carry `manualSourceCommitSha`. Record the Actions run and deployment IDs as evidence for issue #32.
4. Recheck API health, the browser's cross-origin request, and a signed-in Dashboard or Orders read when a demo account is available. The current workflow waits for Vercel's deploy commands. These HTTP and browser checks are a separate verification step. Keep migrations compatible with the previous release because a successful migration can precede a failed application build.

## Least-access demo account

After approval, an existing authorized database operator can create one active synthetic merchant and one `merchant` user linked to it in a single transaction against the initialized Neon database. The bootstrap operation needs only the relevant reads and inserts on `merchants` and `users`. The registered user record needs a valid email, that merchant's ID, and a password hash generated with the app's `get_password_hash()` helper. Prompt privately for the demo password, persist only its hash, and deliver the sign-in details through the approved private channel. [Account provisioning decision](SRS.md#13-review-status-and-open-decisions) · [Password hashing helper](../backend/app/core/security.py)

The tester needs only the app login. The merchant role confines it to its synthetic tenant, so the demo needs neither a platform-admin user nor GitHub, Vercel, or Neon access for the tester. Verify it by signing in and opening Dashboard or Orders. After the demo, an authorized operator can deactivate the synthetic merchant to end access. [Merchant role and deactivation checks](../backend/app/api/dependencies.py)
