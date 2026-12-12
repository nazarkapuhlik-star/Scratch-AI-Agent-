VIBE CODER PLUS — ОБНОВЛЁННЫЙ КОМПЛЕКТ

СОСТАВ
- vibe_coder_plus.py — приложение Vibe Coder Plus.
- scratch_blocks_dataset.json — справочник Scratch opcode/inputs/fields.
- requirements.txt — Python-зависимости.
- package.json — необязательная проверка через Scratch VM.
- build_windows.bat — сборка Windows EXE.

СБОРКА EXE (WINDOWS)
Требуется Windows, Python 3.11 с включённым py launcher. Для дополнительной проверки Scratch VM установите Node.js LTS.

Самый простой способ:
1. Распакуйте архив в обычную папку (не запускайте .bat прямо из ZIP).
2. Откройте эту папку в Проводнике.
3. Дважды нажмите build_windows.bat и дождитесь завершения.
4. EXE появится здесь: dist\VibeCoder\VibeCoder.exe
5. Для переноса приложения копируйте ВСЮ папку dist\VibeCoder, а не один EXE.

КОМАНДА СБОРКИ ВРУЧНУЮ
Откройте CMD в папке с файлами и выполните:
py -3.11 -m pip install -r requirements.txt && py -3.11 -m PyInstaller --noconfirm --clean --onedir --windowed --name VibeCoder --collect-all customtkinter --collect-all PIL --hidden-import keyboard --hidden-import faster_whisper --add-data "scratch_blocks_dataset.json;." vibe_coder_plus.py

После команды EXE: dist\VibeCoder\VibeCoder.exe

ОПТИМИЗАЦИИ
- HTTP-сессия Ollama переиспользуется между шагами агента.
- Список моделей Ollama кешируется на короткий срок, чтобы не вызывать /api/tags на каждом шаге.
- Для Ollama запрашивается keep_alive=10m, чтобы модель не выгружалась между последовательными шагами.
- Справочник Scratch не дублируется одновременно в system и user prompt.
- Сохранены режимы Ollama/Hugging Face, Thinking toggle, вложения, генерация .sb3, проверки, логирование и управление агентом.

ЛОКАЛЬНЫЕ МОДЕЛИ OLLAMA (РАЗМЕРЫ МЕНЯЮТСЯ ПО ТЕГУ/КВАНТИЗАЦИИ)
1) qwen2.5-coder:3b — ориентир около 1.9 ГБ. Лучший первый вариант именно для генерации/починки кода среди компактных моделей.
   Установка: ollama pull qwen2.5-coder:3b
2) qwen2.5-coder:1.5b — ориентир около 986 МБ. Быстрее и легче, но чаще ошибается в длинных JSON-структурах.
   Установка: ollama pull qwen2.5-coder:1.5b
3) qwen3.5:4b — ориентир 3.3–4.0 ГБ. Универсальнее, поддерживает текст и изображения; может быть полезен для запросов с картинками.
   Установка: ollama pull qwen3.5:4b

В GUI выберите провайдера Ollama и укажите точное имя модели, например qwen2.5-coder:3b. Для простых проектов начните с 3B; если компьютер слабый — с 1.5B. Для изображений попробуйте qwen3.5:4b.

Важно: размер файла модели — не вся потребность в памяти. Во время работы дополнительно нужна RAM/VRAM под контекст и KV-cache; фактическая скорость зависит от CPU/GPU, объёма RAM и длины запроса. Для стабильной работы агента компактная модель может требовать больше попыток исправления, чем более крупная.

SCRATCH VM
Если Node.js установлен, build_windows.bat пытается установить scratch-vm рядом с EXE. Если Node.js/npm недоступны, приложение продолжает работать, но проверка через Scratch VM будет пропущена; структурная проверка Python остаётся доступной.

ПРИМЕЧАНИЕ О СБОРКЕ
Этот архив подготовлен в Linux-среде. Windows EXE здесь не собран и не проверен запуском; его нужно собрать на Windows указанной командой.
