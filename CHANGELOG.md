# 更新日志 / Changelog

本文件记录每个版本的主要变化。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)。

All notable changes to this project are documented here, following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

---

## [v1.5.0] - 2026-12-24

### Windows 启动修复 / Windows startup fix

- 重新打包 CPU 和 CUDA 版，补齐 Qt Windows 插件，修复启动报错和闪退。已下载早期 v1.5.0 且无法启动的用户，请重新下载对应压缩包，退出程序后解压到原目录，保留配置与模型。
  Both packages now include the required Qt Windows plugins. If the original v1.5.0 fails to start, download the matching ZIP again, close the app and extract it over the original installation. Your configuration and models are preserved.

### 实时字幕 / Live captions

- **原文先显示，译文随后补齐。** 识别、快照翻译和定稿翻译独立运行。流式译文立即显示首字，合并高频刷新。网络持续拥堵时保留已识别的原文，可能跳过排队过久的翻译。
  Recognition, previews and final translations run independently. Source text appears first. Streaming shows the first token immediately and batches later updates. Under sustained load, older translations may be skipped while recognized sentences stay in history.
- **智能混合识别**可在「识别模型」中选择。支持的语种使用 SenseVoice 生成快照，由 Whisper 定稿。尚未确认语种、语言不支持或极速引擎不可用时改用 Whisper。首次可能需要下载两个模型。
  Select Hybrid in Recognition to use SenseVoice previews and Whisper finals. Unknown or unsupported languages and fast-engine failures fall back to Whisper. Both models may need downloading.

### 性能设置 / Performance settings

- **四种翻译策略**可选自定义、极速、质量和免费。按语言组合、近期耗时、成功率和术语需求排序，免费模式排除大模型 API。相同的无上下文非流式请求会合并，已冷却的后端不再反复请求。
  Choose Custom, Speed, Quality or Free. Adaptive routing considers language pairs, latency, reliability and glossary needs. Free excludes the LLM API. Matching stateless non-streaming requests share work and cooldowns are respected.
- 新增**动态断句和快照间隔、游戏背景降噪、智能语言锁定、节省显存和空闲卸载模型**。默认关闭，原有配置可继续使用。降噪可能影响轻声对白，唤醒后第一句可能较慢。
  Optional adaptive timing, background noise reduction, smart language lock, reduced VRAM use and idle unloading are off by default. Noise reduction can affect quiet voices. Waking may delay the first sentence.
- **运行监控**显示识别和翻译耗时、请求复用、跳过次数及各后端表现。设置内容可滚动，方便小屏操作。
  The performance panel shows recognition and translation times, reused requests, skipped items and backend statistics. Settings pages now scroll on smaller displays.

### 修复 / Fixes

- 修复模型加载失败后重试、切换语言时的上下文、过期字幕覆盖和重复翻译。仅原文模式跳过翻译，截图仅原文时使用本地 OCR。同步截图默认值和 Index-Translate 术语表说明。
  Fixed model retries, language context changes, stale captions and redundant requests. Source-only mode skips translation and uses local OCR for source-only screenshots. Updated OCR defaults and Index-Translate glossary guidance.

---

## [v1.4.3] - 2026-10-13

### 新增 / Added

- **新增 B站 Index-Translate 免费翻译后端**：设置 → 翻译服务 → 后端优先级里勾选「Index-Translate（B站，在线）」即可使用。官方免费 API、无需填 key、国内直连，实测日→中约 0.8 秒返回，支持流式输出和术语表；番剧/游戏的口语和梗翻译质量好。可作为 DeepSeek 之外的免费选择或备用兜底。
  New free translation backend: Bilibili's official Index-Translate API (Settings → Translation Services). No API key needed, direct connection in China, ~0.8s for a Japanese sentence, streaming and glossary supported. A free alternative or fallback to DeepSeek, with strong anime/game translation quality.
- **截图翻译新增「看图直翻」模式**：设置 → 字幕外观 → 截图翻译弹窗 → 识别方式 → B站看图直翻。截图直接发给多模态模型识别并翻译（不再先 OCR），对漫画竖排文字、艺术字、复杂排版明显更准；仍支持双语/仅译文/仅原文显示。识别失败会自动回退到本地 OCR，离线时也可切回本地模式。
  New "vision translation" mode for screenshot translation (Settings → Subtitle Appearance → popup → Recognition Method): the image is sent directly to a multimodal model instead of OCR first — noticeably better on vertical manga text, stylized fonts and complex layouts. Falls back to local OCR automatically on failure; local OCR remains available offline.

---

## [v1.4.2] - 2026-10-13

### 修复 / Fixed

- **识别不再"卡带"复读**：偶尔会把同一句话重复识别几十遍（实测约一百句里有一两句），字幕条上刷出一大段重复文字。现在软件会自己察觉这种异常、换一种解码方式重跑一遍；万一还有残留，也会把连续重复的部分折叠成一遍。
  Speech recognition no longer gets stuck repeating one sentence dozens of times (it used to hit roughly 1-2 sentences out of 100 and flood the caption bar). The app now detects the anomaly and retries with a different decoding setting, and folds away any repetition that survives.

### 优化 / Changed

- **浅色快照更跟手**：实时字幕里颜色较浅、还会变动的那半句（"快照"）之前和整句定稿走同一套后端顺序，排在前面的慢后端会拖慢它。现在快照单独按"跟手"排一遍——有道 → 大模型 API → MyMemory，整句定稿仍走你在设置里排的完整顺序。也就是说，把「大模型 API」放第一位 = 定稿最准，快照照样跟手；没填 API Key 的话这一步自动跳过，行为不变。
  The dim "snapshot" half-sentence in the live caption now uses its own responsiveness-first backend order - Youdao -> LLM API -> MyMemory - while finalized sentences keep the full order you configured. Putting "LLM API" first gives you the most accurate final text while snapshots stay snappy; without an API key the LLM step is simply skipped.
