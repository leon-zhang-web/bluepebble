// JSON responses for the routes in Bilibili.sgmodule. No logging or network access.
(function () {
  "use strict";

  const yes = value => value === true || value === 1 || value === "1";
  const object = value => value !== null && typeof value === "object" && !Array.isArray(value);

  function ad(item) {
    if (!object(item)) return false;
    const live = item.card_data && item.card_data.small_card_v1;
    if (live) {
      const meta = live.ad_transparent_content;
      if (yes(live.is_ad) || yes(live.show_ad_icon) ||
          (typeof meta === "string" && meta.trim()) || (object(meta) && Object.keys(meta).length)) return true;
    }
    // ad_info alone is also present on ordinary videos.
    return yes(item.is_ad) || yes(item.is_ad_loc) || yes(item.show_ad_icon) ||
      /^(?:cm_|ad_)/.test(item.card_type) || /^(?:vertical_)?ad(?:_|$)/.test(item.card_goto) ||
      [item.goto, item.type, item.linktype, item.result_type].some(
        kind => ["ad", "cm", "ad_inline", "DYNAMIC_TYPE_AD"].includes(kind)
      );
  }

  function clean(root, path) {
    let changed = false;
    function drop(obj, keys) {
      if (!object(obj)) return;
      for (const key of keys) {
        if (obj[key] != null) {
          delete obj[key];
          changed = true;
        }
      }
    }
    function filter(items, depth) {
      if (!Array.isArray(items) || depth > 5) return items;
      const kept = items.filter(item => {
        if (ad(item)) return false;
        if (!object(item)) return true;
        if (Array.isArray(item.banner_item) && item.banner_item.length) {
          item.banner_item = filter(item.banner_item, depth + 1);
          if (!item.banner_item.length) return false;
        }
        for (const key of ["items", "list", "data", "replies"]) {
          if (Array.isArray(item[key])) item[key] = filter(item[key], depth + 1);
        }
        return true;
      });
      if (kept.length !== items.length) changed = true;
      return kept;
    }

    if (path.includes("/splash/")) {
      drop(root.data, ["show", "preload", "account", "event_list", "list", "brand_list", "splash_list"]);
    } else {
      for (const key of ["data", "result"]) {
        const data = root[key];
        if (Array.isArray(data)) root[key] = filter(data, 0);
        if (!object(data)) continue;
        for (const list of ["item", "items", "list", "cards", "card_list", "modules",
                            "relates", "related", "result", "replies", "hots"]) {
          if (Array.isArray(data[list])) data[list] = filter(data[list], 0);
        }
        if (path.includes("/reply")) drop(data, ["cm", "ad"]);
        if (path.includes("/view")) drop(data, ["cms", "cm_config", "cm_under_player", "cm_ipad"]);
        if (path.endsWith("/getInfoByRoom")) drop(data, ["activity_banner_info"]);
      }
    }
    return changed;
  }

  // Keep long video/user IDs as raw numeric tokens, including adjacent quoted IDs.
  const token = /"(?:[^"\\]|\\.)*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g;
  const marker = "__bp_number__";
  function run({body, statusCode, status}, url) {
    if ((statusCode || status) && !/^(?:HTTP\/[\d.]+ )?200(?:\s|$)/.test(statusCode || status)) return {};
    if (typeof body !== "string" || body.length > 4194304 || !/^\s*\{/.test(body)) return {};
    let root = JSON.parse(body);
    if (root.code != null && root.code !== 0 && root.code !== "0") return {};
    const protect = /\d{16}|\d[eE][+-]?\d/.test(body);
    if (protect) {
      root = JSON.parse(body.replace(token, part => {
        if (part[0] === '"') {
          if ((part.includes(marker) || part.includes("\\u")) && JSON.parse(part).startsWith(marker)) {
            throw new Error("Reserved token");
          }
          return part;
        }
        return /[.eE]/.test(part) || !Number.isSafeInteger(Number(part)) ? '"' + marker + part + '"' : part;
      }));
    }
    if (!clean(root, url.split("?")[0].replace(/\/$/, ""))) return {};
    const json = JSON.stringify(root);
    return {body: protect ? json.replace(token, part =>
      part.startsWith('"' + marker) ? part.slice(marker.length + 1, -1) : part
    ) : json};
  }

  let result = {};
  try { result = run($response, $request.url); } catch (_) { /* Pass through. */ }
  $done(result);
})();
