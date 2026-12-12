import os
import re
import json
import uuid
import shutil
import hashlib
import zipfile
import threading
import base64
import mimetypes
import datetime
import logging
import copy
import time
import subprocess
import sys
from pathlib import Path
import requests
import keyboard
import customtkinter as ctk
from tkinter import filedialog

# Гарантируем, что локальный трафик не уходит в системный прокси или VPN-туннель
for _proxy_var in (
    "HTTP_PROXY",
    "HTTPS_PROXY",
    "ALL_PROXY",
    "http_proxy",
    "https_proxy",
    "all_proxy",
):
    os.environ.pop(_proxy_var, None)

_existing_no_proxy = os.environ.get("NO_PROXY", "")
_no_proxy_parts = [p.strip() for p in _existing_no_proxy.split(",") if p.strip()]
for _host in ("localhost", "127.0.0.1", "::1"):
    if _host not in _no_proxy_parts:
        _no_proxy_parts.append(_host)
os.environ["NO_PROXY"] = ",".join(_no_proxy_parts)
os.environ["no_proxy"] = os.environ["NO_PROXY"]

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

DEFAULT_BACKDROP_SVG = """<svg version="1.1" xmlns="http://www.w3.org/2000/svg" width="480" height="360" viewBox="0 0 480 360">
  <rect x="0" y="0" width="480" height="360" fill="#1E222D"/>
  <line x1="0" y1="300" x2="480" y2="300" stroke="#3A4154" stroke-width="3"/>
</svg>"""

SPRITE_TEMPLATES = {
    "player": (
        """<svg version="1.1" xmlns="http://www.w3.org/2000/svg" width="60" height="60" viewBox="0 0 60 60">
  <polygon points="30,6 52,50 30,40 8,50" fill="#4C97FF" stroke="#265FB3" stroke-width="3" stroke-linejoin="round"/>
  <circle cx="30" cy="28" r="5" fill="#FFFFFF"/>
</svg>""",
        30,
        30,
    ),
    "coin": (
        """<svg version="1.1" xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48">
  <circle cx="24" cy="24" r="19" fill="#FFAB19" stroke="#C47D00" stroke-width="3"/>
  <circle cx="24" cy="24" r="12" fill="none" stroke="#FFE082" stroke-width="2.5"/>
  <rect x="22" y="15" width="4" height="18" rx="1" fill="#FFF3C4"/>
</svg>""",
        24,
        24,
    ),
    "enemy": (
        """<svg version="1.1" xmlns="http://www.w3.org/2000/svg" width="56" height="56" viewBox="0 0 56 56">
  <polygon points="28,4 35,17 50,15 41,28 50,41 35,39 28,52 21,39 6,41 15,28 6,15 21,17" fill="#FF4D4F" stroke="#A8071A" stroke-width="2.5" stroke-linejoin="round"/>
  <circle cx="22" cy="26" r="3" fill="#FFF1F0"/>
  <circle cx="34" cy="26" r="3" fill="#FFF1F0"/>
</svg>""",
        28,
        28,
    ),
    "button": (
        """<svg version="1.1" xmlns="http://www.w3.org/2000/svg" width="120" height="50" viewBox="0 0 120 50">
  <rect x="3" y="3" width="114" height="44" rx="12" fill="#28A745" stroke="#186A2B" stroke-width="3"/>
  <rect x="14" y="18" width="92" height="14" rx="6" fill="#A3E4B5" opacity="0.6"/>
</svg>""",
        60,
        25,
    ),
    "projectile": (
        """<svg version="1.1" xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32">
  <circle cx="16" cy="16" r="10" fill="#00E5FF" stroke="#00838F" stroke-width="2.5"/>
  <circle cx="13" cy="13" r="3" fill="#FFFFFF"/>
</svg>""",
        16,
        16,
    ),
    "box": (
        """<svg version="1.1" xmlns="http://www.w3.org/2000/svg" width="54" height="54" viewBox="0 0 54 54">
  <rect x="4" y="4" width="46" height="46" rx="6" fill="#9966FF" stroke="#5E35B1" stroke-width="3"/>
  <line x1="4" y1="4" x2="50" y2="50" stroke="#D1C4E9" stroke-width="2"/>
  <line x1="50" y1="4" x2="4" y2="50" stroke="#D1C4E9" stroke-width="2"/>
</svg>""",
        27,
        27,
    ),
}

PALETTE_COLORS = [
    ("#4C97FF", "#265FB3"),
    ("#FFAB19", "#C47D00"),
    ("#FF4D4F", "#A8071A"),
    ("#28A745", "#186A2B"),
    ("#9966FF", "#5E35B1"),
    ("#00BCD4", "#00796B"),
    ("#FF7043", "#BF360C"),
    ("#EC407A", "#880E4F"),
]


def _svg_md5(svg_text: str) -> str:
    return hashlib.md5(svg_text.encode("utf-8")).hexdigest()


def _build_custom_svg(shape_kind: str, fill_color: str, stroke_color: str):
    if shape_kind == "coin":
        svg = f"""<svg version="1.1" xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48">
  <circle cx="24" cy="24" r="19" fill="{fill_color}" stroke="{stroke_color}" stroke-width="3"/>
  <circle cx="24" cy="24" r="11" fill="none" stroke="#FFFFFF" stroke-width="2.5" opacity="0.8"/>
</svg>"""
        return svg, 24, 24
    if shape_kind == "enemy":
        svg = f"""<svg version="1.1" xmlns="http://www.w3.org/2000/svg" width="56" height="56" viewBox="0 0 56 56">
  <polygon points="28,4 35,17 50,15 41,28 50,41 35,39 28,52 21,39 6,41 15,28 6,15 21,17" fill="{fill_color}" stroke="{stroke_color}" stroke-width="2.5" stroke-linejoin="round"/>
  <circle cx="22" cy="26" r="3" fill="#FFFFFF"/>
  <circle cx="34" cy="26" r="3" fill="#FFFFFF"/>
</svg>"""
        return svg, 28, 28
    if shape_kind == "button":
        svg = f"""<svg version="1.1" xmlns="http://www.w3.org/2000/svg" width="120" height="50" viewBox="0 0 120 50">
  <rect x="3" y="3" width="114" height="44" rx="12" fill="{fill_color}" stroke="{stroke_color}" stroke-width="3"/>
  <rect x="16" y="20" width="88" height="10" rx="5" fill="#FFFFFF" opacity="0.75"/>
</svg>"""
        return svg, 60, 25
    if shape_kind == "projectile":
        svg = f"""<svg version="1.1" xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32">
  <polygon points="16,3 29,16 16,29 3,16" fill="{fill_color}" stroke="{stroke_color}" stroke-width="2.5"/>
</svg>"""
        return svg, 16, 16
    if shape_kind == "box":
        svg = f"""<svg version="1.1" xmlns="http://www.w3.org/2000/svg" width="54" height="54" viewBox="0 0 54 54">
  <rect x="4" y="4" width="46" height="46" rx="7" fill="{fill_color}" stroke="{stroke_color}" stroke-width="3"/>
  <rect x="15" y="15" width="24" height="24" rx="4" fill="none" stroke="#FFFFFF" stroke-width="2" opacity="0.75"/>
</svg>"""
        return svg, 27, 27
    svg = f"""<svg version="1.1" xmlns="http://www.w3.org/2000/svg" width="60" height="60" viewBox="0 0 60 60">
  <polygon points="30,6 52,50 30,40 8,50" fill="{fill_color}" stroke="{stroke_color}" stroke-width="3" stroke-linejoin="round"/>
  <circle cx="30" cy="28" r="5" fill="#FFFFFF"/>
</svg>"""
    return svg, 30, 30


DEFAULT_BACKDROP_MD5 = _svg_md5(DEFAULT_BACKDROP_SVG)
DEFAULT_SPRITE_SVG, DEFAULT_SPRITE_CX, DEFAULT_SPRITE_CY = SPRITE_TEMPLATES["player"]
DEFAULT_SPRITE_MD5 = _svg_md5(DEFAULT_SPRITE_SVG)


