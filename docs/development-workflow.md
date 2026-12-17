# Development workflow

Use this workflow for new work so each feature has a clear branch, commits, and review.

1. Check out the latest `main`:

   ```bash
   git switch main
   git pull --ff-only origin main
   ```

2. Create a branch for one issue or feature. Use a short name such as `feature/order-search`, `docs/api-guide`, or `fix/login-error`. Before creating a branch, check that a branch with that name does not already exist. Do not reuse another student's branch.

   ```bash
   git switch -c feature/short-feature-name
   ```

3. Commit related changes with a message that describes the change. Keep the configured Git author accurate, and do not rewrite another contributor's commits.

4. Push the feature branch and open a Pull Request targeting `main`. Link the relevant issue in the description with `Closes #<issue-number>` when the work completes that issue. If a PR covers more than one task, explain why they belong together.

5. Ask a teammate to review the PR. Wait for the required GitHub Actions checks to pass, address review feedback on the same branch, and merge through GitHub after approval. Do not commit directly to `main`.

The repository's commit history includes earlier exceptions to this workflow. Keep those records intact; use this process for future contributions.
