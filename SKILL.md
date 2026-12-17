---
name: voice-meeting-minutes
description: 将语音会议录音（包括 Codex 语音会议记录，以及 mp3/wav/m4a/mp4/flac/ogg 等任意会议音频）转写并整理为结构清晰、可直接分发的会议纪要报告。当用户提供会议录音/语音文件，或提出「整理会议记录、根据录音生成纪要、总结语音会议、提取会议待办与决议、会议录音转文字」等需求时使用。覆盖音频预检、转写、说话人归并、口语清洗、议题/决议/行动项抽取、纪要撰写与校验的完整流程。同时兼容 Codex CLI/IDE/App 与 WorkBuddy 两种运行环境。
agent_created: true
---

# 语音会议纪要生成

## 概述

把一段语音会议录音，变成一份干净、结构化、可执行的会议纪要。端到端流程分六个阶段：音频预检 → 语音转写 → 转写清洗 → 信息抽取 → 纪要撰写 → 校验交付。

核心原则：

- **忠于原声**：只写录音中真实出现的内容。听不清、有争议或未明确结论的内容，明确标注，绝不臆造决议与责任人。
- **区分事实与推断**：原文陈述直接记录；基于上下文的归纳标注为「推断」，供人工确认。
- **结果可执行**：每条决议、每个行动项都尽量补齐「谁 / 做什么 / 何时 / 状态」四要素，缺失项用「待确认」占位。

## 何时使用

- 用户提供本地音频文件或可访问的音频 URL，要求整理成会议纪要。
- 用户提到 Codex 语音会议记录、会议录音、语音纪要、录音转文字并总结。
- 场景包括：项目例会、需求评审、复盘会、客户访谈、技术讨论等一切需要留档的语音会议。

若用户提供的已经是文字转录稿（而非音频），跳过「语音转写」阶段，直接从「转写清洗」开始。

## 运行环境与转写后端

本 skill 支持两种运行环境。**先判断当前环境，再选择转写后端**：

| 环境 | 识别方式 | 转写后端 | 交付方式 |
|------|----------|----------|----------|
| WorkBuddy | 存在 `ToolSearch` / `DeferExecuteTool` 工具 | 内置 `AudioTranscribe` 工具（见阶段 2A） | 写文件 + `present_files` 展示 |
| Codex | CLI / IDE / App，有 shell，无上述内置工具 | `scripts/transcribe.py`（调用 whisper，见阶段 2B） | 写文件到工作目录并报告路径 |

两种后端的转写目标一致：产出带时间戳、尽量带说话人信息的 `transcript_raw.md`。后续阶段 3-6 完全相同。

在 Codex 中，用户可用 `$voice-meeting-minutes` 显式调用，或当请求与上方 description 匹配时隐式触发。

## 工作流决策树

```
收到输入
├─ 输入是文字转录稿 ────────────────► 从阶段 3 开始
└─ 输入是音频文件 / URL
   ├─ 判断运行环境
   │  ├─ WorkBuddy ─► 阶段 2A（AudioTranscribe）
   │  └─ Codex ─────► 阶段 2B（whisper CLI）
   ├─ 时长/体积在限制内 ────────────► 单次转写
   └─ 超长/超大 ────────────────────► 分片转写后合并
```

## 阶段 1：音频预检

1. 确认音频路径存在、可读。相对路径先解析为绝对路径；URL 需确认可公开访问。
2. 用 `ffprobe` 获取时长、编码、采样率：
   ```bash
   ffprobe -v error -show_entries format=duration,size -of default=noprint_wrappers=1 "<音频路径>"
   ```
3. 判断是否需要分片：单次转写上限约 **5 小时 / 1 GB**（Codex 本地 whisper 受显存/内存限制，可能更低）。超过则调用 `scripts/split_audio.py` 切分，逐片转写后再按时间顺序合并（见 `references/transcription.md`）。
4. 若本机无 `ffmpeg`/`ffprobe`，先告知安装方式；无法安装时，对超长文件说明限制并请用户自行切分。

## 阶段 2A：语音转写（WorkBuddy 环境）

使用内置的 `AudioTranscribe` 工具（长音频 ASR，支持中文、英文及方言，并做说话人分离）。该工具是**延迟加载工具**，调用方式固定为两步：

1. 先用 `ToolSearch` 加载 schema：
   ```
   ToolSearch({ tool_names: ["AudioTranscribe"] })
   ```
2. 再用 `DeferExecuteTool` 调用：
   ```
   DeferExecuteTool({
     toolName: "AudioTranscribe",
     params: { filePath: "<绝对路径或音频URL>" }
   })
   ```

要点：`filePath` 支持本地路径与可访问 URL；支持 wav/mp3/m4a/flv/mp4/wma/3gp/amr/aac/ogg-opus/flac。

## 阶段 2B：语音转写（Codex 环境）

