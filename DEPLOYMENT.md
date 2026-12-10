# UUCC deployment notes

## Public website (React + Express)

The redesign is isolated on the `redesign/react-public-site` branch. Keep this branch as the production branch for the **public Vercel project**.

- Repository: `argonbhujel1/uucc`
- Production branch: `redesign/react-public-site`
- Framework/runtime: Express on Node.js, React + Vite, Three.js / React Three Fiber, Framer Motion
- Build: `npm run build`
- Public domain: `uucc.org.np` and `www.uucc.org.np`
- Health check: `/api/health`

Vite builds the browser assets into `public/`. Vercel serves those files from its CDN; Express handles the application routes and API. Do not configure an output directory that excludes the Express app.

## Existing Flask admin

Keep the existing Flask deployment on the untouched `main` branch in a **separate Vercel project**:

1. Import the same GitHub repository as a second Vercel project.
2. Set its Production Branch to `main` (not `redesign/react-public-site`).
3. Keep its existing Python/Flask deployment settings and environment variables.
4. Add `admin.uucc.org.np` under that project's Domains.
5. Apply the exact DNS record Vercel displays for that domain in Cloudflare.
6. Set the Flask app's public URL / canonical URL environment setting to `https://admin.uucc.org.np` if required by the existing configuration.
7. Verify login, session cookies, database reads/writes, media uploads and email from the admin domain before changing any existing DNS.

The public website's footer links to `https://admin.uucc.org.np/`.

## Safe release order

1. Deploy the public branch as a Vercel Preview first.
2. Test desktop/mobile layout, the 3D hero, static assets, page refreshes and `/api/health`.
3. Set up and test the Flask admin project on its preview URL, then attach `admin.uucc.org.np`.
4. Only after both are verified, attach `uucc.org.np` to the public project.
5. Keep the old deployment available for rollback until production checks pass.

**Important:** This repository branch does not move the existing Flask deployment or change DNS automatically. The two Vercel projects and domain assignments must be configured in the Vercel dashboard.
