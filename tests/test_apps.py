"""Exercise the published matchers and script entrypoints without real user traffic."""

import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path
from urllib.parse import urlsplit

from scripts.build import merge

ROOT = Path(__file__).resolve().parents[1]
JSC = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc")
ENGINES = [name for name in (shutil.which("node"), str(JSC) if JSC.exists() else None) if name]
APP = "https://app.bilibili.com"
WEB = "https://api.bilibili.com"
RPC = "https://grpc.biliapi.net/bilibili."
MAP = "https://newclient.map.baidu.com/client/phpui2/"
PAN = "https://pan.baidu.com"
CDN = "https://issuecdn.baidupcs.com/issue/netdisk/"
SPLASH_PATHS = ("v2/index/splash", "v2/splash/list", "v2/splash/show", "v2/splash/brand/list",
                "v2/splash/brand/show", "v2/splash/event/list", "v2/splash/event/list2",
                "v2/splash/ad/list", "v2/splash/topview/list")
BILI = (ROOT / "modules/Bilibili.sgmodule").read_text(encoding="utf-8")


def routes(text, url):
    result = []
    for line in text.splitlines():
        if line.startswith("^") and re.search(line.split()[0], url):
            result.append(line.split()[-1])
        if line.startswith("DOMAIN,") and urlsplit(url).hostname == line.split(",")[1]:
            result.append(line.split(",")[2])
        if ",pattern=" in line and re.search(line.split("pattern=")[1].split(",requires-body=")[0], url):
            result.append(line.split(" = ")[0])
        if line.startswith("http-request ") and re.search(line.split()[1], url):
            result.append("header")
    return result


def varint(n):
    prefix = bytearray()
    while n >= 128:
        prefix.append(128 | (n & 127))
        n >>= 7
    return bytes(prefix) + bytes([n])


def field(key, payload):
    if isinstance(payload, int):
        return varint(key * 8) + varint(payload)
    return varint(key * 8 + 2) + varint(len(payload)) + payload


def frame(data):
    return b"\0" + len(data).to_bytes(4, "big") + data


