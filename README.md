# Fluency Random Drill (Anki Add-on)

A truly read-only, stateless random practice add-on for Anki — ideal for **speed-recall drills, cramming, and custom study across any subject**, with **zero `revlog` pollution and zero sibling burying**.

[中文说明](#中文说明)

<img width="480" alt="Fluency Random Drill Screenshot" src="https://github.com/user-attachments/assets/a115821e-60e3-4ecd-a917-d3e5ba50f191" />

---

## Why This Add-on?

Anki's native reviewer and Filtered Decks are tightly coupled to spaced repetition (SRS): even when rescheduling is disabled, Filtered Decks still write to `revlog`, bury interday siblings, and walk through cards without replacement.

**Fluency Random Drill** opens a lightweight, **strictly read-only** practice window that works for any subject (languages, exams, medicine, coding, facts, audio reflexes). It reuses Anki's native card renderer (text, images, audio, ruby/furigana, dark mode) while leaving your scheduling algorithm (SM-2, FSRS, RWKV, etc.) and review history completely untouched.

> **Note:** For active SRS cards, hiding frequent extra practice from Anki can affect FSRS/SM-2 scheduling accuracy. This add-on is primarily intended for dedicated/suspended drill decks or deliberate read-only sessions.

## Features

* **100% Read-Only (Zero Data Pollution):** Only performs read-only queries (`find_cards` / `get_card`). Never writes to `revlog`, never buries siblings, and never alters due dates or memory states.
* **Three Sampling Modes:**
  * **Strict Random (With Replacement)** *(Default)*: Independent uniform random draw on every card; natural back-to-back repeats can occur (e.g., `January → January → March → January`).
  * **Random (No Back-to-Back Repeat)**: Random with replacement, avoiding drawing the exact same card twice in a row.
  * **Shuffle Cycle**: Random without replacement; automatically reshuffles when a round completes.
* **In-Memory "Again" Retry (`A`):** Forgot a card? Press `A` on the answer side to bring it back after a few cards (default `3–5`, configurable) without touching your Anki database. In **Shuffle Cycle** mode, queued `Again` cards are always finished before starting a new round.
* **Searchable Deck Picker (`D`):** Lists all decks with real-time multi-keyword filtering and full keyboard navigation (`↑`/`↓`, `Enter`, `Esc`).
* **Flexible Pool Filtering:** Supports Anki search syntax (e.g., `tag:exam -tag:skip`) plus toggles for Suspended, Buried, and New cards. *(Tip: Suspend a dedicated drill deck to keep it completely out of your main review queue while still practicing it here.)*
* **Native Rendering & Audio:** Full support for card templates, CSS, dark mode, `[sound:...]` autoplay, and one-key replay (`R`).
* **Temporary Voice Recording (`Shift+V` / `V`):** Mirrors Anki's native reviewer voice check — press `Shift+V` to record your own voice and `V` to play it back. Recordings stay available when flipping to the answer side for easy shadowing comparison, and are stored only in temporary files (never added to `collection.media`) with automatic cleanup on the next card or when closing the window.
* **Quick Note Edit (`E`):** Edit the current note in place and immediately re-render without leaving the drill.
* **Bilingual UI & Persistent Settings:** Automatically switches between English and Simplified Chinese based on Anki's language setting; remembers last deck, filters, sampling mode, and window size.

## Installation

### Option 1: AnkiWeb (Recommended)

1. Open Anki → **Tools** → **Add-ons** → **Get Add-ons...**
2. Enter code: [`614246555`](https://ankiweb.net/shared/info/614246555)
3. Restart Anki.

### Option 2: Manual Install (`.ankiaddon`)

1. Download `fluency_random_drill.ankiaddon` from the [Releases](https://github.com/ramen-curator/anki-fluency-random-drill/releases) page.
2. Double-click the file or use **Tools** → **Add-ons** → **Install from file...**
3. Restart Anki.

## Usage & Default Shortcuts

Launch from **Tools → Fluency Random Drill**.

| Action | Default Shortcut |
| :--- | :--- |
| Show Answer / Next Card | `Space` / `Enter` |
| Again (Show Again After a Few Cards) | `A` |
| Replay Audio | `R` |
| Record Own Voice (Temporary) | `Shift+V` |
| Replay Recorded Voice | `V` |
| Edit Current Note | `E` |
| Open Searchable Deck Picker | `D` |

All shortcuts, retry delay (`again_delay_min` / `again_delay_max`), and language preferences can be customized in **Tools → Add-ons → Fluency Random Drill → Config**.

## Related Projects

* **[repeated-listening](https://github.com/ramen-curator/repeated-listening)**: A zero-dependency, single-file browser trainer implementing Paul Nation's *Activity 6.1: Repeated Listening* — featuring a full pointing/quiz recognition board, browser TTS, and progressive speed/pause controls for listening decoding drills without Anki.

## License

Licensed under the [GNU AGPL-3.0](LICENSE).

---

## 中文说明

**流利度无限随机训练（Fluency Random Drill）** 是一款面向桌面端 Anki 的轻量级、**完全只读**的随机刷题插件。无论是外语流利度与听力反射训练，还是考前突击、专业知识与各类非语言牌组刷题，它都能作为 Anki 原生筛选牌组的真正只读替代方案——**不写入 `revlog`、不搁置兄弟卡片、不干扰任何记忆调度算法**。

> **提示：** 对于日常处于活跃复习状态的 SRS 卡片，在 Anki 之外频繁额外练习而不记录日志，可能会影响 FSRS/SM-2 的排期准确度。本插件主要推荐用于独立的已暂停刷题牌组，或明确需要只读练习的场景。

### 核心特性

* **100% 只读与零数据污染：** 仅对牌组执行只读查询，不改变卡片到期时间，不搁置同笔记兄弟卡，不影响 SM-2、FSRS、RWKV 等任何调度模型的数据与统计。
* **三种随机抽样模式：**
  * **严格有放回随机（默认）：** 每次独立等概率抽题，允许自然出现连续命中同一张卡片（如：一月 → 一月 → 三月 → 一月）。
  * **有放回（避免连续重复）：** 随机抽题但避免连续两次抽到同一张。
  * **不放回循环洗牌：** 每轮走完所有卡片后自动重新洗牌并进入下一轮。
* **纯内存“重来”队列（`A`）：** 在背面按下 `A` 键，可将未答出的卡片加入短期重现队列，间隔几题（默认 `3–5` 题，可自定义）后再次出现，全程不写入数据库；在“不放回循环洗牌”模式下，待重练卡片会在进入下一轮前全部出完。
* **可搜索牌组选择器（快捷键 `D`）：** 仿 Anki 添加笔记界面，展开全量牌组列表并支持空格分隔的多关键字实时搜索与纯键盘选择。
* **完整支持暂停卡与搜索过滤：** 可勾选是否包含已暂停、已搁置、新卡片，并支持标准 Anki 搜索语法（如 `tag:jlpt`）。推荐将专用刷题素材牌组全部暂停，彻底隔离日常复习队列。
* **原生渲染与音频支持：** 完整保留多语种排版、假名注音、图片、深色模式以及音频自动播放与重播（`R`）。
* **临时录音与回放（`Shift+V` / `V`）：** 复刻 Anki 原生复习界面的跟读自检体验——按 `Shift+V` 临时录音，按 `V` 随时回放自己的声音。正面录音后翻到背面仍会保留，方便听完原音后即时对比发音；录音仅保存在临时目录，不写入媒体库（`collection.media`），切题或关闭窗口后自动清理。
* **训练中快捷编辑（`E`）：** 刷题时按 `E` 直接编辑当前笔记，关闭后立即刷新当前卡片。

### 使用方法

安装并重启 Anki 后，从顶部菜单栏点击 **工具 → 流利度无限随机训练** 启动。快捷键、重来间隔题数与界面语言均可在 **工具 → 插件 → 配置** 中自定义。

### 相关项目

* **[repeated-listening](https://github.com/ramen-curator/repeated-listening)**：无需安装 Anki 的单文件网页版流利度训练器，基于 Paul Nation《学语言你需要知道什么》中的“活动 6.1：重复听”，提供看板指认/测验模式、浏览器离线 TTS 播报以及语速与停顿间隔的递进提速训练。
