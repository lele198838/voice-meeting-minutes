# 转写与清洗参考规范

## 1. 转写后端选择

根据运行环境选择后端：

| 环境 | 后端 | 说明 |
|------|------|------|
| WorkBuddy | 内置 `AudioTranscribe` 工具 | 支持中英及方言，带说话人分离，上限约 5 小时 / 1 GB |
| Codex / 通用 CLI | `scripts/transcribe.py` + 本地 whisper | 无内置 ASR，需本机安装 whisper 后端 |

### 1A. WorkBuddy：AudioTranscribe 工具

长音频语音识别工具，支持中文、英文及方言，带说话人分离，单次上限约 5 小时 / 1 GB。

支持格式：wav、mp3、m4a、flv、mp4、wma、3gp、amr、aac、ogg-opus、flac。

调用方式（延迟加载工具，两步）：

```
# 第一步：加载 schema
ToolSearch({ tool_names: ["AudioTranscribe"] })

# 第二步：调用
DeferExecuteTool({
  toolName: "AudioTranscribe",
  params: { filePath: "<绝对路径或可访问 URL>" }
})
```

调用前确认 `filePath` 是绝对路径或可公开访问的 URL。相对路径先解析。转写可能耗时较长，属于正常现象，不要在等待中重复提交。

### 1B. Codex：命令行 whisper 转写

Codex（CLI / IDE / App）没有内置 ASR 工具，使用 `scripts/transcribe.py`，它按优先级自动探测后端：`faster-whisper` → `whisper.cpp` → `openai-whisper`。

首次使用先检查后端：

```bash
python scripts/transcribe.py --check
```

若提示无后端，安装其一（推荐 faster-whisper，中文效果好）：

```bash
pip install faster-whisper          # 推荐；首次会下载模型
# 或
pip install openai-whisper          # OpenAI 官方 CLI，需 ffmpeg
# 或编译 whisper.cpp：https://github.com/ggml-org/whisper.cpp
```

执行转写（输出带 `[HH:MM:SS]` 时间戳的 Markdown）：

```bash
python scripts/transcribe.py "<音频路径>" \
  --model medium --language zh --output transcript_raw.md
```

参数：

- `--model`：模型名/大小。`medium` 适合大多数中文会议；追求精度用 `large-v3`；资源有限用 `small`/`base`。
- `--language`：语言代码，如 `zh`、`en`；省略则自动检测。
- `--backend`：强制指定后端（`faster-whisper` / `whisper.cpp` / `openai-whisper`），默认 `auto`。
- `--output`：输出路径，默认 `transcript_raw.md`。

whisper 默认不做说话人分离，转写为纯文本时按阶段 3 的说话人归并规范处理。本地 whisper 受内存/显存限制，超长音频务必先按第 3 节分片。

## 2. 预检命令

```bash
# 时长（秒）与体积（字节）
ffprobe -v error -show_entries format=duration,size \
  -of default=noprint_wrappers=1 "<音频路径>"

# 流信息（编码/采样率/声道）
ffprobe -v error -show_entries stream=codec_name,sample_rate,channels \
  -of default=noprint_wrappers=1 "<音频路径>"
```

若 ffprobe 缺失或文件损坏，转写仍可直接尝试；失败时再回退处理。

## 3. 分片策略

触发条件：时长 > 5 小时，或文件 > 1 GB。

```bash
# 每 3600 秒（1 小时）切一片，输出 mp3
python scripts/split_audio.py "<音频路径>" --segment 3600 --out-dir ./chunks
```

脚本会输出一个 `chunks/manifest.json`，记录每片的序号、起始时间与文件路径。处理流程：

1. 按 manifest 顺序逐片调用 AudioTranscribe。
2. 每片转写文本保存为 `transcript_raw_part<N>.md`。
3. 合并：按起始时间排序，片与片交界处若句子被截断，做语义衔接（补全断句，不增删信息）。
4. 合并结果写入 `transcript_raw.md`，保留时间戳（加上分片起始偏移）。

若无法切分（无 ffmpeg），向用户说明工具上限并请求提供已切分的文件。

## 4. 原始转写留存

转写完成后立即原样保存 `transcript_raw.md`，包含：

- 说话人标签（工具返回什么就保留什么，如 `说话人1`、`Speaker A`）。
- 时间戳（若有）。
- 原始措辞、停顿标记、识别存疑标记。

该文件是唯一可追溯底稿。后续所有清洗与抽取都可回溯到它。

## 5. 口语清洗规范

基于 `transcript_raw.md` 生成 `transcript_clean.md`。目标：去掉噪音、保留全部信息。

允许删除：

- 口头填充词：嗯、啊、呃、那个、这个、就是说、你知道的、然后呢（作为纯填充时）。
- 重复啰嗦：同一人在一句话内无意义的重复。
- 明显口误且说话人当场更正的部分（保留更正后的内容）。

必须保留：

- 所有实质观点、数字、日期、金额、人名、项目名、专有名词。
- 语气所表达的确定性差异（「可能」「大概」「我确定」）。
- 反问、强调所含的态度信息。

纠错原则：

- 结合会议主题与领域术语修正同音错误（如「敏捷」被识别为「敏感」）。
- 不确定的词写原词并加 `[?]`，例如「这个迭代周期是两周[?]」。
- 不确定的说话人写 `发言人X[?]`。

## 6. 说话人归并

转写工具返回的说话人标签是匿名编号时：

1. 收集所有出现过的标签。
2. 依据称呼（「张工」「李经理」）、自我介绍、内容角色（「我这边负责前端」）推断身份。
3. 能推断出姓名的用姓名；否则统一改名为「发言人A / 发言人B / …」，保持全篇一致。
4. 若同一个人被标为多个标签，合并；在 `transcript_clean.md` 顶部记录一张「标签 → 姓名/代号」映射表。

## 7. 分段与结构化

按议程或话题切换点把清洗稿分段，添加二级/三级小标题。切换信号包括：

- 主持人宣布进入下一议题（「下一个话题」「接下来看…」）。
- 话题明显跳转且无人回溯。
- 长时间停顿或明确的新发言主体组合。

分段后每段开头可标注 `[议题]` 或 `[时间区间]`，便于阶段 4 抽取。
