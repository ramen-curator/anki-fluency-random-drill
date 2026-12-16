# Fluency Random Drill - Configuration

* **`language`**: UI language. Supported values: `"auto"` (follows Anki client language), `"en"`, `"zh"`.
* **`sampling_mode`**: Random draw strategy.
  * `"with_replacement"` (Default): Strict i.i.d. random sampling. Every card has an equal probability on every draw; consecutive repeats can occur naturally.
  * `"no_immediate_repeat"`: Random with replacement, avoiding drawing the exact same card twice in a row (when the pool has more than 1 card).
  * `"shuffle_cycle"`: Random without replacement; automatically reshuffles and starts a new round once all cards in the pool have been seen.
* **`last_deck`**: Last selected deck name. `""` selects the active deck; `"__ALL__"` selects all decks.
* **`search_filter`**: Optional Anki search syntax filter applied on top of the selected deck (e.g., `tag:jlpt`, `note:Basic`, `-tag:skip`).
* **`include_suspended` / `include_buried` / `include_new`**: Control whether suspended, buried, or new cards are included in the drill pool.
* **`autoplay_audio`**: Automatically play front/back audio when a card side is shown.
* **`again_delay_min` / `again_delay_max`**: Number of intervening cards before a card marked **Again** reappears in the current session (default: `3` to `5`). Stored in memory only; never writes to `revlog`.
* **`window_width` / `window_height`**: Remembered drill dialog size in pixels.
* **`shortcuts`**: Keyboard shortcuts (set to `""` to disable a shortcut).
  * `primary` / `primary_alt`: Show Answer / Next Card (default: `"Space"` / `"Return"`).
  * `again`: Mark current card as Again on the answer side to see it again soon (default: `"A"`).
  * `replay_audio`: Replay audio on the current side (default: `"R"`).
  * `edit_card`: Edit the current card's note (default: `"E"`).
  * `choose_deck`: Open the searchable deck picker dialog (default: `"D"`).
  * `menu_open`: Optional global shortcut in Anki's Tools menu (e.g., `"Ctrl+Shift+D"`). Requires Anki restart after changing.
  * `record_voice`: Record your own voice temporarily for the current card (default: `"Shift+V"`).
  * `replay_voice`: Replay your recorded voice for the current card (default: `"V"`).

---

# 流利度无限随机训练 - 配置说明

* **`language`**：界面语言。可选 `"auto"`（自动跟随 Anki 客户端语言）、`"en"`（英文）、`"zh"`（简体中文）。
* **`sampling_mode`**：随机抽样模式。
  * `"with_replacement"`（默认）：严格有放回随机，每次独立等概率抽取，可能连续抽到同一张卡片。
  * `"no_immediate_repeat"`：有放回随机，但避免连续两次抽到同一张（题库大于 1 张时生效）。
  * `"shuffle_cycle"`：不放回洗牌循环，每轮全部走完后自动重新打乱并进入下一轮。
* **`last_deck`**：上次选择的牌组。留空 `""` 默认当前选中牌组，`"__ALL__"` 表示全部牌组。
* **`search_filter`**：附加的 Anki 搜索语法过滤条件（例如 `tag:jlpt`、`-tag:ignore`）。
* **`include_suspended` / `include_buried` / `include_new`**：控制题库是否包含已暂停、已搁置或新卡片。
* **`autoplay_audio`**：翻面或抽题时自动播放对应面的音频。
* **`again_delay_min` / `again_delay_max`**：按下 **重来 (Again)** 后，间隔多少题再次出现该卡片（默认 `3` 到 `5` 题）。纯内存队列，不写入复习日志。
* **`window_width` / `window_height`**：记忆的训练窗口宽度与高度（单位：像素）。
* **`shortcuts`**：自定义快捷键（设为 `""` 可禁用对应快捷键）。
  * `primary` / `primary_alt`：显示答案 / 下一题（默认 `"Space"` / `"Return"`）。
  * `again`：在背面将当前卡片加入短期重现队列，间隔几题后再练一次（默认 `"A"`）。
  * `replay_audio`：重播当前面音频（默认 `"R"`）。
  * `edit_card`：编辑当前卡片对应的笔记（默认 `"E"`）。
  * `choose_deck`：打开可搜索的牌组选择弹窗（默认 `"D"`）。
  * `menu_open`：Anki 顶部“工具”菜单的全局启动快捷键（例如 `"Ctrl+Shift+D"`），修改后需重启 Anki 生效。
  * `record_voice`：为当前卡片临时录音，不写入媒体库（默认 `"Shift+V"`）。
  * `replay_voice`：回放当前卡片刚刚录制的声音（默认 `"V"`）。