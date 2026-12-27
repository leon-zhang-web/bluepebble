// Unary gRPC. Field numbers follow Biliverse/protobuf v1.1.0.
// Preserve unknown fields and large integer encodings byte-for-byte.
(function () {
  "use strict";
  const fail = () => { throw new Error("Unsupported frame"); };

  // Return original slices unless the visitor explicitly removes/replaces a field.
  function edit(bytes, visit) {
    let pos = 0, start = 0;
    const chunks = [];
    function number() {
      let value = 0;
      for (let i = 0; i < 10 && pos < bytes.length; i++) {
        const b = bytes[pos++];
        if (i === 9 && b > 1) fail();
        value += (b & 127) * Math.pow(128, i);
        if (b < 128) return value;
      }
      fail();
    }
    while (pos < bytes.length) {
      const offset = pos;
      const tag = number();
      if (tag < 8 || tag > 0xffffffff) fail();
      const wire = tag & 7, id = tag >>> 3, tagEnd = pos;
      let value;
      if (wire === 0) value = number();
      else if (wire === 1) pos += 8;
      else if (wire === 5) pos += 4;
      else if (wire === 2) {
        const size = number();
        if (size > bytes.length - pos) fail();
        value = bytes.subarray(pos, pos + size);
        pos += size;
      } else fail();
      if (pos > bytes.length) fail();
      const replacement = visit(id, wire, value);
      if (replacement === undefined || replacement === value) continue;
      chunks.push(bytes.subarray(start, offset));
      if (replacement !== null) {
        if (wire !== 2) fail();
        let n = replacement.length;
        const size = [];
        while (n >= 128) { size.push((n & 127) | 128); n >>>= 7; }
        size.push(n);
        chunks.push(bytes.subarray(offset, tagEnd), new Uint8Array(size), replacement);
      }
      start = pos;
    }
    if (!chunks.length) return bytes;
    chunks.push(bytes.subarray(start));
    const result = new Uint8Array(chunks.reduce((total, part) => total + part.length, 0));
    let cursor = 0;
    for (const part of chunks) { result.set(part, cursor); cursor += part.length; }
    return result;
  }

  function matches(message, field, code) {
    let found = false;
    edit(message, (id, wire, value) => {
      if (field === id && (code === undefined ? wire === 2 : wire === 0 && value === code)) found = true;
    });
    return found;
  }

  // ViewReply.tab → tab_module → introduction → modules → relates → cards.
  function cleanRelates(message, path) {
    return edit(message, (id, wire, value) => {
      if (wire !== 2 || id !== path[0]) return;
      if (path.length > 1) return cleanRelates(value, path.slice(1));
      if (matches(value, 6)) return null;
    });
  }

  function strip(data, route) {
    const legacy = route.startsWith("bilibili.app.view.v1.");
    return edit(data, (id, wire, value) => {
      if (wire !== 2) return;
      switch (route) {
        case "bilibili.app.view.v1.View/View":
          if ([30, 31, 41, 48].includes(id) || (id === 10 && matches(value, 28))) return null;
          break;
        case "bilibili.app.viewunite.v1.View/View":
          if (id === 7) return null;
          if (id === 5) return cleanRelates(value, [1, 2, 2, 22, 1]);
          break;
        case "bilibili.app.view.v1.View/RelatesFeed":
        case "bilibili.app.viewunite.v1.View/RelatesFeed":
          if (id === 1 && matches(value, legacy ? 28 : 6)) return null;
          break;
        case "bilibili.main.community.reply.v1.Reply/MainList":
          if (id === 11) return null;
          break;
        case "bilibili.polymer.app.search.v1.Search/SearchAll":
          if (id === 4 && matches(value, 25)) return null;
          break;
        case "bilibili.app.dynamic.v2.Dynamic/DynAll":
        case "bilibili.app.dynamic.v2.Dynamic/DynVideo":
          if (id === 1) return edit(value, (key, type, card) => {
            if (key === 1 && type === 2 && matches(card, 1, 15)) return null;
          });
          break;
      }
    });
  }

  function run(response, url) {
    const status = response.statusCode || response.status;
    if (status && !/^(?:HTTP\/[\d.]+ )?200(?:\s|$)/.test(status)) return {};
    const body = response.body;
    const bytes = body instanceof ArrayBuffer ? new Uint8Array(body) : body;
    if (!(bytes instanceof Uint8Array) || bytes.length < 5 || bytes.length > 4194304 || bytes[0] !== 0) return {};
    if (new DataView(bytes.buffer, bytes.byteOffset, 5).getUint32(1) !== bytes.length - 5) return {};
    const data = bytes.subarray(5);
    const result = strip(data, url.split("?")[0].split("/").slice(3).join("/"));
    if (result === data) return {};
    const frame = new Uint8Array(result.length + 5);
    new DataView(frame.buffer).setUint32(1, result.length);
    frame.set(result, 5);
    return {body: frame};
  }

  let result = {};
  try { result = run($response, $request.url); } catch (_) { /* Pass through. */ }
  $done(result);
})();
