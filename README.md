# Voice Meeting Minutes Skill

将语音会议录音（包括 Codex 语音会议记录，以及 mp3/wav/m4a/mp4/flac/ogg 等任意会议音频）转写并整理为结构清晰、可直接分发的会议纪要报告。

同时兼容 **OpenAI Codex**（CLI / IDE / App）与 **WorkBuddy** 两种运行环境，覆盖 **音频预检 → 语音转写 → 转写清洗 → 信息抽取 → 纪要撰写 → 校验交付** 的完整流程。

## 功能

- 双环境转写：WorkBuddy 用内置 `AudioTranscribe`；Codex 用本地 whisper（自动探测后端）
- 长音频分片：超过时长/体积上限自动切分、逐片转写、按时间合并
- 口语清洗、说话人归并、术语纠错，保留原始底稿可追溯
- 抽取会议摘要、参会人、议题讨论、决议、行动项、风险与待确认事项
- 输出结构化 Markdown 纪要，不臆造内容，不确定处统一标注 `【待确认】`

## 目录结构

```
voice-meeting-minutes/
├── SKILL.md                          # 主指令：六阶段工作流（双环境）
├── agents/
│   └── openai.yaml                   # Codex UI 元数据与调用策略
├── references/
│   ├── transcription.md              # 两种转写后端、分片、清洗规范
│   └── minutes_guide.md              # 字段抽取规则、判定标准、检查清单
├── assets/
│   ├── minutes_template.md           # 标准纪要模板
│   └── example_minutes.md            # 填好的范例
└── scripts/
    ├── transcribe.py                 # Codex 命令行转写（whisper 后端探测）
    └── split_audio.py                # 超长音频分片（依赖 ffmpeg）
```

## 安装

### 在 Codex 中使用（CLI / IDE / App）

Codex 从 `.agents/skills/` 目录发现技能。两种方式任选其一：

**方式一 — 用户级（所有项目可用，推荐）**

```bash
git clone https://github.com/lele198838/voice-meeting-minutes.git
mkdir -p ~/.agents/skills
cp -r voice-meeting-minutes/voice-meeting-minutes ~/.agents/skills/   # 若无嵌套则 cp -r voice-meeting-minutes ~/.agents/skills/
```

> 说明：仓库根目录即技能目录。克隆后将技能文件夹（含 `SKILL.md`）放到 `~/.agents/skills/voice-meeting-minutes/` 即可。也可直接下载 `dist/voice-meeting-minutes.zip` 解压到该目录。

**方式二 — 仓库级（团队共享）**

把整个技能文件夹放到目标仓库的 `.agents/skills/voice-meeting-minutes/`。Codex 会从当前工作目录向上扫描至仓库根的每一层 `.agents/skills`。

安装后运行 `/skills` 查看，或输入 `$` 提及技能。Codex 会自动检测技能变更，未生效时重启即可。

**Codex 转写依赖**：首次使用需安装 whisper 后端：

```bash
pip install faster-whisper   # 推荐，中文效果好
python ~/.agents/skills/voice-meeting-minutes/scripts/transcribe.py --check
```

### 在 WorkBuddy 中使用

将技能文件夹放到以下任一位置：

- **用户级**（所有项目可用）：`~/.workbuddy/skills/voice-meeting-minutes/`
- **项目级**（团队共享）：`<项目>/.workbuddy/skills/voice-meeting-minutes/`

WorkBuddy 使用内置的 `AudioTranscribe` 工具转写，无需安装 whisper。

## 使用

安装后，直接说：

- 「把这段录音整理成会议纪要：/path/to/meeting.m4a」
- 「根据这个语音会议记录生成纪要」
- 「总结这次会议，列出决议和待办」（Codex 中可用 `$voice-meeting-minutes` 显式调用）

输出：

```
<会议主题>_会议纪要_<YYYYMMDD>.md
transcript_raw.md      # 原始转写底稿
transcript_clean.md    # 清洗稿
```

## 依赖

- **Codex**：Python 3.9+、whisper 后端（faster-whisper / whisper.cpp / openai-whisper 三选一）；长音频分片需 `ffmpeg`/`ffprobe`。
- **WorkBuddy**：内置 `AudioTranscribe` 工具；长音频分片同样需 `ffmpeg`/`ffprobe`。

## 分发

技能源码在仓库根目录；可直接安装的 zip 位于 `dist/voice-meeting-minutes.zip`，同时附于 [Release v1.0.0](https://github.com/lele198838/voice-meeting-minutes/releases/tag/v1.0.0)。

## 许可

MIT
