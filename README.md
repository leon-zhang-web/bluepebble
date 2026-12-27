# Blue Pebble

[使用说明与订阅地址](modules/README.md) · [更新记录](https://github.com/luoquanquan/bluepebble/commits/main/)

## 本地检查

安装 Python 3 和 Node.js 后，在仓库根目录运行以下命令。macOS 上如果有 JavaScriptCore，也会同时验证该引擎。

```sh
python3 -B -m unittest discover -s tests -v
```

每个模块独立维护。新增模块时，将入口放在 `modules/`，脚本放在 `js/`，测试放在 `tests/`，并在[使用说明](modules/README.md)中列出订阅地址和适用范围。