class ScratchSB3VibeCoder(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Scratch / TurboWarp AI Vibe-Coder (.sb3 Agent)")
        self.geometry("1100x750")

        # Рабочая папка приложения: рядом с EXE в собранной версии,
        # либо рядом с .py при запуске из исходников. Не зависит от cwd.
        self.app_dir = os.path.dirname(os.path.abspath(
            sys.executable if getattr(sys, "frozen", False) else __file__
        ))
        self.current_sb3_path = os.path.join(self.app_dir, "vibe_project.sb3")
        self.chat_history = []
        self.is_running = False
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.pause_event.set()  # set = работа разрешена, clear = пауза
        self.agent_thread = None
        self.current_goal = ""
        self.pending_attachments = []
        self._attachment_cache = {}
        # Reuse HTTP connections between agent steps; this avoids repeated TCP/TLS setup.
        self._llm_http_session = requests.Session()
        self._llm_http_session.trust_env = False
        self._llm_http_session.proxies = {"http": None, "https": None, "all": None}
        # HF Router may rely on the user's normal network/proxy configuration.
        self._hf_http_session = requests.Session()
        self._ollama_discovery_cache = {}
        self._ollama_cache_ttl = 30.0
        self.max_sprites = 8
        self.log_path = os.path.join(self.app_dir, "vibe_agent.log")
        logging.basicConfig(filename=self.log_path, level=logging.INFO, encoding="utf-8",
                            format="%(asctime)s [%(levelname)s] %(message)s")

        self._build_ui()
        self._register_hotkeys()
        self._ensure_base_project()
        self.reload_sprites_list()

    def _build_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # === ЛЕВАЯ ПАНЕЛЬ ===
        self.sidebar = ctk.CTkFrame(self, width=340, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        self.sidebar.grid_propagate(False)

        ctk.CTkLabel(
            self.sidebar, text="🧩 Проект (.sb3)", font=ctk.CTkFont(size=17, weight="bold")
        ).pack(pady=(14, 6), padx=15, anchor="w")

        self.file_label = ctk.CTkLabel(
            self.sidebar,
            text=f"Файл: {os.path.basename(self.current_sb3_path)}",
            text_color="#4C97FF",
            anchor="w",
        )
        self.file_label.pack(fill="x", padx=15, pady=(0, 6))

        file_btns = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        file_btns.pack(fill="x", padx=15, pady=(0, 10))

        ctk.CTkButton(file_btns, text="📂 Открыть .sb3", width=145, command=self.open_sb3_file).pack(
            side="left", padx=(0, 5)
        )
        ctk.CTkButton(file_btns, text="✨ Новый .sb3", width=145, command=self.create_new_sb3).pack(
            side="right"
        )

        ctk.CTkLabel(self.sidebar, text="Лимит спрайтов (включая Stage):").pack(padx=15, anchor="w")
        self.sprite_limit_entry = ctk.CTkEntry(self.sidebar)
        self.sprite_limit_entry.insert(0, "8")
        self.sprite_limit_entry.pack(fill="x", padx=15, pady=(2, 8))

        ctk.CTkLabel(self.sidebar, text="Текущий / целевой спрайт:").pack(padx=15, anchor="w")
        self.sprite_combo = ctk.CTkComboBox(
            self.sidebar, values=["+ Создать новый спрайт", "VibeSprite", "Stage"]
        )
        self.sprite_combo.set("VibeSprite")
        self.sprite_combo.pack(fill="x", padx=15, pady=(2, 8))

        ctk.CTkLabel(self.sidebar, text="Режим запуска:").pack(padx=15, anchor="w")
        self.run_mode_var = ctk.StringVar(value="Авто-агент (спрайты + проверки)")
        ctk.CTkOptionMenu(
            self.sidebar,
            values=["Авто-агент (спрайты + проверки)", "Один запрос в выбранный спрайт"],
            variable=self.run_mode_var,
        ).pack(fill="x", padx=15, pady=(2, 8))

        action_btns = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        action_btns.pack(fill="x", padx=15, pady=(2, 12))

        self.pause_btn = ctk.CTkButton(
            action_btns, text="⏸ Пауза", width=105,
            fg_color="#D69E2E", hover_color="#B7791F",
            command=self.pause_agent,
        )
        self.pause_btn.pack(side="left", padx=(0, 5))

        self.resume_btn = ctk.CTkButton(
            action_btns, text="▶ Продолжить", width=115,
            fg_color="#28a745", hover_color="#218838",
            command=self.resume_agent, state="disabled",
        )
        self.resume_btn.pack(side="left", padx=(0, 5))

        self.stop_btn = ctk.CTkButton(
            action_btns, text="🛑 Стоп (F8)",
            fg_color="#dc3545", hover_color="#c82333", width=105,
            command=self.stop_agent,
        )
        self.stop_btn.pack(side="right")

        self.open_app_btn = ctk.CTkButton(
            action_btns,
            text="🚀 TurboWarp (F5)",
            fg_color="#28a745",
            hover_color="#218838",
            width=145,
            command=self.launch_sb3_in_os,
        )
        self.open_app_btn.pack(side="right")

        # === НАСТРОЙКИ НЕЙРОСЕТИ ===
        ctk.CTkLabel(
            self.sidebar, text="🤖 Настройки ИИ", font=ctk.CTkFont(size=17, weight="bold")
        ).pack(pady=(4, 6), padx=15, anchor="w")

        ctk.CTkLabel(self.sidebar, text="Провайдер:").pack(padx=15, anchor="w")
        self.provider_var = ctk.StringVar(value="Ollama (Локально)")
        ctk.CTkOptionMenu(
            self.sidebar,
            values=["Ollama (Локально)", "Hugging Face API"],
            variable=self.provider_var,
            command=self._on_provider_change,
        ).pack(fill="x", padx=15, pady=(2, 8))

        ctk.CTkLabel(self.sidebar, text="Модель:").pack(padx=15, anchor="w")
        self.model_entry = ctk.CTkEntry(self.sidebar)
        self.model_entry.insert(0, "qwen3.5:4b")
        self.model_entry.pack(fill="x", padx=15, pady=(2, 8))

        self.endpoint_label = ctk.CTkLabel(self.sidebar, text="Ollama URL:")
        self.endpoint_label.pack(padx=15, anchor="w")
        self.endpoint_entry = ctk.CTkEntry(self.sidebar)
        self.endpoint_entry.insert(0, "http://127.0.0.1:11434/api/chat")
        self.endpoint_entry.pack(fill="x", padx=15, pady=(2, 8))

        self.disable_thinking_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            self.sidebar,
            text="Отключить thinking (не думать)",
            variable=self.disable_thinking_var,
        ).pack(padx=15, pady=4, anchor="w")

        self.auto_open_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            self.sidebar,
            text="Открыть .sb3 после завершения",
            variable=self.auto_open_var,
        ).pack(padx=15, pady=4, anchor="w")

        hotkey_info = (
            "Горячие клавиши:\n"
            "• Enter — Запустить задачу / агента\n"
            "• F5 — Открыть .sb3 в TurboWarp\n"
            "• F8 — Остановить агента\n"
            "• Пауза / Продолжить — управление агентом\n"
            "• Ctrl+N — Новый чистый .sb3"
        )
        ctk.CTkLabel(
            self.sidebar,
            text=hotkey_info,
            justify="left",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        ).pack(side="bottom", pady=12, padx=15, anchor="w")

        # === ПРАВАЯ ПАНЕЛЬ ===
        self.main_area = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_area.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.main_area.grid_rowconfigure(0, weight=1)
        self.main_area.grid_columnconfigure(0, weight=1)

        self.chat_box = ctk.CTkTextbox(self.main_area, font=ctk.CTkFont(size=13), wrap="word")
        self.chat_box.grid(row=0, column=0, sticky="nsew", pady=(0, 10))
        self.chat_box.configure(state="disabled")

        input_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        input_frame.grid(row=1, column=0, sticky="ew")
        input_frame.grid_columnconfigure(0, weight=1)

        self.prompt_entry = ctk.CTkEntry(
            input_frame,
            placeholder_text="Опиши игру или задачу: 'Сделай кликер: спрайт монеты, враг-бомба и счётчик'...",
            height=42,
        )
        self.prompt_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        attach_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        attach_frame.grid(row=2, column=0, sticky="ew", pady=(6, 0))
        ctk.CTkButton(attach_frame, text="🖼 Картинки", width=110, command=self.attach_images).pack(side="left", padx=(0, 6))
        ctk.CTkButton(attach_frame, text="🎵 Аудио", width=100, command=self.attach_audio).pack(side="left", padx=(0, 6))
        ctk.CTkButton(attach_frame, text="📎 Файлы", width=100, command=self.attach_files).pack(side="left", padx=(0, 6))
        ctk.CTkButton(attach_frame, text="🧾 Лог", width=80, command=self.open_log).pack(side="left", padx=(0, 6))
        self.attach_label = ctk.CTkLabel(attach_frame, text="Вложения: нет", anchor="w")
        self.attach_label.pack(side="left", padx=8, fill="x", expand=True)
        self.prompt_entry.bind("<Return>", lambda e: self.send_user_message())

        self.send_btn = ctk.CTkButton(
            input_frame, text="Запустить", width=130, height=42, command=self.send_user_message
        )
        self.send_btn.grid(row=0, column=1)

    def _update_attach_label(self):
        names = [os.path.basename(x) for x in self.pending_attachments]
        self.attach_label.configure(text=("Вложения: " + ", ".join(names)) if names else "Вложения: нет")

    def attach_images(self):
        paths = filedialog.askopenfilenames(title="Выбери изображения", filetypes=[("Изображения", "*.png *.jpg *.jpeg *.webp *.bmp")])
        self._add_attachments(paths)

    def attach_audio(self):
        paths = filedialog.askopenfilenames(title="Выбери аудио", filetypes=[("Аудио", "*.wav *.mp3 *.m4a *.ogg *.flac *.webm")])
        self._add_attachments(paths)

    def attach_files(self):
        paths = filedialog.askopenfilenames(title="Выбери файлы для контекста", filetypes=[("Поддерживаемые файлы", "*.txt *.md *.json *.csv *.py *.wav *.mp3 *.m4a *.ogg *.flac *.png *.jpg *.jpeg *.webp")])
        self._add_attachments(paths)

    def _add_attachments(self, paths):
        for path in paths:
            if path not in self.pending_attachments:
                self.pending_attachments.append(path)
        self._update_attach_label()

    def open_log(self):
        try:
            if not os.path.exists(self.log_path):
                Path(self.log_path).touch()
            os.startfile(self.log_path)
        except Exception as exc:
            self.log_chat("Лог", f"Не удалось открыть лог: {exc}. Файл: {self.log_path}")

    def _attachment_context(self, paths):
        image_payloads, notes = [], []
        for path in paths or []:
            if not os.path.isfile(path):
                continue
            ext = os.path.splitext(path)[1].lower()
            size = os.path.getsize(path)
            cache_key = (os.path.abspath(path), os.path.getmtime(path), size)
            if cache_key in self._attachment_cache:
                cached_images, cached_note = self._attachment_cache[cache_key]
                image_payloads.extend(cached_images)
                if cached_note:
                    notes.append(cached_note)
                continue
            item_images, item_notes = [], []
            if ext in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
                if size > 8 * 1024 * 1024:
                    notes.append(f"{os.path.basename(path)}: изображение больше 8 МБ, пропущено.")
                    continue
                mime = mimetypes.guess_type(path)[0] or "image/png"
                with open(path, "rb") as f:
                    encoded = base64.b64encode(f.read()).decode("ascii")
                item_images.append((encoded, mime))
                item_notes.append(f"Изображение приложено: {os.path.basename(path)}")
            elif ext in {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".webm"}:
                transcript = None
                try:
                    from faster_whisper import WhisperModel
                    if not hasattr(self, "_whisper_model"):
                        self._whisper_model = WhisperModel("tiny", device="cpu", compute_type="int8")
                    segments, _ = self._whisper_model.transcribe(path)
                    transcript = " ".join(seg.text.strip() for seg in segments).strip()
                except ImportError:
                    item_notes.append(f"Аудио {os.path.basename(path)}: для распознавания установи faster-whisper; пока передано только имя файла.")
                except Exception as exc:
                    item_notes.append(f"Не удалось распознать {os.path.basename(path)}: {exc}")
                if transcript:
                    item_notes.append(f"Транскрипция {os.path.basename(path)}: {transcript[:12000]}")
            elif ext in {".txt", ".md", ".json", ".csv", ".py"}:
                try:
                    with open(path, "r", encoding="utf-8", errors="replace") as f:
                        item_notes.append(f"Содержимое {os.path.basename(path)}:\n{f.read(16000)}")
                except Exception as exc:
                    item_notes.append(f"Не удалось прочитать {os.path.basename(path)}: {exc}")
            self._attachment_cache[cache_key] = (item_images, "\n".join(item_notes))
            image_payloads.extend(item_images)
            if item_notes:
                notes.extend(item_notes)
        return image_payloads, "\n".join(notes)

    def _register_hotkeys(self):
        try:
            keyboard.add_hotkey("f5", lambda: self.after(0, self.launch_sb3_in_os))
            keyboard.add_hotkey("f8", lambda: self.after(0, self.stop_agent))
            keyboard.add_hotkey("ctrl+n", lambda: self.after(0, self.create_new_sb3))
        except Exception:
            pass

    def _on_provider_change(self, choice):
        self.endpoint_entry.delete(0, "end")
        self.model_entry.delete(0, "end")
        if choice == "Ollama (Локально)":
            self.endpoint_label.configure(text="Ollama URL:")
            self.endpoint_entry.insert(0, "http://127.0.0.1:11434/api/chat")
            self.model_entry.insert(0, "qwen3.5:4b")
        else:
            self.endpoint_label.configure(text="Hugging Face Token (hf_...):")
            self.endpoint_entry.insert(0, os.getenv("HF_TOKEN", ""))
            self.model_entry.insert(0, "Qwen/Qwen2.5-Coder-7B-Instruct")

    def log_chat(self, sender, text):
        try:
            logging.info("[%s] %s", sender, text)
        except Exception:
            pass
        self.chat_box.configure(state="normal")
        self.chat_box.insert("end", f"[{sender}]: {text}\n\n")
        self.chat_box.see("end")
        self.chat_box.configure(state="disabled")

    def _create_default_project_dict(self):
        return {
            "targets": [
                {
                    "isStage": True,
                    "name": "Stage",
                    "variables": {},
                    "lists": {},
                    "broadcasts": {},
                    "blocks": {},
                    "comments": {},
                    "currentCostume": 0,
                    "costumes": [
                        {
                            "name": "backdrop1",
                            "dataFormat": "svg",
                            "assetId": DEFAULT_BACKDROP_MD5,
                            "md5ext": f"{DEFAULT_BACKDROP_MD5}.svg",
                            "rotationCenterX": 240,
                            "rotationCenterY": 180,
                        }
                    ],
                    "sounds": [],
                    "volume": 100,
                    "layerOrder": 0,
                },
                {
                    "isStage": False,
                    "name": "VibeSprite",
                    "variables": {},
                    "lists": {},
                    "broadcasts": {},
                    "blocks": {},
                    "comments": {},
                    "currentCostume": 0,
                    "costumes": [
                        {
                            "name": "costume1",
                            "bitmapResolution": 1,
                            "dataFormat": "svg",
                            "assetId": DEFAULT_SPRITE_MD5,
                            "md5ext": f"{DEFAULT_SPRITE_MD5}.svg",
                            "rotationCenterX": DEFAULT_SPRITE_CX,
                            "rotationCenterY": DEFAULT_SPRITE_CY,
                        }
                    ],
                    "sounds": [],
                    "volume": 100,
                    "layerOrder": 1,
                    "visible": True,
                    "x": 0,
                    "y": 0,
                    "size": 100,
                    "direction": 90,
                    "draggable": False,
                    "rotationStyle": "all around",
                },
            ],
            "monitors": [],
            "extensions": [],
            "meta": {"semver": "3.0.0", "vm": "0.2.0", "agent": "ScratchSB3VibeCoder"},
        }

    def _ensure_base_project(self):
        if not os.path.exists(self.current_sb3_path):
            self._write_fresh_sb3(self.current_sb3_path, self._create_default_project_dict())

    def _write_fresh_sb3(self, path, project_json):
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("project.json", json.dumps(project_json, ensure_ascii=False, indent=2))
            zf.writestr(f"{DEFAULT_BACKDROP_MD5}.svg", DEFAULT_BACKDROP_SVG)
            zf.writestr(f"{DEFAULT_SPRITE_MD5}.svg", DEFAULT_SPRITE_SVG)

    def create_new_sb3(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".sb3",
            filetypes=[("Scratch 3 Project", "*.sb3")],
            initialfile="vibe_project.sb3",
            initialdir=self.app_dir,
        )
        if not path:
            return
        self.current_sb3_path = path
        self._write_fresh_sb3(path, self._create_default_project_dict())
        self.file_label.configure(text=f"Файл: {os.path.basename(path)}")
        self.reload_sprites_list()
        self.log_chat("Система", f"Создан новый чистый проект: {path}")

    def open_sb3_file(self):
        path = filedialog.askopenfilename(filetypes=[("Scratch 3 Project", "*.sb3")])
        if not path:
            return
        self.current_sb3_path = path
        self.file_label.configure(text=f"Файл: {os.path.basename(path)}")
        self.reload_sprites_list()
        self.log_chat("Система", f"Загружен проект: {path}")

    def reload_sprites_list(self, preferred_name=None):
        try:
            with zipfile.ZipFile(self.current_sb3_path, "r") as zf:
                data = json.loads(zf.read("project.json").decode("utf-8"))
            names = [t["name"] for t in data.get("targets", [])]
            options = ["+ Создать новый спрайт"] + names
            self.sprite_combo.configure(values=options)
            if preferred_name and preferred_name in names:
                self.sprite_combo.set(preferred_name)
            else:
                non_stage = [n for n in names if n != "Stage"]
                self.sprite_combo.set(non_stage[0] if non_stage else "Stage")
        except Exception as e:
            self.log_chat("Ошибка чтения .sb3", f"{type(e).__name__}: {repr(e)}")

    def launch_sb3_in_os(self):
        if os.path.exists(self.current_sb3_path):
            try:
                os.startfile(self.current_sb3_path)
                self.log_chat("Система", f"Открываю {os.path.basename(self.current_sb3_path)}...")
            except Exception as e:
                self.log_chat("Ошибка запуска", f"{type(e).__name__}: {repr(e)}")

    def pause_agent(self):
        if self.is_running and self.pause_event.is_set():
            self.pause_event.clear()
            self.pause_btn.configure(state="disabled")
            self.resume_btn.configure(state="normal")
            self.log_chat("Система", "Агент на паузе. Текущее состояние и история сохранены.")

    def resume_agent(self):
        if self.is_running and not self.pause_event.is_set():
            self.pause_event.set()
            self.pause_btn.configure(state="normal")
            self.resume_btn.configure(state="disabled")
            self.log_chat("Система", "Продолжаю с того же шага...")

    def _wait_while_paused(self):
        while not self.stop_event.is_set() and not self.pause_event.wait(timeout=0.25):
            pass
        return not self.stop_event.is_set()

    def stop_agent(self):
        if self.is_running:
            self.stop_event.set()
            self.pause_event.set()  # разбудить поток, если он был на паузе
            self.log_chat("Система", "Останавливаю агента. Уже сохранённые изменения проекта останутся.")

    def send_user_message(self):
        if self.is_running:
            return
        msg = self.prompt_entry.get().strip()
        if not msg:
            return
        self.prompt_entry.delete(0, "end")
        self.log_chat("Ты", msg)
        self.chat_history.append({"role": "user", "content": msg})
        self.current_goal = msg
        self._run_attachments = list(self.pending_attachments)
        self.pending_attachments.clear()
        self._update_attach_label()

        self.is_running = True
        self.stop_event.clear()
        self.pause_event.set()
        self.pause_btn.configure(state="normal")
        self.resume_btn.configure(state="disabled")
        self.send_btn.configure(state="disabled", text="Работаю...")

        if self.run_mode_var.get().startswith("Авто-агент"):
            self.agent_thread = threading.Thread(target=self._run_autonomous_agent, args=(msg,), daemon=True)
        else:
            self.agent_thread = threading.Thread(target=self._run_single_shot, args=(msg,), daemon=True)
        self.agent_thread.start()

    def _make_no_proxy_session(self):
        """Return a reusable session with environment proxies disabled."""
        session = getattr(self, "_llm_http_session", None)
        if session is None:
            session = requests.Session()
            session.trust_env = False
            session.proxies = {"http": None, "https": None, "all": None}
            self._llm_http_session = session
        return session

    def _query_llm(self, system_prompt, user_text, attachments=None):
        provider = self.provider_var.get()
        model = self.model_entry.get().strip()
        endpoint = self.endpoint_entry.get().strip().rstrip("/")
        no_think = bool(self.disable_thinking_var.get())

        if not model:
            raise ValueError("Не указано имя модели!")

        effective_system = f"{system_prompt}\n/no_think" if no_think else system_prompt
        effective_user = f"{user_text}\n/no_think" if no_think else user_text
        image_payloads, attachment_notes = self._attachment_context(attachments or [])
        if attachment_notes:
            effective_user += "\n\nМАТЕРИАЛЫ ПОЛЬЗОВАТЕЛЯ:\n" + attachment_notes

        if provider == "Ollama (Локально)":
            session = self._make_no_proxy_session()

            base_candidates = []
            if endpoint:
                clean_base = endpoint.split("/api/")[0].split("/v1/")[0].rstrip("/")
                if clean_base:
                    base_candidates.append(clean_base)
            for fallback in [
                "http://127.0.0.1:11434",
                "http://localhost:11434",
                "http://[::1]:11434",
            ]:
                if fallback not in base_candidates:
                    base_candidates.append(fallback)

            working_base = None
            available_models = []
            last_conn_err = None
            now = time.monotonic()

            # /api/tags is only needed occasionally, not before every agent step.
            for base in base_candidates:
                cached = self._ollama_discovery_cache.get(base)
                if cached and now - cached[0] < self._ollama_cache_ttl:
                    working_base, available_models = base, cached[1]
                    break
                try:
                    r = session.get(f"{base}/api/tags", timeout=(1.5, 3))
                    if r.status_code == 200:
                        working_base = base
                        available_models = [
                            m.get("name", "") for m in r.json().get("models", []) if m.get("name")
                        ]
                        self._ollama_discovery_cache[base] = (now, available_models)
                        break
                except Exception as e:
                    last_conn_err = e

            if not working_base:
                raise ConnectionError(
                    f"Не удалось достучаться до Ollama ни по одному адресу ({base_candidates}) "
                    f"в обход прокси/VPN. Проверь, запущен ли процесс ollama. Последняя ошибка: {last_conn_err}"
                )

            if available_models and model not in available_models and f"{model}:latest" not in available_models:
                raise ValueError(
                    f"Модель '{model}' не найдена в Ollama ({working_base}).\n"
                    f"Доступные модели: {', '.join(available_models)}"
                )

            chat_payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": effective_system},
                    {"role": "user", "content": effective_user, **({"images": [x[0] for x in image_payloads]} if image_payloads else {})},
                ],
                "stream": False,
                "format": "json",
                "think": not no_think,
                "keep_alive": "10m",
                "options": {"temperature": 0.1},
            }
            resp = session.post(f"{working_base}/api/chat", json=chat_payload, timeout=(10, 90))
            if resp.status_code == 404:
                gen_payload = {
                    "model": model,
                    "system": effective_system,
                    "prompt": effective_user,
                    "stream": False,
                    "format": "json",
                    "think": not no_think,
                    "keep_alive": "10m",
                    "options": {"temperature": 0.1},
                }
                resp = session.post(f"{working_base}/api/generate", json=gen_payload, timeout=(10, 90))

            if not resp.ok:
                raise ValueError(f"Ollama ({working_base}) вернула {resp.status_code}: {resp.text[:300]}")

            data = resp.json()
            if "message" in data and "content" in data["message"]:
                return data["message"]["content"]
            return data.get("response", "")

        else:
            if not endpoint:
                raise ValueError("Не указан Hugging Face Token!")

            headers = {
                "Authorization": f"Bearer {endpoint}",
                "Content-Type": "application/json",
            }
            user_content = [{"type": "text", "text": effective_user}]
            for encoded, mime in image_payloads:
                user_content.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64,{encoded}"}})
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": effective_system},
                    {"role": "user", "content": user_content if image_payloads else effective_user},
                ],
                "max_tokens": 2500,
                "temperature": 0.1,
            }
            resp = self._hf_http_session.post(
                "https://router.huggingface.co/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=(10, 90),
            )
            if not resp.ok:
                raise ValueError(f"Ошибка Hugging Face ({resp.status_code}): {resp.text[:300]}")
            return resp.json()["choices"][0]["message"]["content"]

    def _repair_common_json(self, text: str) -> str:
        # Убираем висячие запятые перед } или ]
        repaired = re.sub(r",\s*([}\]])", r"\1", text)
        # Экранируем сырые переносы строк внутри текста
        repaired = repaired.replace("\r\n", "\\n").replace("\r", "\\n")
        return repaired

    def _extract_json_obj(self, raw_reply):
        if not raw_reply or not raw_reply.strip():
            raise ValueError("Модель вернула пустой ответ.")

        clean_str = raw_reply.strip()
        if "```" in clean_str:
            for part in clean_str.split("```"):
                p_strip = part.strip()
                if p_strip.startswith("json"):
                    p_strip = p_strip[4:].strip()
                if "{" in p_strip and "}" in p_strip:
                    clean_str = p_strip
                    break

        start_idx = clean_str.find("{")
        if start_idx == -1:
            raise ValueError(f"JSON не найден в ответе: {raw_reply[:300]}")

        candidate = clean_str[start_idx:]
        decoder = json.JSONDecoder()

        try:
            obj, _ = decoder.raw_decode(candidate)
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass

        repaired = self._repair_common_json(candidate)
        obj, _ = decoder.raw_decode(repaired)
        if not isinstance(obj, dict):
            raise ValueError("Ожидался JSON-объект ({...}).")
        return obj

    def _load_sb3_state(self):
        other_files = {}
        with zipfile.ZipFile(self.current_sb3_path, "r") as zf:
            for item in zf.namelist():
                if item == "project.json":
                    project_data = json.loads(zf.read(item).decode("utf-8"))
                else:
                    other_files[item] = zf.read(item)
        if f"{DEFAULT_SPRITE_MD5}.svg" not in other_files:
            other_files[f"{DEFAULT_SPRITE_MD5}.svg"] = DEFAULT_SPRITE_SVG.encode("utf-8")
        if f"{DEFAULT_BACKDROP_MD5}.svg" not in other_files:
            other_files[f"{DEFAULT_BACKDROP_MD5}.svg"] = DEFAULT_BACKDROP_SVG.encode("utf-8")
        return project_data, other_files

    def _save_sb3_state(self, project_data, other_files):
        tmp_path = self.current_sb3_path + ".tmp"
        with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("project.json", json.dumps(project_data, ensure_ascii=False, indent=2))
            for fname, content in other_files.items():
                zf.writestr(fname, content)
        shutil.move(tmp_path, self.current_sb3_path)

    def _pick_sprite_visual(self, sprite_name: str, existing_count: int, requested_kind: str = ""):
        low = sprite_name.lower()
        kind = (requested_kind or "").strip().lower()

        if kind not in SPRITE_TEMPLATES:
            if any(k in low for k in ("coin", "монет", "gold", "star", "звезд", "score", "point")):
                kind = "coin"
            elif any(k in low for k in ("enemy", "враг", "bomb", "бомб", "evil", "monster", "spike", "шипы")):
                kind = "enemy"
            elif any(k in low for k in ("btn", "button", "кнопк", "upg", "upgrade", "shop", "play")):
                kind = "button"
            elif any(k in low for k in ("bullet", "пул", "laser", "shot", "missile", "снаряд")):
                kind = "projectile"
            elif any(k in low for k in ("box", "block", "блок", "wall", "стен", "plat", "платформ", "crate")):
                kind = "box"
            else:
                kind = "player"

        fill_color, stroke_color = PALETTE_COLORS[existing_count % len(PALETTE_COLORS)]
        svg_text, cx, cy = _build_custom_svg(kind, fill_color, stroke_color)
        md5_hash = _svg_md5(svg_text)
        return svg_text, md5_hash, cx, cy, kind

    def _make_new_sprite_obj(self, sprite_name, layer_order, other_files=None, visual_kind=""):
        svg_text, md5_hash, cx, cy, chosen_kind = self._pick_sprite_visual(
            sprite_name, layer_order, visual_kind
        )
        if other_files is not None:
            other_files[f"{md5_hash}.svg"] = svg_text.encode("utf-8")

        return {
            "isStage": False,
            "name": sprite_name,
            "variables": {},
            "lists": {},
            "broadcasts": {},
            "blocks": {},
            "comments": {},
            "currentCostume": 0,
            "costumes": [
                {
                    "name": f"{chosen_kind}_costume",
                    "bitmapResolution": 1,
                    "dataFormat": "svg",
                    "assetId": md5_hash,
                    "md5ext": f"{md5_hash}.svg",
                    "rotationCenterX": cx,
                    "rotationCenterY": cy,
                }
            ],
            "sounds": [],
            "volume": 100,
            "layerOrder": layer_order,
            "visible": True,
            "x": 0,
            "y": 0,
            "size": 100,
            "direction": 90,
            "draggable": False,
            "rotationStyle": "all around",
        }

    def _coerce_blocks_dict(self, raw_blocks):
        """Normalize model output: Scratch blocks may arrive as dict or list."""
        if isinstance(raw_blocks, dict):
            return raw_blocks
        if isinstance(raw_blocks, list):
            normalized = {}
            for index, item in enumerate(raw_blocks):
                if not isinstance(item, dict):
                    continue
                block_id = item.get("id") or item.get("block_id") or f"model_block_{index}"
                block = dict(item)
                block.pop("id", None)
                block.pop("block_id", None)
                normalized[str(block_id)] = block
            return normalized
        return {}

    def _sanitize_and_namespace_blocks(self, raw_blocks, existing_blocks_count=0):
        raw_blocks = self._coerce_blocks_dict(raw_blocks)
        prefix = f"vb_{uuid.uuid4().hex[:6]}_"
        id_map = {old_id: f"{prefix}{old_id}" for old_id in raw_blocks.keys()}
        clean_blocks = {}
        y_offset = existing_blocks_count * 45

        for old_id, block in raw_blocks.items():
            if not isinstance(block, dict) or "opcode" not in block:
                continue

            new_id = id_map[old_id]
            new_block = dict(block)

            nxt = new_block.get("next")
            new_block["next"] = id_map.get(nxt, nxt) if isinstance(nxt, str) else nxt

            prt = new_block.get("parent")
            new_block["parent"] = id_map.get(prt, prt) if isinstance(prt, str) else prt

            inputs = new_block.get("inputs", {})
            if isinstance(inputs, list):
                # Some models serialize input maps as [{name:..., value:...}].
                inputs = {str(x.get("name")): x.get("value") for x in inputs
                          if isinstance(x, dict) and x.get("name") is not None}
            if not isinstance(inputs, dict):
                inputs = {}
            if isinstance(inputs, dict):
                fixed_inputs = {}
                for inp_key, inp_val in inputs.items():
                    if isinstance(inp_val, list):
                        fixed_inputs[inp_key] = [
                            id_map[item] if (isinstance(item, str) and item in id_map) else item
                            for item in inp_val
                        ]
                    else:
                        fixed_inputs[inp_key] = inp_val
                new_block["inputs"] = fixed_inputs

            if new_block.get("topLevel"):
                new_block["x"] = int(new_block.get("x", 50))
                new_block["y"] = int(new_block.get("y", 50)) + y_offset

            new_block.setdefault("shadow", False)
            new_block.setdefault("fields", {})
            new_block.setdefault("inputs", {})

            clean_blocks[new_id] = new_block

        return clean_blocks

    def _load_block_dataset(self):
        for path in (os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch_blocks_dataset.json'), os.path.join(os.getcwd(), 'scratch_blocks_dataset.json')):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                if isinstance(data, dict) and isinstance(data.get('blocks'), dict):
                    return data
            except (OSError, json.JSONDecodeError):
                pass
        return {'version': 1, 'blocks': {}}

    def _dataset_prompt(self, limit=9000):
        data = self._load_block_dataset()
        lines = ['СПРАВОЧНИК SCRATCH 3 (opcode, inputs, fields):']
        dataset_blocks = data.get('blocks', {})
        if isinstance(dataset_blocks, list):
            dataset_blocks = {str(x.get('opcode', f'unknown_{i}')): x for i, x in enumerate(dataset_blocks) if isinstance(x, dict)}
        if not isinstance(dataset_blocks, dict):
            dataset_blocks = {}
        for opcode, item in dataset_blocks.items():
            if not isinstance(item, dict):
                continue
            lines.append(f"- {opcode}: {item.get('description', '')}; inputs={item.get('inputs', {})}; fields={item.get('fields', {})}")
        lines.append('Не выдумывай opcode и имена inputs/fields. Неизвестные расширения проверяй через runtime.')
        return '\n'.join(lines)[:limit]

    def _validate_with_scratch_vm(self, sb3_path, timeout=25):
        node = shutil.which('node')
        if not node:
            return None, 'Node.js не найден — проверка Scratch VM пропущена.'
        js = "const fs=require('fs'); (async()=>{try{const VM=require('scratch-vm');const vm=new VM();await vm.loadProject(fs.readFileSync(process.argv[2]));const ts=vm.runtime.targets||[];const n=ts.reduce((a,t)=>a+(t.blocks?Object.keys(t.blocks._blocks||{}).length:0),0);console.log(JSON.stringify({ok:true,targets:ts.length,blocks:n}));if(vm.quit)vm.quit();}catch(e){console.log(JSON.stringify({ok:false,error:String(e&&e.stack||e)}));process.exitCode=2;}})();"
        try:
            app_dir = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, 'frozen', False) else __file__))
            env = os.environ.copy()
            node_paths = [os.path.join(app_dir, 'node_modules'), os.path.join(os.path.dirname(os.path.abspath(sb3_path)), 'node_modules')]
            env['NODE_PATH'] = os.pathsep.join(node_paths + ([env['NODE_PATH']] if env.get('NODE_PATH') else []))
            r = subprocess.run([node, '-e', js, os.path.abspath(sb3_path)], capture_output=True, text=True, timeout=timeout, cwd=os.path.dirname(os.path.abspath(sb3_path)) or None, env=env)
            lines = (r.stdout or '').strip().splitlines()
            obj = json.loads(lines[-1]) if lines else {'ok': False, 'error': r.stderr[-2000:]}
            if obj.get('ok'):
                return True, f"Scratch VM загрузила проект: targets={obj.get('targets')}, blocks={obj.get('blocks')}."
            return False, 'Scratch VM отклонила проект: ' + str(obj.get('error', 'неизвестная ошибка'))[-2500:]
        except FileNotFoundError:
            return None, 'Пакет npm scratch-vm не установлен — проверка пропущена.'
        except subprocess.TimeoutExpired:
            return False, f'Scratch VM не завершила загрузку за {timeout} секунд.'
        except Exception as exc:
            return False, f'Ошибка запуска Scratch VM: {type(exc).__name__}: {exc}'

    def _validate_generated_blocks(self, blocks, existing_ids=None):
        """Проверяет новые блоки и ссылки на блоки, уже имеющиеся в спрайте."""
        issues = []
        if not isinstance(blocks, dict) or not blocks:
            return ["Модель вернула пустой или не словарный blocks."]
        valid_ids = set(blocks) | set(existing_ids or [])
        required = ("opcode", "next", "parent", "inputs", "fields", "shadow", "topLevel")
        for block_id, block in blocks.items():
            if not isinstance(block, dict):
                issues.append(f"{block_id}: блок должен быть объектом.")
                continue
            for key in required:
                if key not in block:
                    issues.append(f"{block_id}: отсутствует обязательное поле {key}.")
            if not isinstance(block.get("opcode"), str) or not block.get("opcode"):
                issues.append(f"{block_id}: opcode должен быть непустой строкой.")
            if not isinstance(block.get("inputs", {}), dict):
                issues.append(f"{block_id}: inputs должен быть объектом.")
            if not isinstance(block.get("fields", {}), dict):
                issues.append(f"{block_id}: fields должен быть объектом.")
            if not isinstance(block.get("topLevel"), bool):
                issues.append(f"{block_id}: topLevel должен быть true/false.")
            for link_name in ("next", "parent"):
                linked = block.get(link_name)
                if linked is not None and (not isinstance(linked, str) or linked not in valid_ids):
                    issues.append(f"{block_id}: {link_name} должен ссылаться на существующий id блока или быть null.")
            if block.get("topLevel") is True and block.get("parent") is not None:
                issues.append(f"{block_id}: верхнеуровневый блок должен иметь parent=null.")
            if block.get("topLevel") is False and block.get("parent") is None:
                issues.append(f"{block_id}: вложенный блок должен иметь parent.")
            block_inputs = block.get("inputs") or {}
            if isinstance(block_inputs, list):
                block_inputs = {str(x.get("name")): x.get("value") for x in block_inputs if isinstance(x, dict) and x.get("name") is not None}
            if not isinstance(block_inputs, dict):
                block_inputs = {}
            for input_name, input_value in block_inputs.items():
                if not isinstance(input_value, list):
                    issues.append(f"{block_id}.{input_name}: input должен быть массивом Scratch.")
                    continue
                for item in input_value[1:]:
                    if isinstance(item, str) and item not in valid_ids and item.startswith(("vb_", "block_", "id_")):
                        issues.append(f"{block_id}.{input_name}: ссылка на отсутствующий блок {item}.")
                    elif isinstance(item, list) and len(item) >= 2:
                        nested_id = item[-1]
                        if isinstance(nested_id, str) and nested_id not in valid_ids and nested_id.startswith(("vb_", "block_", "id_")):
                            issues.append(f"{block_id}.{input_name}: ссылка на отсутствующий блок {nested_id}.")
        for block_id, block in blocks.items():
            if not isinstance(block, dict):
                continue
            nxt = block.get('next')
            if nxt in blocks and blocks[nxt].get('parent') != block_id:
                issues.append(f"{block_id}: next -> {nxt}, но parent следующего блока должен быть {block_id}.")
            block_inputs = block.get('inputs') or {}
            if isinstance(block_inputs, list):
                block_inputs = {str(x.get("name")): x.get("value") for x in block_inputs if isinstance(x, dict) and x.get("name") is not None}
            if not isinstance(block_inputs, dict):
                block_inputs = {}
            for input_name, input_value in block_inputs.items():
                if isinstance(input_value, list):
                    for elem in input_value:
                        refs = [elem] if isinstance(elem, str) else (elem if isinstance(elem, list) else [])
                        for ref in refs:
                            if isinstance(ref, str) and ref in blocks and blocks[ref].get('parent') != block_id:
                                issues.append(f"{block_id}.{input_name}: вложенный блок {ref} должен иметь parent={block_id}.")
        return issues

    def _validate_project(self, project_data):
        issues = []
        targets = project_data.get("targets")
        if not isinstance(targets, list) or not targets:
            return ["В проекте нет targets."]

        has_stage = any(t.get("isStage") for t in targets)
        if not has_stage:
            issues.append("Отсутствует сцена (isStage: true).")

        seen_names = set()
        for t in targets:
            name = t.get("name", "<без имени>")
            if name in seen_names:
                issues.append(f"Дублирующееся имя спрайта/сцены: '{name}'.")
            seen_names.add(name)

            blocks = t.get("blocks", {})
            if not isinstance(blocks, dict):
                issues.append(f"У '{name}' некорректный словарь blocks.")
                continue

            for bid, b in blocks.items():
                if not isinstance(b, dict) or not b.get("opcode"):
                    issues.append(f"В '{name}' блок '{bid}' не имеет opcode.")
                    continue

                nxt = b.get("next")
                if nxt is not None and nxt not in blocks:
                    issues.append(f"В '{name}' блок '{bid}' ссылается на несуществующий next='{nxt}'.")

                prt = b.get("parent")
                if prt is not None and prt not in blocks:
                    issues.append(f"В '{name}' блок '{bid}' ссылается на несуществующий parent='{prt}'.")

                if b.get("topLevel") and prt is not None:
                    issues.append(f"В '{name}' блок верхнего уровня '{bid}' имеет parent != null.")

                inputs = b.get("inputs", {})
                if isinstance(inputs, list):
                    inputs = {str(x.get("name")): x.get("value") for x in inputs if isinstance(x, dict) and x.get("name") is not None}
                if not isinstance(inputs, dict):
                    issues.append(f"В '{name}' блок '{bid}' имеет inputs типа {type(inputs).__name__}; ожидается объект.")
                    inputs = {}
                if isinstance(inputs, dict):
                    for ikey, ival in inputs.items():
                        if isinstance(ival, list):
                            for elem in ival:
                                if isinstance(elem, str) and elem.startswith("vb_") and elem not in blocks:
                                    issues.append(
                                        f"В '{name}' блок '{bid}' input '{ikey}' ссылается на отсутствующий блок '{elem}'."
                                    )

        return issues

    def _summarize_project(self, project_data, active_sprite):
        lines = [f"Активный спрайт: {active_sprite}"]
        for t in project_data.get("targets", []):
            role = "Сцена" if t.get("isStage") else "Спрайт"
            blocks = t.get("blocks", {})
            opcodes = [b.get("opcode") for b in blocks.values() if isinstance(b, dict)]
            lines.append(f"- [{role}] {t.get('name')}: блоков={len(blocks)}, opcodes={opcodes[:12]}")
        return "\n".join(lines)

    def _install_clicker_fallback(self, project_data, target_obj):
        """Создаёт базовую механику кликера, если небольшая модель вернула пустые блоки."""
        blocks = target_obj.setdefault("blocks", {})
        if any(isinstance(b, dict) and b.get("opcode") == "event_whenthisspriteclicked"
               for b in blocks.values()):
            return 0
        stage = next((t for t in project_data.get("targets", []) if t.get("isStage")), None)
        if stage is None:
            return 0

        variable_id = f"clicks_{uuid.uuid4().hex[:10]}"
        hat_id = f"click_hat_{uuid.uuid4().hex[:10]}"
        change_id = f"click_add_{uuid.uuid4().hex[:10]}"
        stage.setdefault("variables", {})[variable_id] = ["Клики", 0]

        blocks[hat_id] = {
            "opcode": "event_whenthisspriteclicked", "next": change_id, "parent": None,
            "inputs": {}, "fields": {}, "shadow": False, "topLevel": True, "x": 50, "y": 50
        }
        blocks[change_id] = {
            "opcode": "data_changevariableby", "next": None, "parent": hat_id,
            "inputs": {"VALUE": [1, [4, "1"]]},
            "fields": {"VARIABLE": ["Клики", variable_id]},
            "shadow": False, "topLevel": False
        }
        project_data.setdefault("monitors", []).append({
            "id": variable_id, "mode": "default", "opcode": "data_variable",
            "params": {"VARIABLE": "Клики"}, "spriteName": None, "value": 0,
            "width": 0, "height": 0, "x": 5, "y": 5, "visible": True,
            "sliderMin": 0, "sliderMax": 100, "isDiscrete": True
        })
        return 2

    def _run_single_shot(self, user_prompt):
        system_prompt = (
            "Ты архитектор Scratch 3.0 (project.json). Верни ТОЛЬКО валидный JSON-словарь блоков.\n"
            "Каждый блок обязан иметь opcode, next, parent, inputs, fields, shadow и topLevel.\n"
            "Шапки событий имеют topLevel=true и parent=null; вложенные блоки имеют parent с id родителя.\n"
            "Scratch inputs должны быть массивами в формате Scratch 3.0. Числа: [1, [4, \"10\"]].\n"
            "Не добавляй markdown и пояснения. Верни только JSON."
        )
        try:
            target_name = self.sprite_combo.get()
            last_error = ""
            for attempt in range(1, 4):
                if self.stop_event.is_set():
                    break
                if not self._wait_while_paused():
                    break
                prompt = user_prompt
                if last_error:
                    prompt += "\n\nИСПРАВЬ ПРЕДЫДУЩИЙ ОТВЕТ. Ошибки проверки: " + last_error + "\nВерни полностью исправленный JSON, не объяснение."
                raw_reply = self._query_llm(system_prompt, prompt, getattr(self, "_run_attachments", []))
                if self.stop_event.is_set():
                    break
                if not self._wait_while_paused():
                    break
                raw_blocks = self._extract_json_obj(raw_reply)
                if isinstance(raw_blocks, dict) and "blocks" in raw_blocks:
                    raw_blocks = raw_blocks.get("blocks")
                raw_blocks = self._coerce_blocks_dict(raw_blocks)
                project_data, other_files = self._load_sb3_state()
                targets = project_data.get("targets", [])

                if target_name == "+ Создать новый спрайт":
                    target_name = f"Sprite_{len(targets)}"
                    target_obj = self._make_new_sprite_obj(target_name, len(targets), other_files=other_files)
                    targets.append(target_obj)
                else:
                    target_obj = next((t for t in targets if t["name"] == target_name), None)
                    if not target_obj:
                        raise ValueError(f"Спрайт '{target_name}' не найден.")

                safe_blocks = self._sanitize_and_namespace_blocks(raw_blocks, len(target_obj.get("blocks", {})))
                issues = self._validate_generated_blocks(safe_blocks, target_obj.get("blocks", {}).keys())
                if issues:
                    last_error = " | ".join(issues[:12])
                    self.after(0, lambda a=attempt, e=last_error: self.log_chat("Автоисправление", f"Попытка {a}/3: {e}"))
                    continue

                before = copy.deepcopy(project_data)
                target_obj.setdefault("blocks", {}).update(safe_blocks)
                before_issues = self._validate_project(before)
                after_issues = self._validate_project(project_data)
                new_issues = [x for x in after_issues if x not in before_issues]
                if new_issues:
                    last_error = " | ".join(new_issues[:12])
                    continue

                self._save_sb3_state(project_data, other_files)
                msg = f"В '{target_name}' добавлено блоков: {len(safe_blocks)}. Проверка структуры пройдена."
                self.after(0, lambda n=target_name: self.reload_sprites_list(n))
                self.after(0, lambda m=msg: self.log_chat("Готово", m))
                if self.auto_open_var.get():
                    self.after(0, self.launch_sb3_in_os)
                return

            if not self.stop_event.is_set():
                raise ValueError("Не удалось получить корректные Scratch-блоки после 3 попыток. Последняя ошибка: " + (last_error or "неизвестная ошибка"))
        except Exception as e:
            err_msg = f"{type(e).__name__}: {repr(e)}"
            self.after(0, lambda m=err_msg: self.log_chat("Ошибка", m))
        finally:
            self.is_running = False
            self.pause_event.set()
            self.after(0, lambda: self.send_btn.configure(state="normal", text="Запустить"))
            self.after(0, lambda: self.pause_btn.configure(state="disabled"))
            self.after(0, lambda: self.resume_btn.configure(state="disabled"))

    def _run_autonomous_agent(self, goal):
        active_sprite = self.sprite_combo.get()
        if active_sprite == "+ Создать новый спрайт":
            active_sprite = "VibeSprite"

        step_logs = []
        seen_actions = {}
        stagnant_steps = 0
        last_progress = None

        system_prompt = (
            "Ты автономный ИИ-агент, собирающий проект Scratch 3.0 (.sb3) по задаче пользователя.\n"
            "На каждом шаге ты видишь текущее состояние проекта, список спрайтов, историю шагов и результаты проверок.\n"
            "Верни ТОЛЬКО ОДИН валидный JSON-объект (строго двойные кавычки, без запятых после последнего элемента) одного из действий:\n"
            "1. Добавить новый спрайт (указывай visual: player, coin, enemy, button, projectile или box):\n"
            '   {"thought": "причина", "action": "add_sprite", "sprite_name": "ИмяСпрайта", "visual": "coin"}\n'
            "2. Переключиться на существующий спрайт или сцену:\n"
            '   {"thought": "причина", "action": "switch_sprite", "sprite_name": "ИмяСпрайтаИлиStage"}\n'
            "3. Записать блоки Scratch 3.0 в текущий активный спрайт:\n"
            '   {"thought": "причина", "action": "write_blocks", "blocks": { ...словарь блоков Scratch 3.0... }}\n'
            "4. Подключить расширение: action=load_extension, extension=pen|music|videoSensing|text2speech|translate|microbit|ev3|boost|gdxfor.\n"
            "5. Завершить работу (ТОЛЬКО когда задача выполнена):\n"
            '   {"thought": "итог проверки", "action": "done", "summary": "краткий отчёт что сделано"}\n\n'
            "ВАЖНО: НЕ создавай новый спрайт, если можно использовать уже существующий. Соблюдай установленный пользователем лимит спрайтов.\n"
            "Не повторяй одно и то же действие без изменений. Если блоки не проходят проверку, исправь именно перечисленные ошибки.\n"
            "Перед созданием нового спрайта проверь, нельзя ли добавить функциональность в существующий.\n"
            "Сначала реализуй логику в одном подходящем спрайте, затем добавляй только действительно нужные объекты.\n"
            "Используй расширения только если они нужны; после load_extension используй их opcodes.\n"
            "Правила блоков Scratch 3.0:\n"
            "- Шапки (event_whenflagclicked, event_whenkeypressed, control_start_as_clone): topLevel: true, parent: null, x: 50, y: 50.\n"
            "- Последовательные блоки: next -> id следующего, parent -> id предыдущего, topLevel: false.\n"
            '- Вложенные блоки в циклах/условиях: "inputs": {"SUBSTACK": [2, "id_блока"]}, у первого вложенного parent = id цикла/условия.\n'
            '- Числа: [1, [4, "10"]], строки: [1, [10, "текст"]].'
        )

        try:
            step = 0
            while not self.stop_event.is_set():
                if not self._wait_while_paused():
                    break
                step += 1

                project_data, other_files = self._load_sb3_state()
                existing_names = [t["name"] for t in project_data.get("targets", [])]
                if active_sprite not in existing_names:
                    non_stage = [n for n in existing_names if n != "Stage"]
                    active_sprite = non_stage[0] if non_stage else "Stage"

                issues = self._validate_project(project_data)
                state_summary = self._summarize_project(project_data, active_sprite)
                issues_text = (
                    "Ошибок не найдено."
                    if not issues
                    else "Найдены проблемы:\n- " + "\n- ".join(issues)
                )
                history_text = "\n".join(step_logs[-12:]) if step_logs else "Шагов ещё не было."

                user_payload = (
                    f"Главная цель: {goal}\n"
                    f"Шаг: {step} (без лимита)\n\n"
                    f"Текущий проект:\n{state_summary}\n"
                    f"Подключённые расширения: {project_data.get('extensions', [])}\n\n"
                    f"Проверка структуры:\n{issues_text}\n\n"
                    "ОБЯЗАТЕЛЬНОЕ ИСПРАВЛЕНИЕ: если в истории есть ошибки проверки, исправь именно их; "
                    "не повторяй прежний JSON без изменений. Укажи корректные opcode, inputs, fields и связи parent/next.\n\n"
                    f"Справочник блоков:\n{self._dataset_prompt(4500)}\n\n"
                    f"Последние шаги:\n{history_text}"
                )

                self.after(
                    0,
                    lambda s=step, sp=active_sprite: self.log_chat(
                        "Агент", f"Шаг {s} (спрайт: {sp}) — думаю..."
                    ),
                )
                try:
                    llm_started = time.perf_counter()
                    raw_reply = self._query_llm(system_prompt, user_payload, getattr(self, "_run_attachments", []))
                    llm_elapsed = time.perf_counter() - llm_started
                    timing_note = f"Шаг {step}: модель отвечала {llm_elapsed:.2f} сек."
                    step_logs.append(timing_note)
                    logging.info(timing_note)
                    self.after(0, lambda m=timing_note: self.log_chat("Таймер ИИ", m))
                    if self.stop_event.is_set():
                        break
                    if not self._wait_while_paused():
                        break
                    cmd = self._extract_json_obj(raw_reply)
                    if isinstance(cmd, list):
                        # Accept a one-element action list from models that wrap JSON.
                        cmd = next((x for x in cmd if isinstance(x, dict)), {})
                    if not isinstance(cmd, dict):
                        raise ValueError(f"Ожидался JSON-объект действия, получен {type(cmd).__name__}")
                except Exception as parse_err:
                    note = f"Ошибка формата JSON на шаге {step}: {parse_err}. Сформируй валидный JSON заново."
                    step_logs.append(note)
                    self.after(0, lambda m=note: self.log_chat("Самокоррекция JSON", m))
                    stagnant_steps += 1
                    if stagnant_steps >= 3:
                        self.pause_event.clear()
                        self.after(0, lambda: self.log_chat("Агент на паузе", "Три ответа подряд не удалось разобрать. Исправь модель/endpoint или нажми «Продолжить» для новой попытки."))
                        self.after(0, lambda: (self.pause_btn.configure(state="disabled"), self.resume_btn.configure(state="normal")))
                        stagnant_steps = 0
                    continue

                action = cmd.get("action")
                thought = cmd.get("thought", "")
                signature = json.dumps(cmd, ensure_ascii=False, sort_keys=True)[:5000]
                seen_actions[signature] = seen_actions.get(signature, 0) + 1
                if seen_actions[signature] >= 3:
                    seen_actions[signature] = 0
                    self.pause_event.clear()
                    self.after(0, lambda: self.log_chat("Анти-зацикливание", "Одинаковый ответ повторился 3 раза. Агент поставлен на паузу; проверь журнал, измени запрос при необходимости и нажми «Продолжить»."))
                    self.after(0, lambda: (self.pause_btn.configure(state="disabled"), self.resume_btn.configure(state="normal")))
                    if not self._wait_while_paused():
                        break
                    continue
                before_state = (sum(len(t.get("blocks", {})) for t in project_data.get("targets", [])), len(project_data.get("targets", [])), tuple(project_data.get("extensions", [])))

                if action == "add_sprite":
                    sprite_limit = max(2, min(30, int(self.sprite_limit_entry.get() or "8")))
                    if len(project_data["targets"]) >= sprite_limit:
                        note = f"Лимит спрайтов ({sprite_limit}) достигнут. Используй существующие спрайты и добавляй блоки в них."
                        step_logs.append(note)
                        self.after(0, lambda m=note: self.log_chat("Лимит", m))
                        continue
                    req_name = str(
                        cmd.get("sprite_name") or f"Sprite_{len(project_data['targets'])}"
                    ).strip()
                    base_name = (
                        "".join(ch for ch in req_name if ch.isalnum() or ch in ("_", "-"))
                        or f"Sprite_{len(project_data['targets'])}"
                    )
                    final_name = base_name
                    counter = 2
                    while final_name in existing_names:
                        final_name = f"{base_name}_{counter}"
                        counter += 1

                    visual_kind = str(cmd.get("visual") or "")
                    new_obj = self._make_new_sprite_obj(
                        final_name,
                        len(project_data["targets"]),
                        other_files=other_files,
                        visual_kind=visual_kind,
                    )
                    project_data["targets"].append(new_obj)
                    active_sprite = final_name
                    self._save_sb3_state(project_data, other_files)

                    costume_label = new_obj["costumes"][0]["name"]
                    note = (
                        f"Создан спрайт '{final_name}' (вид: {costume_label}) и выбран активным. "
                        f"Мысль: {thought}"
                    )
                    step_logs.append(note)
                    self.after(0, lambda n=final_name: self.reload_sprites_list(n))
                    self.after(0, lambda m=note: self.log_chat("Действие: add_sprite", m))

                elif action == "switch_sprite":
                    target_name = str(cmd.get("sprite_name", "")).strip()
                    if target_name in existing_names:
                        active_sprite = target_name
                        note = f"Переключился на '{active_sprite}'. Мысль: {thought}"
                        step_logs.append(note)
                        self.after(0, lambda n=active_sprite: self.sprite_combo.set(n))
                        self.after(0, lambda m=note: self.log_chat("Действие: switch_sprite", m))
                    else:
                        note = f"Спрайт '{target_name}' не найден. Доступные: {existing_names}"
                        step_logs.append(note)
                        self.after(0, lambda m=note: self.log_chat("Проверка", m))

                elif action == "write_blocks":
                    raw_blocks = self._coerce_blocks_dict(cmd.get("blocks", {}))
                    if not raw_blocks:
                        note = "ОШИБКА ГЕНЕРАЦИИ: blocks пустой или имеет неверный тип. Верни непустой JSON-объект блоков с полями opcode/next/parent/inputs/fields/shadow/topLevel."
                        step_logs.append(note)
                        stagnant_steps += 1
                        self.after(0, lambda m=note: self.log_chat("Самоисправление", m))
                        if stagnant_steps >= 4:
                            self.pause_event.clear()
                            self.after(0, lambda: self.log_chat("Агент на паузе", "Четыре неудачных попытки генерации. Проверь модель или измени запрос, затем продолжи."))
                            self.after(0, lambda: (self.pause_btn.configure(state="disabled"), self.resume_btn.configure(state="normal")))
                            stagnant_steps = 0
                        continue

                    target_obj = next(
                        (t for t in project_data["targets"] if t["name"] == active_sprite), None
                    )
                    if not target_obj:
                        target_obj = project_data["targets"][-1]
                        active_sprite = target_obj["name"]

                    safe_blocks = self._sanitize_and_namespace_blocks(
                        raw_blocks, len(target_obj.get("blocks", {}))
                    )

                    # Резервная реализация: небольшой локальной модели часто трудно
                    # сгенерировать корректный project.json для простого кликера.
                    if not safe_blocks and "кликер" in goal.lower() and not target_obj.get("isStage"):
                        fallback_count = self._install_clicker_fallback(project_data, target_obj)
                        if fallback_count:
                            self._save_sb3_state(project_data, other_files)
                            note = (
                                f"ИИ вернул неподходящие блоки (получено: {len(raw_blocks)}, принято: 0). "
                                f"Добавлена базовая механика кликера: {fallback_count} блока и переменная «Клики»."
                            )
                            step_logs.append(note)
                            self.after(0, lambda m=note: self.log_chat("Автоисправление", m))
                            continue

                    if not safe_blocks:
                        note = (
                            f"Блоки не добавлены: модель вернула {len(raw_blocks)} элементов, "
                            "но ни один не прошёл проверку opcode. Попробуй ещё раз с непустым "
                            "словарём Scratch-блоков."
                        )
                        step_logs.append(note)
                        self.after(0, lambda m=note: self.log_chat("Проверка", m))
                        continue

                    block_issues = self._validate_generated_blocks(safe_blocks, target_obj.get("blocks", {}).keys())
                    if block_issues:
                        note = "Блоки отклонены до сохранения. Исправь ошибки: " + " | ".join(block_issues[:12])
                        step_logs.append(note)
                        stagnant_steps += 1
                        self.after(0, lambda m=note: self.log_chat("Проверка кода", m))
                        if stagnant_steps >= 4:
                            self.pause_event.clear()
                            self.after(0, lambda: self.log_chat("Агент на паузе", "Четыре раза получены некорректные блоки. Проект не изменён. Можно поправить задачу и продолжить."))
                            self.after(0, lambda: (self.pause_btn.configure(state="disabled"), self.resume_btn.configure(state="normal")))
                            stagnant_steps = 0
                        continue

                    project_before_merge = copy.deepcopy(project_data)
                    target_obj.setdefault("blocks", {}).update(safe_blocks)
                    post_issues = self._validate_project(project_data)
                    prior_issues = self._validate_project(project_before_merge)
                    new_issues = [issue for issue in post_issues if issue not in prior_issues]
                    if new_issues:
                        project_data = project_before_merge
                        note = "Изменения отменены: проверка нашла новые структурные ошибки: " + " | ".join(new_issues[:10])
                        step_logs.append(note)
                        stagnant_steps += 1
                        self.after(0, lambda m=note: self.log_chat("Откат изменений", m))
                        continue
                    self._save_sb3_state(project_data, other_files)
                    stagnant_steps = 0

                    note = (
                        f"В '{active_sprite}' добавлено блоков: {len(safe_blocks)} "
                        f"(новых проблем проверки: 0). Мысль: {thought}"
                    )
                    step_logs.append(note)
                    self.after(0, lambda n=active_sprite: self.reload_sprites_list(n))
                    self.after(0, lambda m=note: self.log_chat("Действие: write_blocks", m))

                elif action == "load_extension":
                    allowed_extensions = {"pen", "music", "videoSensing", "text2speech", "translate", "microbit", "ev3", "boost", "gdxfor"}
                    extension = str(cmd.get("extension", "")).strip()
                    if extension not in allowed_extensions:
                        note = f"Неизвестное/неподдерживаемое расширение: {extension}"
                    else:
                        project_data.setdefault("extensions", [])
                        if extension not in project_data["extensions"]:
                            project_data["extensions"].append(extension)
                            self._save_sb3_state(project_data, other_files)
                        note = f"Расширение {extension} подключено к проекту."
                    step_logs.append(note)
                    self.after(0, lambda m=note: self.log_chat("Расширение", m))

                elif action == "done":
                    final_issues = self._validate_project(project_data)
                    if final_issues:
                        note = (
                            "Попытка завершить, но проверка нашла проблемы:\n- "
                            + "\n- ".join(final_issues)
                            + "\nИсправь их перед завершением."
                        )
                        step_logs.append(note)
                        self.after(0, lambda m=note: self.log_chat("Проверка перед завершением", m))
                        continue

                    self._save_sb3_state(project_data, other_files)
                    vm_ok, vm_message = self._validate_with_scratch_vm(self.current_sb3_path)
                    logging.info("Scratch VM: %s", vm_message)
                    self.after(0, lambda m=vm_message: self.log_chat("Проверка Scratch VM", m))
                    if vm_ok is False:
                        note = "Scratch VM обнаружила ошибку загрузки. Исправь проект, не повторяя прежнее изменение. Диагностика: " + vm_message
                        step_logs.append(note)
                        self.after(0, lambda m=note: self.log_chat("Самоисправление Scratch VM", m))
                        continue
                    summary = cmd.get("summary") or thought or "Проект собран и прошёл структурную проверку."
                    summary += " " + vm_message
                    self.after(0, lambda n=active_sprite: self.reload_sprites_list(n))
                    self.after(0, lambda s=summary: self.log_chat("Агент завершил работу", s))
                    if self.auto_open_var.get():
                        self.after(0, self.launch_sb3_in_os)
                    break

                if action not in {"add_sprite", "switch_sprite", "write_blocks", "load_extension", "done"}:
                    note = f"Неизвестное действие '{action}'."
                    step_logs.append(note)
                    self.after(0, lambda m=note: self.log_chat("Проверка", m))

                new_state = self._load_sb3_state()[0]
                progress = (sum(len(t.get("blocks", {})) for t in new_state.get("targets", [])), len(new_state.get("targets", [])), tuple(new_state.get("extensions", [])))
                if progress == before_state:
                    stagnant_steps += 1
                else:
                    stagnant_steps = 0
                if stagnant_steps >= 5:
                    self.pause_event.clear()
                    self.after(0, lambda: self.log_chat("Анти-зависание", "Пять действий подряд не изменили проект. Агент поставлен на паузу, а не завершён. Проверь журнал и нажми «Продолжить» после корректировки."))
                    self.after(0, lambda: (self.pause_btn.configure(state="disabled"), self.resume_btn.configure(state="normal")))
                    stagnant_steps = 0

        except Exception as e:
            err_msg = f"{type(e).__name__}: {repr(e)}"
            logging.exception("Необработанная ошибка шага автономного агента")
            self.after(0, lambda m=err_msg: self.log_chat("Ошибка шага — проект сохранён", m + " Агент завершил только текущий запуск; приложение остаётся доступным. Нажми Продолжить/Запустить для новой попытки."))
        finally:
            self.is_running = False
            self.pause_event.set()
            self.after(0, lambda: self.send_btn.configure(state="normal", text="Запустить"))
            self.after(0, lambda: self.pause_btn.configure(state="disabled"))
            self.after(0, lambda: self.resume_btn.configure(state="disabled"))


if __name__ == "__main__":
    app = ScratchSB3VibeCoder()
    app.mainloop()