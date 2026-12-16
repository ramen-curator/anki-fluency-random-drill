import copy
import inspect
import json
import os
import random
from typing import Any, Callable, Dict, List, Optional, Tuple

from anki.cards import Card
from anki.notes import Note
from aqt import dialogs, gui_hooks, mw
from aqt.editor import Editor
from aqt.qt import (
    QAction,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QEvent,
    QHBoxLayout,
    QKeySequence,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QShortcut,
    Qt,
    QVBoxLayout,
    QWidget,
    pyqtSignal,
)
from aqt.sound import av_player, play_clicked_audio
from aqt.theme import theme_manager
from aqt.utils import showInfo, tooltip
from aqt.webview import AnkiWebView

try:
    from aqt.sound import record_audio
except Exception:
    record_audio = None

try:
    from anki.sound import SoundOrVideoTag
except Exception:
    SoundOrVideoTag = None

try:
    from anki import lang as anki_lang
except Exception:
    anki_lang = None


# ---------------------------------------------------------------------------
# Qt5 / Qt6 兼容常量与工具函数
# ---------------------------------------------------------------------------

NO_FOCUS = Qt.FocusPolicy.NoFocus if hasattr(Qt, "FocusPolicy") else Qt.NoFocus
CLICK_FOCUS = Qt.FocusPolicy.ClickFocus if hasattr(Qt, "FocusPolicy") else Qt.ClickFocus
USER_ROLE = Qt.ItemDataRole.UserRole if hasattr(Qt, "ItemDataRole") else Qt.UserRole
KEY_ESCAPE = Qt.Key.Key_Escape if hasattr(Qt, "Key") else Qt.Key_Escape
KEY_UP = Qt.Key.Key_Up if hasattr(Qt, "Key") else Qt.Key_Up
KEY_DOWN = Qt.Key.Key_Down if hasattr(Qt, "Key") else Qt.Key_Down
KEY_PAGE_UP = Qt.Key.Key_PageUp if hasattr(Qt, "Key") else Qt.Key_PageUp
KEY_PAGE_DOWN = Qt.Key.Key_PageDown if hasattr(Qt, "Key") else Qt.Key_PageDown
KEY_RETURN = Qt.Key.Key_Return if hasattr(Qt, "Key") else Qt.Key_Return
KEY_ENTER = Qt.Key.Key_Enter if hasattr(Qt, "Key") else Qt.Key_Enter
EVENT_KEY_PRESS = QEvent.Type.KeyPress if hasattr(QEvent, "Type") else QEvent.KeyPress
WINDOW_SHORTCUT = (
    Qt.ShortcutContext.WindowShortcut
    if hasattr(Qt, "ShortcutContext")
    else Qt.WindowShortcut
)
BTN_OK = (
    QDialogButtonBox.StandardButton.Ok
    if hasattr(QDialogButtonBox, "StandardButton")
    else QDialogButtonBox.Ok
)
BTN_CANCEL = (
    QDialogButtonBox.StandardButton.Cancel
    if hasattr(QDialogButtonBox, "StandardButton")
    else QDialogButtonBox.Cancel
)
BTN_CLOSE = (
    QDialogButtonBox.StandardButton.Close
    if hasattr(QDialogButtonBox, "StandardButton")
    else QDialogButtonBox.Close
)
DIALOG_ACCEPTED = (
    QDialog.DialogCode.Accepted
    if hasattr(QDialog, "DialogCode")
    else QDialog.Accepted
)

ALL_DECKS_TOKEN = "__ALL__"

DEFAULT_CONFIG: Dict[str, Any] = {
    "language": "auto",
    "sampling_mode": "with_replacement",
    "last_deck": "",
    "search_filter": "",
    "include_suspended": True,
    "include_buried": True,
    "include_new": True,
    "autoplay_audio": True,
    "again_delay_min": 3,
    "again_delay_max": 5,
    "window_width": 840,
    "window_height": 620,
    "shortcuts": {
        "primary": "Space",
        "primary_alt": "Return",
        "again": "A",
        "replay_audio": "R",
        "record_voice": "Shift+V",
        "replay_voice": "V",
        "edit_card": "E",
        "choose_deck": "D",
        "menu_open": "",
    },
}


def exec_dialog(dlg: QDialog) -> int:
    if hasattr(dlg, "exec"):
        return dlg.exec()
    return dlg.exec_()


def stop_audio() -> None:
    if hasattr(av_player, "clear_queue_and_maybe_interrupt"):
        av_player.clear_queue_and_maybe_interrupt()
    elif hasattr(av_player, "stop_and_clear_queue"):
        av_player.stop_and_clear_queue()


def play_audio_file(path: str) -> None:
    stop_audio()
    if hasattr(av_player, "play_file"):
        av_player.play_file(path)
    elif SoundOrVideoTag is not None:
        av_player.play_tags([SoundOrVideoTag(filename=path)])


def invoke_record_audio(parent: QWidget, on_done: Callable[[str], None]) -> bool:
    """兼容不同 Anki 版本的 aqt.sound.record_audio 签名，确保不写入媒体库。"""
    if record_audio is None:
        return False

    try:
        sig = inspect.signature(record_audio)
        pos_args: List[Any] = []
        kwargs: Dict[str, Any] = {}
        can_bind = True

        for p in sig.parameters.values():
            if p.kind in (
                inspect.Parameter.VAR_POSITIONAL,
                inspect.Parameter.VAR_KEYWORD,
            ):
                continue

            name = p.name.lower()
            matched = True
            if name in ("parent", "window", "widget"):
                val: Any = parent
            elif name == "mw":
                val = mw
            elif name == "col":
                val = mw.col
            elif name in ("save_in_media", "add_to_media", "media"):
                val = False
            elif name in ("on_done", "cb", "callback", "on_complete", "func"):
                val = on_done
            else:
                matched = False

            if matched:
                if p.kind == inspect.Parameter.POSITIONAL_ONLY:
                    pos_args.append(val)
                else:
                    kwargs[p.name] = val
            elif p.default is inspect.Parameter.empty:
                can_bind = False
                break

        if can_bind and (pos_args or kwargs):
            record_audio(*pos_args, **kwargs)
            return True
    except Exception:
        pass

    for candidate in (
        (parent, mw, False, on_done),
        (parent, mw.col, False, on_done),
        (parent, mw, on_done),
        (parent, mw.col, on_done),
        (parent, on_done),
    ):
        try:
            record_audio(*candidate)
            return True
        except TypeError:
            continue
    return False


