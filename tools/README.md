# 工具说明

## fix_font_width.py 字宽修正（参考脚本）

松果字体 App 1.1.3 起，下载/本地导入的字体在应用前由 App 自动转换字宽
和苹方双槽位，不再需要手动处理字体文件。本脚本保留作离线参考，
逻辑与 App 内 `FontConverter` 一致：

- 中文分太开：按字形实际宽度收紧中文（及假名/韩文/全角）字距。
- 英文数字贴一块：按字形宽度放宽英文/数字字距，数字保持等宽。

用法：

```bash
pip install fonttools
# 成对处理（主字体 + 苹方 TTC），原地覆盖；-SFUI 文件自动补零等长
python3 fix_font_width.py 字体名-SFUI.ttf 字体名-PingFangUI.ttc
# 只处理单个文件
python3 fix_font_width.py 字体.ttf
```

处理前请先备份原文件。
