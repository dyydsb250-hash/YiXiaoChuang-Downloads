# 译小窗

在桌面小窗里输入或粘贴原文，停顿半秒，下方就会显示译文。支持调整大小、置顶、切换皮肤和离线翻译。

**[下载 Windows x64 安装包 · v0.2.0 Beta · 69 MB](https://github.com/dyydsb250-hash/YiXiaoChuang-Downloads/releases/download/v0.2.0-beta/YiXiaoChuang-Setup-x64.exe)**　｜　[版本说明](https://github.com/dyydsb250-hash/YiXiaoChuang-Downloads/releases/tag/v0.2.0-beta)　｜　[反馈问题](https://github.com/dyydsb250-hash/YiXiaoChuang-Downloads/issues)

适用于 Windows 10 / 11 x64，无需安装 Python、注册账号或填写 API Key。此测试版未签名，Windows 可能提示未知发布者。请核对 [SHA-256](SHA256SUMS.txt)。GitHub 自动生成的 Source code 压缩包只含下载页资料，请选择 **YiXiaoChuang-Setup-x64.exe**。

## 第一次翻译

1. 双击安装包，安装后从开始菜单打开「译小窗」。
2. 首次启动会打开「引擎」。联网下载所需的语言包，等按钮显示「已安装」。要将英文翻成中文，只需下载 **英语 → 简体中文**。
3. 在「翻译」中选择目标语言，保存并应用。试着输入 `The train arrives at six.`。下载完成后，对应方向可断网使用。

| 离线翻译方向 | 下载大小 |
|---|---:|
| 英语 → 简体中文 | 70.7 MB |
| 简体中文 → 英语 | 74.5 MB |
| 英语 → 日语 | 120.5 MB |
| 英语 → 韩语 | 120.8 MB |

中英互译需要两个方向的包。把原文和目标语言分别设为英语和简体中文，再开启「双向翻译」。自动识别遇到混排或短句可能出错，可手动选择原文语言。机器翻译可能误译，请核对重要内容。

## 六款皮肤

| 浮光 | 云朵 | 月影 |
|:---:|:---:|:---:|
| ![浮光](images/1.png) | ![云朵](images/2.png) | ![月影](images/3.png) |
| **青柚** | **信笺** | **无界** |
| ![青柚](images/4.png) | ![信笺](images/5.png) | ![无界](images/6.png) |

鼠标移到气泡右侧，点击齿轮进入设置。拖动内边距移动窗口，拖动边缘调整大小。按 **Ctrl + Enter** 立即翻译，按 **Ctrl + Alt + Y** 显示或隐藏小窗。快捷键冲突时可用托盘菜单打开设置。

## 隐私与许可

默认仅离线，原文在本机处理。手动下载语言包时访问 Argos 模型站点。可关闭或清空内存缓存。

若主动开启 MyMemory，符合条件的原文会发送给该服务，服务商可能长期保存并与合作方共享。匿名额度为每天 5,000 字符，每次限单段 500 字节。请勿在线提交敏感内容。[服务条款](https://mymemory.translated.net/terms-and-conditions) · [使用限制](https://mymemory.translated.net/doc/usagelimits.php)

[第三方组件与对应源码](NOTICES.md) · [反馈时请移除私人文本和本机路径](https://github.com/dyydsb250-hash/YiXiaoChuang-Downloads/issues)