def load_config() -> Dict[str, Any]:
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    raw = mw.addonManager.getConfig(__name__) or {}
    for key, val in raw.items():
        if key == "shortcuts" and isinstance(val, dict):
            cfg["shortcuts"].update(val)
        else:
            cfg[key] = val
    return cfg


def save_config(updates: Dict[str, Any]) -> None:
    cfg = load_config()
    for key, val in updates.items():
        if key == "shortcuts" and isinstance(val, dict):
            cfg["shortcuts"].update(val)
        else:
            cfg[key] = val
    mw.addonManager.writeConfig(__name__, cfg)


# ---------------------------------------------------------------------------
# 国际化文本（中 / 英自动切换）
# ---------------------------------------------------------------------------

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "en": {
        "menu_title": "Fluency Random Drill",
        "window_title": "Fluency Random Drill",
        "edit_dialog_title": "Edit Current Note",
        "deck_picker_title": "Choose Deck",
        "deck_search_placeholder": "Type keywords to filter decks (Up/Down + Enter)...",
        "deck_btn_tooltip": "Current deck: {deck} (Click or press {key} to search)",
        "deck_btn_tooltip_nokey": "Current deck: {deck} (Click to search)",
        "no_profile": "Please open a profile first.",
        "deck_label": "Deck:",
        "all_decks": "All Decks",
        "mode_label": "Mode:",
        "mode_with_replacement": "Strict Random (With Replacement)",
        "mode_no_immediate_repeat": "Random (No Back-to-Back Repeat)",
        "mode_shuffle_cycle": "Shuffle Cycle (No Repeat per Round)",
        "filter_label": "Filter:",
        "filter_placeholder": "Anki search syntax, e.g. tag:jlpt -tag:skip (Enter to apply)",
        "apply_btn": "Apply",
        "include_suspended": "Suspended",
        "include_buried": "Buried",
        "include_new": "New",
        "autoplay_audio": "Autoplay Audio",
        "refresh_btn": "Reload Pool",
        "replay_btn": "Replay Audio",
        "record_btn": "Record",
        "record_tooltip": "Record your own voice for this card (temporary, not saved to media)",
        "replay_voice_btn": "Play Voice",
        "replay_voice_tooltip": "Replay your recorded voice for this card",
        "no_voice_recorded": "No voice recorded for this card yet. Press {key} to record.",
        "no_voice_recorded_nokey": "No voice recorded for this card yet.",
        "record_unavailable": "Voice recording is not available in this Anki version.",
        "edit_btn": "Edit Card",
        "again_btn": "Again",
        "again_tooltip": "Show this card again after a few cards (in-memory only, zero revlog)",
        "show_answer_btn": "Show Answer",
        "next_card_btn": "Next Card",
        "no_cards_btn": "No Cards",
        "side_front": "Front",
        "side_back": "Back",
        "repeat_hint": " [Repeat]",
        "again_card_hint": " [Again]",
        "round_hint": " | Round {round} ({rem} left)",
        "again_queue_hint": " | Again: {again}",
        "status_tpl": "Pool: {pool} | Practiced: {count} | {side}{repeat}{again_card}{round}{again_q}",
        "empty_no_decks": "No available decks found.",
        "empty_no_cards": "No cards match the current deck and filter settings.",
        "query_error": "Invalid search filter syntax:\n{error}",
        "card_deleted": "This card is no longer available. Reloading pool...",
    },
    "zh": {
        "menu_title": "流利度无限随机训练",
        "window_title": "流利度无限随机训练",
        "edit_dialog_title": "编辑当前笔记",
        "deck_picker_title": "选择牌组",
        "deck_search_placeholder": "输入关键字过滤牌组（支持空格多词，↑/↓ 选择，回车确认）...",
        "deck_btn_tooltip": "当前牌组：{deck}（点击或按 {key} 搜索切换）",
        "deck_btn_tooltip_nokey": "当前牌组：{deck}（点击搜索切换）",
        "no_profile": "请先打开一个用户配置（牌组集合）。",
        "deck_label": "牌组：",
        "all_decks": "全部牌组",
        "mode_label": "模式：",
        "mode_with_replacement": "严格有放回随机（默认）",
        "mode_no_immediate_repeat": "有放回（避免连续重复）",
        "mode_shuffle_cycle": "不放回循环洗牌",
        "filter_label": "过滤：",
        "filter_placeholder": "输入 Anki 搜索语法，如 tag:jlpt -tag:skip（回车生效）",
        "apply_btn": "应用",
        "include_suspended": "含暂停卡",
        "include_buried": "含搁置卡",
        "include_new": "含新卡",
        "autoplay_audio": "自动播音",
        "refresh_btn": "刷新题库",
        "replay_btn": "重播音频",
        "record_btn": "录音",
        "record_tooltip": "为当前卡片临时录音（不写入媒体库，切题后自动清理）",
        "replay_voice_btn": "听录音",
        "replay_voice_tooltip": "回放当前卡片刚刚录制的声音",
        "no_voice_recorded": "当前卡片还没有录音，请先按 {key} 录音。",
        "no_voice_recorded_nokey": "当前卡片还没有录音，请先点击录音按钮。",
        "record_unavailable": "当前 Anki 版本不支持内置录音功能。",
        "edit_btn": "编辑卡片",
        "again_btn": "重来",
        "again_tooltip": "间隔几题后再次出现当前卡片（纯内存队列，不写入复习日志）",
        "show_answer_btn": "显示答案",
        "next_card_btn": "下一题",
        "no_cards_btn": "无可用卡片",
        "side_front": "正面",
        "side_back": "背面",
        "repeat_hint": "（连续命中同一张）",
        "again_card_hint": "（重练）",
        "round_hint": " | 第 {round} 轮（余 {rem}）",
        "again_queue_hint": " | 待重练 {again}",
        "status_tpl": "题库 {pool} 张 | 已练 {count} 题 | {side}{repeat}{again_card}{round}{again_q}",
        "empty_no_decks": "未检测到可用牌组。",
        "empty_no_cards": "当前牌组和过滤条件下没有符合条件的卡片。",
        "query_error": "搜索过滤语法无效：\n{error}",
        "card_deleted": "当前卡片已被删除，正在重新加载题库……",
    },
}


