const MAX_BYTES = 20 * 1024 * 1024;
const API = "https://pdf-services.adobe.io";
const TYPES = {
  pdf: "application/pdf",
  docx: "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
};

function cors(origin, allowed) {
  const headers = new Headers({
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, X-File-Name, X-Adobe-Consent",
    "Access-Control-Max-Age": "86400",
    "Vary": "Origin"
  });
  if (origin && (origin === allowed || origin === "http://localhost:8787")) {
    headers.set("Access-Control-Allow-Origin", origin);
  }
  return headers;
}

function reply(body, status, headers) {
  headers.set("Content-Type", "application/json");
  headers.set("Cache-Control", "no-store");
  return new Response(JSON.stringify(body), { status, headers });
}

async function adobeConvert(fileBytes, inputType, outputType, env) {
  const tokenResponse = await fetch(API + "/token", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      client_id: env.ADOBE_CLIENT_ID,
      client_secret: env.ADOBE_CLIENT_SECRET
    })
  });
  if (!tokenResponse.ok) throw new Error("Adobe authentication failed.");
  const { access_token: token } = await tokenResponse.json();

  const assetResponse = await fetch(API + "/assets", {
    method: "POST",
    headers: {
      Authorization: "Bearer " + token,
      "x-api-key": env.ADOBE_CLIENT_ID,
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ mediaType: inputType })
  });
  if (!assetResponse.ok) throw new Error("Could not prepare the file upload.");
  const { uploadUri, assetID } = await assetResponse.json();
  if (!uploadUri || !assetID) throw new Error("Adobe returned an invalid upload request.");

  const uploadResponse = await fetch(uploadUri, {
    method: "PUT",
    headers: { "Content-Type": inputType },
    body: fileBytes
  });
  if (!uploadResponse.ok) throw new Error("File upload to Adobe failed.");

  const isPdfToDocx = inputType === TYPES.pdf;
  const operation = isPdfToDocx ? "exportpdf" : "createpdf";
  const payload = isPdfToDocx ? { assetID, targetFormat: "docx" } : { assetID };
  const jobResponse = await fetch(API + "/operation/" + operation, {
    method: "POST",
    headers: {
      Authorization: "Bearer " + token,
      "x-api-key": env.ADOBE_CLIENT_ID,
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });
  if (!jobResponse.ok) throw new Error("Adobe could not start the conversion.");
  const jobUrl = jobResponse.headers.get("location");
  if (!jobUrl || new URL(jobUrl).origin !== API) throw new Error("Adobe returned an invalid job URL.");

  let job;
  for (let attempt = 0; attempt < 25; attempt++) {
    await new Promise(resolve => setTimeout(resolve, 1200));
    const poll = await fetch(jobUrl, {
      headers: { Authorization: "Bearer " + token, "x-api-key": env.ADOBE_CLIENT_ID }
    });
    if (!poll.ok) throw new Error("Could not check conversion status.");
    job = await poll.json();
    if (job.status === "done") break;
    if (job.status === "failed") throw new Error("Adobe conversion failed.");
  }

  const downloadUri = job?.asset?.downloadUri || job?.downloadUri;
  if (job?.status !== "done" || !downloadUri) throw new Error("Conversion timed out. Please try again.");
  const downloadUrl = new URL(downloadUri);
  if (downloadUrl.protocol !== "https:") throw new Error("Adobe returned an invalid download URL.");
  const output = await fetch(downloadUrl);
  if (!output.ok) throw new Error("Could not download the converted file.");
  return output;
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    const headers = cors(origin, env.ALLOWED_ORIGIN || "https://masoomh250.github.io");
    if (origin && !headers.has("Access-Control-Allow-Origin")) {
      return reply({ error: "Origin not allowed." }, 403, headers);
    }
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers });

    const path = new URL(request.url).pathname;
    const routes = {
      "/convert": { input: TYPES.pdf, output: TYPES.docx, label: "PDF" },
      "/convert-docx": { input: TYPES.docx, output: TYPES.pdf, label: "DOCX" }
    };
    const route = routes[path];
    if (request.method !== "POST" || !route) return reply({ error: "Not found." }, 404, headers);
    if (request.headers.get("X-Adobe-Consent") !== "yes") {
      return reply({ error: "Confirm that you agree to send this file to Adobe before converting." }, 400, headers);
    }
    if (!request.headers.get("Content-Type")?.toLowerCase().startsWith(route.input)) {
      return reply({ error: route.label + " file type is not supported." }, 415, headers);
    }
    const length = Number(request.headers.get("Content-Length") || 0);
    if (length > MAX_BYTES) return reply({ error: "File must be 20 MB or smaller." }, 413, headers);
    if (!env.ADOBE_CLIENT_ID || !env.ADOBE_CLIENT_SECRET) {
      return reply({ error: "Conversion service is not configured." }, 503, headers);
    }

    try {
      const fileBytes = await request.arrayBuffer();
      if (!fileBytes.byteLength || fileBytes.byteLength > MAX_BYTES) {
        return reply({ error: "File must be between 1 byte and 20 MB." }, 413, headers);
      }
      const output = await adobeConvert(fileBytes, route.input, route.output, env);
      headers.set("Content-Type", route.output);
      headers.set("Content-Disposition", 'attachment; filename="converted.' + (route.output === TYPES.pdf ? "pdf" : "docx") + '"');
      headers.set("Cache-Control", "no-store");
      return new Response(output.body, { status: 200, headers });
    } catch (error) {
      return reply({ error: error instanceof Error ? error.message : "Conversion failed." }, 502, headers);
    }
  }
};
