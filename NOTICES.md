# 译小窗 · 第三方组件

许可全文位于安装目录的 `_internal/licenses`，其余说明见 `_internal/THIRD_PARTY_NOTICES.md`。本仓库提供应用下载、使用说明和第三方许可资料。

- Qt、PySide6 Essentials 和 Shiboken6 6.9.2 使用 LGPLv3，动态链接。可以用兼容版本替换库并为调试其修改进行逆向工程。对应源码与构建说明可从 [Qt 6.9.2](https://download.qt.io/archive/qt/6.9/6.9.2/single/qt-everywhere-src-6.9.2.tar.xz) 和 [Qt for Python 6.9.2](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.9.2-src/pyside-setup-everywhere-src-6.9.2.tar.xz) 获取。[LGPLv3](https://www.gnu.org/licenses/lgpl-3.0.html) · [GPLv3](https://www.gnu.org/licenses/gpl-3.0.html)
- [Argos Translate 1.11.0](https://pypi.org/project/argostranslate/1.11.0/) 包管理和分词组件，MIT，Copyright (c) 2020 Argos Open Technologies, LLC。[CTranslate2 4.9.3](https://github.com/OpenNMT/CTranslate2/tree/v4.9.3) 使用 MIT，[SentencePiece 0.2.3](https://github.com/google/sentencepiece/tree/v0.2.3) 使用 Apache-2.0。
- 英译日和英译韩离线包由用户按需从 [Argos 官方索引](https://github.com/argosopentech/argospm-index) 所列站点下载。中英双向包的原始 OPUS 模型标注 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，Jörg Tiedemann 和 Santhosh Thottingal，OPUS-MT — Building open translation services for the World，EAMT 2020。英日、英韩模型来源详见各包的 README.md。本版内置中英双向推理文件，省略 Stanza 文件，模型权重未修改。
- 使用 Python 3.13.9、PyInstaller 6.22.3 和 [Inno Setup 7.1.1](https://jrsoftware.org/isinfo.php)。