# LunaTranslator 的 WebVTT 字幕翻译

2026-12-19 修复了 WebVTT 文件翻译时的字幕错位问题。改动仅涉及 `.vtt` 文件的读取和写回。

翻译 `sample.vtt` 时，程序把译文写到同目录的 `luna_sample.vtt`。每条字幕的多行正文一起翻译，编号、时间和显示设置原样保留。文件头、UTF-8 BOM、换行符以及 `NOTE`、`STYLE`、`REGION` 块也保持不变。

## 复现与验证

下面这条字幕有一个标识符 `intro`。旧版每三行取第二行，读到的是带 `align:start` 的时间行。修复后，程序只把 `first` 和 `second` 两行作为一条字幕送去翻译。

```vtt
WEBVTT

intro
00:00.000 --> 00:02.000 align:start
first
second
```

在仓库根目录用 Python 3 运行[回归测试](tests/test_parsevtt.py)。

```sh
python -I -B -S -X utf8 tests/test_parsevtt.py -v
```

9 项测试均通过。测试用合成字幕和模拟译文逐字节核对输出，无需启动应用或连接翻译服务。

WebVTT 用空行分隔字幕。写回时，如果译文仍有空行或行数与原文不同，程序会保留整条原文，继续处理下一条。

本次修复基于 [HIllya51/LunaTranslator 的 `1cafa7b`](https://github.com/HIllya51/LunaTranslator/commit/1cafa7beee2548a8ad82ff26151bab092378fc88)。原项目由 HIllya51 和项目贡献者维护，沿用 [GPLv3 许可](LICENSE)。