Codex 无内置 ASR 工具，改用命令行 whisper 转写。统一通过 `scripts/transcribe.py` 调用，它会自动探测已安装的 whisper 后端（`faster-whisper` → `whisper.cpp` → `openai-whisper`），并输出带时间戳的文本。

1. 首次使用先确认后端可用：
   ```bash
   python scripts/transcribe.py --check
   ```
   若无任何后端，按 `references/transcription.md` 的说明安装（推荐 `pip install faster-whisper`，中文场景模型建议 `medium` 或 `large-v3`）。

2. 执行转写：
   ```bash
   # 中文会议，medium 模型
   python scripts/transcribe.py "<音频路径>" --model medium --language zh --output transcript_raw.md

   # 多语言/不确定语种，自动检测
   python scripts/transcribe.py "<音频路径>" --model large-v3 --output transcript_raw.md
   ```

3. 超长音频先分片，逐片转写后按 `manifest.json` 的顺序与时间偏移合并（见 `references/transcription.md`）。

4. 若 whisper 未做说话人分离，转写为纯文本时，依据语气、称呼、内容角色人工归并发言人。

无论哪种后端，都把原始转写完整保存为 `transcript_raw.md`（含时间戳与说话人标签），作为可追溯底稿。

## 阶段 3：转写清洗

在原始转写基础上生成 `transcript_clean.md`，只做「无损于原意」的整理。详细规范见 `references/transcription.md`：

- 删除口头填充词与重复（嗯、啊、那个、就是说…），保留完整语义。
- 修正明显的 ASR 同音/近音错误，结合会议主题与术语表判断；无法确定的词用 `[?]` 标注，不擅自改写。
- 说话人归并：把同一人的多个标签统一为「发言人A / 发言人B」或真实姓名（若录音中可识别）。
- 按议题对转写分段，添加小标题，便于后续抽取。
- 保留关键数字、日期、金额、专有名词原文，不改写。

## 阶段 4：信息抽取

从清洗稿中抽取结构化信息，逐项对照 `references/minutes_guide.md` 的判定规则：

- **会议元数据**：主题、时间、地点/形式、主持人、记录人。
- **参会人员**：出席、列席、缺席（按录音中出现或明确说明记录）。
- **议题与讨论**：每个议题的背景、关键观点、分歧点、结论。
- **决议**：已明确达成的决定；含争议或未定论的单独归入「待议事项」。
- **行动项**：任务、负责人、截止时间、状态（未开始/进行中/已完成/待确认）。
- **风险与阻塞**：被点名的问题、依赖、延期风险。
- **待确认**：所有听不清、缺失或推断的内容集中列出。

不确定处统一使用 `【待确认】` 标记，并尽量注明原因（如「录音未提及负责人」）。

## 阶段 5：纪要撰写

使用 `assets/minutes_template.md` 作为输出骨架，按以下优先级组织内容：

1. 一句话结论 / 会议摘要（3-5 句）
2. 会议信息表
3. 参会人员
4. 议题与讨论要点
5. 决议事项
6. 行动项清单（表格）
7. 风险与阻塞
8. 待确认事项
9. 附录：关键原话摘录（可选）

写作风格：客观、简洁、信息密度高；避免流水账，用要点式表达；同一议题的观点合并归类。完整范例见 `assets/example_minutes.md`。

## 阶段 6：校验与交付

生成后逐条自检 `references/minutes_guide.md` 末尾的「交付前检查清单」，重点：

- 每条决议/行动项都能在清洗稿中找到出处。
- 负责人、日期、数字与原文一致，无臆造。
- 所有不确定内容已标注 `【待确认】`。
- Markdown 结构完整，表格对齐。

交付物命名与保存：

- `<会议主题>_会议纪要_<YYYYMMDD>.md`（默认输出 Markdown）。
- 同时保留 `transcript_raw.md` 与 `transcript_clean.md` 供追溯；用户需要 Word 版时，再调用文档转换能力输出 `.docx`。
- **交付展示**：WorkBuddy 环境用 `present_files` 展示纪要文件；Codex 环境将文件写入当前工作目录并在回复中报告文件路径。

## 资源

- `references/transcription.md`：转写后端安装、分片策略、口语清洗与说话人归并规范、术语纠错方法。
- `references/minutes_guide.md`：纪要各字段的抽取规则、决议与行动项判定标准、交付前检查清单。
- `assets/minutes_template.md`：标准会议纪要 Markdown 模板。
- `assets/example_minutes.md`：一份填好的纪要范例，用于对齐风格与格式。
- `scripts/split_audio.py`：超长音频按时间分片工具（依赖 ffmpeg）。
- `scripts/transcribe.py`：Codex 环境命令行转写工具（自动探测 whisper 后端）。
- `agents/openai.yaml`：Codex UI 元数据与调用策略配置。
