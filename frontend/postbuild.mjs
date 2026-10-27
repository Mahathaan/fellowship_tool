// Turn the built index.html into www/fellowship.html so Frappe serves the app
// at /fellowship with the session CSRF token injected server-side.
import { readFileSync, writeFileSync } from "node:fs";

const dist = "../fellowship_tool/public/frontend/index.html";
const out = "../fellowship_tool/www/fellowship.html";

let html = readFileSync(dist, "utf8");
html = html.replace(
  "</head>",
  `<script>window.csrf_token = '{{ csrf_token }}';</script>\n</head>`
);
writeFileSync(out, html);
console.log(`wrote ${out}`);
