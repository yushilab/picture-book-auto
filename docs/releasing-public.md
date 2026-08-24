# 公开发布检查清单

> [English](releasing-public.en.md)

本仓库当前同时承载开发中的私有内容和公开框架。初始化 Git 仓库或创建公开仓库前，只添加下列路径：

```text
src/video_studio/
templates/（如新增）
examples/
skills/
docs/
tests/
pyproject.toml
README.md
LICENSE
.gitignore
.env.example
```

`.gitignore` 已默认排除既有系列、成片、音频、图片、个人创作设定和未确认授权音乐。它们不会被删除，公开前仍应使用 `git status --ignored` 复核。

发布前逐项确认：

1. `.env` 不含在提交中，所有真实密钥均已轮换或确认未泄露。
2. 示例不含真实用户数据、第三方图片、字体、音乐、完整受版权保护文本或成片。
3. 代码使用 `LICENSE` 的 MIT 条款；若加入素材，为素材单独写明来源与许可证。
4. 在空目录创建项目并执行 `video-studio validate`、`synthesize --dry-run`。
5. 在 README 标注目前的平台范围：本地生产与本地发布包，不自动向平台发布。

首次公开时建议创建一个全新的 GitHub 仓库，并仅提交上述白名单路径；不要直接把历史生产目录推送出去。
