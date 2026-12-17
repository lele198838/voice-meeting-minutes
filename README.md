# Voice Meeting Minutes Skill

将语音会议录音（尤其是 Codex 语音会议记录，以及 mp3/wav/m4a/mp4/flac/ogg 等任意会议音频）转写并整理为结构清晰、可直接分发的会议纪要报告。

一个 [WorkBuddy](https://www.workbuddy.cn/) Skill，覆盖 **音频预检 → 语音转写 → 转写清洗 → 信息抽取 → 纪要撰写 → 校验交付** 的完整流程。

## 功能

- 长音频自动转写（中文/英文/方言，含说话人分离，单次上限约 5 小时 / 1 GB）
- 超长会议自动分片、逐片转写后按时间合并
- 口语清洗、说话人归并、术语纠错，保留原始底稿可追溯
- 抽取会议摘要、参会人、议题讨论、决议、行动项、风险与待确认事项
- 输出结构化 Markdown 纪要，不臆造内容，不确定处统一标注 `【待确认】`

## 目录结构

```
voice-meeting-minutes/
├── SKILL.md                          # 主指令：六阶段工作流
├── references/
│   ├── transcription.md              # 转写工具用法、分片、清洗规范
│   └── minutes_guide.md              # 字段抽取规则、判定标准、检查清单
├── assets/
│   ├── minutes_template.md           # 标准纪要模板
│   └── example_minutes.md            # 填好的范例
└── scripts/
    └── split_audio.py                # 超长音频分片工具（依赖 ffmpeg）
```

## 安装

将本目录放入 WorkBuddy 的 skills 目录之一：

- **用户级**（所有项目可用）：`~/.workbuddy/skills/voice-meeting-minutes/`
- **项目级**（团队共享）：`<项目>/.workbuddy/skills/voice-meeting-minutes/`

也可以直接下载仓库 `dist/voice-meeting-minutes.zip`（或 [Release v1.0.0](https://github.com/lele198838/voice-meeting-minutes/releases/tag/v1.0.0) 中的同名附件），解压到上述目录即可。

## 使用

安装后，直接对 WorkBuddy 说：

- 「把这段录音整理成会议纪要：/path/to/meeting.m4a」
- 「根据这个语音会议记录生成纪要」
- 「总结这次会议，列出决议和待办」

Skill 会自动触发，依次完成转写、清洗、抽取和纪要撰写，最终输出：

```
<会议主题>_会议纪要_<YYYYMMDD>.md
transcript_raw.md      # 原始转写底稿
transcript_clean.md    # 清洗稿
```

## 依赖

- `AudioTranscribe`：WorkBuddy 内置长音频转写工具（延迟加载，Skill 内自动调用）。
- `ffmpeg` / `ffprobe`：仅在音频超过 5 小时或 1 GB、需要预检或分片时使用。

## 许可

MIT
