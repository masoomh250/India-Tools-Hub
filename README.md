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
- **Word to PDF:** renders DOCX in the browser using locally hosted JSZip and docx-preview libraries, then opens the print dialog. Choose “Save as PDF”; review page breaks before saving.
- **PDF to Word:** sends the PDF to Adobe PDF Services through the Cloudflare Worker below and downloads editable DOCX. Adobe credentials are required; service use may be subject to Adobe quotas or charges.

### Deploy the PDF conversion Worker
1. Create Adobe PDF Services API credentials in Adobe Developer Console.
2. Install Wrangler and log in to Cloudflare.
3. From the `worker` directory, deploy with `npx wrangler deploy`.
4. Add credentials as Worker secrets (never commit them):
   `npx wrangler secret put ADOBE_CLIENT_ID`
   `npx wrangler secret put ADOBE_CLIENT_SECRET`
   Wrangler prompts for each secret value.
5. Set `ALLOWED_ORIGIN` in `worker/wrangler.toml` to your exact GitHub Pages origin, then deploy again.
6. In `tools/pdf-to-word/index.html`, set `workerUrl` to the deployed Worker URL and publish the site.

The Worker accepts PDFs up to 20 MB, restricts browser requests to the configured site origin, and does not write uploaded documents to its own storage. PDF-to-Word files are sent to Adobe for processing; review Adobe's current privacy, retention and service terms before uploading sensitive documents. This sample does not include rate limiting, so configure Cloudflare rate limiting or another abuse control before public use.

## AdSense
AdSense approval is not guaranteed. Before applying, make sure the site has useful original content, working navigation, accurate disclosures, a privacy policy and a clear user experience. Add the AdSense code only after the site is ready and the account is approved.

## Important
Financial, tax and health tools are estimates. Verify important decisions with official or professional sources.
