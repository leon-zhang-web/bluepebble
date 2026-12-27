"""Exercise the actual module routes and response JS with synthetic Zhihu payloads."""

import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE = (ROOT / "modules/ZhihuBlock.sgmodule").read_text(encoding="utf-8")
SCRIPT = (ROOT / "js/zhihu.js").read_text(encoding="utf-8")
SCRIPT_URL = "https://raw.githubusercontent.com/leon-zhang-web/bluepebble/main/js/zhihu.js"
API = "https://api.zhihu.com"
WEB = "https://www.zhihu.com/api/v4"
FEED = API + "/topstory/recommend?limit=20"
SCRIPTS = {}
REWRITES = []
for line in MODULE.splitlines():
    if line.startswith("zhihu-"):
        name, options = line.split(" = ", 1)
        SCRIPTS[name] = dict(part.split("=", 1) for part in options.split(","))
    elif line.startswith("^"):
        pattern, _, action = line.split()
        REWRITES.append((pattern, action))

JSC = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc")
ENGINES = [engine for engine in (shutil.which("node"), str(JSC) if JSC.is_file() else None) if engine]


def matches(url):
    return ([action for regex, action in REWRITES if re.search(regex, url)] +
            [name for name, opts in SCRIPTS.items() if re.search(opts["pattern"], url)])


