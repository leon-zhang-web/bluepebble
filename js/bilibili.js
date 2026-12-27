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

  function splashPath(path) {
    return path.includes("/x/v2/splash/") || path.endsWith("/x/v2/index/splash");
  }

  function disableSplash(data) {
    if (!object(data)) return false;
    let changed = false;
    function replace(obj, key, value) {
      if (obj[key] == null || obj[key] === value) return;
      obj[key] = value;
      changed = true;
    }
    // Preserve IDs and the server's refresh cycle. Expire the existing schedule
    // instead of returning a failed request or an empty replacement manifest.
    function expire(item) {
      if (!object(item)) return;
      replace(item, "duration", 0);
      replace(item, "begin_time", 1);
      replace(item, "end_time", 2);
      replace(item, "enable_pre_download", false);
    }
    if (Array.isArray(data.list)) {
      for (const item of data.list) {
        expire(item);
        if (object(item)) expire(item.splash_content);
      }
    }
    for (const key of ["show", "account", "preload", "event_list", "brand_list",
                       "splash_list", "ad_list", "topview_list", "top_view_list"]) {
      if (data[key] != null) {
        delete data[key];
        changed = true;
      }
    }
    replace(data, "max_time", 0);
    replace(data, "forcibly", false);
    if (typeof data.min_interval === "number" && data.min_interval < 86400) {
      replace(data, "min_interval", 86400);
    }
    return changed;
  }

  function clean(root, path) {
    if (splashPath(path)) return disableSplash(root.data);
    let changed = false;
    // This endpoint also supplies unrelated assets. Never run feed filters here.
    if (path.endsWith("/x/resource/peak/download")) {
      const resources = root.data && root.data.resource;
      if (Array.isArray(resources)) {
        for (const item of resources) {
          if (object(item) && item.type === "brand_splash" && Array.isArray(item.list) && item.list.length) {
            item.list = [];
            changed = true;
          }
        }
      }
      return changed;
    }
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
    return changed;
  }

  // Keep long video/user IDs as raw numeric tokens, including adjacent quoted IDs.
  const token = /"(?:[^"\\]|\\.)*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g;
  const marker = "__bp_number__";
  function run({body, statusCode, status}, url) {
    // Opt-in Safari check on the actual list route. Discard the server body.
    if (url === "https://app.bilibili.com/x/v2/splash/list?bluepebble=check") {
      const sample = {list: [{duration: 5, enable_pre_download: true}], show: [1]};
      disableSplash(sample);
      const ok = !sample.show && sample.list[0].duration === 0 && !sample.list[0].enable_pre_download;
      const check = JSON.stringify({bluepebble: ok ? "splash-v3" : "failed"});
      return body === check ? {} : {body: check};
    }
    if ((statusCode || status) && !/^(?:HTTP\/[\d.]+ )?200(?:\s|$)/.test(statusCode || status)) return {};
    const path = url.split("?")[0].replace(/\/$/, "");
    const limit = splashPath(path) || path.endsWith("/x/resource/peak/download") ? 8388608 : 4194304;
    if (typeof body !== "string" || body.length > limit || !/^\s*\{/.test(body)) return {};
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
    if (!clean(root, path)) return {};
    const json = JSON.stringify(root);
    return {body: protect ? json.replace(token, part =>
      part.startsWith('"' + marker) ? part.slice(marker.length + 1, -1) : part
    ) : json};
  }

  let result = {};
  try { result = run($response, $request.url); } catch (_) { /* Pass through. */ }
  $done(result);
})();
