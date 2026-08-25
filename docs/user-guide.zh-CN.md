# 使用指南：从想法到短视频

> [English](user-guide.en.md)

这个项目适合把“几张图片 + 一段讲解”做成带配音、字幕的竖屏短视频。它不会替你自动发布内容；最后会生成一个本地文件夹，方便你自己检查后上传。

## 开始前要准备什么

1. 一台安装了 Python 3.11–3.13 的电脑。
2. FFmpeg 和 FFprobe，并让系统能找到它们。Windows 可以把路径写到环境变量 `VIDEO_STUDIO_FFMPEG`、`VIDEO_STUDIO_FFPROBE`。
3. 想使用自动配音时，需要腾讯云语音合成的密钥和音色 ID。把密钥填到本地 `.env`，不要发给别人或提交到 GitHub。
4. 每一幕对应的一张图片。图片中不要自带字幕、水印或 Logo。

## 第一次创建项目

在项目根目录打开 PowerShell，运行：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .

video-studio init children-story .\my-first-video --name "我的第一个视频"
```

最后一条命令会创建 `my-first-video` 文件夹。若你要做带出处和观点核验的内容，可把 `children-story` 改成 `classic-commentary`；若你已经找到一条可使用的视频素材，则改成 `single-clip-narration`。

## 认识三个重要文件

进入 `my-first-video\episodes\001-first-video\`：

- `brief.yaml`：写本集想讲什么、给谁看，以及审核时要检查什么。
- `episode.yaml`：真正的分镜脚本。每一幕都有旁白、画面说明、图片文件名和停留时间。
- `state\review.yaml`：记录人工是否已看过剧本、图片和最终视频。

第一次可以直接修改模板里的文字。图片文件名必须与 `episode.yaml` 中的 `image` 一致，例如第一幕填写 `assets/images/01-opening.png`，就把图片放到同一个位置。

## 使用一条视频素材解说

`single-clip-narration` 不需要每幕图片。把已下载、确认可用的视频放到 `assets/clips/`，然后在 `episode.yaml` 的 `media` 中填写：

- `file`：本地视频文件路径；
- `trim_start_ms`、`trim_end_ms`：本次使用的视频起止时间；
- `source`：原始素材页、平台、作者、许可证和下载日期。

原视频的整条音轨会被静音，不会保留其中的音乐、人声或环境声。成片只输出自己生成的配音和可选 BGM。旁白加镜头停留时间不能超过所选视频时长；第一版不会自动循环、拼接或延长素材。

## 推荐制作顺序

### 1. 写剧本并检查

编辑 `brief.yaml` 和 `episode.yaml` 后运行：

```powershell
video-studio validate .\my-first-video\episodes\001-first-video\episode.yaml
```

这一步只检查文件格式，不会收费、不会生成音频或视频。确认旁白和画面说明后，人工批准剧本：

```powershell
video-studio approve .\my-first-video\episodes\001-first-video\episode.yaml --stage script
```

### 2. 放入图片并确认

按分镜把图片放进 `assets/images/`，封面图放到 `assets/cover/`。然后确认没有漏图、人物和画面是否符合剧本，再批准素材：

```powershell
video-studio approve .\my-first-video\episodes\001-first-video\episode.yaml --stage assets
```

### 3. 配置并生成配音

在项目的 `series.yaml` 中填写腾讯云的 `voice_type`。复制根目录 `.env.example` 为 `.env`，填写腾讯云密钥。先用不收费的预演检查：

```powershell
video-studio synthesize .\my-first-video\episodes\001-first-video\episode.yaml --dry-run
```

预演无误后，移除 `--dry-run` 才会调用语音服务并产生音频：

```powershell
video-studio synthesize .\my-first-video\episodes\001-first-video\episode.yaml
```

### 4. 生成字幕和视频

```powershell
video-studio timeline .\my-first-video\episodes\001-first-video\episode.yaml
video-studio captions .\my-first-video\episodes\001-first-video\episode.yaml
video-studio render .\my-first-video\episodes\001-first-video\episode.yaml
video-studio qa .\my-first-video\episodes\001-first-video\episode.yaml
```

`timeline` 会读取每段真实配音的长度；`captions` 因此能让字幕和声音同步。视频生成后先完整观看一遍，确认画面、声音和字幕都正确。

### 5. 终审并拿到发布素材

```powershell
video-studio approve .\my-first-video\episodes\001-first-video\episode.yaml --stage final
video-studio package .\my-first-video\episodes\001-first-video\episode.yaml
```

最终文件在 `output/`，可交给你自己上传。项目不会自动登录或发布到任何平台。

## 常见问题

- **提示找不到 FFmpeg**：安装 FFmpeg 并加入 `PATH`，或设置 `VIDEO_STUDIO_FFMPEG` 和 `VIDEO_STUDIO_FFPROBE`。
- **提示缺少图片或音频**：检查 `episode.yaml` 的路径、图片文件名和音频编号是否一致。
- **不想立刻开通配音服务**：可以先完成剧本、图片和 `synthesize --dry-run`；真正生成视频前再配置音色与密钥。
- **单条视频时长不够**：缩短解说、减少停留时间，或选择更长的连续片段；不要通过默认流程重复循环素材。
- **想更换配音服务**：当前默认是腾讯云。项目已把配音放在独立适配器中，开发者可新增供应商，不必改动剧本和渲染流程。
