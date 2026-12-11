# Fluency Random Drill (Anki Add-on)

An infinite, stateless random practice add-on for Anki designed for **fluency and speed-recall drills** — with **zero scheduling or `revlog` pollution**.

[中文说明](#中文说明)

<img width="480" alt="Fluency Random Drill Screenshot" src="https://github.com/user-attachments/assets/1da667f9-693e-4dbe-8018-a3012952c4c0" />

---

## Why This Add-on?

Anki's native reviewer and filtered decks are built around spaced repetition (SRS) and sampling without replacement. When you want to train raw recall fluency (e.g., months, numbers, verb conjugations, audio reflexes) with irregular repetition — such as seeing `January → January → March → January` — Anki's built-in queues get in the way and record noisy review logs.

**Fluency Random Drill** opens a lightweight, read-only practice window that reuses Anki's native card renderer (text, images, audio, ruby/furigana, dark mode) while leaving your scheduling algorithm (SM-2, FSRS, RWKV, etc.) completely untouched.

## Features

* **Zero Data Pollution:** Strictly read-only queries (`find_cards` / `get_card`). Never writes to `revlog` and never alters due dates or memory states.
* **Three Sampling Modes:**
  * **Strict Random (With Replacement)** *(Default)*: Independent uniform random draw on every card; natural back-to-back repeats can occur.
  * **Random (No Back-to-Back Repeat)**: Random with replacement, avoiding drawing the exact same card twice in a row.
  * **Shuffle Cycle**: Random without replacement; automatically reshuffles when a round completes.
* **Searchable Deck Picker (`D`):** Lists all decks with real-time multi-keyword filtering and full keyboard navigation (`↑`/`↓`, `Enter`, `Esc`).
* **Flexible Pool Filtering:** Supports Anki search syntax (e.g., `tag:jlpt -tag:skip`) plus toggles for Suspended, Buried, and New cards. *(Tip: Suspend a dedicated drill deck to keep it completely out of your main review queue while still practicing it here.)*
* **Native Rendering & Audio:** Full support for card templates, CSS, dark mode, `[sound:...]` autoplay, and one-key replay (`R`).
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
| Replay Audio | `R` |
| Edit Current Note | `E` |
| Open Searchable Deck Picker | `D` |

All shortcuts and language preferences can be customized in **Tools → Add-ons → Fluency Random Drill → Config**.

## Related Projects

- **[repeated-listening](https://github.com/ramen-curator/repeated-listening)**: A zero-dependency, single-file browser trainer implementing Paul Nation's *Activity 6.1: Repeated Listening* — featuring a full pointing/quiz recognition board, browser TTS, and progressive speed/pause controls for listening decoding drills without Anki.

## License

Licensed under the [GNU AGPL-3.0](LICENSE).

---

## 中文说明

**流利度无限随机训练（Fluency Random Drill）** 是一款面向桌面端 Anki 的轻量级无限随机刷题插件。它专为语言反应速度、听力反射与高频流利度训练设计，**完全不写入复习日志（`revlog`），不干扰任何记忆调度算法**。

### 核心特性

* **零数据污染：** 仅对牌组执行只读查询，不改变卡片到期时间，不影响 SM-2、FSRS、RWKV 等任何调度模型的数据与统计。
* **三种随机抽样模式：**
  * **严格有放回随机（默认）：** 每次独立等概率抽题，允许自然出现连续命中同一张卡片（如：一月 → 一月 → 三月 → 一月）。
  * **有放回（避免连续重复）：** 随机抽题但避免连续两次抽到同一张。
  * **不放回循环洗牌：** 每轮走完所有卡片后自动重新洗牌并进入下一轮。
* **可搜索牌组选择器（快捷键 `D`）：** 仿 Anki 添加笔记界面，展开全量牌组列表并支持空格分隔的多关键字实时搜索与纯键盘选择。
* **完整支持暂停卡与搜索过滤：** 可勾选是否包含已暂停、已搁置、新卡片，并支持标准 Anki 搜索语法（如 `tag:jlpt`）。推荐将流利度素材牌组全部暂停，彻底隔离日常复习队列。
* **原生渲染与音频支持：** 完整保留多语种排版、假名注音、图片、深色模式以及音频自动播放与重播（`R`）。
* **训练中快捷编辑（`E`）：** 刷题时按 `E` 直接编辑当前笔记，关闭后立即刷新当前卡片。

### 使用方法

安装并重启 Anki 后，从顶部菜单栏点击 **工具 → 流利度无限随机训练** 启动。快捷键和界面语言均可在 **工具 → 插件 → 配置** 中自定义。

### 相关项目

- **[repeated-listening](https://github.com/ramen-curator/repeated-listening)**：无需安装 Anki 的单文件网页版流利度训练器，基于 Paul Nation《学语言你需要知道什么》中的“活动 6.1：重复听”，提供看板指认/测验模式、浏览器离线 TTS 播报以及语速与停顿间隔的递进提速训练。
