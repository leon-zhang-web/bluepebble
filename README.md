# Blue Pebble

[使用说明与独立订阅](modules/README.md) · [构建记录](https://github.com/leon-zhang-web/bluepebble/actions/workflows/build.yml) · [更新记录](https://github.com/leon-zhang-web/bluepebble/commits/main/)

## 全量订阅

在「配置 → 模块」中添加并启用以下远程地址。当前收录 7 个模块，覆盖 B 站、知乎去广告，以及高德地图、百度地图、美团、QQ 音乐、百度网盘的开屏去广告。新增模块会随合集一起更新，无需逐个导入。

```text
https://raw.githubusercontent.com/leon-zhang-web/bluepebble/main/all.sgmodule
```

首次使用请按[安装说明](modules/README.md)配置 HTTPS 解密。在支持模块自动更新的版本中，开启模块的后台更新，或定期手动更新。全量订阅会一起启用所有收录的规则，新版本可能扩大解密域名范围。希望逐项控制时，请选择独立订阅。请勿同时启用合集和已收录的独立模块。

## 维护

每个应用在 `modules/` 下维护一个独立的 `.sgmodule` 文件。添加脚本到 `js/`、测试到 `tests/`，并在[模块目录](modules/README.md)登记独立订阅地址。所有顶层 `modules/*.sgmodule` 自动收录。

合并请求只检查构建与测试。推送到 `main` 或在该分支手动运行 [Build collection](.github/workflows/build.yml) 后，检查全部通过才会更新 `all.sgmodule`。内容未变化时不产生提交。合集中的脚本链接固定到对应文件最后一次变更的提交，独立订阅继续使用 `main`。请勿手动编辑生成文件。

### 本地验证

需要 Git 完整历史、Python 3 和 Node.js。macOS 上如果有 JavaScriptCore，也会同时验证该引擎。新增或修改的 JS 文件需先在本地提交，以便生成带提交号的链接。

```sh
python3 -B scripts/build.py
python3 -B -m unittest discover -s tests -v
python3 -B scripts/build.py --check
```

生成器按源文件名字典序合并，分区内保留原顺序。相同规则只保留第一次出现的位置。`[MITM]` 只接受追加的主机名列表，按域名去重。

遇到不支持的分区、相同网络条件指向不同策略、相同重写模式对应不同动作、同名脚本或相同触发条件的脚本定义冲突时，构建会报错。不同正则也可能匹配同一请求，新增规则时应补充分流和误拦测试。