- **翻译失败后恢复更快**：以前某个后端失败一次就被静默 60 秒，这段时间全靠备用后端硬扛（字幕可能又慢又不准）。现在改成 5 秒 → 20 秒 → 60 秒的阶梯：网络抖一下就恢复，真的被限流才逐步拉开距离，成功一次就清零。
  A failed translation backend now backs off 5 -> 20 -> 60 seconds instead of a flat 60-second timeout: a brief network hiccup recovers quickly, while genuine rate-limiting still backs off as needed.

---

## [v1.4.1] - 2026-10-11

### 修复 / Fixed

- **日语截图不再被认成"中日混合"**：源语言是「自动检测」时，之前一直用系统语言（中文）的识别引擎，日语假名会被认成形近汉字（"こんにちは"→"乙、今 日 00"）。现在会自动多试一遍日语引擎，按识别结果里的假名比例判断这是不是日语，是就改用日语引擎的结果、并按日语去翻译，译文自然对了。中文、英文截图的表现与之前完全一样。
  Japanese screenshots are no longer garbled into mixed Chinese/Japanese: with source language set to Auto-detect the app used to always OCR with the system (Chinese) engine, which turns kana into look-alike kanji. It now also runs the Japanese engine and judges by kana ratio, so Japanese is recognized and translated as Japanese. Chinese and English screenshots behave exactly as before.
- **没装日语语言包会提示一次**：Windows 里没装日语 OCR 语言包的用户，第一次截到日语会收到一条提示，写明到「设置 → 时间和语言 → 语言和区域」添加日语（勾选"语言包"）即可；看过一次不再打扰。
  If the Windows Japanese language pack (OCR) isn't installed, you get a one-time hint telling you to add Japanese under Settings → Time & Language → Language & Region.

---

## [v1.4.0] - 2026-10-11

### 新增 / Added

