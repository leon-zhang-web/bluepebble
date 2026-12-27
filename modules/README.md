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

## 安装与验证

在「配置 → 模块」中添加合集或所需的独立订阅。在当前配置中启用 HTTPS 解密，核对模块末尾的主机名，并使用自己在本机生成并信任的证书。B 站的 gRPC 过滤还需要客户端支持并启用 [HTTP/2 解密](https://lowertop.github.io/Shadowrocket/)。更新后重新连接并彻底退出目标应用再启动。已有的本地开屏缓存可能要等待应用重新拉取才会消失。

以下三个模块使用[合成样本测试](../tests/test_apps.py)，尚未经过 iOS 真机验证。遇到问题时可停用合集，分别启用独立模块定位原因。

### B 站

拦截开屏展示与广告素材请求，清理开屏预加载。过滤首页、短视频、搜索、动态、视频相关推荐、评论和直播间中有明确标记的广告。按接口处理 JSON 和 gRPC，保留普通视频、弹幕与播放地址。仅对列出的 gRPC 请求协商未压缩响应，遇到压缩帧、多帧、异常数据或不支持的结构时原样放行。响应上限 4 MiB。视频内嵌推广无法通过这些规则过滤。

接口参考 [Biliverse 的响应处理](https://github.com/Biliverse/ADBlock/blob/main/src/process/Response.mjs) 和 [Protobuf 定义](https://github.com/Biliverse/protobuf)。

### 百度地图

仅拦截 `newclient.map.baidu.com/client/phpui2/` 的 `qt=ads` 请求。该接口也可能下发横幅，拦截后可能一并消失。保留检索、定位、路线规划与导航请求。接口参考 [app2smile 的地图模块](https://github.com/app2smile/rules/blob/master/module/baidumap.sgmodule)。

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
