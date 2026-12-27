// Shadowrocket http-response. The module limits execution to selected Zhihu APIs.
// No network requests, persistent storage, logging, or account changes.
(function () {
  "use strict";

  const adTypes = new Set([
    "ad", "ads", "advert", "advertisement", "feed_advert", "feed_ad",
    "market_card", "ad_card", "banner_ad", "commercial_ad", "svipactivity",
    "search_ad", "search_advert", "hot_list_ad", "hot_list_advert", "hot_list_feed_ad",
    "comment_ad", "featured_comment_ad", "answer_ad", "sponsored"
  ]);
  const slots = ["ad_info", "ad", "ads", "adjson", "ad_json", "ad_commercial_json",
                 "ad_banner", "banner_ad", "commercial_ad", "featured_comment_ad"];
  const containers = ["data", "items", "feeds", "cards", "results", "answers", "comments",
                      "child_comments", "root", "recommendations", "related_queries",
                      "preset_words", "words", "recommend_queries", "queries", "suggestions"];
  const wrappers = ["target", "object", "extra", "common_card"];

  function record(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }

  function populated(value) {
    if (typeof value === "string") return !/^\s*(?:null|false|0|\{\s*\}|\[\s*\])?\s*$/i.test(value);
    if (Array.isArray(value)) return value.length > 0;
    if (record(value)) return Object.keys(value).length > 0;
    return Boolean(value);
  }

  function sponsored(item) {
    if (!record(item)) return false;
    const flag = item.is_ad === true || item.is_ad === 1 || item.is_ad === "1" ||
                 item.is_sponsored === true || item.is_advertisement === true;
    return flag || [item.type, item.card_type, item.content_type, item.biz_type].some(
      type => typeof type === "string" && adTypes.has(type.toLowerCase())
    ) || populated(item.adjson) || populated(item.ad_json) ||
      populated(item.ad_commercial_json) || populated(item.promotion_extra);
  }

  function adCard(item) {
    if (!record(item)) return false;
    if (sponsored(item) || wrappers.some(key => sponsored(item[key]))) return true;
    if (item.common_card && sponsored(item.common_card.feed_content)) return true;
    // A real answer may carry an adjacent ad slot. Keep the answer and clear only the slot.
    const content = item.target || item.object || item.author || item.content || item.title ||
      ["answer", "article", "question", "comment", "zvideo", "pin"].includes(item.type);
    if (content) return false;
    return populated(item.ad) || populated(item.ad_info && item.ad_info.data) ||
      (Array.isArray(item.biz_type_list) && item.biz_type_list.includes("ad"));
  }

  // JavaScript numbers round long Zhihu video and answer IDs. Temporarily quote
  // unsafe numeric tokens, never digits in JSON strings, and restore their raw type.
  const token = /"(?:[^"\\]|\\.)*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g;
  const marker = "__zhihu_raw_number__";
  function decode(body) {
    const parsed = JSON.parse(body);
    if (!/\d{16}|[0-9][eE][+-]?\d/.test(body)) return {root: parsed, masked: false};
    const protectedBody = body.replace(token, part => {
      if (part[0] === '"') {
        if ((part.includes(marker) || part.includes("\\u")) && JSON.parse(part).startsWith(marker)) {
          throw new Error("Reserved token");
        }
        return part;
      }
      return Number.isSafeInteger(Number(part)) && !/[.eE]/.test(part) ? part : '"' + marker + part + '"';
    });
    return protectedBody === body ? {root: parsed, masked: false} :
      {root: JSON.parse(protectedBody), masked: true};
  }

  function filter(response, url) {
    const status = response.statusCode || response.status;
    if (status && !/^(?:HTTP\/[\d.]+ )?2\d\d(?:\s|$)/.test(String(status))) return {};
    const body = response.body;
    if (typeof body !== "string" || !/^\s*[\[{]/.test(body) || body.length > 4194304) return {};
    const path = url.split("?")[0];
    const detail = /\/(articles|answers)\/v\d+\/\d+\/?$/.test(path);
    const {root, masked} = decode(body);
    if (populated(root.error) || populated(root.errors)) return {};
    let changed = false;

    function clearSlots(obj) {
      for (const key of slots) {
        if (populated(obj[key])) {
          delete obj[key];
          changed = true;
        }
      }
    }

    // Only traverse known list envelopes. Never match free text or arbitrary author data.
    function clean(value, depth) {
      if (depth > 12) return value;
      if (Array.isArray(value)) {
        const kept = value.filter(item => !adCard(item));
        if (kept.length !== value.length) changed = true;
        for (const item of kept) clean(item, depth + 1);
        return kept;
      }
      if (!record(value)) return value;
      clearSlots(value);
      if (detail && depth <= 1 && populated(value.third_business)) {
        delete value.third_business;
        changed = true;
      }
      for (const key of wrappers) {
        if (record(value[key])) clearSlots(value[key]);
      }
      for (const key of containers) {
        if (Array.isArray(value[key]) || record(value[key])) {
          value[key] = clean(value[key], depth + 1);
        }
      }
      return value;
    }

    const result = clean(root, 0);
    if (!changed) return {};
    const json = JSON.stringify(result);
    const output = masked ? json.replace(token, part =>
      part.startsWith('"' + marker) ? part.slice(marker.length + 1, -1) : part
    ) : json;
    return {body: output};
  }

  let result = {};
  try {
    result = filter($response, $request.url);
  } catch (_) {
    // Leave malformed or unsupported responses byte-for-byte intact.
  }
  $done(result);
})();