def detect_lang_code(cfg_lang: str) -> str:
    if cfg_lang in ("en", "zh"):
        return cfg_lang

    raw_lang = ""
    if anki_lang is not None:
        attr = getattr(anki_lang, "current_lang", "")
        raw_lang = attr() if callable(attr) else str(attr or "")
    if not raw_lang and mw and getattr(mw, "pm", None):
        raw_lang = str(mw.pm.meta.get("defaultLang", ""))

    if raw_lang.lower().startswith("zh"):
        return "zh"
    return "en"


def make_translator(cfg_lang: str) -> Callable[[str], str]:
    code = detect_lang_code(cfg_lang)
    table = TRANSLATIONS.get(code, TRANSLATIONS["en"])

    def tr(key: str) -> str:
        return table.get(key, TRANSLATIONS["en"].get(key, key))

    return tr


# ---------------------------------------------------------------------------
# 辅助组件：可搜索牌组选择器、过滤输入框、独立笔记编辑窗口
# ---------------------------------------------------------------------------

class DeckPickerDialog(QDialog):
    """仿 Anki 添加笔记窗口的牌组/模板选择器：展开全量列表，支持实时多词过滤与纯键盘操作。"""

    def __init__(
        self,
        decks: List[Tuple[str, str]],
        current_data: str,
        tr: Callable[[str], str],
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("deck_picker_title"))
        self.resize(500, 440)

        self._all_decks = decks
        self._initial_data = current_data
        self.selected_data: Optional[str] = None
        self.selected_label: Optional[str] = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        self.search_edit = QLineEdit(self)
        self.search_edit.setPlaceholderText(tr("deck_search_placeholder"))
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self._refresh_list)
        self.search_edit.installEventFilter(self)
        layout.addWidget(self.search_edit)

        self.list_widget = QListWidget(self)
        self.list_widget.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.list_widget.installEventFilter(self)
        layout.addWidget(self.list_widget, 1)

        self.button_box = QDialogButtonBox(BTN_OK | BTN_CANCEL, self)
        self.button_box.accepted.connect(self._accept_current)
        self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)

        self._refresh_list("")
        self.search_edit.setFocus()

    def _refresh_list(self, text: str) -> None:
        tokens = text.strip().lower().split()
        self.list_widget.clear()

        target_row = 0
        matched_idx = 0
        for label, data in self._all_decks:
            low = label.lower()
            if tokens and not all(tok in low for tok in tokens):
                continue
            item = QListWidgetItem(label)
            item.setData(USER_ROLE, data)
            self.list_widget.addItem(item)
            if not tokens and data == self._initial_data:
                target_row = matched_idx
            matched_idx += 1

        has_items = self.list_widget.count() > 0
        ok_btn = self.button_box.button(BTN_OK)
        if ok_btn is not None:
            ok_btn.setEnabled(has_items)

        if has_items:
            self.list_widget.setCurrentRow(target_row)
            current_item = self.list_widget.currentItem()
            if current_item is not None:
                self.list_widget.scrollToItem(current_item)

    def _move_selection(self, delta: int) -> None:
        count = self.list_widget.count()
        if count <= 0:
            return
        row = self.list_widget.currentRow()
        new_row = 0 if row < 0 else max(0, min(count - 1, row + delta))
        self.list_widget.setCurrentRow(new_row)
        item = self.list_widget.currentItem()
        if item is not None:
            self.list_widget.scrollToItem(item)

    def _on_item_double_clicked(self, item: QListWidgetItem) -> None:
        self.list_widget.setCurrentItem(item)
        self._accept_current()

    def _accept_current(self) -> None:
        item = self.list_widget.currentItem()
        if item is None:
            return
        self.selected_label = item.text()
        self.selected_data = str(item.data(USER_ROLE))
        self.accept()

    def eventFilter(self, obj, event) -> bool:
        if event.type() == EVENT_KEY_PRESS:
            key = event.key()
            if obj is self.search_edit:
                if key == KEY_DOWN:
                    self._move_selection(1)
                    return True
                if key == KEY_UP:
                    self._move_selection(-1)
                    return True
                if key == KEY_PAGE_DOWN:
                    self._move_selection(8)
                    return True
                if key == KEY_PAGE_UP:
                    self._move_selection(-8)
                    return True
                if key in (KEY_RETURN, KEY_ENTER):
                    self._accept_current()
                    return True
            elif obj is self.list_widget and key in (KEY_RETURN, KEY_ENTER):
                self._accept_current()
                return True
        return super().eventFilter(obj, event)


class FilterLineEdit(QLineEdit):
    """获取焦点时通知主窗口暂时停用单键快捷键，按 Esc 退出焦点而不关闭窗口。"""

    focusChanged = pyqtSignal(bool)
    escapePressed = pyqtSignal()

    def focusInEvent(self, event: QEvent) -> None:
        self.focusChanged.emit(True)
        super().focusInEvent(event)

    def focusOutEvent(self, event: QEvent) -> None:
        super().focusOutEvent(event)
        self.focusChanged.emit(False)

    def keyPressEvent(self, event) -> None:
        if event.key() == KEY_ESCAPE:
            self.escapePressed.emit()
            event.accept()
            return
        super().keyPressEvent(event)


