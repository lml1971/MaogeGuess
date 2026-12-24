# 茂哥盲猜 · 直播源盲猜扫描器

<div align="center">

**一条能播的链接 → 盲猜同服务器上的其它频道 → 真实验活 → 导出 TXT / M3U**

Windows x64 图形版单文件工具，无需安装 Python。

[下载最新版](https://github.com/lml1971/MaogeGuess/releases) · [茂哥TV 测速工具](https://github.com/lml1971/MaogeTV-SpeedTool) · [问题反馈](https://github.com/lml1971/MaogeGuess/issues)

</div>

---

## 这是什么

很多时候手里只有一条台（比如 `CCTV-1`）能播，但同一个 CDN 上其实还有一堆同套路的频道。这个工具做的事情很土但有效：**跟着 302 找到真实源址，把里面的频道标识换成别的频道，挨个试一遍，能出图的留下**，最后导成 TVBox 能直接吃的 txt / m3u。

## 功能

- **单条或批量导入**：粘贴、拖 txt / m3u、`url$备注` 写法都认
- **真实源址优先**：先跟随 302 / 重定向拿到真实地址，再推断模板，避免在跳转地址上白猜
- **多种写法通吃**：频道名、`1005_1` 数字 ID、`/hls/1/index.m3u8` 等常见模板
- **多服务器并行**：自动识别同一套 CDN 下的多台服务器，一起盲猜
- **真实验活**：检查 m3u8 清单并下载分片，不拿空清单充数；失效项可复查
- **OCR 台标识别**：显示为「频道 N」的未知频道，抓一帧读台标，自动改回真实频道名（如 `CCTV-1 综合`）
- **一键导出**：同名的 txt + m3u 两份，可直接给 TVBox 类壳子用；另可导出 CSV 报表（含探测地址 / 真实地址 / 重定向标记）
- **看得见的过程**：进度条、速度、剩余时间、可用数量统计，随时可停
- **在线更新**：点「检测更新」查新版本，程序内加速下载并重启安装，不展示下载地址
- **窗口自适应**：按屏幕大小自动定尺寸，可手动拖拽缩放；标题旁「欢迎使用茂哥影视」点击直达

## 使用

1. 到 [Releases](https://github.com/lml1971/MaogeGuess/releases) 下载 `MaogeGuess.exe`，双击运行（单文件，无需安装）
2. 在「节目源」里粘贴一条或多条**确认能播**的 m3u8 链接（也可以导入 txt / m3u 文件）
3. 按需调并发、超时；「下载分片校验」更准，「扩展写法」候选更多；OCR 默认识别 20 条未知频道
4. 点「开始扫描」，等进度跑完
5. 点「导出 TXT + M3U」，把导出的文件丢给 TVBox 类壳子的直播源

命令行也能用：

```bash
MaogeGuess.exe "https://example.com/live/G_CCTV-1-HQ.m3u8" -o out
MaogeGuess.exe -f 节目源.txt -t 10 --extended
```

## 从源码构建

```bash
python -m pip install -r requirements.txt
pyinstaller --noconfirm --clean MaogeGuess.spec
# 产物：dist/MaogeGuess.exe
```

Windows 下也可以直接双击 `build.bat`。GitHub Actions（`.github/workflows/build-maoge-guess.yml`）在推送 `maoge-guess-v*` 标签时自动打包，**每次只保留最新一版发布**，旧 release / tag 自动删除。

## 目录结构

```
.
├── main.py                 # 入口：图形界面 / 命令行
├── scanner/
│   ├── gui.py              # tkinter 界面
│   ├── pipeline.py         # 盲猜编排：解析→推断→验活→去重
│   ├── candidates.py       # 候选地址生成
│   ├── template.py         # 服务器模板推断
│   ├── probe.py            # 验活与重定向跟随
│   ├── ocr.py              # OCR 台标识别（ffmpeg + RapidOCR）
│   ├── names.py            # 频道字典与中文名归一
│   ├── seeds.py            # 节目源解析
│   └── export.py           # txt / m3u / csv 导出
├── assets/                 # 程序图标（Maoge 头像）
├── MaogeGuess.spec         # PyInstaller 单文件配置
├── build.bat               # Windows 一键打包
└── requirements.txt
```

## 相关工具

- **茂哥TV 测速工具**：批量测速、死链探测、清晰度实测，同为 Windows 单文件版，见 [lml1971/MaogeTV-SpeedTool](https://github.com/lml1971/MaogeTV-SpeedTool)
- **茂哥点播 & 直播源接口**：[lml1971/tv](https://github.com/lml1971/tv)

---

## 许可证

[MIT](LICENSE) © 2026 lml1971

---

> ⚠️ 仅供学习研究与技术交流，直播源均来自公开网络，不保证稳定性与合法性，请遵守当地法律法规。
