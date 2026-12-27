// loadInfo contains both startup configuration and splash inventory.
(function () {
  "use strict";

  function rewrite({body, statusCode, status}) {
    const http = statusCode || status;
    if (http && !/^(?:HTTP\/[\d.]+ )?200(?:\s|$)/.test(http)) return {};
    if (typeof body !== "string" || body.length > 2097152 || !/^\s*\{/.test(body)) return {};
    const root = JSON.parse(body);
    if (root.code != null && ![0, "0", 200, "200"].includes(root.code)) return {};
    const picture = root.data && root.data.startpicture;
    if (!picture || typeof picture !== "object") return {};

    // Keep IDs and coordinates byte-for-byte as numeric tokens across JSON serialization.
    const token = /"(?:[^"\\]|\\.)*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g;
    const marker = "__bp_mt_number__";
    const protectedBody = body.replace(token, raw => {
      if (raw[0] !== '"') return '"' + marker + raw + '"';
      if (JSON.parse(raw).startsWith(marker)) throw new Error("Reserved token");
      return raw;
    });
    const output = JSON.parse(protectedBody);
    const start = output.data.startpicture;
    let changed = false;
    if (Array.isArray(start) && start.length) {
      output.data.startpicture = [];
      changed = true;
    } else {
      for (const key of ["ad", "mk"]) {
        if (Array.isArray(start[key]) && start[key].length) {
          start[key] = [];
          changed = true;
        }
      }
    }
    if (!changed) return {};
    return {body: JSON.stringify(output).replace(token, raw =>
      raw.startsWith('"' + marker) ? raw.slice(marker.length + 1, -1) : raw
    )};
  }

  let result = {};
  try { result = rewrite($response); } catch (_) { /* Keep the original response. */ }
  $done(result);
})();