class QuickNoteEditorDialog(QDialog):
    """复刻 Anki 原生编辑体验的轻量模态窗口，避免依赖 mw.reviewer 状态。"""

    def __init__(self, note: Note, title: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.mw = mw
        self.setWindowTitle(title)
        self.resize(680, 520)

        self._is_saving = False
        self._ready_to_close = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        editor_host = QWidget(self)
        layout.addWidget(editor_host, 1)

        self.editor = Editor(mw, editor_host, self)
        if hasattr(self.editor, "set_note"):
            self.editor.set_note(note)
        else:
            self.editor.setNote(note)

        button_box = QDialogButtonBox(BTN_CLOSE, self)
        button_box.rejected.connect(self.close)
        layout.addWidget(button_box)

    def closeEvent(self, event) -> None:
        if self._ready_to_close:
            event.accept()
            return

        event.ignore()
        if self._is_saving:
            return
        self._is_saving = True
        self._save_and_close()

    def _save_and_close(self) -> None:
        def _finish() -> None:
            try:
                if hasattr(self.editor, "cleanup"):
                    self.editor.cleanup()
            except Exception:
                pass
            self._ready_to_close = True
            self.accept()

        if hasattr(self.editor, "saveNow"):
            try:
                self.editor.saveNow(_finish)
                return
            except Exception:
                pass
        _finish()


# ---------------------------------------------------------------------------
# 主训练窗口
# ---------------------------------------------------------------------------

class FluencyDrillDialog(QDialog):
    """无状态、支持多种随机抽样策略与纯内存重练队列的训练窗口（零复习日志写入）。"""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.cfg = load_config()
        self.tr = make_translator(self.cfg.get("language", "auto"))

        self.setWindowTitle(self.tr("window_title"))
        self.resize(
            max(560, int(self.cfg.get("window_width", 840))),
            max(420, int(self.cfg.get("window_height", 620))),
        )

        self.selected_deck_data: str = ALL_DECKS_TOKEN
        self.selected_deck_label: str = self.tr("all_decks")

        self.card_ids: List[int] = []
        self.cycle_queue: List[int] = []
        self.cycle_round: int = 0
        self.again_queue: List[Tuple[int, int]] = []  # [(due_step, cid), ...]
        self.current_cid: Optional[int] = None
        self.current_card: Optional[Card] = None
        self.is_answer_shown: bool = False
        self.drill_count: int = 0
        self.repeated_last: bool = False
        self.from_again: bool = False

        self.recorded_voice_path: Optional[str] = None
        self._pending_cleanup_files: List[str] = []
        self._is_closed: bool = False

        self._shortcuts: List[QShortcut] = []
        self._theme_hook_registered = False

        self._setup_ui()
        self._setup_shortcuts()
        self._init_selected_deck()
        self._register_theme_hook()
        self.load_card_pool()
        self.web.setFocus()

    def _setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(8)

        # 第一行：可搜索牌组选择按钮、抽样模式、刷新
        row1 = QHBoxLayout()
        row1.addWidget(QLabel(self.tr("deck_label")))

        self.btn_deck = QPushButton()
        self.btn_deck.setMinimumWidth(220)
        self.btn_deck.setFocusPolicy(NO_FOCUS)
        self.btn_deck.clicked.connect(self.open_deck_picker)
        row1.addWidget(self.btn_deck, 2)

        row1.addWidget(QLabel(self.tr("mode_label")))
        self.mode_combo = QComboBox()
        self.mode_combo.setFocusPolicy(NO_FOCUS)
        self.mode_combo.addItem(self.tr("mode_with_replacement"), "with_replacement")
        self.mode_combo.addItem(
            self.tr("mode_no_immediate_repeat"), "no_immediate_repeat"
        )
        self.mode_combo.addItem(self.tr("mode_shuffle_cycle"), "shuffle_cycle")
        saved_mode = self.cfg.get("sampling_mode", "with_replacement")
        mode_idx = self.mode_combo.findData(saved_mode)
        self.mode_combo.setCurrentIndex(mode_idx if mode_idx >= 0 else 0)
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        row1.addWidget(self.mode_combo, 1)

        self.btn_refresh = QPushButton(self.tr("refresh_btn"))
        self.btn_refresh.setFocusPolicy(NO_FOCUS)
        self.btn_refresh.clicked.connect(self.load_card_pool)
        row1.addWidget(self.btn_refresh)

        main_layout.addLayout(row1)

        # 第二行：搜索/标签过滤与卡片范围开关
        row2 = QHBoxLayout()
        row2.addWidget(QLabel(self.tr("filter_label")))

        self.filter_input = FilterLineEdit()
        self.filter_input.setFocusPolicy(CLICK_FOCUS)
        self.filter_input.setPlaceholderText(self.tr("filter_placeholder"))
        self.filter_input.setText(str(self.cfg.get("search_filter", "")))
        self.filter_input.setClearButtonEnabled(True)
        self.filter_input.focusChanged.connect(self._on_filter_focus_changed)
        self.filter_input.escapePressed.connect(self._unfocus_filter)
        self.filter_input.returnPressed.connect(self._apply_filter)
        row2.addWidget(self.filter_input, 1)

        self.btn_apply = QPushButton(self.tr("apply_btn"))
        self.btn_apply.setFocusPolicy(NO_FOCUS)
        self.btn_apply.clicked.connect(self._apply_filter)
        row2.addWidget(self.btn_apply)

        self.chk_suspended = QCheckBox(self.tr("include_suspended"))
        self.chk_suspended.setChecked(bool(self.cfg.get("include_suspended", True)))
        self.chk_suspended.setFocusPolicy(NO_FOCUS)
        self.chk_suspended.toggled.connect(self._on_setting_changed_reload)
        row2.addWidget(self.chk_suspended)

        self.chk_buried = QCheckBox(self.tr("include_buried"))
        self.chk_buried.setChecked(bool(self.cfg.get("include_buried", True)))
        self.chk_buried.setFocusPolicy(NO_FOCUS)
        self.chk_buried.toggled.connect(self._on_setting_changed_reload)
        row2.addWidget(self.chk_buried)

        self.chk_new = QCheckBox(self.tr("include_new"))
        self.chk_new.setChecked(bool(self.cfg.get("include_new", True)))
        self.chk_new.setFocusPolicy(NO_FOCUS)
        self.chk_new.toggled.connect(self._on_setting_changed_reload)
        row2.addWidget(self.chk_new)

        self.chk_autoplay = QCheckBox(self.tr("autoplay_audio"))
        self.chk_autoplay.setChecked(bool(self.cfg.get("autoplay_audio", True)))
        self.chk_autoplay.setFocusPolicy(NO_FOCUS)
        self.chk_autoplay.toggled.connect(self._persist_ui_state)
        row2.addWidget(self.chk_autoplay)

        main_layout.addLayout(row2)

        # 中间原生渲染区
        self.web = AnkiWebView(parent=self)
        self.web.set_bridge_command(self._on_bridge_cmd, self)
        main_layout.addWidget(self.web, 1)

        # 底部状态行（独立一行，避免窄窗口下被按钮挤压）
        self.status_label = QLabel("")
        main_layout.addWidget(self.status_label)

        # 底部操作按钮行
        bottom_bar = QHBoxLayout()
        sc = self.cfg.get("shortcuts", {})
        edit_key = str(sc.get("edit_card", "E")).strip()
        replay_key = str(sc.get("replay_audio", "R")).strip()
        record_key = str(sc.get("record_voice", "Shift+V")).strip()
        replay_voice_key = str(sc.get("replay_voice", "V")).strip()
        again_key = str(sc.get("again", "A")).strip()

        edit_label = (
            f"{self.tr('edit_btn')} ({edit_key})" if edit_key else self.tr("edit_btn")
        )
        self.btn_edit = QPushButton(edit_label)
        self.btn_edit.setFocusPolicy(NO_FOCUS)
        self.btn_edit.clicked.connect(self.edit_current_card)
        bottom_bar.addWidget(self.btn_edit)

        replay_label = (
            f"{self.tr('replay_btn')} ({replay_key})"
            if replay_key
            else self.tr("replay_btn")
        )
        self.btn_replay = QPushButton(replay_label)
        self.btn_replay.setFocusPolicy(NO_FOCUS)
        self.btn_replay.clicked.connect(self.replay_audio)
        bottom_bar.addWidget(self.btn_replay)

        record_label = (
            f"{self.tr('record_btn')} ({record_key})"
            if record_key
            else self.tr("record_btn")
        )
        self.btn_record = QPushButton(record_label)
        self.btn_record.setToolTip(self.tr("record_tooltip"))
        self.btn_record.setFocusPolicy(NO_FOCUS)
        self.btn_record.clicked.connect(self.record_voice)
        bottom_bar.addWidget(self.btn_record)

        replay_voice_label = (
            f"{self.tr('replay_voice_btn')} ({replay_voice_key})"
            if replay_voice_key
            else self.tr("replay_voice_btn")
        )
        self.btn_replay_voice = QPushButton(replay_voice_label)
        self.btn_replay_voice.setToolTip(self.tr("replay_voice_tooltip"))
        self.btn_replay_voice.setFocusPolicy(NO_FOCUS)
        self.btn_replay_voice.clicked.connect(self.replay_recorded_voice)
        bottom_bar.addWidget(self.btn_replay_voice)

        bottom_bar.addStretch(1)

        again_label = (
            f"{self.tr('again_btn')} ({again_key})"
            if again_key
            else self.tr("again_btn")
        )
        self.btn_again = QPushButton(again_label)
        self.btn_again.setToolTip(self.tr("again_tooltip"))
        self.btn_again.setFocusPolicy(NO_FOCUS)
        self.btn_again.clicked.connect(self.mark_again_and_next)
        bottom_bar.addWidget(self.btn_again)

        self.btn_action = QPushButton()
        self.btn_action.setMinimumWidth(150)
        self.btn_action.setFocusPolicy(NO_FOCUS)
        self.btn_action.clicked.connect(self.on_primary_action)
        bottom_bar.addWidget(self.btn_action)

        main_layout.addLayout(bottom_bar)

    def _setup_shortcuts(self) -> None:
        sc = self.cfg.get("shortcuts", {})

        def _bind(seq_str: str, handler: Callable[[], None]) -> None:
            key = str(seq_str or "").strip()
            if not key:
                return
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.setContext(WINDOW_SHORTCUT)
            shortcut.activated.connect(handler)
            self._shortcuts.append(shortcut)

        _bind(sc.get("primary", "Space"), self.on_primary_action)
        _bind(sc.get("primary_alt", "Return"), self.on_primary_action)
        if str(sc.get("primary_alt", "Return")).strip().lower() == "return":
            _bind("Enter", self.on_primary_action)
        _bind(sc.get("again", "A"), self.mark_again_and_next)
        _bind(sc.get("replay_audio", "R"), self.replay_audio)
        _bind(sc.get("record_voice", "Shift+V"), self.record_voice)
        _bind(sc.get("replay_voice", "V"), self.replay_recorded_voice)
        _bind(sc.get("edit_card", "E"), self.edit_current_card)
        _bind(sc.get("choose_deck", "D"), self.open_deck_picker)

    def _set_shortcuts_enabled(self, enabled: bool) -> None:
        for shortcut in self._shortcuts:
            shortcut.setEnabled(enabled)

    def _on_filter_focus_changed(self, has_focus: bool) -> None:
        self._set_shortcuts_enabled(not has_focus)

    def _unfocus_filter(self) -> None:
        self.web.setFocus()

    def _apply_filter(self) -> None:
        self.web.setFocus()
        self._persist_ui_state()
        self.load_card_pool()

    def _register_theme_hook(self) -> None:
        if hasattr(gui_hooks, "theme_did_change"):
            gui_hooks.theme_did_change.append(self._on_theme_changed)
            self._theme_hook_registered = True

    def _on_theme_changed(self) -> None:
        if self.current_card is not None:
            self._render_card(show_answer=self.is_answer_shown)

    # -----------------------------------------------------------------------
    # 临时录音文件清理（严禁误删用户媒体库文件）
    # -----------------------------------------------------------------------

    def _is_inside_media_dir(self, path: str) -> bool:
        if not mw.col:
            return False
        try:
            media_dir = os.path.abspath(mw.col.media.dir())
            target = os.path.abspath(path)
            return os.path.commonpath([media_dir, target]) == media_dir
        except Exception:
            return False

    def _remove_temp_file(self, path: Optional[str]) -> None:
        if not path or self._is_inside_media_dir(path):
            return
        try:
            if os.path.exists(path):
                os.unlink(path)
        except OSError:
            if path not in self._pending_cleanup_files:
                self._pending_cleanup_files.append(path)

    def _flush_pending_cleanup(self) -> None:
        if not self._pending_cleanup_files:
            return
        remaining: List[str] = []
        for path in self._pending_cleanup_files:
            if self._is_inside_media_dir(path):
                continue
            try:
                if os.path.exists(path):
                    os.unlink(path)
            except OSError:
                remaining.append(path)
        self._pending_cleanup_files = remaining

    def _clear_recorded_voice(self) -> None:
        old_path = self.recorded_voice_path
        self.recorded_voice_path = None
        self._remove_temp_file(old_path)
        self._flush_pending_cleanup()

    # -----------------------------------------------------------------------
    # 牌组、题库与抽卡逻辑
    # -----------------------------------------------------------------------

    def _get_available_decks(self) -> List[Tuple[str, str]]:
        items: List[Tuple[str, str]] = [(self.tr("all_decks"), ALL_DECKS_TOKEN)]
        if not mw.col:
            return items

        decks = sorted(
            mw.col.decks.all_names_and_ids(),
            key=lambda d: d.name.lower(),
        )
        for deck in decks:
            items.append((deck.name, deck.name))
        return items

    def _init_selected_deck(self) -> None:
        decks = self._get_available_decks()
        saved_deck = str(self.cfg.get("last_deck", ""))
        target_data = saved_deck
        if not target_data and mw.col:
            try:
                target_data = mw.col.decks.current()["name"]
            except Exception:
                target_data = ALL_DECKS_TOKEN

        valid_map = {data: label for label, data in decks}
        if target_data in valid_map:
            self.selected_deck_data = target_data
            self.selected_deck_label = valid_map[target_data]
        else:
            self.selected_deck_data = ALL_DECKS_TOKEN
            self.selected_deck_label = self.tr("all_decks")

        self._update_deck_button()

    def _update_deck_button(self) -> None:
        # 转义 &，防止牌组名含 & 时被 Qt 解析为助记符下划线
        safe_label = self.selected_deck_label.replace("&", "&&")
        self.btn_deck.setText(f"{safe_label}  ▾")

        deck_key = str(self.cfg.get("shortcuts", {}).get("choose_deck", "D")).strip()
        if deck_key:
            tooltip_text = self.tr("deck_btn_tooltip").format(
                deck=self.selected_deck_label, key=deck_key
            )
        else:
            tooltip_text = self.tr("deck_btn_tooltip_nokey").format(
                deck=self.selected_deck_label
            )
        self.btn_deck.setToolTip(tooltip_text)

    def open_deck_picker(self) -> None:
        if not mw.col:
            return

        decks = self._get_available_decks()
        dlg = DeckPickerDialog(
            decks=decks,
            current_data=self.selected_deck_data,
            tr=self.tr,
            parent=self,
        )
        if exec_dialog(dlg) == DIALOG_ACCEPTED and dlg.selected_data is not None:
            if dlg.selected_data != self.selected_deck_data:
                self.selected_deck_data = dlg.selected_data
                self.selected_deck_label = dlg.selected_label or dlg.selected_data
                self._update_deck_button()
                self._persist_ui_state()
                self.load_card_pool()

    def _on_setting_changed_reload(self) -> None:
        self._persist_ui_state()
        self.load_card_pool()

    def _on_mode_changed(self) -> None:
        self._persist_ui_state()
        self.cycle_queue = []
        self.cycle_round = 0
        self.again_queue = []
        self._update_controls()

    def _persist_ui_state(self) -> None:
        mode_data = self.mode_combo.currentData() or "with_replacement"
        save_config(
            {
                "last_deck": str(self.selected_deck_data),
                "sampling_mode": str(mode_data),
                "search_filter": self.filter_input.text().strip(),
                "include_suspended": self.chk_suspended.isChecked(),
                "include_buried": self.chk_buried.isChecked(),
                "include_new": self.chk_new.isChecked(),
                "autoplay_audio": self.chk_autoplay.isChecked(),
                "window_width": self.width(),
                "window_height": self.height(),
            }
        )

    def _build_query(self) -> str:
        parts: List[str] = []
        deck_data = self.selected_deck_data
        if deck_data and deck_data != ALL_DECKS_TOKEN:
            escaped = str(deck_data).replace("\\", "\\\\").replace('"', '\\"')
            parts.append(f'deck:"{escaped}"')

        if not self.chk_suspended.isChecked():
            parts.append("-is:suspended")
        if not self.chk_buried.isChecked():
            parts.append("-is:buried")
        if not self.chk_new.isChecked():
            parts.append("-is:new")

        extra = self.filter_input.text().strip()
        if extra:
            parts.append(f"({extra})")

        return " ".join(parts)

    def _get_again_delay_bounds(self) -> Tuple[int, int]:
        try:
            min_d = max(1, int(self.cfg.get("again_delay_min", 3)))
        except (TypeError, ValueError):
            min_d = 3
        try:
            max_d = max(min_d, int(self.cfg.get("again_delay_max", 5)))
        except (TypeError, ValueError):
            max_d = max(min_d, 5)
        return min_d, max_d

    def _remove_from_again_queue(self, cid: int) -> None:
        if self.again_queue:
            self.again_queue = [
                (due_at, q_cid) for due_at, q_cid in self.again_queue if q_cid != cid
            ]

    def load_card_pool(self) -> None:
        stop_audio()
        self._clear_recorded_voice()

        if not mw.col:
            self.card_ids = []
            self._render_empty(self.tr("empty_no_decks"))
            return

        query = self._build_query()
        try:
            self.card_ids = list(mw.col.find_cards(query))
        except Exception as err:
            self.card_ids = []
            self.again_queue = []
            self.current_cid = None
            self.current_card = None
            self._render_empty(self.tr("query_error").format(error=str(err)))
            return

        self.cycle_queue = []
        self.cycle_round = 0
        self.again_queue = []
        self.current_cid = None
        self.current_card = None
        self.is_answer_shown = False
        self.drill_count = 0
        self.repeated_last = False
        self.from_again = False

        if not self.card_ids:
            self._render_empty(self.tr("empty_no_cards"))
            return

        self.draw_next_card()

    def _select_next_cid(self) -> Tuple[int, bool]:
        next_step = self.drill_count + 1
        mode = self.mode_combo.currentData() or "with_replacement"

        # 1. 优先检查内存重练队列中是否有已到期的卡片
        due_idx: Optional[int] = None
        for idx, (due_at, cid) in enumerate(self.again_queue):
            if due_at <= next_step:
                if len(self.card_ids) > 1 and cid == self.current_cid:
                    continue
                due_idx = idx
                break

        if due_idx is not None:
            _, cid = self.again_queue.pop(due_idx)
            return cid, True

        # 2. 按当前抽样模式正常抽卡
        if mode == "shuffle_cycle":
            if not self.cycle_queue:
                # 当前轮次常规卡片抽完后，先把剩余待重练卡片出完再开下一轮
                if self.again_queue:
                    pick_idx = 0
                    if len(self.again_queue) > 1:
                        for idx, (_, cid) in enumerate(self.again_queue):
                            if cid != self.current_cid:
                                pick_idx = idx
                                break
                    _, cid = self.again_queue.pop(pick_idx)
                    return cid, True

                self.cycle_queue = list(self.card_ids)
                random.shuffle(self.cycle_queue)
                self.cycle_round += 1
            cid = self.cycle_queue.pop()
            self._remove_from_again_queue(cid)
            return cid, False

        if (
            mode == "no_immediate_repeat"
            and len(self.card_ids) > 1
            and self.current_cid is not None
        ):
            candidate = random.choice(self.card_ids)
            while candidate == self.current_cid:
                candidate = random.choice(self.card_ids)
            self._remove_from_again_queue(candidate)
            return candidate, False

        candidate = random.choice(self.card_ids)
        self._remove_from_again_queue(candidate)
        return candidate, False

    def draw_next_card(self) -> None:
        if not self.card_ids or not mw.col:
            return

        stop_audio()
        self._clear_recorded_voice()

        next_cid, from_again = self._select_next_cid()
        try:
            card = mw.col.get_card(next_cid)
        except Exception:
            self._render_empty(self.tr("card_deleted"))
            self.load_card_pool()
            return

        self.repeated_last = next_cid == self.current_cid
        self.from_again = from_again
        self.current_cid = next_cid
        self.current_card = card
        self.is_answer_shown = False
        self.drill_count += 1

        self._render_card(show_answer=False)
        self._update_controls()

        if self.chk_autoplay.isChecked():
            tags = card.question_av_tags()
            if tags:
                av_player.play_tags(tags)

    def show_answer(self) -> None:
        if not self.current_card:
            return

        # 翻到背面时保留当前卡片的录音，便于听原音后按 V 对比发音
        self.is_answer_shown = True
        self._render_card(show_answer=True)
        self._update_controls()

        stop_audio()
        if self.chk_autoplay.isChecked():
            tags = self.current_card.answer_av_tags()
            if tags:
                av_player.play_tags(tags)

    def on_primary_action(self) -> None:
        if not self.card_ids:
            return
        if not self.is_answer_shown:
            self.show_answer()
        else:
            self.draw_next_card()

    def mark_again_and_next(self) -> None:
        if not self.card_ids or self.current_cid is None or not self.is_answer_shown:
            return

        min_d, max_d = self._get_again_delay_bounds()
        delay = random.randint(min_d, max_d)
        due_at = self.drill_count + delay + 1

        self._remove_from_again_queue(self.current_cid)
        self.again_queue.append((due_at, self.current_cid))
        self.again_queue.sort(key=lambda item: item[0])

        self.draw_next_card()

    def replay_audio(self) -> None:
        if not self.current_card:
            return

        stop_audio()
        if self.is_answer_shown:
            tags = self.current_card.answer_av_tags()
            if not tags:
                tags = self.current_card.question_av_tags()
        else:
            tags = self.current_card.question_av_tags()

        if tags:
            av_player.play_tags(tags)

    def record_voice(self) -> None:
        if not self.current_card or not mw.col:
            return

        stop_audio()
        target_step = self.drill_count
        target_cid = self.current_cid

        def _on_done(path: str) -> None:
            self._on_voice_recorded(path, target_step, target_cid)

        ok = invoke_record_audio(self, _on_done)
        if not ok:
            tooltip(self.tr("record_unavailable"), parent=self)

    def _on_voice_recorded(
        self, path: str, target_step: int, target_cid: Optional[int]
    ) -> None:
        if not path:
            return

        # 窗口已关闭或已切换至其他卡片时，丢弃并清理临时文件
        if (
            self._is_closed
            or self.drill_count != target_step
            or self.current_cid != target_cid
        ):
            self._remove_temp_file(path)
            return

        old_path = self.recorded_voice_path
        self.recorded_voice_path = path
        if old_path and old_path != path:
            self._remove_temp_file(old_path)

        self._update_controls()
        self.web.setFocus()
        # 与 Anki 原生 Shift+V 行为一致：录完后自动回放一遍
        self.replay_recorded_voice()

    def replay_recorded_voice(self) -> None:
        if not self.current_card:
            return

        if not self.recorded_voice_path or not os.path.exists(self.recorded_voice_path):
            self.recorded_voice_path = None
            self._update_controls()
            record_key = str(
                self.cfg.get("shortcuts", {}).get("record_voice", "Shift+V")
            ).strip()
            if record_key:
                msg = self.tr("no_voice_recorded").format(key=record_key)
            else:
                msg = self.tr("no_voice_recorded_nokey")
            tooltip(msg, parent=self)
            return

        play_audio_file(self.recorded_voice_path)

    def edit_current_card(self) -> None:
        if not self.current_card or self.current_cid is None or not mw.col:
            return

        stop_audio()
        try:
            note = mw.col.get_note(self.current_card.nid)
            editor_dlg = QuickNoteEditorDialog(
                note=note,
                title=self.tr("edit_dialog_title"),
                parent=self,
            )
            exec_dialog(editor_dlg)
        except Exception:
            browser = dialogs.open("Browser", mw)
            if browser and hasattr(browser, "search_for"):
                browser.search_for(f"cid:{self.current_cid}")
            return

        try:
            self.current_card = mw.col.get_card(self.current_cid)
            self._render_card(show_answer=self.is_answer_shown)
        except Exception:
            self.load_card_pool()

    def _render_card(self, show_answer: bool) -> None:
        assert self.current_card is not None
        card = self.current_card

        raw_html = card.answer() if show_answer else card.question()
        html = mw.prepare_card_text_for_display(raw_html)
        hook_kind = "previewAnswer" if show_answer else "previewQuestion"
        html = gui_hooks.card_will_show(html, card, hook_kind)

        if hasattr(theme_manager, "body_classes_for_card_ord"):
            body_classes = theme_manager.body_classes_for_card_ord(card.ord)
        else:
            dark_cls = (
                " nightMode night_mode"
                if getattr(theme_manager, "night_mode", False)
                else ""
            )
            body_classes = f"card card{card.ord + 1}{dark_cls}"

        class_list_json = json.dumps(body_classes.split())
        full_body = f"""
        <div id="qa">{html}</div>
        <script>
        (function() {{
            var classes = {class_list_json};
            for (var i = 0; i < classes.length; i++) {{
                if (classes[i]) document.body.classList.add(classes[i]);
            }}
        }})();
        </script>
        """

        self.web.stdHtml(
            full_body,
            css=["css/reviewer.css"],
            js=["js/reviewer.js"],
            context=self,
        )

    def _render_empty(self, message: str) -> None:
        safe_msg = (
            message.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\n", "<br>")
        )
        self.web.stdHtml(
            f'<div style="text-align:center; padding-top:48px; color:inherit; opacity:0.75;">{safe_msg}</div>',
            css=["css/reviewer.css"],
            context=self,
        )
        self.status_label.setText(message.splitlines()[0])
        self.btn_action.setText(self.tr("no_cards_btn"))
        self.btn_edit.setEnabled(False)
        self.btn_replay.setEnabled(False)
        self.btn_record.setEnabled(False)
        self.btn_replay_voice.setEnabled(False)
        self.btn_again.setEnabled(False)
        self.btn_action.setEnabled(False)

    def _update_controls(self) -> None:
        has_card = self.current_card is not None
        has_voice = bool(
            self.recorded_voice_path and os.path.exists(self.recorded_voice_path)
        )
        self.btn_edit.setEnabled(has_card)
        self.btn_replay.setEnabled(has_card)
        self.btn_record.setEnabled(has_card and record_audio is not None)
        self.btn_replay_voice.setEnabled(has_card and has_voice)
        self.btn_again.setEnabled(has_card and self.is_answer_shown)
        self.btn_action.setEnabled(has_card)

        side_text = (
            self.tr("side_back") if self.is_answer_shown else self.tr("side_front")
        )
        again_card_hint = (
            self.tr("again_card_hint")
            if (self.from_again and not self.is_answer_shown)
            else ""
        )
        repeat_hint = (
            self.tr("repeat_hint")
            if (self.repeated_last and not self.from_again and not self.is_answer_shown)
            else ""
        )

        mode = self.mode_combo.currentData() or "with_replacement"
        round_hint = ""
        if mode == "shuffle_cycle" and self.cycle_round > 0:
            round_hint = self.tr("round_hint").format(
                round=self.cycle_round, rem=len(self.cycle_queue)
            )

        again_q_hint = (
            self.tr("again_queue_hint").format(again=len(self.again_queue))
            if self.again_queue
            else ""
        )

        self.status_label.setText(
            self.tr("status_tpl").format(
                pool=len(self.card_ids),
                count=self.drill_count,
                side=side_text,
                repeat=repeat_hint,
                again_card=again_card_hint,
                round=round_hint,
                again_q=again_q_hint,
            )
        )

        primary_key = str(self.cfg.get("shortcuts", {}).get("primary", "Space")).strip()
        action_base = (
            self.tr("next_card_btn")
            if self.is_answer_shown
            else self.tr("show_answer_btn")
        )
        self.btn_action.setText(
            f"{action_base} ({primary_key})" if primary_key else action_base
        )

    def _on_bridge_cmd(self, cmd: str) -> None:
        if cmd.startswith("play:") and self.current_card:
            try:
                play_clicked_audio(cmd, self.current_card)
            except Exception:
                parts = cmd.split(":")
                if len(parts) == 3:
                    _, ctx, idx_str = parts
                    tags = (
                        self.current_card.question_av_tags()
                        if ctx == "q"
                        else self.current_card.answer_av_tags()
                    )
                    idx = int(idx_str)
                    if 0 <= idx < len(tags):
                        av_player.play_tags([tags[idx]])

    def closeEvent(self, event) -> None:
        self._is_closed = True
        stop_audio()
        self._clear_recorded_voice()
        self._persist_ui_state()

        if self._theme_hook_registered and hasattr(gui_hooks, "theme_did_change"):
            try:
                gui_hooks.theme_did_change.remove(self._on_theme_changed)
            except ValueError:
                pass
            self._theme_hook_registered = False

        if hasattr(self.web, "cleanup"):
            self.web.cleanup()
        if getattr(mw, "_fluency_drill_dialog", None) is self:
            mw._fluency_drill_dialog = None
        super().closeEvent(event)


# ---------------------------------------------------------------------------
# 插件入口与生命周期挂钩
# ---------------------------------------------------------------------------

def open_fluency_drill() -> None:
    cfg = load_config()
    tr = make_translator(cfg.get("language", "auto"))

    if not mw.col:
        showInfo(tr("no_profile"))
        return

    existing = getattr(mw, "_fluency_drill_dialog", None)
    if existing is not None:
        try:
            existing.raise_()
            existing.activateWindow()
            return
        except RuntimeError:
            mw._fluency_drill_dialog = None

    dialog = FluencyDrillDialog(mw)
    mw._fluency_drill_dialog = dialog
    dialog.show()


def _on_profile_will_close() -> None:
    existing = getattr(mw, "_fluency_drill_dialog", None)
    if existing is not None:
        try:
            existing.close()
        except Exception:
            pass
        mw._fluency_drill_dialog = None


def _init_addon() -> None:
    cfg = load_config()
    tr = make_translator(cfg.get("language", "auto"))

    action = QAction(tr("menu_title"), mw)
    menu_shortcut = str(cfg.get("shortcuts", {}).get("menu_open", "")).strip()
    if menu_shortcut:
        action.setShortcut(QKeySequence(menu_shortcut))

    action.triggered.connect(open_fluency_drill)
    mw.form.menuTools.addAction(action)
    gui_hooks.profile_will_close.append(_on_profile_will_close)


_init_addon()