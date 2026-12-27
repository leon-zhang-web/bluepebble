# 模块目录

## 全量订阅

在 Shadowrocket 的「配置 → 模块」中添加并启用以下远程模块。无需替换现有主配置。已经单独订阅知乎的用户，切换到合集时请停用原模块。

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
