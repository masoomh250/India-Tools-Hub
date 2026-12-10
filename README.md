# India Tools Hub

A fast static collection of practical calculators and utilities for India.

## Deploy on GitHub Pages
1. Upload the contents of this folder to the repository root.
2. Open Settings → Pages.
3. Choose Deploy from a branch.
4. Select `main` and `/ (root)`.
5. Save and wait for the site to publish.

## Included
22 calculator and utility pages, responsive design, search, categories, dark mode, SEO metadata, sitemap, robots.txt and legal pages.

## Document tools
- **PDF Merger:** combines PDFs in the browser. The PDF library is served by jsDelivr.
- **Word to PDF:** sends the DOCX to the separate India Tools Hub LibreOffice service on Render after the user confirms the upload. The service returns a converted PDF and does not intentionally retain the document.
- **PDF to Word:** sends the PDF to Adobe PDF Services through the Cloudflare Worker after the user confirms the upload, then downloads editable DOCX. Adobe credentials are required; service use may be subject to Adobe quotas or charges.

### Deploy the Word-to-PDF Render service
1. In Render, create a new Blueprint using this repository and set its Blueprint file path to `services/docx-pdf-renderer/render.yaml`. This creates a separate service and does not modify DataGuard.
2. Choose the Free plan for `india-tools-docx-pdf-renderer` and deploy. The service installs LibreOffice in its container and listens on Render's assigned port.
3. Copy the service's `onrender.com` URL after its first deploy.
4. Set `DOCX_PDF_RENDERER_URL` in `js/document-tools-config.js` to that base URL, without a trailing slash, and publish the site.

The Render service accepts DOCX files up to 20 MB at `/convert-docx`. It only writes each file to a temporary directory during conversion and removes that directory after responding. It enforces the allowed GitHub Pages origin and serializes conversions to limit memory use. Free Render services sleep after 15 minutes without requests and can take about a minute to wake. The Free plan has 512 MB RAM and is intended for hobby/testing use; large or complex DOCX files may exceed its resources.

### Deploy the PDF-to-Word Cloudflare Worker
1. Create Adobe PDF Services API credentials in Adobe Developer Console.
2. Install Wrangler and log in to Cloudflare.
3. From the `worker` directory, deploy with `npx wrangler deploy`.
4. Add credentials as Worker secrets (never commit them):
   `npx wrangler secret put ADOBE_CLIENT_ID`
   `npx wrangler secret put ADOBE_CLIENT_SECRET`
   Wrangler prompts for each secret value.
5. Set `ALLOWED_ORIGIN` in `worker/wrangler.toml` to your exact GitHub Pages origin, then deploy again.
6. Set `DOCUMENT_TOOLS_WORKER_URL` in `js/document-tools-config.js` to the deployed Worker base URL and publish the site.

PDF-to-Word uploads go to Adobe for processing; review Adobe's current privacy, retention and service terms before uploading sensitive documents. The Worker has no rate limiting, so configure Cloudflare rate limiting or another abuse control before public use.

## AdSense
AdSense approval is not guaranteed. Before applying, make sure the site has useful original content, working navigation, accurate disclosures, a privacy policy and a clear user experience. Add the AdSense code only after the site is ready and the account is approved.

## Important
Financial, tax and health tools are estimates. Verify important decisions with official or professional sources.
