# 译小窗 0.3.0 第三方说明

Windows 测试版。Windows x64，Python 3.13.9。依赖版本见 requirements.lock，发行目录的 _internal/licenses 含许可文本。

- [Argos Translate 1.11.0](https://pypi.org/project/argostranslate/1.11.0/) · MIT，Copyright (c) 2020 Argos Open Technologies, LLC。使用 package.py、tokenizer.py 及其 settings、networking、utils 依赖，参考 translate.py 的 apply_packaged_translation 编写本机分句及推理适配。未调用其在线服务或自动下载分句器。
- [CTranslate2](https://github.com/OpenNMT/CTranslate2) 4.9.3 · MIT，[SentencePiece](https://github.com/google/sentencepiece) 0.2.3 · Apache-2.0。CPU 推理。NumPy、HTTPX 等声明见 licenses。
- [Qt、PySide6 Essentials、Shiboken6](https://www.qt.io/licensing/open-source-lgpl-obligations) 6.9.2 · LGPLv3，动态链接，允许替换库及为调试其修改进行逆向工程。对应源码 [Qt](https://download.qt.io/archive/qt/6.9/6.9.2/single/) 与 [Qt for Python](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.9.2-src/)。Python 许可见 Python.txt。
- PyInstaller 6.22.3 采用 GPL 及引导程序分发例外，Inno Setup 7.1.1 用于构建。正式公开分发前仍需复核二进制运行库、源码提供与安装器许可。

## Argos 语言包

[官方索引](https://github.com/argosopentech/argospm-index/blob/main/index.json) 的四个 HTTPS 地址与本地 SHA-256 指纹见 models.json。指纹由此次下载计算，未获得官方签名。安装包仅内置中英双向 1.9 离线包的推理文件，模型权重未作修改，省略 Stanza 目录，保留 README.md 和来源、许可标注。仅安装推理文件和原说明，不加载 Stanza 权重。
中英双向 1.9 原始 OPUS 模型标注 CC BY 4.0，Jörg Tiedemann、Santhosh Thottingal，OPUS-MT — Building open translation services for the World，EAMT 2020。[许可](https://creativecommons.org/licenses/by/4.0/)。
英日、英韩 1.1 的 README 列出 OPUS、Wiktionary、Wiktextract 等来源，未列统一再分发许可。原文分别保留于各包 README.md 与工程 docs 文件夹，未重新分发英日、英韩模型。

## 调研过的源码快照

以下均为 GitHub 仓库，除上述 Argos 组件外没有复制代码或 UI。

| 仓库 | commit | 许可或处理 |
|---|---|---|
| argosopentech/argos-translate | 5d65831325b9a7971431e532d2e8c98e0c577090 | MIT/CC0，运行采用 PyPI 版本 |
| eleksbai/translate-gadget | cb4cdcd8bbfb438763538a0a82d1be75b9791b8d | MIT |
| nidhaloff/deep-translator | fa67ada6c5d17617628fb13447de5457a5158dc6 | 此快照 LICENSE 为 Apache 2.0 |
| thedaviddelta/lingva-translate | 0190ea5da9fbccba51e82184ca855c4ef5728fc7 | AGPLv3 |
| KDE/crow-translate | cbef4b1e1f94b8ab1245d589b13d324431682746 | 按文件许可，含 GPL，未采用 |
| LibreTranslate/LibreTranslate | 9ea7a9939fc60d329465ca49f7870123f0cc57d0 | AGPLv3 |
