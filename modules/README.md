# 模块目录

## 全量订阅

在 Shadowrocket 的「配置 → 模块」中添加并启用以下远程模块。无需替换现有主配置。切换到合集时请停用已收录的独立模块。

```text
https://raw.githubusercontent.com/leon-zhang-web/bluepebble/main/all.sgmodule
```

- 首次使用按下方说明配置 HTTPS 解密。核对[合集](../all.sgmodule)末尾的主机名列表以及其他已启用的模块。
- 支持自动更新的客户端可在「设置 → 模块」中开启自动后台更新。若未开启或后台刷新受限，可在模块列表手动更新合集。
- 新模块会随合集更新一同启用，可能新增需要解密的主机名。合集只有一个开关，需要逐项选择时请使用下方的独立订阅。
- 以下各项均已收录，无需重复安装。

## 独立订阅

| 模块 | 下载 | 源码 | 需要 HTTPS 解密 |
| --- | --- | --- | --- |
| 知乎去广告 | [订阅地址](https://raw.githubusercontent.com/leon-zhang-web/bluepebble/main/modules/ZhihuBlock.sgmodule) | [规则](ZhihuBlock.sgmodule) · [脚本](../js/zhihu.js) | 是 |
| B 站去广告 | [订阅地址](https://raw.githubusercontent.com/leon-zhang-web/bluepebble/main/modules/Bilibili.sgmodule) | [规则](Bilibili.sgmodule) · [JSON](../js/bilibili.js) · [gRPC](../js/bilibili-grpc.js) | 是，gRPC 还需要 HTTP/2 解密 |
| 百度地图开屏 | [订阅地址](https://raw.githubusercontent.com/leon-zhang-web/bluepebble/main/modules/BaiduMap.sgmodule) | [规则](BaiduMap.sgmodule) | 是 |
| 百度网盘开屏 | [订阅地址](https://raw.githubusercontent.com/leon-zhang-web/bluepebble/main/modules/BaiduNetdisk.sgmodule) | [规则](BaiduNetdisk.sgmodule) | 是，域名规则可独立生效 |
| 高德地图开屏 | [订阅地址](https://raw.githubusercontent.com/leon-zhang-web/bluepebble/main/modules/AMap.sgmodule) | [规则](AMap.sgmodule) | 是，域名规则可独立生效 |
| 美团开屏 | [订阅地址](https://raw.githubusercontent.com/leon-zhang-web/bluepebble/main/modules/Meituan.sgmodule) | [规则](Meituan.sgmodule) · [脚本](../js/meituan.js) | 是，域名规则可独立生效 |
| QQ 音乐开屏 | [订阅地址](https://raw.githubusercontent.com/leon-zhang-web/bluepebble/main/modules/QQMusic.sgmodule) | [规则](QQMusic.sgmodule) | 是，域名规则可独立生效 |

## 安装与验证

在「配置 → 模块」中添加合集或所需的独立订阅。在当前配置中启用 HTTPS 解密，核对模块末尾的主机名，并使用自己在本机生成并信任的证书。B 站的 gRPC 过滤还需要客户端支持并启用 [HTTP/2 解密](https://lowertop.github.io/Shadowrocket/)。更新后重新连接并彻底退出目标应用再启动。已有的本地开屏缓存可能要等待应用重新拉取才会消失。

自动化测试使用[合成样本](../tests/test_apps.py)，结果仍需在实际设备上验证。遇到问题时可停用合集，分别启用独立模块定位原因。

### 更新后仍有开屏广告

1. 确认启用的是本页的订阅地址。旧账号的合集不会同步本仓库。手动更新模块，查看模块内容中是否已有 `tam-ogel` 和 `bili-splash` 两个标记。
2. 检查 Shadowrocket 的全局路由是否为「配置」，并核对当前配置的 HTTPS 解密与证书信任状态。[使用手册](https://lowertop.github.io/Shadowrocket/)说明了重写拒绝策略在其他路由模式下的限制。
3. 重新连接，彻底关闭应用后再打开。如果仍有广告，请仅反馈应用版本、是否有跳过按钮以及连接记录中的域名和命中情况。无需提供位置、查询参数、账号或完整抓包。本地缓存的素材不一定触发网络请求。

### B 站

**手机自检**　更新模块并重新连接后，在 Safari 打开[开屏脚本自检](https://app.bilibili.com/x/v2/splash/list?bluepebble=check)。这会向 B 站请求一次开屏接口。仅该自检地址会用内置样例测试脚本，成功时页面显示 `{"bluepebble":"splash-v3"}`。脚本不读取账号信息或上传诊断结果。

- 看到 `splash-v3` 说明这次 Safari 请求命中了新版脚本。再从后台划掉 B 站，联网启动，让应用刷新清单，稍后再次冷启动。Safari 的结果无法证明 App 的请求也走了相同路径。
- 没看到标记时，检查模块中是否包含 `bili-splash`、是否启用 HTTPS 解密、脚本能否下载，以及有无其他模块同时处理开屏。不要发送页面原文。
- 若断开 Wi-Fi 和蜂窝网络后仍可冷启动播放商业广告，说明本地已有可展示的素材。网络规则无法直接删除 App 内的文件。可以只清理 B 站的普通缓存，保留离线视频。恢复联网后如仍有广告，请反馈 B 站版本和连接记录中是否出现 `/x/v2/splash/` 或 `/x/v2/index/splash`。

开屏规则保留原清单 ID 和刷新周期，让已有展示时段过期，关闭预下载并移除展示、活动和预加载字段。覆盖 `/x/v2/index/splash` 及 `/x/v2/splash/` 下的普通、品牌、活动、广告和 TopView 接口。通用启动资源 `/x/resource/peak/download` 仅清空 `brand_splash` 列表。部分节日启动画面也会被过滤。

开屏脚本的响应上限为 8 MiB。素材规则在 `upos-sz-static.bilivideo.com` 和直连资源路径按开屏视频文件名匹配，在 `i0.hdslb.com`、`i1.hdslb.com`、`i2.hdslb.com` 按广告创意和品牌目录匹配。后两个图片域名新增到 HTTPS 解密范围，普通头像和封面不在拦截路径内。

参考[开屏时段处理](https://github.com/May-3/adblock-rules/blob/main/scripts/bilibili-splash.js)、[开屏请求与图片域名](https://github.com/UserC23/bilibili-ads-loon)、[预加载资源](https://github.com/beckyeeky/bilibili-cleaner-loon/blob/main/bilibili_cleaner.js)和[开屏响应样例](https://github.com/pskdje/bilibili-API-collect/blob/main/docs/APP_widget/splash.md)。

过滤首页、短视频、搜索、动态、视频相关推荐、评论和直播间中有明确标记的广告。按接口处理 JSON 和 gRPC，保留普通视频、弹幕与播放地址。仅对列出的 gRPC 请求协商未压缩响应，遇到压缩帧、多帧、异常数据或不支持的结构时原样放行。这些接口的响应上限为 4 MiB。视频内嵌推广无法通过这些规则过滤。

接口参考 [Biliverse 的响应处理](https://github.com/Biliverse/ADBlock/blob/main/src/process/Response.mjs) 和 [Protobuf 定义](https://github.com/Biliverse/protobuf)。

### 高德地图

拦截 `optimus-ads.amap.com` 及其已知 CDN 别名。解密 `m5.amap.com` 和 `amap-aos-info-nogw.amap.com`，匹配开屏清单、实时投放及广告启动配置。保留其他增值服务、定位和导航接口。更新后可检查地点搜索和路线规划。

参考[原项目的开屏规则](https://github.com/deezertidal/shadowrocket-rules/blob/main/modules/AdBlock.module)和 [fmz200 的高德规则](https://github.com/fmz200/wool_scripts/blob/main/Shadowrocket/module/split/partG/AutoNavi.srmodule)。

### 美团

覆盖美团及外卖。过滤商城开屏、外卖启动图片、带独立 `ad` 参数的 `appstatus` 请求和品牌广告素材。对混合启动接口 `loadInfo`，脚本只清空 `data.startpicture` 下的 `ad`、`mk` 数组或直接返回的开屏数组。响应上限 2 MiB，异常或未知结构原样放行。

解密 `mall.meituan.com`、`www.meituan.com`、`wmapi.meituan.com`、`img.meituan.net`、`s3plus.meituan.net` 和 `flowplus.meituan.net`。同一主机上的其他 HTTPS 请求也在解密范围内。共享广告域名和素材规则可能影响其他美团系应用。更新后可检查门店、商品图、购物车和订单列表。

参考 [fmz200 的美团和外卖规则](https://github.com/fmz200/wool_scripts/blob/main/Shadowrocket/module/split/partM/Meituan-MeituanWaimai.srmodule)、[商城开屏接口](https://github.com/osuphi/shadowrocket-startup-ads/blob/main/StartupAds.module)、[美团主站参数](https://github.com/ihxperfect/loon-plugin/blob/main/startingad.plugin)和 [blackmatrix7 的启动响应字段](https://github.com/blackmatrix7/ios_rule_script/blob/master/script/startup/startup.js)。

### QQ 音乐

过滤腾讯音乐广告域名，解密 `y.gtimg.cn` 和 `music.y.qq.com`，按目录和接口匹配开屏素材与广告配置。对直连 IP 仅匹配明文 HTTP 的开屏素材路径。共享广告服务也可能影响其他腾讯音乐应用。更新后可检查搜索、封面、播放、歌词和切歌。

参考 [fmz200 的 QQ 音乐规则](https://github.com/fmz200/wool_scripts/blob/main/Shadowrocket/module/split/partQ/QQMusic.srmodule)和[原项目的素材路径](https://github.com/deezertidal/shadowrocket-rules/blob/main/modules/AdBlock.module)。

### 百度地图

拦截 `newclient.map.baidu.com` 上的 `qt=ads` 请求，并解密 `dss0.bdstatic.com`，匹配 `tam-ogel` 路径下的图片和视频。另有两条百度共享广告域名规则，`afd.baidu.com` 和 `afdconf.baidu.com`。这些规则也可能影响地图横幅及其他百度应用的广告。未拦截整个地图、定位或 DNS 服务。参考 [app2smile 的地图模块](https://github.com/app2smile/rules/blob/master/module/baidumap.sgmodule)和 [fmz200 的地图规则](https://github.com/fmz200/wool_scripts/blob/main/Shadowrocket/module/split/partB/BaiduMaps.srmodule)。

### 百度网盘

拦截网盘的广告下发和素材路径，避免拦截整个文件服务域名。另有两条共享广告 SDK 域名规则，`sdk.1rtb.net` 和 `sdklog.zhangyuyidong.cn`。启用后，其他使用这两个域名的应用也可能受影响。未匹配文件列表、分享、上传和下载接口。参考 [原项目通用规则](https://github.com/deezertidal/shadowrocket-rules/blob/main/modules/AdBlock.module) 与 [网盘广告域名记录](https://github.com/Liu-rz/loon-plugin/blob/main/BaiduNetdisk.plugin)。

## 知乎去广告

在 Shadowrocket 的「配置 → 模块」中添加以下远程模块。已有其他知乎去广告模块时，先停用旧模块，避免同一请求被多次改写。

```text
https://raw.githubusercontent.com/leon-zhang-web/bluepebble/main/modules/ZhihuBlock.sgmodule
```

1. 启用模块，检查当前配置的 HTTPS 解密范围。本模块追加 `api.zhihu.com`、`www.zhihu.com`、`web-render.zhihu.com`、`page-info.zhihu.com`、`zhuanlan.zhihu.com`。其他模块可能追加更多主机。
2. 在当前配置中启用 HTTPS 解密（MITM），使用自己在本机生成并信任的证书。未解密时，模块无法识别 HTTPS 路径或过滤响应内容。
3. 重新连接并重启知乎。刷新推荐、热榜和搜索结果，检查回答翻页、视频播放及评论回复。遇到异常时，停用本模块后重新连接对照。

### 过滤范围

- 直接拦截已知的开屏、浮层、横幅、品牌问题卡和评论广告请求。
- 按结构化广告标记过滤推荐、关注、热榜、搜索、回答、文章和评论中的广告。响应脚本不记录正文、不发送数据，不处理个人账号接口。
- 响应处理上限为 4 MiB。缓存广告、无标记软文、嵌入图片或视频的推广，以及尚未适配的接口可能仍会显示。

[测试](../tests/test_zhihu.py)使用合成数据，覆盖路径匹配、长数字 ID、正常内容保留和异常放行，不能替代客户端实测。反馈漏拦或误拦时，请提供客户端版本、页面和去掉查询参数的请求路径。请勿提交 Cookie、令牌、完整抓包或个人内容。

### 来源

本模块从[此前的独立重构](https://github.com/luoquanquan/shadowrocket-rules/commit/7e28c07eca14d7322144e31ca8321f6350e757fe)迁入。参考了 [deezertidal 的项目结构](https://github.com/deezertidal/shadowrocket-rules)、[哲也的接口路径](https://github.com/blackmatrix7/ios_rule_script/blob/master/script/zheye/zheye.sgmodule)与 [app2smile 的响应字段示例](https://github.com/app2smile/rules/blob/master/js/zhihu.js)。运行时使用本仓库的脚本。