class ZhihuTests(unittest.TestCase):
    def test_module(self):
        self.assertEqual(len(SCRIPTS), 7)
        self.assertEqual(len(REWRITES), 4)
        self.assertNotIn("blackmatrix7", MODULE)
        self.assertIn("DOMAIN-SUFFIX,zhihu.xmcimg.com,REJECT", MODULE)
        self.assertIn("hostname = %APPEND% ", MODULE)
        self.assertEqual(set(MODULE.split("%APPEND% ")[1].strip().split(",")), {
            "api.zhihu.com", "www.zhihu.com", "web-render.zhihu.com",
            "page-info.zhihu.com", "zhuanlan.zhihu.com"})
        for opts in SCRIPTS.values():
            self.assertEqual(opts["script-path"], SCRIPT_URL)
            self.assertEqual(opts["type"], "http-response")
            self.assertEqual(opts["requires-body"], "1")
            self.assertEqual(opts["max-size"], "4194304")

    def test_rewrites(self):
        for url in (API + "/commercial_api/launch_v2", API + "/commercial_api/real_time_launch_v2?x=1",
                    API + "/commercial_api/banners_v3/app_topstory_banner",
                    API + "/commercial_api/answer/42/bottom-v2", API + "/commercial_api/app_float_layer",
                    API + "/fringe/ad", API + "/ad-style-service/request", API + "/bazaar/float_window",
                    WEB + "/brand/question/42/card?", API + "/answers/3/comments/featured-comment-ad"):
            self.assertEqual(matches(url), ["reject-dict"], url)

    def test_out_of_scope(self):
        for url in (API + "/people/self", API + "/notifications/v3/count", API + "/me/guides",
                    API + "/settings/blocked_users", API + "/moments/recommend/people",
                    API + "/commercial_api/launch_v2_extra", API + "/fringe/address",
                    API + "/search/history", API + "/answers/12/comments/like",
                    "https://www.zhihu.com/search?q=ad", "https://www.zhihu.com/question/42",
                    "https://api.zhihu.com.example.org/topstory/recommend",
                    "https://other.example/?url=" + FEED, "https://apiXzhihu.com/topstory/recommend"):
            self.assertEqual(matches(url), [], url)

    def test_response(self):
        self.assertTrue(ENGINES, "Install Node.js or JavaScriptCore to run the JS fixtures")
        cases = []

        def case(url, route, raw, expected=None, status=200):
            self.assertEqual(matches(url), ["zhihu-" + route], url)
            body = raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=False)
            cases.append((url, {"body": body, "status": status}, expected))

        answer = {"type": "answer", "content": "这是讨论广告、盐选推荐的正常回答",
                  "author": {"name": "广告研究者"}, "is_copyable": False}
        video = {"type": "zvideo", "title": "视频"}
        unknown = {"type": "new_card", "is_ad": False, "adjson": "", "ad_info": {}}
        ad = {"type": "feed_advert"}
        paging = {"next": "cursor=abc", "is_end": False}
        case(FEED, "feed", {"data": [ad, answer, video, {"extra": {"type": "SvipActivity"}},
                                     {"promotion_extra": {"id": 3}}, unknown], "paging": paging},
             {"data": [answer, video, unknown], "paging": paging})
        case("https://web-render.zhihu.com/topstory/recommend", "feed",
             {"data": [{"common_card": {"type": "market_card"}}, {"type": "pin"}]},
             {"data": [{"type": "pin"}]})
        case(API + "/topstory?action=refresh", "feed",
             {"data": [{"common_card": {"feed_content": ad}}, video]}, {"data": [video]}, "HTTP/1.1 200 OK")
        case(API + "/v4/questions/10", "answers", dict(answer, ad_info={"id": 1}), answer)
        case(API + "/moments_v3?limit=10", "feed", {"data": [{"adjson": "1"}, answer]}, {"data": [answer]})
        case(API + "/topstory/hot-lists/total", "feed",
             {"data": [{"type": "hot_list_feed_video"}, {"type": "hot_list_ad"}, unknown]},
             {"data": [{"type": "hot_list_feed_video"}, unknown]})
        case(API + "/search/preset_words?", "search",
             {"preset_words": {"words": [{"type": "ad"}, {"type": "general"}]}},
             {"preset_words": {"words": [{"type": "general"}]}})
        case(API + "/search/recommend_query", "search",
             {"recommend_queries": {"queries": [{"ad_commercial_json": "payload"}, {"query": "天空"}]}},
             {"recommend_queries": {"queries": [{"query": "天空"}]}})
        case(WEB + "/search_v3?q=ad", "search", {"data": [{"object": {"type": "search_ad"}}, answer]},
             {"data": [answer]})
        case(API + "/v4/questions/3/answers", "answers",
             {"data": {"ad_info": {"id": 2}, "answers": [answer, ad]}}, {"data": {"answers": [answer]}})
        case(API + "/questions/3/feeds", "answers", {"data": [{"target": ad}, {"target": answer}],
             "ad_info": {"id": 5}}, {"data": [{"target": answer}]})
        case(API + "/next-render?", "next", {"data": [{"ad_info": {"data": "ad"}},
             {"type": "article", "ad_info": {"data": "slot"}}, video]}, {"data": [{"type": "article"}, video]})
        case("https://page-info.zhihu.com/answers/v2/123", "detail",
             dict(answer, third_business={"ad": 1}), answer)
        case(API + "/articles/v2/456", "detail", {"data": dict(answer, ad_info={"n": 2})}, {"data": answer})
        case(WEB + "/answers/3/recommendations", "related", {"data": [answer, ad]}, {"data": [answer]})
        case("https://zhuanlan.zhihu.com/api/articles/3/recommendation", "related",
             {"data": [ad, video]}, {"data": [video]})
        case(API + "/comment_v5/answers/22/root_comment?", "comments",
             {"ad_info": {"slot": 1}, "data": [{"child_comments": [ad, {"content": "回复"}]}]},
             {"data": [{"child_comments": [{"content": "回复"}]}]})
        case(WEB + "/comment_v5/answers/2/abstract_comment?limit=2", "comments",
             {"data": [{"is_ad": 1}, None, {"content": "广告"}]}, {"data": [None, {"content": "广告"}]})
        case(API + "/next-data", "next", [ad, {"ad": {"id": 1}}, video], [video])
        # Python compares integers exactly, including identifiers beyond JS safe precision.
        large = {"id": 1234567890123456789, "type": "zvideo", "title": '"id": 1234567890123456789',
                 "other_id": "1234567890123456789", "rating": 4.52}
        case(FEED, "feed", {"data": [ad, large]}, {"data": [large]})
        case(FEED, "feed", {"data": [ad, {"title": "__zhihu_raw_number__22"}]},
             {"data": [{"title": "__zhihu_raw_number__22"}]})
        case(FEED, "feed", {"data": [ad, large, {"title": "__zhihu_raw_number__22"}]})
        for raw in ("", "<html>登录</html>", "{not json", "null", {"data": [answer, unknown]},
                    {"error": {"code": 401}, "data": [ad]}, {"unexpected": [ad]}):
            case(FEED, "feed", raw)
        case(FEED, "feed", {"data": [ad]}, status=403)

        # Run the real $done entry point in both engines where available.
        program = """
        const run = ($request, $response) => {
          const results = [];
          const $done = obj => results.push(obj);
          %s
          return results;
        };
        const out = %s.map(([url, response]) => {
          const result = run({url}, response);
          if (result[0] && result[0].body) {
            const again = run({url}, {body: result[0].body, status: 200});
            if (JSON.stringify(again) !== '[{}]') throw Error("Not idempotent: " + url);
          }
          return result;
        });
        (typeof print === 'function' ? print : console.log)(JSON.stringify(out));
        """ % (SCRIPT, json.dumps([[url, res] for url, res, _ in cases]))
        for engine in ENGINES:
            with self.subTest(engine=engine):
                output = subprocess.check_output([engine, "-e", program], text=True, timeout=10)
                results = json.loads(output)
                self.assertEqual(len(results), len(cases))
                for (url, _, expected), result in zip(cases, results):
                    if expected is None:
                        self.assertEqual(result, [{}], url)
                    else:
                        self.assertEqual(len(result), 1, url)
                        self.assertIn("body", result[0], url)
                        self.assertEqual(json.loads(result[0]["body"]), expected, url)