- **安装包大瘦身，按需选择**：以前只有一个约 750 MB 的安装包，其中约 600 MB 是 NVIDIA 运行库——没有 N 卡的用户下了也用不上。现在拆成两个：**标准包（约 110 MB，默认选这个）** 和 **CUDA 包（约 640 MB）**。两个包功能完全一样，CUDA 包只是多带显卡运行库，让有 N 卡的用户能开 GPU 加速；软件内更新会自动下载你当前装的那一个，不会让你白下 600 MB。
  Much smaller downloads: the single ~750 MB package (about 600 MB of which was NVIDIA runtime libraries many users can't use) is now split into a **standard build (~110 MB, default)** and a **CUDA build (~640 MB)**. Both contain the same program; in-app updates always fetch the flavor you already have.
- **装了标准包想改用显卡加速？设置页一键换包**：设置 → 主页 → 「检查更新」处新增「切换到 CUDA 版」按钮，软件内下载并自动替换，你的配置与已下载的模型都保留。有 N 卡却装着标准包的用户，首次启动会提示一次。
  You can now switch to the CUDA build straight from Settings → Home → "Check for Updates" (your config and downloaded models are kept). Users with an NVIDIA GPU running the standard build get a one-time hint on startup.
- **术语表（自定义词典）**：设置 → 翻译服务，每行一条「原文=译文」，例如 `原神=Genshin Impact`。大模型后端会强制按你的译法翻译；词条原文还会作为识别提示词，帮识别把专名拼对。只有「大模型 API」后端支持词典——有道 / Google / MyMemory / 本地 NLLB 用不了。
  Glossary (custom dictionary) under Settings → Translation: one entry per line as `source=target`. The LLM backend is required to use your wording, and the source terms double as a recognition prompt to help spell proper nouns. Only the "LLM API" backend supports it.
- **模型下载有进度了**：首次使用下载识别/翻译模型时，字幕条与设置页会显示「下载中 x/y MB（z%）→ 加载中 → 就绪」，不用再对着转圈干等，也能看出是网慢还是卡住。
  First-run model downloads now show progress — downloading x/y MB (z%) → loading → ready — in both the subtitle bar and Settings.

### 优化 / Changed

- **软件内下载更新不再"特别慢"**：下载前先给几个镜像并发测速、挑最快的；下载中途速度掉到几十 KB/s 会自动换通道，已下的部分接着下（断点续传）；实在都慢就退回实测最快的一条走到底。完整性校验（sha256）照旧。
  In-app update downloads no longer crawl: mirrors are speed-tested first, a slow channel is swapped automatically, and downloads resume where they left off. sha256 verification is unchanged.
- **在线翻译请求量减少约六成**：同一句话不再被翻两遍（边滚动边翻一次、定稿后又翻一次的老问题）。10 分钟对话的在线请求从约 840 次降到约 340 次，更不容易触发限流，也更省流量；字幕出现的时机不变。
  About 60% fewer online translation requests — the same sentence is no longer translated twice — so rate limits are far less likely. Subtitles appear just as quickly.
- **"听不到声音"时能一眼看出问题在哪**：设置 → 主页新增实时音频电平条与「检测到人声 / 静音 / 未监听」状态，一眼分清是设备没抓到声音，还是没判到人声（后者把识别灵敏度阈值调低一点即可）。
  A live audio-level bar and a speech/silent state in Settings → Home show at a glance whether audio is being captured at all.
- **包体再小约 65 MB**：移除了程序用不到的一个音频解码库（声音直接从系统里抓，不需要解码音频文件）。
  About 65 MB smaller still: an audio-decoding library the app never uses has been removed.

---

## [v1.3.9] - 2026-10-11

### 修复 / Fixed

- **换音频设备后不用再重启软件**：插耳机、切蓝牙音箱或改系统默认设备时，软件会自动跟随切换到新的默认扬声器/麦克风；原来的设备被拔掉则自动回退到默认设备并提示。
  No more restarting the app after changing audio devices: it now follows the system default speaker/microphone when you plug in headphones or switch devices, and falls back to the default device with a hint if the old one disappears.
- **音频设备异常后不再"永远听不到声音"**：以前只有捕获线程彻底退出才会自动重连；某些设备切换会让捕获"活着但一直失败"，字幕从此停更。现在连续失败也会触发重建。
  Fixed the app going deaf permanently after certain device glitches: capture threads that stayed alive but kept failing now trigger a rebuild, not just fully dead threads.
- **切换翻译语言后译文被上一门语言带偏**：使用大模型翻译时，更换源语言/目标语言会清空对话上下文，不再把旧语言的句子喂给模型干扰译文。
  Switching the translation language no longer skews results: the LLM backend now clears its conversation context when the source/target language changes.
- **连续截图翻译时旧弹窗留在屏幕上**：新结果弹出时会先关掉上一个弹窗，不再叠着旧译文。
  Consecutive screenshot translations no longer leave the previous popup on screen.
- **连续两句译文相同时，历史行短暂显示错误**：上一句相同的译文会正确显示，不再停留在上上一句。
  Fixed the history line briefly showing the wrong sentence when two consecutive translations are identical.
- **改分辨率或换显示器后字幕条跑到屏幕外**：字幕窗位置会自动拉回屏幕可见范围，不用去改配置文件。
  The subtitle bar is now clamped back into the visible screen area after a resolution or monitor change.

### 优化 / Changed

- **启动时的更新检查不再每次都联网**：同一台电脑 6 小时内只自动检查一次更新（GitHub 匿名接口有次数限制，频繁检查反而容易失败）；设置页手动点「检查更新」不受影响，随时可用。
  The startup update check now runs at most once every 6 hours per machine to avoid GitHub rate limits; the manual "Check for updates" button in settings still works at any time.

---

## [v1.3.8] - 2026-10-10

### 修复 / Fixed

- **网络卡顿时字幕彻底停更**：Google 和 MyMemory 翻译后端之前没有请求超时，网络抖动或被拦截时会一直卡住，字幕不再更新。现在两个后端都加了超时（10 秒/8 秒），卡住自动切换下一个后端。
  Fixed subtitles freezing on network stalls: the Google and MyMemory backends had no request timeout and could block indefinitely. Both now have timeouts (10s/8s) and fall back to the next backend automatically.
- **后端返回空译文导致字幕空白**：空结果现在视同翻译失败，自动回退到下一个后端（大模型/本地模型）兜底。
  Empty translation results are now treated as failures and fall back to the next backend instead of showing a blank line.
- **超长文本误伤 MyMemory 后端**：超过其 500 字符上限的文本不再让整个后端冷却 60 秒，只换下一个后端处理。
  Over-long text no longer triggers a 60-second cooldown of the MyMemory backend.
- **热键被误配成单个字母会劫持键盘**：热键现在必须包含 Ctrl/Alt/Shift/Win 之一，配置写错时设置页会提示并保留原热键。
  Hotkeys now require a modifier key (Ctrl/Alt/Shift/Win); a bare key in the config no longer hijacks that key system-wide.
- **首次启动模型加载完成后"补翻"旧语音**：模型下载期间积压的音频会在模型就绪时丢弃，不再集中翻出一堆过期字幕。
  Audio queued while the model was still downloading is now discarded once the model is ready, instead of producing a burst of stale subtitles.
- **译文含 `<` `>` `&` 时历史行显示异常**：字幕条三行现在统一做转义处理。
  The history line is now escaped like the other two lines, so special characters render literally.

### 优化 / Changed

- **日志不再被实时快照刷屏**：约每秒一条的滚动识别日志改记调试级别，日志页只看得到有用信息。
  Live-snapshot recognition logs moved to debug level so the log page stays readable.
- **示例配置文件与程序默认值同步**（config.example.yaml 补齐 11 个缺失项）。
  config.example.yaml is back in sync with the built-in defaults.

---

## [v1.3.7] - 2026-10-10

### 修复 / Fixed

- **长时间无语音后软件"听不到声音"、不再出字幕**：WASAPI 音频捕获线程遇到音频服务重启/设备被独占抢占/系统休眠等异常时会无声死亡，此前无任何日志且无法自愈。现在捕获线程出错会自动重连（指数退避，1s→15s），并有看门狗每 2 秒检查兜底重建——不再需要手动重启监听。
  Fixed the app silently going deaf after a long quiet period: the WASAPI capture thread could die without any log when the audio service glitched. The capture thread now auto-reconnects with exponential backoff, and a watchdog re-checks it every 2 seconds — no more manual restart of listening.
- **截图翻译弹窗颜色跟随字幕颜色设置**：译文/原文颜色现在与字幕颜色（设置 → 字幕外观 → 颜色）联动，不再固定黄色。
  Screenshot-translation popup now follows the subtitle color settings instead of a hard-coded yellow.

---

## [v1.3.6] - 2026-10-10

### 修复 / Fixed

- **下载完更新包后误关界面需重新下载 750MB**：现在点「软件内下载更新」时会先检查本地是否已有完整且校验通过的安装包（上次下载留下的），有则跳过下载直接进入安装步骤；文件不完整或校验失败才会重新下载。
  No more re-downloading the 750MB package after accidentally closing the update dialog: the updater now reuses a previously downloaded package if it is complete and passes integrity verification, jumping straight to the install step.

---

## [v1.3.5] - 2026-10-10

### 修复 / Fixed

- **每次启动后的第一次截图翻译偶发"未识别到文字"**：旧流程在松开鼠标同一瞬间截取屏幕，选区遮罩层可能还没从屏幕合成器中消失，截到的是被压暗的画面导致 OCR 失败（首次启动时图形管线未预热更容易触发）。现在改为**按下热键的瞬间先冻结屏幕画面**，选区层直接显示这张冻结图，松开后从中裁剪——所见即所截，彻底消除该竞态。
  Fixed the intermittent "no text recognized" on the first screenshot translation after launch: the old flow captured the screen in the same instant the selection overlay disappeared, so it could capture the still-dimmed frame. The screen is now frozen the moment the hotkey fires, the overlay shows that frozen frame, and the selection is cropped from it — what you see is what gets recognized.

---

## [v1.3.4] - 2026-10-09

### 新增 / Added

- **截图翻译弹窗内容可选**：设置 → 字幕外观 → 截图翻译弹窗 → 弹窗内容，可选 双语显示（原文 + 译文）/ 只显示译文 / 只显示原文，与字幕显示模式一致。
  Screenshot-translation popup content mode (Settings → Subtitle Appearance → popup): bilingual, translation only, or original only — same options as the subtitle bar.

### 修复 / Fixed

- **截图翻译弹窗对原文中的特殊字符（如 `<`、`>`、`&`）做了转义处理**，避免日文/代码类文本被误当富文本渲染而显示异常。
  Screenshot popup now escapes special characters (`<`, `>`, `&`) in recognized text, so code-like or symbol-heavy text renders correctly.

---

## [v1.3.3] - 2026-10-09

### 修复 / Fixed

- **点击穿透未真正生效**：字幕窗的"点击穿透"此前只设置了 Qt 属性，在半透明置顶窗口上会被 Windows 忽略，鼠标点击仍被字幕条拦截（游戏里点不到字幕下方的内容）。现在改用系统级窗口样式（WS_EX_TRANSPARENT），鼠标事件在系统层面直接落到字幕下方的窗口，拖动定位时临时关闭穿透不受影响。
  Click-through now actually works: the Qt attribute alone was ignored on translucent topmost windows, so clicks were still blocked by the subtitle bar. The subtitle window now uses the native WS_EX_TRANSPARENT style so mouse events fall through to whatever is underneath (e.g. your game). Manual drag positioning still temporarily disables it as before.

---

## [v1.3.2] - 2026-10-09

### 修复 / Fixed

- **软件内更新后 Temp 目录残留数百 MB 安装包**：更新完成重启后现在会连同下载的 zip 一起清理。
  The downloaded update zip (hundreds of MB) is now cleaned up from the Temp folder after a successful in-app update, instead of being left behind.
- **源码版点"软件内更新"提示不明确**：更新提示现在会明确说明当前运行的是源码版、无法自动替换，并指引改用安装包版本（桌面快捷方式）完成更新。
  The in-app update notice in the source-code build now clearly explains that it cannot replace itself and guides you to update via the packaged build (desktop shortcut) instead.

---

## [v1.3.1] - 2026-10-09

### 修复 / Fixed

- **截图翻译偶发"有道返回异常 errorCode 102"**：截图翻译时已知源语言（如日语）现在会明确传给有道接口，不再依赖自动检测，大幅减少 102 报错。
  Fixed intermittent Youdao "errorCode 102" in screenshot translation: the known source language (e.g. Japanese) is now passed explicitly instead of relying on auto-detection.
- **单条文本翻译失败会拖累后端 60 秒**：有道等后端遇到翻不了的文本（语言不支持/内容异常）时，旧逻辑会把整个后端冷却 60 秒；现在区分"文本级错误"与"服务故障"，前者只换下一个后端重试，不再触发冷却。
  A single untranslatable text no longer cools down a backend for 60s: text-level errors are now distinguished from service failures — the chain moves on to the next backend without penalizing the current one.
- **截图识别到纯符号/数字时不再空调用翻译接口**：直接显示原文，避免无意义的报错日志。
  Screenshot OCR results containing no actual words (symbols/noise only) no longer trigger a translation call; the original text is shown as-is.
- **自动发版日志缺失**：修复 CI 发布流程中版本号变量在 PowerShell 步骤取不到值，导致 GitHub Release 页面丢失更新日志的问题；提取失败时构建将直接报错终止，不再静默发布。
  Fixed CI release notes going missing (the version variable was empty in the PowerShell step); extraction failure now fails the build instead of silently publishing a bare release page.

---

## [v1.3.0] - 2026-10-08

### 新增 / Added

- **界面多语言**：设置 → 主页 → 界面 → 界面语言，支持 中文 / English，覆盖设置窗口、托盘菜单、弹窗提示、字幕状态提示等全部界面文字（重启后完全生效）。
  UI language setting (Settings → Home → Interface → Language): Simplified Chinese or English, covering the settings window, tray menu, dialogs and subtitle status messages (takes full effect after restart).
- **截图翻译弹窗自定义**：设置 → 字幕外观 → 截图翻译弹窗，可调弹窗停留时长（0 = 不自动关闭，点击关闭）、字号、背景不透明度。弹窗现在默认 8 秒自动关闭。
  Customizable screenshot-translation popup: duration (0 = stay until clicked), font size, and background opacity (Settings → Subtitle Appearance). The popup now auto-closes after 8 seconds by default.

### 修复 / Fixed

- **修改热键后热键静默失灵**：同一线程用相同 id 重复注册全局热键会"替换"旧注册，而旧代码先注册新热键再停旧管理器，旧管理器的注销把刚注册的新热键一起删掉了——修改热键后功能即失效（托盘菜单仍可用）。同时修复旧事件过滤器未从 Qt 移除导致的悬挂指针隐患。
  Fixed hotkeys silently dying after being rebound: re-registering the same hotkey id on the same thread *replaces* the old registration, but the old code registered the new hotkey before stopping the old manager — whose unregister then deleted the brand-new registration. Also removed a dangling Qt native-event-filter left behind by the old manager.

---

## [v1.2.2] - 2026-10-08

### 变更 / Changed

- **截图翻译默认热键由 Alt+R 改为 Ctrl+Alt+R**：Alt+R 与 AMD Radeon 显卡面板等常见软件的全局热键冲突，导致部分电脑上注册失败。已自定义过热键的用户不受影响，新安装或未设置过的用户使用新默认值。
  Default screenshot-translation hotkey changed from Alt+R to Ctrl+Alt+R: Alt+R conflicts with common software such as the AMD Radeon overlay, causing registration to fail on some machines. Users who already customized the hotkey are unaffected.

---

## [v1.2.1] - 2026-10-08

### 修复 / Fixed

- **截图翻译中文/日文识别结果多余空格**：Windows OCR 对中日文会逐字加空格（"你 好 世 界"），直接送翻译会影响质量。现在自动清除 CJK 字符之间的空格后再翻译和显示。
  Screenshot translation: Windows OCR inserts a space between every CJK character ("你 好 世 界"). These spaces are now stripped before translation and display.

---

## [v1.2.0] - 2026-10-08

### 新增 / Added

- **截图翻译（OCR）**：按 Alt+R（可在设置页自定义）框选屏幕任意区域 → Windows 内置 OCR 识别文字 → 走当前翻译链 → 在选区旁弹窗显示原文和译文。看漫画、游戏内图片文字、不可复制的界面文字都可以直接翻。识别语言跟随设置的源语言（翻译日语需在 Windows 设置 → 时间和语言 → 语言 中安装日语语言包，否则自动降级到已有语言并记日志提示）。托盘菜单也新增"截图翻译"入口。
  Screenshot translation (OCR): press Alt+R (customizable) to drag-select any screen region → built-in Windows OCR recognizes the text → it goes through your translation chain → a popup next to the region shows original and translation. Great for manga, in-game image text, and non-copyable UI text. OCR language follows the configured source language (Japanese manga requires the Japanese language pack in Windows Settings → Time & Language → Language; otherwise it falls back gracefully).
- **第二个全局热键**：截图翻译热键与启停热键相互独立，均可在设置页点击捕获修改、一键恢复默认，保存后立即生效，无需重启。
  Second global hotkey: the OCR hotkey is independent from the start/stop hotkey — both are rebindable with capture-to-set, one-click restore to default, and apply instantly.

---

## [v1.1.0] - 2026-10-08

### 新增 / Added

- **SenseVoice 极速识别引擎**：设置 → 识别模型 → 识别引擎，新增 SenseVoice 选项（阿里开源，sherpa-onnx 推理）。专为中/英/日/韩/粤优化，CPU 上约 30 倍实时速度（7 秒语音约 0.25 秒出结果），模型加载仅约 1 秒，不占用显卡——显卡可以完全留给游戏。首次使用自动下载约 230MB 模型。看日/英视频强烈推荐；识别引擎切换保存后自动重启生效。
  New SenseVoice engine option (Settings → Recognition): optimized for zh/en/ja/ko/yue, ~30x real-time on CPU (a 7-second clip decodes in ~0.25 s), model loads in ~1 s, and uses no GPU at all. Downloads ~230 MB on first use.

---

## [v1.0.12] - 2026-10-08

### 新增 / Added

- **麦克风输入**：设置 → 主页 → 音频来源，除了系统声音（游戏/视频）外，现在可以选麦克风，用于会议、网课、语音聊天等场景。改动保存后自动重启监听生效。
  Microphone input: Settings → Home → audio source now lists real microphones alongside system audio, for meetings/online classes/voice chat. Applies with an automatic capture restart.
- **开机自动启动**：设置 → 主页 → 界面 → 勾选“开机自动启动”，登录 Windows 后自动托盘常驻。
  Optional “launch on Windows startup” toggle (tray-resident).
- **字幕记录页**：设置 → 字幕记录，回看本次会话的所有定稿字幕（最多 5000 条），可一键导出为带时间戳的 TXT 文本。
  New “Subtitle history” page: review all finalized subtitles of this session (up to 5000) and export them as a timestamped TXT file.

### 其他 / Misc

- 默认大模型名由 `deepseek-chat` 改为正式名称 `deepseek-flash`（DeepSeek V4.1 Flash；旧名官方已停用并被路由到新模型，旧配置不受影响）。
  Default LLM model name updated to `deepseek-flash` (DeepSeek V4.1 Flash). The retired `deepseek-chat` name is routed there by DeepSeek, so existing configs keep working.

---

## [v1.0.11] - 2026-09-30

### 新增 / Added

- **新增 large-v3-turbo 识别档位**：识别精准度接近最大的 large-v3，但专为实时设计（解码层仅 4 层），显卡上速度与 small 相当，追求准确度推荐使用。首次选择需下载约 1.6GB，显存多占约 1GB。
  New `large-v3-turbo` model tier: near-large-v3 accuracy at small-like speed on GPU (turbo is built for real-time use). First use downloads ~1.6 GB and uses ~1 GB more VRAM.
- **识别提示词**：设置 → 识别模型 → 识别提示词，填入作品名/角色名/术语（如“原神 派蒙 元素爆发”），专有名词识别明显更准。改动立即生效，无需重载模型。
  Recognition prompt: tell the recognizer background vocabulary (show/character names, terminology) for noticeably better proper-noun accuracy. Applies instantly without reloading the model.
- **int8_float16 计算精度选项**（cuda）：比 float16 更快、显存更省，质量几乎无损。
  New `int8_float16` compute type for CUDA: faster and less VRAM than float16 with nearly identical quality.

### 优化 / Improved

- **模型加载后自动预热**：加载完成即跑一遍静音识别，提前完成 CUDA 内核编译与调优，消除第一句话的 1~2 秒卡顿。
  Warm-up pass right after model load (CUDA kernels pre-compiled), removing the 1–2 s stall on the first sentence.
- **识别改为单遍模式**：旧版遇到嘈杂音频（游戏 BGM/音效）会触发升温重试、最多重复 8 遍，是长时间使用后延迟越积越高的隐藏原因之一。现在固定单遍出结果，杜绝延迟突刺。
  Single-pass recognition: the old temperature-fallback could re-run a noisy segment up to 8 times, a hidden cause of growing latency during long sessions. Now it always decodes in one pass.

---

## [v1.0.10] - 2026-09-30

### 新增 / Added

- **自定义全局热键**：设置 → 主页 → 全局热键，点击按钮后按下新组合键（Ctrl/Alt/Shift/Win + 字母/数字/F1~F12），保存后立即生效；旁边有"恢复默认 (Alt+T)"按钮。新热键被其他程序占用时会提示并保留原热键。托盘菜单的快捷键提示文字同步更新。
  Customizable global hotkey: press any Ctrl/Alt/Shift/Win + key combo in Settings → Home. Takes effect immediately on save, with a "restore default (Alt+T)" button; conflicts are detected and the old hotkey is kept.
- **新版本主动提醒**：软件启动后自动静默检查一次更新，发现新版本时托盘弹通知，点击通知直接打开设置页。
  Startup update check: a tray notification appears when a new version is available; clicking it opens the settings page.
- **软件内下载更新（镜像优先，GitHub 保底）**：发现新版本后可直接在软件内下载——优先依次尝试国内 GitHub 加速镜像（ghfast.top / gh-proxy.com / ghproxy.net），全部失败才用 GitHub 直连；带进度条、可取消；下载完成自动校验（zip 完整性 + GitHub 官方 sha256），确认后自动替换旧文件并重启，你的配置和已下载的模型都会保留。
  In-app update download: tries China-friendly GitHub mirrors first, falls back to GitHub direct; progress bar with cancel; verifies zip integrity and official sha256; then replaces files and restarts automatically, preserving your config and downloaded models.

### 修复 / Fixed

- **设置页改动识别/翻译参数可能不生效**：设置页与主程序共享同一个配置对象，导致"改动检测"永远认为没变化，修改识别模型等参数后不会自动重建。现在用独立快照对比，参数改动可靠生效。
  Changing recognition/translation settings could silently do nothing because the change-detection compared the shared config object against itself. A snapshot-based comparison now reliably detects changes.

---

## [v1.0.9] - 2026-09-30

### 新增 / Added

- **单实例运行**：重复双击快捷方式不再开出多个软件窗口，而是把已运行实例的设置页弹到前台（和其他桌面软件行为一致）。
  Single-instance: launching the app again now brings the running instance's settings window to the front instead of spawning a second copy.

### 修复 / Fixed

- **"热键被占用"误报**：之前多开的每个实例都会抢同一个全局热键，只有第一个能注册成功，其余实例报"alt+t 被其他程序占用"——占用的其实是自己。单实例化后此问题消除。
  The "hotkey alt+t is occupied" warning was caused by duplicate instances of this app competing for the same global hotkey. Single-instance enforcement removes the conflict.
- **模型加载失败：Requested float16 compute type...**：当 GPU 后端本次不可用（驱动/显存/缺库）时，float16 不被支持，旧版直接报错罢工。现在自动降级：同设备 int8 → CPU int8，并在日志中记录降级过程。
  Whisper model loading now falls back automatically (float16 → int8 → CPU int8) instead of failing outright when the GPU backend is unavailable.

---

## [v1.0.8] - 2026-09-30

### 修复 / Fixed

- **MyMemory 后端永远失败**：whisper 给的是 en/zh 短语言码，MyMemory 要求 en-US/zh-CN 格式，导致该后端一直报 "No support for the provided language"，从未成功过。已修正语言码映射。
  MyMemory backend never worked: whisper's short language codes (en) are now mapped to MyMemory's format (en-US).
- **有道频繁触发限流（411 请求频率过快）**：实时快照每 0.8 秒都会翻译一次尾部文字，即使尾部没变也重复请求。现在尾部内容不变时直接复用上次译文，大幅减少在线翻译请求量。
  Live snapshots no longer re-translate an unchanged tail, greatly reducing online translation calls that were tripping Youdao's rate limit.
- **NLLB 离线模型下载偶发失败**：下载失败时现在会记录完整错误堆栈，并 5 秒后自动重试一次。
  NLLB model download failures now log a full traceback and retry once automatically.
- **日志查看时滚动条被弹回顶部**：日志页每 2 秒自动刷新会重置滚动位置。现在翻阅历史时保持你的滚动位置，只有停在底部时才跟随最新日志。
  Log viewer no longer resets the scroll position on auto-refresh while you're reading history; it only follows new entries when you're already at the bottom.

---

## [v1.0.7] - 2026-09-30

### 修复 / Fixed

- **停止后再开始可能永远不出字幕（严重）**：旧版"停止监听"会往任务队列里塞一个结束标记；这个标记如果没被及时消费掉，下次"开始监听"时新线程会立刻把它吃掉并退出——之后所有语音都进队列但无人处理，表现为字幕完全不出现、日志只剩丢弃警告。现在停止时改为等待线程自然退出，启动时清空队列残留，从根上消除这个问题。
  Fixed a critical bug where toggling stop→start could permanently break subtitles: a leftover stop-marker in the queue was immediately consumed by the new worker thread, killing it. Stop now waits for threads to exit, and start purges queue leftovers.
- **线程意外死亡无痕迹**：VAD 线程和识别线程增加了崩溃日志与退出日志；识别线程异常退出时字幕条会提示"请停止后重新开始"。
  VAD/worker threads now log unexpected exits, and the subtitle bar warns if the worker thread dies.

### 排查工具 / Internal

- 流水线线程增加"代数"标记：重启后旧线程即使因长任务滞留也会自动退出，不会和新线程抢任务。
  Pipeline threads carry a generation marker so stale threads from a previous session retire themselves.

---

## [v1.0.6] - 2026-09-30

### 修复 / Fixed

- **字幕延迟越积越多**：之前所有待处理语音排在同一个队列里（最多 8 条，每条最长 10 秒），一旦某条处理慢了，队列逐渐堆满，积压的旧段落仍按顺序慢慢上屏，导致字幕落后视频越来越多。现在：
  - 实时快照队列容量为 1，新快照直接替换旧快照（旧快照是同一段话的过期识别，处理它纯属浪费）
  - 定稿段落单独一个小队列（3 条），满了丢弃**最旧的**而不是最新的，宁可跳句也不让字幕越落越远
  - 段落定稿时自动清掉它之前滞留的过期快照
  - 发生丢弃时日志会记录"处理跟不上语速"，方便排查
  Subtitle lag no longer accumulates: live snapshots now keep only the newest one (older snapshots of the same utterance are worthless), finalized segments use a small drop-oldest queue, and stale snapshots are purged when a segment finalizes.

---

## [v1.0.5] - 2026-09-30

### 新增 / Added

- **字幕内容模式**：设置 → 字幕外观新增"字幕内容"选项，可切换 双语显示 / 只显示译文 / 只显示原文，支持实时预览。
  New "subtitle content" option: bilingual / translation only / original only, with live preview.
- **大模型流式翻译**：设置 → 翻译服务新增"流式输出"开关（默认开）。开启后译文逐字上屏，不用等整句翻完，观感接近同传。仅当"大模型 API"后端实际承担翻译时生效——想体验它，请把大模型 API 移到后端优先级第一位。
  New "streaming output" toggle for the LLM API backend (on by default): translations appear word-by-word instead of all at once. Applies when the LLM backend actually handles the translation — move it to the top of the backend priority list to experience it.

### 优化 / Changed

- **翻译连接复用**：大模型 API 翻译改为长连接，每次翻译省 0.2~0.5 秒的握手开销（有道此前已是长连接）。
  LLM API translation now reuses a persistent HTTP connection, saving 0.2~0.5s of handshake per call.
- **默认参数调快**：语音停顿判定 400ms → 250ms（句子定稿更快），快照间隔 1.5s → 0.8s（实时字幕更跟手）。已有用户的 config.yaml 不会被覆盖，可在配置文件中手动调整 vad 段。
  Faster defaults: VAD silence threshold 400ms → 250ms (sentences finalize sooner), snapshot interval 1.5s → 0.8s (more responsive live captions). Existing config.yaml files keep their values — edit the vad section manually if desired.

---

## [v1.0.4] - 2026-09-30

### 优化 / Changed

- **模型就绪提示**：模型加载完成后字幕条会显示"模型已就绪，开始监听"，不再需要猜测什么时候加载完。
  The subtitle bar now shows a "model ready, listening" message once model loading finishes.
- **日志不再误导**：之前每次按开始监听，日志都会写一句"首次启动需加载模型"（实际模型早已加载好）；现在只在真正加载模型时才记录"模型加载中"，模型已在内存时直接记"已开始监听"。
  The log previously printed "first-run model loading" on every start even when models were already loaded; it now only mentions loading when a load is actually happening.

---

## [v1.0.3] - 2026-09-30

### 新增 / Added

- **创作者署名**：设置页"关于"区域新增作者（Twilight719）与 GitHub 仓库链接（可点击跳转）。
  Settings → About now shows the author (Twilight719) and a clickable link to the GitHub repository.
- **开源协议文件**：补充 MIT LICENSE 文件；README 明确：借鉴或二次开发请标明原作者与仓库地址。
  Added the MIT LICENSE file; READMEs now ask that adaptations and derivative works credit the original author and link back to this repository.

---

## [v1.0.2] - 2026-09-30

### 修复 / Fixed

- **打包版"检查更新"报 HTTPS 证书错误**：打包环境漏装 `truststore`（用 Windows 系统证书库校验 HTTPS 的库），导致在网络存在 TLS 拦截的环境中检查更新失败。已将其加入打包清单。
  Fixed "check for updates" failing with an SSL certificate error in the packaged build: `truststore` (which validates HTTPS against the Windows system certificate store) was not bundled. It is now included in the build.
- **网络错误提示过长**：检查更新失败时原本会显示一整段英文堆栈，现在精简为一句中文提示（如"无法连接 GitHub（请检查网络或代理）"），完整错误仍记录在日志中。
  Network error messages shown in the settings window were a long raw exception dump; they are now concise one-line messages, with details still written to the log file.

---

## [v1.0.1] - 2026-09-30

### 修复 / Fixed

- **打包版启动即崩溃**：窗口模式（无控制台）下 `sys.stderr` 为 `None`，`faulthandler` 初始化直接抛异常导致程序无法启动（双击 exe / 桌面快捷方式均受影响）。启动时现在会把空标准流重定向到空设备。
  Fixed the packaged build crashing on startup: in windowed mode (no console) `sys.stderr` is `None`, which made `faulthandler` initialization raise. Null stdio streams are now redirected to the null device at startup.
- **桌面快捷方式中文名乱码**：创建快捷方式的 PowerShell 脚本保存为无 BOM 的 UTF-8，被 Windows PowerShell 5.1 按 GBK 误读。脚本已改为带 BOM 的 UTF-8。
  Fixed garbled Chinese characters in the desktop shortcut name: the shortcut script was saved as UTF-8 without BOM, which Windows PowerShell 5.1 misreads as GBK. The script is now saved with a BOM.

---

## [v1.0.0] - 2026-09-29

首个公开发布版本。 / First public release.

### 功能 / Features

- **实时字幕流水线**：捕获系统扬声器回环音频 → Silero VAD 语音分段 → faster-whisper 本地识别 → 翻译 → 悬浮字幕窗显示。
  Real-time caption pipeline: system audio loopback capture → Silero VAD segmentation → local faster-whisper recognition → translation → floating subtitle overlay.
- **语音识别**：faster-whisper，支持 tiny / base / small / medium 档位，CUDA（float16）或 CPU（int8），可调 beam size；首次运行自动从镜像下载模型并显示进度。
  Speech recognition via faster-whisper with tiny/base/small/medium model sizes, CUDA (float16) or CPU (int8), adjustable beam size; models download automatically on first run with progress display.
- **语言**：源语言自动检测，也可手动锁定中/英/日/韩/俄；目标语言可自由设置为这五种之一。
  Source language auto-detection with optional manual lock to Chinese/English/Japanese/Korean/Russian; target language freely selectable among these five.
- **翻译后端链**：有道网页翻译 → 大模型 API（OpenAI 兼容，默认 DeepSeek，可填自己的 key）→ MyMemory → 本地 NLLB 模型，按顺序自动回退。
  Translation backend chain with automatic fallback: Youdao web → LLM API (OpenAI-compatible, DeepSeek by default, bring your own key) → MyMemory → local NLLB model.
- **实时快照字幕**：说话过程中每隔约 1.5 秒出一次快照，配合 LocalAgreement 策略让已定稿部分稳定、尾部滚动，兼顾及时性和可读性。
  Live partial captions every ~1.5s during speech with a LocalAgreement-style strategy: confirmed text stays stable while the tail keeps updating.
- **字幕窗口**：无边框悬浮窗，可调字体大小、字幕条宽度、背景透明度、原文/译文颜色、淡出时间、位置（支持手动拖拽定位）、点击穿透开关。
  Borderless overlay with adjustable font size, bar width, background opacity, source/translation text colors, fade-out time, position (drag-to-place supported), and click-through toggle.
- **设置界面**：类 app 的图形化设置页，含外观实时预览、恢复默认（带二次确认）、运行状态与统计、日志查看、音频设备选择、模型档位等；设置项均附说明文字。
  App-style settings window with live style preview, restore-defaults (with confirmation), runtime status and stats, log viewer, audio device selection, model options; every setting includes a short explanation.
- **全局热键**：默认 Alt+T 启停监听；托盘图标双击启停、右键打开设置/退出；热键被占用时降级提示不崩溃。
  Global hotkey (Alt+T by default) to start/stop listening; tray icon double-click toggles, right-click opens settings/quit; hotkey conflicts degrade gracefully.
- **耳机插拔自适应**：监听默认输出设备时，每 2 秒检测默认设备变化（如插拔耳机），自动切换到新的回环源。
  Automatic audio source switching: when listening to the default output, device changes (e.g. plugging in headphones) are detected every 2 seconds and capture follows the new device.
- **日志**：滚动日志文件（单文件 2MB，保留 2 份，总量约 6MB 封顶），设置页内可直接查看。
  Rotating log files (2 MB each, 2 backups, ~6 MB total cap), viewable directly in the settings window.
- **检查更新**：设置页一键查询 GitHub Releases 是否有新版本。
  One-click update check against GitHub Releases in the settings window.
- **打包发布**：PyInstaller onedir 打包，模型不含在包内（首次运行自动下载），解压即用无需安装 Python。
  Distributed as a PyInstaller onedir build; models are not bundled (downloaded on first run). No Python installation required.

[v1.3.0]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.3.0
[v1.2.2]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.2.2
[v1.2.1]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.2.1
[v1.2.0]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.2.0
[v1.1.0]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.1.0
[v1.0.12]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.0.12
[v1.0.11]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.0.11
[v1.0.10]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.0.10
[v1.0.9]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.0.9
[v1.0.8]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.0.8
[v1.0.7]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.0.7
[v1.0.6]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.0.6
[v1.0.5]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.0.5
[v1.0.4]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.0.4
[v1.0.3]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.0.3
[v1.0.2]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.0.2
[v1.0.1]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.0.1
[v1.0.0]: https://github.com/Twilight719/realtime-translate-subtitles/releases/tag/v1.0.0
