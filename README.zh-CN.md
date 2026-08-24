# Video Narrative Studio

> [English README](README.md) · [架构说明](docs/architecture.md) · [Architecture (English)](docs/architecture.en.md)

一个本地、可追溯的“图片 + 解说”视频生产框架。它将不同内容形态的创作规则与通用生产能力分离：儿童绘本、名著解读等栏目可以使用不同模板，却共用配音、真实音频时间线、字幕、FFmpeg 渲染、质检和发布素材包。

本仓库包含：

- `video-studio`：可独立运行的 Python CLI；
- `children-story`、`classic-commentary`：内置内容模板；
- `skills/video-narrative-studio/`：供 Codex 调用 CLI 的 Skill。

公开仓库不包含任何真实系列素材、账号资料、密钥、字体、音乐或成片。

## 设计原则

```text
内容模板 → 已审核分镜清单 → 配音 / 图片素材
→ 音频时间轴 → 字幕 → FFmpeg 渲染 → 质检 → 本地发布包
```

- 内容模板只定义“如何创作与审核”；生产引擎只处理镜头、媒体和交付物。
- 音频时长是唯一时间轴；字幕不会延长到画面停留时间。
- 外部能力通过适配器接入：腾讯云是默认 TTS，FFmpeg 是默认媒体引擎。
- 默认不调用付费 API、不自动发布；需要用户显式执行生产命令。

## 快速开始

需要 Python 3.11–3.13，以及安装在 `PATH` 中的 FFmpeg/FFprobe。Windows 用户也可通过 `VIDEO_STUDIO_FFMPEG`、`VIDEO_STUDIO_FFPROBE` 配置可执行文件路径。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .

video-studio templates
video-studio init classic-commentary .\my-classics --name "我的名著解读"
video-studio validate .\my-classics\episodes\001-first-video\episode.yaml
video-studio synthesize .\my-classics\episodes\001-first-video\episode.yaml --dry-run
```

编辑 `series.yaml`、`brief.yaml`、`episode.yaml` 后，按顺序运行：

```powershell
video-studio approve <episode.yaml> --stage script
video-studio approve <episode.yaml> --stage assets
video-studio synthesize <episode.yaml>
video-studio timeline <episode.yaml>
video-studio captions <episode.yaml>
video-studio render <episode.yaml>
video-studio qa <episode.yaml>
video-studio approve <episode.yaml> --stage final
video-studio package <episode.yaml>
```

`package` 只生成本地发布包，不会向平台投稿。供应商替换、模板字段与架构细节见 [架构说明](docs/architecture.md)。

## 外部依赖

| 能力 | 默认实现 | 替换边界 |
|---|---|---|
| 配音 | 腾讯云 TextToVoice（Python SDK，Windows cURL 回退） | `VoiceProvider` |
| 时长探测 | FFprobe | 媒体探测适配器 |
| 视频/字幕渲染 | FFmpeg | 媒体渲染适配器 |
| 图片 | 人工导入 | 后续 `ImageProvider` |

真实密钥只写入本地 `.env`，从不提交；复制 `.env.example` 后填写腾讯云凭据即可使用默认 TTS。

## 开源前检查

不要提交真实 `.env`、未获授权字体、音乐、图片、音频、成片或包含个人资料的发布文案。代码许可证和素材许可证应分别确认；详细步骤见 [公开发布检查清单](docs/releasing-public.md)。
