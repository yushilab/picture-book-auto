# 架构说明

> [English](architecture.en.md)

## 定位

Video Narrative Studio 是生产引擎，不是单一内容账号的脚本集合。它支持“静态或 AI 图片 + 旁白 + 字幕 + 轻动画”的竖屏视频；儿童绘本、名著解读和后续科普栏目是可插拔内容模板。

## 分层

```text
templates/                创作结构、审核清单、字段示例
        ↓
series.yaml + brief.yaml  栏目固定规则与本集意图/来源
        ↓
episode.yaml              通过审核、可渲染的标准镜头清单
        ↓
video_studio/             编排、校验、时间线、字幕、渲染、质检、打包
        ↓
providers/ + media.py     腾讯 TTS、FFmpeg/FFprobe 等外部能力适配器
```

### 内容数据

- `series.yaml`：栏目级默认值。包括画幅、字幕、音色、画面风格、封面与发布规则；不保存密钥。
- `brief.yaml`：本集创作输入及审核项。名著模板必须写作品、版本、章节范围、观点和核验项。
- `episode.yaml`：唯一可渲染内容清单。每镜都绑定旁白、字幕、图片、画面重点、动画与最短停留时间。
- 单条视频模式的 `media`：记录本地视频、选段起止时间与素材来源/许可证；原视频音轨固定静音。
- `state/review.yaml`：人为关卡，不混入创作源数据。
- `runs/`：时间线、字幕、运行报告等可再生过程产物。

`episode.yaml` 使用 `schema_version`，未来发生不兼容字段变更时通过迁移命令升级，不悄悄猜测旧格式。

## 运行时与外部工具

Python 是唯一生产运行时，负责数据校验、任务编排、供应商适配和质量报告。Node/TypeScript 当前不属于必需依赖；只有出现分镜拖拽调时、播放器审片、批量任务看板等 UI 需求时，才作为调用 Python CLI/API 的界面层引入。

FFmpeg 与 FFprobe 是默认媒体工具。优先从 `PATH` 发现，也可设置：

```text
VIDEO_STUDIO_FFMPEG=C:\path\to\ffmpeg.exe
VIDEO_STUDIO_FFPROBE=C:\path\to\ffprobe.exe
```

不要将机器绝对路径写入栏目或单集配置。

## 适配器边界

生产层不应该直接依赖某一家平台：

```text
VoiceProvider.synthesize(voice, shot, destination)
MediaRenderer.render(project, timeline, captions, output)
MediaProbe.duration(path)
ImageProvider.generate(request)       # 后续能力；当前默认人工导入
Publisher.package(manifest, assets)   # 当前仅本地打包
```

当前腾讯适配器隔离了腾讯 SDK 与 Windows cURL 网络回退。新增音色供应商时，实现同一配音接口即可；时间线、字幕、渲染与模板不用改动。FFmpeg 参数集中在 `media.py`，未来替换为另一渲染器时也不需要改变内容模型。

## 模板设计

模板应规定创作与审核，不应把通用渲染参数复制进模板：

| 模板 | 特有输入 | 必经审核 |
|---|---|---|
| `children-story` | 教育问题、角色锚点、情绪变化 | 低龄安全、角色/道具连续性、结尾不说教 |
| `classic-commentary` | 作品/版本、章节、观点、证据 | 出处可核验、区分事实与推论、必要且短的引用 |
| `single-clip-narration` | 一条已授权视频、选段时间、来源与许可证 | 素材授权、旁白时长不超片段、原音完整静音 |

所有模板最终都必须产出连续编号的镜头；这是共享媒体生产能力的前提。

## 质量与安全

每次渲染应写入 `runs/run-report.json`，记录命令、产物和检查结果。单条视频模式还会记录素材哈希、选段时间与许可证来源。质量门禁包括：素材完整性、MP4 可解码性、分辨率、字幕与真实音频时间轴一致。默认流程不自动发布，也不会在 `--dry-run` 调用付费 API。

新项目的 `state/review.yaml` 是显式人工门禁：脚本批准和素材批准后才能调用付费配音，素材批准后才能渲染，质量检查完成并经人工终审后才能生成本地发布包。使用 `video-studio approve <episode.yaml> --stage <script|assets|final>` 记录批准。

开源发布时，代码与字体、音乐、示例图片、角色设计和成片的授权必须分别处理；未经授权的素材不能因代码开源而被一并发布。
