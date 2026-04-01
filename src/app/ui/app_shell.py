
from __future__ import annotations

import os
import random
import uuid

from PySide6 import QtCore, QtGui, QtWidgets

from ..constants import MAX_FINAL_FADEOUT_SEC, SUPPORTED_AUDIO_EXTENSIONS, SUPPORTED_VIDEO_EXTENSIONS
from ..enums import AudioEndPolicy, OutputMode, PlaylistMode, QualityPreset, TargetMode, VideoAudioMode
from ..presets.default_options import default_project_options
from ..services import (
    auto_build_service,
    audio_plan_service,
    probe_service,
    project_service,
    render_plan_service,
    render_service,
    video_plan_service,
)
from ..state import AppState
from ..utils.time_utils import format_seconds
from ..validators import validate_options


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Short Video Looper")
        self.resize(1200, 900)

        self.state = AppState(options=default_project_options())
        self.renderer = render_service.RenderService()

        self._build_ui()
        self.refresh_all()

    def _apply_theme(self, app: QtWidgets.QApplication) -> None:
        palette = app.palette()
        palette.setColor(QtGui.QPalette.Window, QtGui.QColor("#0f1115"))
        palette.setColor(QtGui.QPalette.WindowText, QtGui.QColor("#e6e6e6"))
        palette.setColor(QtGui.QPalette.Base, QtGui.QColor("#141821"))
        palette.setColor(QtGui.QPalette.AlternateBase, QtGui.QColor("#171b24"))
        palette.setColor(QtGui.QPalette.Text, QtGui.QColor("#e6e6e6"))
        palette.setColor(QtGui.QPalette.Button, QtGui.QColor("#1b2230"))
        palette.setColor(QtGui.QPalette.ButtonText, QtGui.QColor("#e6e6e6"))
        palette.setColor(QtGui.QPalette.Highlight, QtGui.QColor("#4fb3a6"))
        palette.setColor(QtGui.QPalette.HighlightedText, QtGui.QColor("#0b0d12"))
        app.setPalette(palette)
        app.setFont(QtGui.QFont("Segoe UI Variable", 10))

        app.setStyleSheet(
            "QWidget { color: #e6e6e6; }"
            "QGroupBox { font-weight: 600; border: 1px solid #2a3140; border-radius: 10px; margin-top: 10px; background: #131821; }"
            "QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; }"
            "QLineEdit, QComboBox, QPlainTextEdit { padding: 8px; border: 1px solid #2a3140; border-radius: 8px; background: #0f141d; }"
            "QComboBox::drop-down { border: none; }"
            "QTableWidget { border: 1px solid #2a3140; border-radius: 10px; gridline-color: #2a3140; background: #0f141d; }"
            "QHeaderView::section { background: #1b2230; padding: 8px; border: none; }"
            "QPushButton { padding: 8px 14px; border-radius: 8px; border: 1px solid #2a3140; background: #161c27; }"
            "QPushButton:hover { border-color: #4fb3a6; background: #1b2331; }"
            "QPushButton:disabled { color: #7b8494; background: #121720; }"
            "QScrollArea { border: none; }"
        )

    def _build_ui(self) -> None:
        root = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(root)
        layout.setSpacing(14)
        layout.setContentsMargins(18, 18, 18, 18)

        header = QtWidgets.QLabel("Short Video Looper")
        header.setStyleSheet("font-size: 26px; font-weight: 700; letter-spacing: 0.3px;")
        subtitle = QtWidgets.QLabel("Build long-form videos from short clips and audio")
        subtitle.setStyleSheet("color: #b8c0cc;")
        layout.addWidget(header)
        layout.addWidget(subtitle)

        layout.addWidget(self._build_video_section())
        layout.addWidget(self._build_audio_section())
        layout.addWidget(self._build_options_section())
        layout.addWidget(self._build_output_section())
        layout.addWidget(self._build_plan_summary_section())
        layout.addWidget(self._build_warnings_section())
        layout.addWidget(self._build_actions_section())

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(root)
        self.setCentralWidget(scroll)

    def _build_video_section(self) -> QtWidgets.QGroupBox:
        box = QtWidgets.QGroupBox("Video Sources")
        layout = QtWidgets.QVBoxLayout(box)

        btn_row = QtWidgets.QHBoxLayout()
        self.btn_add_videos = QtWidgets.QPushButton("Add Videos")
        self.btn_remove_video = QtWidgets.QPushButton("Remove Selected")
        self.btn_move_video_up = QtWidgets.QPushButton("Move Up")
        self.btn_move_video_down = QtWidgets.QPushButton("Move Down")
        self.btn_clear_videos = QtWidgets.QPushButton("Clear")
        for btn in [
            self.btn_add_videos,
            self.btn_remove_video,
            self.btn_move_video_up,
            self.btn_move_video_down,
            self.btn_clear_videos,
        ]:
            btn_row.addWidget(btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.video_table = QtWidgets.QTableWidget(0, 5)
        self.video_table.setHorizontalHeaderLabels(["File", "Duration", "Resolution", "FPS", "Audio"])
        self.video_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.video_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.video_table.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.video_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.video_table)

        self.btn_add_videos.clicked.connect(self.on_add_videos)
        self.btn_remove_video.clicked.connect(self.on_remove_selected_video)
        self.btn_move_video_up.clicked.connect(self.on_move_video_up)
        self.btn_move_video_down.clicked.connect(self.on_move_video_down)
        self.btn_clear_videos.clicked.connect(self.on_clear_videos)
        self.video_table.itemSelectionChanged.connect(self.on_video_select)

        return box

    def _build_audio_section(self) -> QtWidgets.QGroupBox:
        box = QtWidgets.QGroupBox("Audio Sources")
        layout = QtWidgets.QVBoxLayout(box)

        btn_row = QtWidgets.QHBoxLayout()
        self.btn_add_audios = QtWidgets.QPushButton("Add Audios")
        self.btn_remove_audio = QtWidgets.QPushButton("Remove Selected")
        self.btn_move_audio_up = QtWidgets.QPushButton("Move Up")
        self.btn_move_audio_down = QtWidgets.QPushButton("Move Down")
        self.btn_clear_audios = QtWidgets.QPushButton("Clear")
        for btn in [
            self.btn_add_audios,
            self.btn_remove_audio,
            self.btn_move_audio_up,
            self.btn_move_audio_down,
            self.btn_clear_audios,
        ]:
            btn_row.addWidget(btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.audio_table = QtWidgets.QTableWidget(0, 4)
        self.audio_table.setHorizontalHeaderLabels(["File", "Duration", "Sample Rate", "Channels"])
        self.audio_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.audio_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.audio_table.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.audio_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.audio_table)

        self.btn_add_audios.clicked.connect(self.on_add_audios)
        self.btn_remove_audio.clicked.connect(self.on_remove_selected_audio)
        self.btn_move_audio_up.clicked.connect(self.on_move_audio_up)
        self.btn_move_audio_down.clicked.connect(self.on_move_audio_down)
        self.btn_clear_audios.clicked.connect(self.on_clear_audios)
        self.audio_table.itemSelectionChanged.connect(self.on_audio_select)

        return box
    def _build_options_section(self) -> QtWidgets.QGroupBox:
        box = QtWidgets.QGroupBox("Options")
        layout = QtWidgets.QVBoxLayout(box)

        audio_group = QtWidgets.QGroupBox("Audio Planning")
        audio_form = QtWidgets.QFormLayout(audio_group)
        self.audio_mode_combo = QtWidgets.QComboBox()
        self.audio_mode_combo.addItems([m.value for m in PlaylistMode])
        self.target_mode_combo = QtWidgets.QComboBox()
        self.target_mode_combo.addItems([m.value for m in TargetMode])
        self.repeat_count_edit = QtWidgets.QLineEdit()
        self.repeat_count_edit.setPlaceholderText("Repeat count")
        self.repeat_count_edit.setValidator(QtGui.QIntValidator(1, 9999, self))
        self.target_duration_edit = QtWidgets.QLineEdit()
        self.target_duration_edit.setPlaceholderText("Target duration")
        self.target_duration_edit.setValidator(QtGui.QDoubleValidator(0.0, 86400.0, 2, self))
        self.end_policy_combo = QtWidgets.QComboBox()
        self.end_policy_combo.addItems([p.value for p in AudioEndPolicy])
        self.smart_ending_check = QtWidgets.QCheckBox("Enable")
        self.fade_in_edit = QtWidgets.QLineEdit()
        self.fade_in_edit.setPlaceholderText("0.0")
        self.fade_in_edit.setValidator(QtGui.QDoubleValidator(0.0, 30.0, 2, self))
        self.fade_out_edit = QtWidgets.QLineEdit()
        self.fade_out_edit.setPlaceholderText("0.0")
        self.fade_out_edit.setValidator(QtGui.QDoubleValidator(0.0, 30.0, 2, self))
        self.volume_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.volume_slider.setRange(0, 200)

        audio_form.addRow("Audio Mode", self.audio_mode_combo)
        audio_form.addRow("Target Mode", self.target_mode_combo)
        audio_form.addRow("Repeat Count", self.repeat_count_edit)
        audio_form.addRow("Target Duration (sec)", self.target_duration_edit)
        audio_form.addRow("End Policy", self.end_policy_combo)
        audio_form.addRow("Smart Ending", self.smart_ending_check)
        audio_form.addRow("Fade In (sec)", self.fade_in_edit)
        audio_form.addRow("Fade Out (sec)", self.fade_out_edit)
        audio_form.addRow("Volume", self.volume_slider)

        video_group = QtWidgets.QGroupBox("Video Planning")
        video_form = QtWidgets.QFormLayout(video_group)
        self.video_mode_combo = QtWidgets.QComboBox()
        self.video_mode_combo.addItems([m.value for m in PlaylistMode])
        self.trim_last_check = QtWidgets.QCheckBox("Enable")
        self.fadeout_check = QtWidgets.QCheckBox("Enable")
        self.fadeout_edit = QtWidgets.QLineEdit()
        self.fadeout_edit.setPlaceholderText("0.0")
        self.fadeout_edit.setValidator(QtGui.QDoubleValidator(0.0, MAX_FINAL_FADEOUT_SEC, 2, self))
        self.light_pan_check = QtWidgets.QCheckBox("Enable")
        self.video_audio_combo = QtWidgets.QComboBox()
        self.video_audio_combo.addItems([m.value for m in VideoAudioMode])

        video_form.addRow("Video Mode", self.video_mode_combo)
        video_form.addRow("Trim Last Clip", self.trim_last_check)
        video_form.addRow("Final Fadeout", self.fadeout_check)
        video_form.addRow("Fadeout Seconds", self.fadeout_edit)
        video_form.addRow("Light Pan (multi-clip)", self.light_pan_check)
        video_form.addRow("Video Audio", self.video_audio_combo)

        layout.addWidget(audio_group)
        layout.addWidget(video_group)

        self.audio_mode_combo.currentTextChanged.connect(self.on_audio_mode_change)
        self.target_mode_combo.currentTextChanged.connect(self.on_target_mode_change)
        self.repeat_count_edit.textChanged.connect(self.on_repeat_count_change)
        self.target_duration_edit.textChanged.connect(self.on_target_duration_change)
        self.end_policy_combo.currentTextChanged.connect(self.on_end_policy_change)
        self.smart_ending_check.toggled.connect(self.on_smart_ending_change)
        self.fade_in_edit.textChanged.connect(self.on_fade_in_change)
        self.fade_out_edit.textChanged.connect(self.on_fade_out_change)
        self.volume_slider.valueChanged.connect(self.on_volume_change)
        self.video_mode_combo.currentTextChanged.connect(self.on_video_mode_change)
        self.trim_last_check.toggled.connect(self.on_trim_last_clip_change)
        self.fadeout_check.toggled.connect(self.on_final_fadeout_toggle)
        self.fadeout_edit.textChanged.connect(self.on_final_fadeout_change)
        self.light_pan_check.toggled.connect(self.on_light_pan_change)
        self.video_audio_combo.currentTextChanged.connect(self.on_video_audio_mode_change)

        return box

    def _build_output_section(self) -> QtWidgets.QGroupBox:
        box = QtWidgets.QGroupBox("Output")
        form = QtWidgets.QFormLayout(box)

        output_row = QtWidgets.QHBoxLayout()
        self.output_dir_edit = QtWidgets.QLineEdit()
        self.output_dir_edit.setPlaceholderText("Choose output folder")
        self.btn_output_dir = QtWidgets.QPushButton("Choose")
        output_row.addWidget(self.output_dir_edit)
        output_row.addWidget(self.btn_output_dir)
        form.addRow("Output Folder", output_row)

        self.output_filename_edit = QtWidgets.QLineEdit()
        self.output_filename_edit.setPlaceholderText("output.mp4")
        form.addRow("Output Filename", self.output_filename_edit)

        self.quality_combo = QtWidgets.QComboBox()
        self.quality_combo.addItems([p.value for p in QualityPreset])
        form.addRow("Quality Preset", self.quality_combo)

        self.output_mode_combo = QtWidgets.QComboBox()
        self.output_mode_combo.addItem("Fast Join", OutputMode.FAST_JOIN.value)
        self.output_mode_combo.addItem("Smaller File", OutputMode.SMALLER_FILE.value)
        form.addRow("Output Mode", self.output_mode_combo)

        self.output_mode_hint = QtWidgets.QLabel()
        self.output_mode_hint.setWordWrap(True)
        self.output_mode_hint.setStyleSheet("color: #9aa6b2;")
        form.addRow("", self.output_mode_hint)

        self.btn_output_dir.clicked.connect(self.on_pick_output_dir)
        self.output_dir_edit.textChanged.connect(self.on_output_dir_change)
        self.output_filename_edit.textChanged.connect(self.on_output_filename_change)
        self.quality_combo.currentTextChanged.connect(self.on_quality_change)
        self.output_mode_combo.currentIndexChanged.connect(self.on_output_mode_change)

        return box

    def _build_plan_summary_section(self) -> QtWidgets.QGroupBox:
        box = QtWidgets.QGroupBox("Plan Summary")
        layout = QtWidgets.QVBoxLayout(box)
        self.plan_summary = QtWidgets.QPlainTextEdit()
        self.plan_summary.setReadOnly(True)
        layout.addWidget(self.plan_summary)
        return box

    def _build_warnings_section(self) -> QtWidgets.QGroupBox:
        box = QtWidgets.QGroupBox("Warnings")
        layout = QtWidgets.QVBoxLayout(box)
        self.warnings_view = QtWidgets.QPlainTextEdit()
        self.warnings_view.setReadOnly(True)
        layout.addWidget(self.warnings_view)
        return box

    def _build_actions_section(self) -> QtWidgets.QGroupBox:
        box = QtWidgets.QGroupBox("Actions")
        layout = QtWidgets.QVBoxLayout(box)

        row = QtWidgets.QHBoxLayout()
        self.btn_analyze = QtWidgets.QPushButton("Analyze")
        self.btn_auto_build = QtWidgets.QPushButton("Auto Build")
        self.btn_render = QtWidgets.QPushButton("Render")
        self.btn_cancel = QtWidgets.QPushButton("Cancel")
        self.btn_cancel.setEnabled(False)
        self.btn_save = QtWidgets.QPushButton("Save Project")
        self.btn_load = QtWidgets.QPushButton("Load Project")
        for btn in [self.btn_analyze, self.btn_auto_build, self.btn_render, self.btn_cancel, self.btn_save, self.btn_load]:
            row.addWidget(btn)
        row.addStretch()
        layout.addLayout(row)

        self.stage_label = QtWidgets.QLabel("Idle")
        self.stage_label.setStyleSheet("font-size: 15px; font-weight: 600;")
        self.stage_detail_label = QtWidgets.QLabel("Ready to analyze, auto build, or render.")
        self.stage_detail_label.setWordWrap(True)
        self.stage_detail_label.setStyleSheet("color: #9aa6b2;")
        self.progress_bar = QtWidgets.QProgressBar()
        self.progress_bar.setRange(0, 100)
        layout.addWidget(self.stage_label)
        layout.addWidget(self.stage_detail_label)
        layout.addWidget(self.progress_bar)

        self.btn_analyze.clicked.connect(self.on_analyze)
        self.btn_auto_build.clicked.connect(self.on_auto_build)
        self.btn_render.clicked.connect(self.on_render)
        self.btn_cancel.clicked.connect(self.on_cancel)
        self.btn_save.clicked.connect(self.on_save)
        self.btn_load.clicked.connect(self.on_load)

        return box

    def refresh_all(self) -> None:
        self.refresh_tables()
        self.refresh_options()
        self.refresh_plan_summary()
        self.refresh_warnings()
        self.stage_label.setText(self.state.status_message or "Idle")
        self.stage_detail_label.setText("Ready to analyze, auto build, or render.")

    def refresh_tables(self) -> None:
        self._refresh_video_table()
        self._refresh_audio_table()

    def _refresh_video_table(self) -> None:
        self.video_table.setRowCount(len(self.state.videos))
        for row, video in enumerate(self.state.videos):
            values = [
                video.name,
                format_seconds(video.duration),
                f"{video.width}x{video.height}",
                f"{video.fps:.2f}",
                "Yes" if video.has_audio else "No",
            ]
            for col, value in enumerate(values):
                item = QtWidgets.QTableWidgetItem(value)
                item.setFlags(item.flags() ^ QtCore.Qt.ItemIsEditable)
                self.video_table.setItem(row, col, item)
        if self.state.selected_video_index is not None:
            self.video_table.selectRow(self.state.selected_video_index)

    def _refresh_audio_table(self) -> None:
        self.audio_table.setRowCount(len(self.state.audios))
        for row, audio in enumerate(self.state.audios):
            values = [
                audio.name,
                format_seconds(audio.duration),
                str(audio.sample_rate),
                str(audio.channels),
            ]
            for col, value in enumerate(values):
                item = QtWidgets.QTableWidgetItem(value)
                item.setFlags(item.flags() ^ QtCore.Qt.ItemIsEditable)
                self.audio_table.setItem(row, col, item)
        if self.state.selected_audio_index is not None:
            self.audio_table.selectRow(self.state.selected_audio_index)

    def refresh_options(self) -> None:
        options = self.state.options
        if not options:
            return
        blockers = [
            QtCore.QSignalBlocker(self.audio_mode_combo),
            QtCore.QSignalBlocker(self.target_mode_combo),
            QtCore.QSignalBlocker(self.repeat_count_edit),
            QtCore.QSignalBlocker(self.target_duration_edit),
            QtCore.QSignalBlocker(self.end_policy_combo),
            QtCore.QSignalBlocker(self.smart_ending_check),
            QtCore.QSignalBlocker(self.fade_in_edit),
            QtCore.QSignalBlocker(self.fade_out_edit),
            QtCore.QSignalBlocker(self.volume_slider),
            QtCore.QSignalBlocker(self.video_mode_combo),
            QtCore.QSignalBlocker(self.trim_last_check),
            QtCore.QSignalBlocker(self.fadeout_check),
            QtCore.QSignalBlocker(self.fadeout_edit),
            QtCore.QSignalBlocker(self.light_pan_check),
            QtCore.QSignalBlocker(self.video_audio_combo),
            QtCore.QSignalBlocker(self.output_dir_edit),
            QtCore.QSignalBlocker(self.output_filename_edit),
            QtCore.QSignalBlocker(self.quality_combo),
            QtCore.QSignalBlocker(self.output_mode_combo),
        ]
        _ = blockers
        self._set_combo_value(self.audio_mode_combo, options.audio_playlist_mode.value)
        self._set_combo_value(self.target_mode_combo, options.audio_target_mode.value)
        self.repeat_count_edit.setText(str(options.audio_repeat_count))
        self.target_duration_edit.setText(f"{options.audio_target_duration_sec:.2f}")
        self._set_combo_value(self.end_policy_combo, options.audio_end_policy.value)
        self.smart_ending_check.setChecked(options.smart_ending_enabled)
        self.fade_in_edit.setText(f"{options.audio_fade_in_sec:.2f}")
        self.fade_out_edit.setText(f"{options.audio_fade_out_sec:.2f}")
        self.volume_slider.setValue(int(options.audio_volume * 100))

        self._set_combo_value(self.video_mode_combo, options.video_playlist_mode.value)
        self.trim_last_check.setChecked(options.video_trim_last_clip)
        self.fadeout_check.setChecked(options.video_final_fadeout_enabled)
        self.fadeout_edit.setText(f"{options.video_final_fadeout_sec:.2f}")
        self.light_pan_check.setChecked(options.video_light_pan_enabled)
        self._set_combo_value(self.video_audio_combo, options.video_audio_mode.value)

        self.output_dir_edit.setText(options.output_dir)
        self.output_filename_edit.setText(options.output_filename)
        self._set_combo_value(self.quality_combo, options.quality_preset.value)
        self._set_combo_data_value(self.output_mode_combo, options.output_mode.value)

        self._update_target_mode_ui(options.audio_target_mode)
        self._update_fadeout_ui(options.video_final_fadeout_enabled)
        self._update_output_mode_hint(options.output_mode)

    def refresh_plan_summary(self) -> None:
        self.plan_summary.setPlainText(self._build_plan_summary_text())

    def refresh_warnings(self) -> None:
        if not self.state.warnings:
            self.warnings_view.setPlainText("No warnings.")
        else:
            self.warnings_view.setPlainText("\n".join(self.state.warnings))

    def _build_plan_summary_text(self) -> str:
        video_count = len(self.state.videos)
        audio_count = len(self.state.audios)
        base_profile = "n/a"
        if self.state.videos:
            base = self.state.videos[0]
            base_profile = f"{base.width}x{base.height} @ {base.fps:.2f}"
        audio_duration = sum(a.duration for a in self.state.audios)
        video_duration = sum(v.duration for v in self.state.videos)
        lines = [
            f"Videos: {video_count}",
            f"Audios: {audio_count}",
            f"Base Video Profile: {base_profile}",
            f"Audio Duration (raw sum): {format_seconds(audio_duration)}",
            f"Video Duration (raw sum): {format_seconds(video_duration)}",
            f"Output Mode: {self.state.options.output_mode.value}",
        ]
        if self.state.audio_plan:
            lines.append("Audio Plan:")
            lines.append(f"- Planned Duration: {format_seconds(self.state.audio_plan.total_duration_sec)}")
            lines.append(f"- Segments: {len(self.state.audio_plan.segments)}")
            lines.append(f"- End Policy: {self.state.audio_plan.policy_used.value}")
        if self.state.video_plan:
            lines.append("Video Plan:")
            lines.append(f"- Planned Duration: {format_seconds(self.state.video_plan.total_duration_sec)}")
            lines.append(f"- Segments: {len(self.state.video_plan.segments)}")
            lines.append(f"- Final Fadeout: {format_seconds(self.state.video_plan.final_fadeout_sec)}")
            if self.state.video_plan.final_trim_sec:
                lines.append(f"- Final Trim: {format_seconds(self.state.video_plan.final_trim_sec)}")
        return "\n".join(lines)

    def _update_target_mode_ui(self, mode: TargetMode) -> None:
        use_repeat = mode == TargetMode.REPEAT_COUNT
        self.repeat_count_edit.setEnabled(use_repeat)
        self.target_duration_edit.setEnabled(not use_repeat)

    def _update_fadeout_ui(self, enabled: bool) -> None:
        self.fadeout_edit.setEnabled(enabled)

    def _update_output_mode_hint(self, mode: OutputMode) -> None:
        if mode == OutputMode.SMALLER_FILE:
            self.output_mode_hint.setText(
                "Smaller File re-encodes the final MP4 once to reduce size. It takes longer, but the output is much lighter."
            )
            return
        self.output_mode_hint.setText(
            "Fast Join keeps concat and final mux in copy mode when possible. It is the fastest render path, but files stay larger."
        )

    def _source_name_by_id(self, source_id: str) -> str:
        for source in [*self.state.videos, *self.state.audios]:
            if source.id == source_id:
                return source.name
        return source_id

    def _describe_stage(self, label: str, progress_sec: float | None = None) -> tuple[str, str]:
        if label == "prepare":
            return "Preparing render...", "Checking the plan and setting up the render job."

        if label.startswith("normalize_audio:"):
            source_id = label.split(":", 1)[1]
            detail = f"Normalizing music track: {self._source_name_by_id(source_id)}"
            if progress_sec is not None:
                detail += f" ({progress_sec:.1f}s processed)"
            return "Step 1/4: Preparing audio", detail

        if label.startswith("normalize_video:"):
            source_id = label.split(":", 1)[1]
            detail = f"Normalizing video clip: {self._source_name_by_id(source_id)}"
            if progress_sec is not None:
                detail += f" ({progress_sec:.1f}s processed)"
            return "Step 1/4: Preparing video", detail

        if label.startswith("normalize_video_audio:"):
            source_id = label.split(":", 1)[1]
            detail = f"Extracting video-source audio: {self._source_name_by_id(source_id)}"
            if progress_sec is not None:
                detail += f" ({progress_sec:.1f}s processed)"
            return "Step 1/4: Preparing video audio", detail

        if label.startswith("audio_cut:"):
            segment_index = int(label.split(":", 1)[1]) + 1
            return "Step 2/4: Building audio timeline", f"Trimming audio segment {segment_index}."

        if label.startswith("silence:"):
            segment_index = int(label.split(":", 1)[1]) + 1
            return "Step 2/4: Building audio timeline", f"Generating silence segment {segment_index}."

        if label.startswith("video_seg:"):
            segment_index = int(label.split(":", 1)[1]) + 1
            return "Step 2/4: Building video timeline", f"Preparing video segment {segment_index}."

        if label.startswith("video_audio_cut:"):
            segment_index = int(label.split(":", 1)[1]) + 1
            return "Step 2/4: Building video-audio timeline", f"Preparing video-audio segment {segment_index}."

        if label == "audio_concat":
            detail = "Joining planned audio segments into one track."
            if progress_sec is not None:
                detail += f" {progress_sec:.1f}s processed."
            return "Step 3/4: Joining audio", detail

        if label == "video_concat":
            detail = "Joining planned video segments into one stream."
            if progress_sec is not None:
                detail += f" {progress_sec:.1f}s processed."
            return "Step 3/4: Joining video", detail

        if label == "video_audio_concat":
            detail = "Joining the extracted video-source audio track."
            if progress_sec is not None:
                detail += f" {progress_sec:.1f}s processed."
            return "Step 3/4: Joining video audio", detail

        if label == "final_mux":
            detail = "Combining prepared video and audio into the final MP4."
            if progress_sec is not None:
                detail += f" {progress_sec:.1f}s written so far."
            return "Step 4/4: Writing final MP4", detail

        pretty = label.replace("_", " ").replace(":", " ")
        return "Working...", pretty

    def _set_stage_status(self, label: str, progress_sec: float | None = None) -> None:
        title, detail = self._describe_stage(label, progress_sec)
        self.stage_label.setText(title)
        self.stage_detail_label.setText(detail)

    def _set_combo_value(self, combo: QtWidgets.QComboBox, value: str) -> None:
        index = combo.findText(value)
        if index >= 0:
            combo.setCurrentIndex(index)

    def _set_combo_data_value(self, combo: QtWidgets.QComboBox, value: str) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

    def _safe_int(self, text: str, fallback: int) -> int:
        try:
            return int(text)
        except (TypeError, ValueError):
            return fallback

    def _safe_float(self, text: str, fallback: float) -> float:
        try:
            return float(text)
        except (TypeError, ValueError):
            return fallback

    def _run_on_ui(self, func) -> None:
        QtCore.QTimer.singleShot(0, func)

    def _notify_error(self, message: str) -> None:
        QtWidgets.QMessageBox.critical(self, "Error", message)

    def _notify_info(self, message: str) -> None:
        QtWidgets.QMessageBox.information(self, "Info", message)

    def _ensure_seed(self) -> None:
        options = self.state.options
        if not options:
            return
        if options.random_seed is None and (
            options.audio_playlist_mode == PlaylistMode.SHUFFLE
            or options.video_playlist_mode == PlaylistMode.SHUFFLE
        ):
            options.random_seed = random.randint(1, 1_000_000_000)

    def _update_warnings(self, warnings: list[str]) -> None:
        if not warnings:
            return
        existing = list(self.state.warnings)
        combined = existing + [w for w in warnings if w not in existing]
        self.state.warnings = combined

    def _persistent_warnings(self) -> list[str]:
        return [
            w
            for w in self.state.warnings
            if w.startswith("Missing") or w.startswith("Some files were missing")
        ]

    def on_video_select(self) -> None:
        rows = self.video_table.selectionModel().selectedRows()
        self.state.selected_video_index = rows[0].row() if rows else None

    def on_audio_select(self) -> None:
        rows = self.audio_table.selectionModel().selectedRows()
        self.state.selected_audio_index = rows[0].row() if rows else None

    def on_add_videos(self) -> None:
        filters = "Video Files (" + " ".join(f"*{ext}" for ext in SUPPORTED_VIDEO_EXTENSIONS) + ")"
        paths, _ = QtWidgets.QFileDialog.getOpenFileNames(self, "Select Videos", "", filters)
        if not paths:
            return
        for path in paths:
            if any(v.path == path for v in self.state.videos):
                self._update_warnings([f"Duplicate video skipped: {path}"])
                continue
            try:
                name = os.path.basename(path)
                source_id = f"video_{uuid.uuid4().hex[:8]}"
                video = probe_service.probe_video(path, source_id, name)
                self.state.videos.append(video)
            except Exception as exc:
                self._notify_error(str(exc))
        self.refresh_tables()
        self.refresh_plan_summary()
        self.refresh_warnings()

    def on_add_audios(self) -> None:
        filters = "Audio Files (" + " ".join(f"*{ext}" for ext in SUPPORTED_AUDIO_EXTENSIONS) + ")"
        paths, _ = QtWidgets.QFileDialog.getOpenFileNames(self, "Select Audios", "", filters)
        if not paths:
            return
        for path in paths:
            if any(a.path == path for a in self.state.audios):
                self._update_warnings([f"Duplicate audio skipped: {path}"])
                continue
            try:
                name = os.path.basename(path)
                source_id = f"audio_{uuid.uuid4().hex[:8]}"
                audio = probe_service.probe_audio(path, source_id, name)
                self.state.audios.append(audio)
            except Exception as exc:
                self._notify_error(str(exc))
        self.refresh_tables()
        self.refresh_plan_summary()
        self.refresh_warnings()

    def on_remove_selected_video(self) -> None:
        idx = self.state.selected_video_index
        if idx is None:
            return
        if 0 <= idx < len(self.state.videos):
            self.state.videos.pop(idx)
        self.state.selected_video_index = None
        self.refresh_tables()
        self.refresh_plan_summary()

    def on_remove_selected_audio(self) -> None:
        idx = self.state.selected_audio_index
        if idx is None:
            return
        if 0 <= idx < len(self.state.audios):
            self.state.audios.pop(idx)
        self.state.selected_audio_index = None
        self.refresh_tables()
        self.refresh_plan_summary()

    def on_move_video_up(self) -> None:
        idx = self.state.selected_video_index
        if idx is None or idx <= 0:
            return
        self.state.videos[idx - 1], self.state.videos[idx] = self.state.videos[idx], self.state.videos[idx - 1]
        self.state.selected_video_index = idx - 1
        self.refresh_tables()

    def on_move_video_down(self) -> None:
        idx = self.state.selected_video_index
        if idx is None or idx >= len(self.state.videos) - 1:
            return
        self.state.videos[idx + 1], self.state.videos[idx] = self.state.videos[idx], self.state.videos[idx + 1]
        self.state.selected_video_index = idx + 1
        self.refresh_tables()

    def on_move_audio_up(self) -> None:
        idx = self.state.selected_audio_index
        if idx is None or idx <= 0:
            return
        self.state.audios[idx - 1], self.state.audios[idx] = self.state.audios[idx], self.state.audios[idx - 1]
        self.state.selected_audio_index = idx - 1
        self.refresh_tables()

    def on_move_audio_down(self) -> None:
        idx = self.state.selected_audio_index
        if idx is None or idx >= len(self.state.audios) - 1:
            return
        self.state.audios[idx + 1], self.state.audios[idx] = self.state.audios[idx], self.state.audios[idx + 1]
        self.state.selected_audio_index = idx + 1
        self.refresh_tables()

    def on_clear_videos(self) -> None:
        self.state.videos.clear()
        self.state.selected_video_index = None
        self.refresh_tables()
        self.refresh_plan_summary()

    def on_clear_audios(self) -> None:
        self.state.audios.clear()
        self.state.selected_audio_index = None
        self.refresh_tables()
        self.refresh_plan_summary()

    def on_audio_mode_change(self, value: str) -> None:
        if not self.state.options:
            return
        self.state.options.audio_playlist_mode = PlaylistMode(value)

    def on_target_mode_change(self, value: str) -> None:
        if not self.state.options:
            return
        mode = TargetMode(value)
        self.state.options.audio_target_mode = mode
        self._update_target_mode_ui(mode)

    def on_repeat_count_change(self, value: str) -> None:
        if not self.state.options:
            return
        self.state.options.audio_repeat_count = max(1, self._safe_int(value, self.state.options.audio_repeat_count))

    def on_target_duration_change(self, value: str) -> None:
        if not self.state.options:
            return
        self.state.options.audio_target_duration_sec = max(0.0, self._safe_float(value, 0.0))

    def on_end_policy_change(self, value: str) -> None:
        if not self.state.options:
            return
        self.state.options.audio_end_policy = AudioEndPolicy(value)

    def on_smart_ending_change(self, checked: bool) -> None:
        if not self.state.options:
            return
        self.state.options.smart_ending_enabled = checked

    def on_fade_in_change(self, value: str) -> None:
        if not self.state.options:
            return
        self.state.options.audio_fade_in_sec = max(0.0, self._safe_float(value, 0.0))

    def on_fade_out_change(self, value: str) -> None:
        if not self.state.options:
            return
        self.state.options.audio_fade_out_sec = max(0.0, self._safe_float(value, 0.0))

    def on_volume_change(self, value: int) -> None:
        if not self.state.options:
            return
        self.state.options.audio_volume = max(0.0, value / 100.0)

    def on_video_mode_change(self, value: str) -> None:
        if not self.state.options:
            return
        self.state.options.video_playlist_mode = PlaylistMode(value)

    def on_trim_last_clip_change(self, checked: bool) -> None:
        if not self.state.options:
            return
        self.state.options.video_trim_last_clip = checked

    def on_final_fadeout_toggle(self, checked: bool) -> None:
        if not self.state.options:
            return
        self.state.options.video_final_fadeout_enabled = checked
        self._update_fadeout_ui(checked)

    def on_final_fadeout_change(self, value: str) -> None:
        if not self.state.options:
            return
        self.state.options.video_final_fadeout_sec = max(0.0, self._safe_float(value, 0.0))

    def on_light_pan_change(self, checked: bool) -> None:
        if not self.state.options:
            return
        self.state.options.video_light_pan_enabled = checked

    def on_video_audio_mode_change(self, value: str) -> None:
        if not self.state.options:
            return
        self.state.options.video_audio_mode = VideoAudioMode(value)

    def on_pick_output_dir(self) -> None:
        directory = QtWidgets.QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if not directory:
            return
        self.output_dir_edit.setText(directory)

    def on_output_dir_change(self, value: str) -> None:
        if not self.state.options:
            return
        self.state.options.output_dir = value

    def on_output_filename_change(self, value: str) -> None:
        if not self.state.options:
            return
        self.state.options.output_filename = value

    def on_quality_change(self, value: str) -> None:
        if not self.state.options:
            return
        self.state.options.quality_preset = QualityPreset(value)

    def on_output_mode_change(self, _index: int) -> None:
        if not self.state.options:
            return
        data = self.output_mode_combo.currentData()
        if not data:
            return
        mode = OutputMode(data)
        self.state.options.output_mode = mode
        self._update_output_mode_hint(mode)

    def on_analyze(self) -> None:
        if not self.state.options:
            return
        if not self.state.videos:
            self._notify_error("Please add at least one video.")
            return
        if not self.state.audios:
            self._notify_error("Please add at least one audio.")
            return
        validation = validate_options(self.state.options)
        persistent = self._persistent_warnings()
        self.state.warnings = persistent + [w for w in validation.warnings if w not in persistent]
        if not validation.ok:
            self.refresh_warnings()
            self._notify_error("\n".join(validation.errors))
            return
        self._ensure_seed()
        try:
            audio_plan = audio_plan_service.build_audio_plan(self.state.audios, self.state.options)
            video_plan = video_plan_service.build_video_plan(
                self.state.videos, self.state.options, audio_plan.total_duration_sec
            )
        except Exception as exc:
            self._notify_error(str(exc))
            return
        self.state.audio_plan = audio_plan
        self.state.video_plan = video_plan
        self.refresh_plan_summary()
        self.refresh_warnings()

    def on_auto_build(self) -> None:
        if not self.state.options:
            return
        try:
            audio_plan, video_plan, warnings = auto_build_service.auto_build(
                self.state.videos, self.state.audios, self.state.options
            )
        except Exception as exc:
            self._notify_error(str(exc))
            return
        self.state.audio_plan = audio_plan
        self.state.video_plan = video_plan
        self._update_warnings(warnings)
        self.refresh_options()
        self.refresh_plan_summary()
        self.refresh_warnings()

    def on_render(self) -> None:
        if self.renderer.is_running:
            return
        if not self.state.options:
            return
        validation = validate_options(self.state.options, require_output=True)
        persistent = self._persistent_warnings()
        self.state.warnings = persistent + [w for w in validation.warnings if w not in persistent]
        if not validation.ok:
            self.refresh_warnings()
            self._notify_error("\n".join(validation.errors))
            return
        self._set_stage_status("prepare")
        self.progress_bar.setRange(0, 0)
        self._ensure_seed()
        if not self.state.audio_plan or not self.state.video_plan:
            self.on_analyze()
            if not self.state.audio_plan or not self.state.video_plan:
                self.stage_label.setText("Idle")
                self.stage_detail_label.setText("Render did not start. Fix the validation issues and try again.")
                self.progress_bar.setRange(0, 100)
                self.progress_bar.setValue(0)
                return
        if not self.state.videos:
            self.stage_label.setText("Idle")
            self.stage_detail_label.setText("Render did not start because no video sources are loaded.")
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)
            self._notify_error("Please add at least one video.")
            return
        base = self.state.videos[0]
        base_profile = {"width": base.width, "height": base.height, "fps": base.fps}
        video_paths = {v.id: v.path for v in self.state.videos}
        audio_paths = {a.id: a.path for a in self.state.audios}
        video_metadata_by_id = {v.id: v for v in self.state.videos}
        audio_metadata_by_id = {a.id: a for a in self.state.audios}
        try:
            plan = render_plan_service.build_render_plan(
                project_id=uuid.uuid4().hex,
                options=self.state.options,
                audio_plan=self.state.audio_plan,
                video_plan=self.state.video_plan,
                video_paths=video_paths,
                audio_paths=audio_paths,
                base_profile=base_profile,
                video_metadata_by_id=video_metadata_by_id,
                audio_metadata_by_id=audio_metadata_by_id,
            )
        except Exception as exc:
            self.stage_label.setText("Error")
            self.stage_detail_label.setText(str(exc))
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)
            self._notify_error(str(exc))
            return

        def on_progress(update, label):
            def _update():
                if self.progress_bar.maximum() == 0:
                    self.progress_bar.setRange(0, 100)
                self.progress_bar.setValue(int(update.ratio * 100))
                self._set_stage_status(label, update.out_time_sec)
            self._run_on_ui(_update)

        def on_stage(label):
            def _update():
                self._set_stage_status(label)
                self.progress_bar.setRange(0, 0)
                self.progress_bar.setValue(0)
            self._run_on_ui(_update)

        def on_complete(output_path):
            def _update():
                self.stage_label.setText("Done")
                self.stage_detail_label.setText(f"Saved final MP4 to {output_path}")
                self.progress_bar.setValue(100)
                self._set_rendering_state(False)
                self._notify_info(f"Render complete: {output_path}")
            self._run_on_ui(_update)

        def on_error(message):
            def _update():
                self.stage_label.setText("Error")
                self.stage_detail_label.setText(message)
                self.progress_bar.setValue(0)
                self._set_rendering_state(False)
                self._notify_error(message)
            self._run_on_ui(_update)

        self._set_rendering_state(True)
        self.renderer.start(plan, on_progress, on_stage, on_complete, on_error)

    def _set_rendering_state(self, running: bool) -> None:
        self.btn_render.setEnabled(not running)
        self.btn_cancel.setEnabled(running)
        self.btn_analyze.setEnabled(not running)
        self.btn_auto_build.setEnabled(not running)
        self.btn_save.setEnabled(not running)
        self.btn_load.setEnabled(not running)
        if running:
            self.progress_bar.setRange(0, 0)
        else:
            self.progress_bar.setRange(0, 100)

    def on_cancel(self) -> None:
        if self.renderer.is_running:
            self.stage_label.setText("Cancelling...")
            self.stage_detail_label.setText("Waiting for the current FFmpeg step to stop.")
            self.renderer.cancel()

    def on_save(self) -> None:
        if not self.state.options:
            return
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Save Project", "", "Project (*.json)")
        if not path:
            return
        snapshot = project_service.ProjectSnapshot(
            videos=self.state.videos,
            audios=self.state.audios,
            options=self.state.options,
        )
        try:
            saved_path = project_service.save_project(path, snapshot)
        except Exception as exc:
            self._notify_error(str(exc))
            return
        self._notify_info(f"Saved to {saved_path}")

    def on_load(self) -> None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Load Project", "", "Project (*.json)")
        if not path:
            return
        try:
            snapshot = project_service.load_project(path)
        except Exception as exc:
            self._notify_error(str(exc))
            return
        self.state.videos = snapshot.videos
        self.state.audios = snapshot.audios
        self.state.options = snapshot.options
        self.state.audio_plan = None
        self.state.video_plan = None
        self.state.warnings = list(snapshot.warnings)
        self.refresh_all()


def run_app() -> None:
    app = QtWidgets.QApplication([])
    window = MainWindow()
    window._apply_theme(app)
    window.show()
    app.exec()