class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = {p.stem: p.read_text(encoding="utf-8")
                       for p in sorted((ROOT / "modules").glob("*.sgmodule"))}
        cls.bundle = merge(cls.sources.items(), pin=lambda url: url)

    def check_routes(self, name, actions, allowed):
        for source in (self.sources[name], self.bundle):
            hosts = source.split("hostname = %APPEND% ")[1].strip().split(",")
            for action, urls in actions.items():
                for url in urls:
                    self.assertEqual(routes(source, url), [action], url)
                    if url.startswith("https://") and action != "REJECT":
                        self.assertIn(urlsplit(url).hostname, hosts, url)
            for url in allowed:
                self.assertEqual(routes(source, url), [], url)

    def test_amap_startup(self):
        core = "https://m5.amap.com/ws/"
        ads = "https://amap-aos-info-nogw.amap.com:443/ws/aos/alimama/"
        self.check_routes("AMap", {
            "REJECT": ["https://optimus-ads.amap.com/uploadimg/a.gif",
                       "https://optimus-ads.amap.com.w.alikunlun.com/"],
            "reject-dict": [core + "valueadded/alimama/splash_screen/?city=1",
                            core + "shield/dsp/app/startup/init?build=1",
                            ads + "splash_screen_rt", ads + "splash_screen?x=1"],
        }, [core + "mapapi/navigation/auto", core + "shield/search/poi",
            core + "shield/dsp/app/startup/initiate", core + "valueadded/traffic",
            ads + "splash_screen_rtx", "https://apilocate.amap.com/",
            "https://optimus-ads.amap.com.other.org/", "https://m5.amap.com/?url=" + ads + "splash_screen"])

    def test_meituan_startup(self):
        api = "https://wmapi.meituan.com/api/v12/"
        status = "https://www.meituan.com/api/v7/appstatus?"
        img = "https://img.meituan.net/"
        cdn = "https://s3plus.meituan.net/v1/mss_123/"
        self.check_routes("Meituan", {
            "REJECT": ["https://mads.meituan.com/", "https://ad.e.waimai.sankuai.com/"],
            "reject-dict": [api + "openscreen?ad=1", api + "startpicture",
                            "https://mall.meituan.com/api/c/homepage/splash/?x=1",
                            status + "ad", status + "x=1&ad=1&v=12"],
            "meituan-startup": [api + "loadInfo?a=1", "https://wmapi.meituan.com:443/api/v7/loadInfo/"],
            "reject": [img + "bizad/bizad_brandCpt_123.jpg.webp", img + "adunion/a.gif",
                       img + "midas/abc.jpg?x=1", img + "brandCpt/a.png",
                       cdn + "linglong/a-b.mp4?x=1", cdn + "brandcpt-vedio/file.zip",
                       "https://flowplus.meituan.net/v2/abc/linglong/123.jpg"],
        }, [status + "address=1", status + "next=ad", status + "x=1%26ad=1",
            api + "order/submit", api + "pay", api + "loadInfoExtra", api + "startpicture2",
            api + "address/list", "https://mall.meituan.com/api/c/homepage/splashHistory",
            img + "wmerchantpic/shop.jpg", img + "food/a.jpg?next=/bizad/foo.jpg",
            cdn + "menu/abc.mp4", cdn + "waimai-alita/file.zip", "https://mads.meituan.com.example.org/"])

    def test_meituan_response(self):
        url = "https://wmapi.meituan.com/api/v7/loadInfo?test=1"
        def payload(picture):
            return {"code": 0, "data": {"startpicture": picture, "ad": [1], "mk": [1],
                    "id": 9223372036854775807, "text": "42", "nested": {"startpicture": {"ad": [1]}}}}
        cases = []
        for before, after in [({"ad": [1], "mk": [2], "extra": 1}, {"ad": [], "mk": [], "extra": 1}),
                              ({"mk": [{"id": 123}]}, {"mk": []}), ([1, 2], [])]:
            cases.append((url, json.dumps(payload(before)), 200, payload(after)))
        for raw in ("invalid", "{}", '{"code":1,"data":{"startpicture":{"ad":[1]}}}',
                    json.dumps(payload({"ad": [], "unrelated": [1]})), json.dumps(payload(None)),
                    json.dumps(payload({"ad": "unknown"})), json.dumps(payload({"ad": [1], "s": "__bp_mt_number__1"}))):
            cases.append((url, raw, 200, None))
        cases.append((url, json.dumps(payload({"ad": [1]})), 503, None))
        self.run_cases("meituan.js", cases)

    def test_qqmusic_startup(self):
        api = "https://music.y.qq.com/maproxy/"
        img = "https://y.gtimg.cn/music/common/upload/"
        self.check_routes("QQMusic", {
            "REJECT": ["https://" + host + "/" for host in ("ad.tencentmusic.com", "adcdn.tencentmusic.com",
                       "adcdn6.tencentmusic.com", "tmead.y.qq.com", "tmeadbak.y.qq.com", "tmeadcomm.y.qq.com")],
            "reject": [img + "t_splash_info/banner.jpg", img + "targeted_ads/a.jpg",
                       "https://y.gtimg.cn:443/music/common//upload/t_splash_info/video.mp4?x=1",
                       "http://192.0.2.20:80/music/common/upload/t_splash_info/file",
                       api + "getPbCompressAd?x=1"],
        }, [api + "getPbCompressInfo", api + "getPbCompressAdExtra", img + "album/cover.jpg",
            img + "t_splash_info_backup/cover.jpg", "https://u.y.qq.com/cgi-bin/musicu.fcg",
            "https://isure.stream.qqmusic.qq.com/song.m4a", "https://music.y.qq.com/lyric",
            "https://ad.tencentmusic.com.example.org/", "https://y.gtimg.cn/other?q=" + img + "t_splash_info/"])

    def test_baidu_scope(self):
        maps = (ROOT / "modules/BaiduMap.sgmodule").read_text(encoding="utf-8")
        disk = (ROOT / "modules/BaiduNetdisk.sgmodule").read_text(encoding="utf-8")
        for query in ("qt=ads", "a=2&qt=ads&b=3", "b=1&qt=ads"):
            self.assertEqual(routes(maps, MAP + "?" + query), ["reject"])
        for query in ("qt=rgc", "qt=nav", "qt=s", "qt=route&text=qt=ads", "qt=ads2", "next=qt%3Dads"):
            self.assertEqual(routes(maps, MAP + "?" + query), [], query)
        for url in (PAN + "/rest/2.0/pcs/ad?", PAN + "/rest/2.0/pcs/adx?x=1"):
            self.assertEqual(routes(disk, url), ["reject-dict"])
        for url in (CDN + "ts_ad/1.png", CDN + "guanggao/asset"):
            self.assertEqual(routes(disk, url), ["reject"])
        for url in (PAN + "/api/list", PAN + "/api/getconfig", PAN + "/rest/2.0/pcs/add",
                    PAN + "/rest/2.0/pcs/file?method=download", PAN + "/rest/2.0/pcs/file?method=upload",
                    PAN + "/s/abc", CDN + "assets/a.png", "https://sdk.1rtb.net.example.com/"):
            self.assertEqual(routes(disk, url), [], url)
        self.assertEqual(routes(disk, "https://sdk.1rtb.net/"), ["REJECT"])

    def test_map_ad_delivery(self):
        maps = (ROOT / "modules/BaiduMap.sgmodule").read_text(encoding="utf-8")
        for host in ("afd.baidu.com", "afdconf.baidu.com"):
            self.assertEqual(routes(maps, "https://" + host + "/afd/entry?action=query"), ["REJECT"])
        base = "https://dss0.bdstatic.com/path/tam-ogel/"
        for name in ("intro.jpg", "video.mp4?from=1", "assets/image.webp"):
            self.assertEqual(routes(maps, base + name), ["reject"])
        for url in ("https://dss0.bdstatic.com/map/tile.jpg", base + "meta.json",
                    "https://dss0.bdstatic.com/other?q=/tam-ogel/p.jpg",
                    "https://map.baidu.com/tam-ogel/1.jpg", "https://lc.map.baidu.com/",
                    "https://afd.baidu.com.test/", "https://httpdns.baidubce.com/"):
            self.assertEqual(routes(maps, url), [], url)

    def test_splash_routes(self):
        hosts = BILI.split("hostname = %APPEND% ")[1].strip().split(",")
        for host in ("i0.hdslb.com", "i1.hdslb.com", "i2.hdslb.com"):
            self.assertIn(host, hosts)
        for host in ("app.bilibili.com", "app.biliapi.net", "app.biliapi.com"):
            self.assertIn(host, hosts)
            for path in (*SPLASH_PATHS, "resource/peak/download"):
                for port in ("", ":443"):
                    for tail in ("", "?build=1", "/?ts=1"):
                        url = f"https://{host}{port}/x/{path}{tail}"
                        self.assertEqual(routes(BILI, url), ["bili-splash"], url)
        prefix = "https://upos-sz-static.bilivideo.com/ssaxcode/89/jl/"
        img = "https://i0.hdslb.com/bfs/"
        for url in (prefix + "a1234-1-SPLASH.mp4?token=1",
                    "http://192.0.2.8:8000/v1/resource/a1234-1-SPLASH",
                    "https://upos-sz-static.bilivideo.com/ssaxcode/23/ab/cd/123-9-SPLASH.mp4",
                    img + "sycp/creative_img/202608/ad.webp",
                    "https://i1.hdslb.com/bfs/sycp_brand/202612/banner.png@2x.webp",
                    "https://i2.hdslb.com/bfs/sycp/creative_img/asset?format=avif"):
            self.assertEqual(routes(BILI, url), ["reject"], url)
        for url in (prefix + "a1234-1-VIDEO.mp4", prefix + "x-1-SPLASH-extra.mp4",
                    img + "archive/cover.webp", img + "face/avatar.jpg",
                    APP + "/x/v2/index/splash/other", APP + "/x/resource/peak/downloads",
                    APP + "/x/resource/show/tab/v2", APP + "/x/v2/splash/ad/listmore",
                    "https://i2.hdslb.com/bfs/archive/cover.jpg?asset=/bfs/sycp_brand/abc",
                    "https://i1.hdslb.com/bfs/sycp_branding/file.png",
                    APP + "/x/v2/splash/brand/listing", APP + "/x/v2/splash/list/history"):
            self.assertEqual(routes(BILI, url), [], url)

    def test_bili_scope(self):
        self.assertEqual(routes(BILI, WEB + "/x/vip/ads/materials"), ["reject-dict"])
        self.assertIn("binary-body-mode=1", BILI)
        for url in (WEB + "/x/player/wbi/playurl", WEB + "/x/v2/dm/list.so", APP + "/x/v2/account/myinfo",
                    APP + "/x/v2/splash/showcase", APP + "/x/v2/feed/index/other",
                    RPC + "community.service.dm.v1.DM/DmView", RPC + "app.playerunite.v1.Player/PlayViewUnite",
                    "https://app.bilibili.com.test/x/v2/splash/list", "https://example.com/?" + APP + "/x/v2/splash/show"):
            self.assertEqual(routes(BILI, url), [], url)

    def run_cases(self, file, cases, binary=False):
        self.assertTrue(ENGINES)
        script = (ROOT / "js" / file).read_text(encoding="utf-8")
        program = """
        const run = ($request, $response) => {
          const results = [];
          const $done = value => results.push(value);
          %s
          if (results.length !== 1) throw Error("callback count");
          return results[0].body;
        };
        const binary = %s;
        const out = %s.map(([url, input, status]) => {
          const body = binary ? new Uint8Array(input) : input;
          const result = run({url}, {body, status});
          if (result === undefined) return null;
          if (run({url}, {body:result, status}) !== undefined) throw Error("non-idempotent " + url);
          return binary ? Array.from(result) : result;
        });
        (typeof print === 'function' ? print : console.log)(JSON.stringify(out));
        """ % (script, json.dumps(binary), json.dumps([c[:3] for c in cases]))
        for engine in ENGINES:
            output = subprocess.check_output([engine, "-e", program], text=True, timeout=10)
            values = json.loads(output)
            self.assertEqual(len(values), len(cases))
            for (url, _, _, expected), actual in zip(cases, values):
                with self.subTest(engine=engine, url=url):
                    if actual is not None and not binary:
                        actual = json.loads(actual)
                    self.assertEqual(actual, expected)

    def test_splash_responses(self):
        video_id = 9223372036854775806
        metadata = {"keep_ids": [video_id], "splash_request_id": "test", "pull_interval": 900}
        material = {"id": video_id, "begin_time": 1760000000, "end_time": 1900000000,
                    "duration": 5, "enable_pre_download": True, "is_ad": True}
        expired = dict(material, duration=0, begin_time=1, end_time=2, enable_pre_download=False)
        raw = {"code": 0, "message": "OK", "data": dict(metadata, list=[material, None, {"splash_content": material}],
               max_time=5, min_interval=900, forcibly=True, show=[1], preload={"ad": 2}, account={},
               event_list=[1], brand_list=[1], topview_list=[2], ad_list=[3])}
        expected = {"code": 0, "message": "OK", "data": dict(metadata, list=[expired, None, {"splash_content": expired}],
                    max_time=0, min_interval=86400, forcibly=False)}
        cases = [(APP + "/x/" + path + "/?build=1", json.dumps(raw), 200, expected) for path in SPLASH_PATHS]
        url = APP + "/x/v2/splash/list"
        for malformed in ("", "invalid", '{"data":null}', '{"code":-1,"data":{"show":[1]}}',
                          '{"data":{"unrelated":true}}', '{"data":{"list":[null,{"id":42}]}}'):
            cases.append((url, malformed, 200, None))
        cases.append((url, json.dumps(raw), 500, None))
        check = url + "?bluepebble=check"
        self.assertEqual(routes(BILI, check), ["bili-splash"])
        cases.extend([(check, "server body", 200, {"bluepebble": "splash-v3"}),
                      (url + "?next=bluepebble=check", json.dumps(raw), 200, expected)])
        peak = "https://app.biliapi.net:443/x/resource/peak/download?build=1"
        other = [{"type": "skin", "list": [material]}, {"type": "egg", "list": [1]}, None]
        def resources(items):
            return {"data": {"resource": [*other, {"type": "brand_splash", "list": items, "id": video_id}]}}
        cases.append((peak, json.dumps(resources([material])), 200, resources([])))
        cases.append((peak, json.dumps({"data": {"resource": other}}), 200, None))
        self.run_cases("bilibili.js", cases)

    def test_splash_large_list(self):
        self.assertRegex(BILI, r"bili-splash = .*max-size=8388608,")
        program = """
        const $request = {url:"https://app.bilibili.com/x/v2/splash/list?build=123"};
        const ad = {duration:5, enable_pre_download:true, id:"ID", url:"x".repeat(8192)};
        const input = JSON.stringify({code:0, data:{list:Array(600).fill(ad)}})
          .replace(/"ID"/g, "9223372036854775806");
        const $response = {body:input, status:200};
        let calls = 0;
        const $done = ({body}) => {
          calls++;
          if (!body || body.split("9223372036854775806").length !== 601) throw Error("lost ids");
          const list = JSON.parse(body).data.list;
          if (list.length !== 600 || list.some(a => a.duration || a.enable_pre_download)) throw Error("active ad");
        };
        %s
        if (calls !== 1) throw Error("callback count");
        """ % (ROOT / "js/bilibili.js").read_text(encoding="utf-8")
        for engine in ENGINES:
            subprocess.check_call([engine, "-e", program], timeout=10)

    def test_bili_json(self):
        cases = []

        def case(url, route, raw, expected=None, status=200):
            self.assertEqual(routes(BILI, url), ["bili-" + route], url)
            cases.append((url, raw if isinstance(raw, str) else json.dumps(raw), status, expected))

        video = {"card_goto": "av", "aid": 9223372036854775806, "ad_info": {"tag": 1}, "title": "广告研究"}
        ad = {"card_type": "cm_v2", "card_goto": "ad_av"}
        feed = APP + "/x/v2/feed/index"
        case(feed, "app", {"data": {"items": [ad, video, {"banner_item": [{"type": "ad"}]},
             {"banner_item": [video, {"type": "ad_inline"}]}], "cursor": "next"}},
             {"data": {"items": [video, {"banner_item": [video]}], "cursor": "next"}})
        case(feed + "/story", "app", {"data": {"items": [{"card_goto": "vertical_ad_av"}, video]}},
             {"data": {"items": [video]}})
        case(APP + "/x/v2/search/square", "app", {"data": [video, {"is_ad": True}]}, {"data": [video]})
        case(WEB + "/x/web-interface/wbi/index/top/feed/rcmd", "web",
             {"data": {"item": [video, {"goto": "ad"}]}}, {"data": {"item": [video]}})
        case(WEB + "/x/v2/reply/wbi/main", "web", {"data": {"cm": {}, "replies": [{"text": "广告"}]}},
             {"data": {"replies": [{"text": "广告"}]}})
        case("https://api.vc.bilibili.com/dynamic_svr/v1/dynamic_svr/dynamic_new", "dynamic",
             {"data": {"cards": [video, {"type": "DYNAMIC_TYPE_AD"}]}}, {"data": {"cards": [video]}})
        case("https://api.live.bilibili.com/xlive/app-room/v1/index/getInfoByRoom", "live",
             {"data": {"activity_banner_info": {}, "room_id": 42}}, {"data": {"room_id": 42}})
        for data in ("", "{bad json", {"code": -1, "data": [ad]}, {"data": [video]}, {"unknown": [ad]}):
            case(feed, "app", data)
        case(feed, "app", {"data": [ad]}, status=403)
        self.run_cases("bilibili.js", cases)

    def test_bili_grpc(self):
        cases = []
        keep = field(91, 2**63 + 1) + field(47, b"unknown")
        content = field(1, 1) + field(2, b"x" * 150)

        def case(method, raw, expected):
            url = RPC + method
            self.assertEqual(routes(BILI, url), ["header", "bili-grpc"])
            cases.append((url, list(frame(raw)), 200, list(frame(expected))))

        case("app.viewunite.v1.View/View", keep + field(7, b"ad"), keep)
        def introduction(cards):
            return field(5, field(1, field(2, field(2, field(22, cards)))))

        case("app.viewunite.v1.View/View",
             introduction(field(1, field(6, b"cm")) + field(1, content)) + keep,
             introduction(field(1, content)) + keep)
        case("app.view.v1.View/View", keep + field(30, b"ad") + field(10, field(28, b"ad")), keep)
        case("main.community.reply.v1.Reply/MainList", keep + field(11, b"ad"), keep)
        for method, key, ad_type in (("app.viewunite.v1.View/RelatesFeed", 1, 6),
                                     ("app.view.v1.View/RelatesFeed", 1, 28),
                                     ("polymer.app.search.v1.Search/SearchAll", 4, 25)):
            normal = keep + field(key, content)
            case(method, normal + field(key, field(ad_type, b"ad")), normal)
        for method in ("DynVideo", "DynAll"):
            case("app.dynamic.v2.Dynamic/" + method,
                 field(1, field(1, field(1, 15)) + field(1, content)) + keep,
                 field(1, field(1, content)) + keep)
        for body in (frame(keep), b"\x01" + frame(keep)[1:], frame(keep)[:-1],
                     frame(field(7, b"ad") + b"\x80"), frame(b"\x0a\xff\x01"), frame(keep) * 2):
            cases.append((RPC + "app.viewunite.v1.View/View", list(body), 200, None))
        self.run_cases("bilibili-grpc.js", cases, binary=True)
