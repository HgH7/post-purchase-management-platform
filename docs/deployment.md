# Deployment setup

The Render Blueprint in [`render.yaml`](../render.yaml) defines the React static site, FastAPI service, and PostgreSQL database. It uses the free plans for a temporary course demonstration. Review [Render's free-service limits](https://render.com/docs/free) before creating the resources: the free API can sleep when idle, and the free PostgreSQL database expires after 30 days. Use a paid database plan if the project needs persistent hosted data beyond that period.

## First-time setup

1. In Render, create a Blueprint from this repository and select `render.yaml`.
2. Confirm the services use the free plans. The Blueprint generates `JWT_SECRET_KEY` and connects the API to PostgreSQL.
3. In the API service settings, set `CORS_ORIGINS` to the frontend's public URL. In the frontend service settings, set `VITE_API_BASE_URL` to the API's public URL. Save the changes and deploy both services again. The service URLs are assigned during setup, so the Blueprint leaves these two values for this step.
4. After the API and frontend services are created, copy each service's Deploy Hook URL from its Render settings.
5. In the GitHub repository, add these Actions secrets:
   - `RENDER_BACKEND_DEPLOY_HOOK_URL`
   - `RENDER_FRONTEND_DEPLOY_HOOK_URL`
6. Add the Actions repository variable `RENDER_DEPLOYMENT_ENABLED` with the value `true`.

The Render services have automatic deploys disabled. GitHub Actions triggers their deploy hooks only after the `CI` workflow succeeds on a push to `main`. Deployment remains disabled until the repository variable is enabled.

## Verify the deployment

- Open the frontend URL shown by Render.
- Open the API URL with `/health` appended and confirm it returns `{"status":"ok"}`.
- Use the API URL and frontend URL shown in Render; do not copy secret deploy hook URLs into documentation.
- After verification, add the public frontend and API URLs to the README.

If a deployment fails, check the matching Render service logs and the `Deploy to Render` GitHub Actions run. Never add database credentials, JWT secrets, or deploy hook URLs to source control.
