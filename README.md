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
- **Word to PDF:** sends the DOCX to the separate India Tools Hub LibreOffice service on Render after the user confirms the upload.
- **PDF to Word:** sends the PDF to that same Render service after the user confirms the upload and downloads editable DOCX. LibreOffice reconstructs document content from the PDF; the result may need review, especially for scans or complex layouts.

Both conversions use the separate `india-tools-docx-pdf-renderer` Render service; this setup does not modify DataGuard and does not require Adobe credentials.

### Deploy the document converter
1. In Render, create a new Blueprint using this repository and set its Blueprint file path to `services/docx-pdf-renderer/render.yaml`. This creates a separate service and does not modify DataGuard.
2. Choose the Free plan for `india-tools-docx-pdf-renderer` and deploy. The service installs LibreOffice in its container and listens on Render's assigned port.
3. Set `DOCX_PDF_RENDERER_URL` in `js/document-tools-config.js` to the service base URL, without a trailing slash, and publish the site.

The Render service accepts DOCX files up to 20 MB at `/convert-docx` and PDF files up to 20 MB at `/convert-pdf`. It temporarily writes each file to a temporary directory during conversion and removes that directory after responding. It enforces the allowed GitHub Pages origin and serializes conversions to limit memory use. Free Render services sleep after 15 minutes without requests and can take about a minute to wake. The Free plan has 512 MB RAM and is intended for hobby/testing use; large or complex files may exceed its resources.

## AdSense
AdSense approval is not guaranteed. Before applying, make sure the site has useful original content, working navigation, accurate disclosures, a privacy policy and a clear user experience. Add the AdSense code only after the site is ready and the account is approved.

## Important
Financial, tax and health tools are estimates. Verify important decisions with official or professional sources.
