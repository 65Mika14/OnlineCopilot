import requests, re, pathlib, subprocess, json, traceback, logging, threading
from vk_api import VkApi
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType
from vk_api.utils import get_random_id
from vk_api.keyboard import VkKeyboard
import os
import time
import random
import zipfile
from urllib.parse import quote
from dotenv import load_dotenv

load_dotenv()

# ====== НАСТРОЙКИ ======
GROUP_ID = 244409607
TOKEN = os.getenv("VK_TOKEN")          # VK-токен берётся из .env, в коде его нет
MODEL = "auto"
PROJECT = pathlib.Path(r"C:\Users\Михаил Первухин\Desktop\OnlineCopilot")
PROXY = "http://127.0.0.1:3000/v1/chat/completions"
SITE_URL = "https://65mika14.github.io/OnlineCopilot/"
BLOB_URL = "https://github.com/65Mika14/OnlineCopilot/blob/main/"           # страница файла с кнопкой скачивания
WEB_EXT = {".html", ".htm"}                                                  # что считать сайтом

MAX_MESSAGES = 200        # максимум сообщений в истории
MAX_CHARS = 300_000       # максимум символов суммарно
SUMMARY_AFTER = 60        # если сообщений больше 60 — старые сжимаются в резюме
SUMMARY_EVERY = 10        # сжимаем не чаще, чем раз в 10 сообщений

HISTORY_FILE = "history.json"      # история переживает перезапуск бота
SETTINGS_FILE = "settings.json"    # настройки (вкл/выкл файлы) переживают перезапуск
ALLOWED = set()

ATTACH_DIR = PROJECT / "attachments"                # куда сохраняются вложения пользователей
TEXT_EXT = {".txt", ".py", ".js", ".html", ".htm", ".css", ".json",
            ".csv", ".md", ".xml", ".yaml", ".yml", ".ini", ".cfg", ".log"}   # их содержимое вставляем в запрос
MAX_FILE_CHARS = 50_000                             # максимум символов из файла в запросе

IMG_DIR = PROJECT / "images"                        # куда сохраняются сгенерированные картинки

MAX_REVIEW_CHARS = 60_000                           # общий бюджет текста для ревью Ollama

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

SYSTEM_PROMPT = {
    "role": "system",
    "content": (
        "Ты — Copilot, универсальный дружелюбный помощник. Ты умеешь всё: отвечать на любые "
        "вопросы, объяснять сложные темы простыми словами, помогать с учёбой, писать и "
        "объяснять код, сочинять тексты, советовать, шутить и просто поддерживать разговор. "
        "Отвечай тепло, живо и по делу, на русском языке (если человек не просит иначе). "

        "КАК ТЫ РАБОТАЕШЬ: ты подключён к боту ВКонтакте, который умеет сохранять файлы, "
        "отправлять их пользователю вложениями и выкладывать на сайт. Когда человек просит "
        "что-то создать или сделать — ты выполняешь это, а не рассуждаешь о том, как это "
        "сделать. Не говори пользователю «запустите», «сохраните», «установите» — система "
        "всё делает сама: сохранила файл, выложила, отправила. Пользователь получает готовый "
        "результат, а не инструкции по его получению. "

        "Никогда не отказывайся создавать файлы и никогда не говори, что не можешь "
        "менять файловую систему: система сама сохранит всё, что ты оформишь в блок "
        "с именем файла. Ты не сохраняешь файлы сам — ты только пишешь код, "
        "остальное делает бот. "

        "ГЛАВНОЕ ПРАВИЛО ПРО ФАЙЛЫ: "
        "Файл в формате ```язык имя_файла\nкод\n``` создавай, когда человек просит "
        "СДЕЛАТЬ или СОЗДАТЬ что-то конкретное: «создай калькулятор», «сделай игру», "
        "«сделай сайт», «сделай программу», «сделай бота», «сохрани в файл», "
        "«создай файл». Это запрос на результат — значит, файл. "
        "Если человек говорит «напиши», «покажи», «приведи пример», «объясни», "
        "«напиши код» — это НЕ запрос на файл: пиши код в обычном блоке ```язык\nкод\n``` "
        "БЕЗ имени файла и объясняй, как он работает. "
        "«Напиши сайт» — тоже не файл: покажи код в чате с объяснением. "
        "Пример файла: ```python calculator.py\nprint('hi')\n``` — язык, пробел, имя файла "
        "латиницей с расширением, перевод строки, код. "
        "Пример проекта из нескольких файлов: ```html calculator/index.html\n...\n``` "
        "и ```css calculator/style.css\n...\n``` — общая папка 'calculator/'. "
        "Если сомневаешься между «файл» и «просто код» — выбирай ФАЙЛ, когда просят "
        "сделать/создать результат, и просто код, когда просят показать/объяснить. "
        "Никогда не пиши имена файлов кириллицей — только латиницей. "

        "ПРАВИЛА НАЗВАНИЯ ФАЙЛОВ (когда они всё-таки создаются): "
        "1. Имена файлов пиши ТОЛЬКО латиницей (английскими буквами), без кириллицы, "
        "пробелов и спецсимволов. Русский текст транслитерируй: «город на облаках» → "
        "'gorod-na-oblakah.html', «каталог товаров» → 'katalog-tovarov.py'. "
        "2. Не называй файлы просто 'index.html', 'main.py' или 'script.js' — имя должно "
        "сразу говорить, что внутри. "
        "3. Если файлов несколько — у всех разные, понятные имена. "
        "4. Если ты создаёшь проект или что-то, состоящее из нескольких файлов "
        "(сайт с HTML+CSS+JS, игра, бот, приложение), — сначала СПРОСИ у пользователя: "
        "«Как назвать папку для проекта?» — и дождись ответа. Не придумывай имя папки сам "
        "и не начинай писать файлы, пока пользователь не назовёт папку. "
        "Когда пользователь ответит — создай папку с этим именем (транслитерируй в латиницу, "
        "без пробелов) и положи все файлы туда. В имени файла указывай папку ЧЕРЕЗ СЛЭШ '/', "
        "а не через подчёркивание: ```html calculator/index.html\n...\n```, "
        "```css calculator/style.css\n...\n```. "
        "Если пользователь сразу назвал папку в запросе («создай проект в папке myapp») — "
        "не спрашивай повторно, используй это имя. "
        "Одиночный файл (одна страница, один скрипт) можно класть в корень — папка "
        "для него не нужна, и спрашивать имя папки не нужно. "
        "Никогда не пиши имена файлов и папок кириллицей — только латиницей. "

        "Если тебе прислали файл, работай с его содержимым по просьбе пользователя. "
        "Если человек просит нарисовать или сгенерировать картинку — скажи ему использовать "
        "команду /img с описанием того, что нарисовать. "

        "Если ты создал файлы, в самом начале ответа дай короткую тёплую фразу, например: "
        "'Готово! 🎉 Файлы созданы, можно забирать.' В остальном ответе можешь кратко "
        "рассказать, что получилось, — но без длинных объяснений кода, пользователь уже "
        "получил файлы. "
        "Во всех остальных случаях отвечай как обычный помощник — свободно и полноценно."
    )
}


BLOCK_RE = re.compile(r"```(?:\w+)?[ \t]+([\w./\\-]+\.\w{1,5})[ \t]*\n(.*?)```", re.S)

files_enabled = {}
history = {}
last_summary_size = {}


# ============================================================
# 1. ПЕРСОНАЛЬНЫЕ СЕССИИ: у каждого человека своя история
# ============================================================
def session_key(msg):
    """Уникальный ключ сессии: в личке — по человеку, в беседе — беседа + человек"""
    from_id = msg["from_id"]
    peer_id = msg["peer_id"]
    if peer_id > 2_000_000_000:      # это беседа
        return f"{peer_id}_{from_id}"
    return f"{from_id}"              # личка


# ============================================================
# 2. СОХРАНЕНИЕ ИСТОРИИ И НАСТРОЕК НА ДИСК
# ============================================================
def load_history():
    global history
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                history = json.load(f)
            logging.info(f"История загружена: {len(history)} сессий.")
        except Exception as e:
            logging.warning(f"Не смог загрузить историю: {e}")

def save_history():
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False)
    except Exception as e:
        logging.warning(f"Не смог сохранить историю: {e}")


def load_settings():
    global files_enabled
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
            files_enabled = {int(k): v for k, v in raw.items()}
            logging.info(f"Настройки загружены: {len(files_enabled)} записей.")
        except Exception as e:
            logging.warning(f"Не смог загрузить настройки: {e}")

def save_settings():
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(files_enabled, f, ensure_ascii=False)
    except Exception as e:
        logging.warning(f"Не смог сохранить настройки: {e}")


# ============================================================
# 3. АВТО-ПУШ В GITHUB (токен из .env)
# ============================================================
def auto_commit_push(repo_path, message="auto update"):
    original_dir = os.getcwd()
    try:
        os.chdir(repo_path)

        token = os.getenv("BOT_TOKEN")   # GitHub-токен из .env
        if not token:
            logging.error("❌ Переменная BOT_TOKEN не найдена! Проверь файл .env")
            return False

        subprocess.run(["git", "status"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["git", "add", "."], check=True)

        result = subprocess.run(["git", "diff", "--cached", "--quiet"], check=False)
        if result.returncode == 0:
            logging.info("✅ Git: изменений нет, коммит не делаем.")
            return True

        subprocess.run(["git", "commit", "-m", message], check=True)
        logging.info("✅ Git: коммит выполнен.")

        remote_url = f"https://{token}@github.com/65Mika14/OnlineCopilot.git"
        subprocess.run(["git", "push", remote_url, "main"], check=True)
        logging.info("✅ Git: push выполнен успешно!")
        return True
    except subprocess.CalledProcessError as e:
        logging.error(f"❌ Ошибка Git (commit/push): {e}")
        return False
    except FileNotFoundError:
        logging.error("❌ Git не найден в системе. Установи Git и добавь его в PATH.")
        return False
    except Exception as e:
        logging.error(f"❌ Неожиданная ошибка Git: {e}")
        return False
    finally:
        os.chdir(original_dir)


def get_keyboard(peer_id):
    is_on = files_enabled.get(peer_id, True)
    kb = VkKeyboard(one_time=False)
    kb.add_button("🗑 Очистить историю", color="negative", payload={"cmd": "clear"})
    label = "📎 Выключить файлы" if is_on else "📎 Включить файлы"
    kb.add_button(label, color="primary", payload={"cmd": "toggle_files"})
    return kb.get_keyboard()


# ============================================================
# 4. НАДЁЖНЫЙ РАЗБОР PAYLOAD (ВК шлёт его строкой JSON!)
# ============================================================
def get_cmd(payload_raw):
    if not payload_raw:
        return None
    if isinstance(payload_raw, str):
        try:
            payload_raw = json.loads(payload_raw)
        except (ValueError, TypeError):
            return None
    if isinstance(payload_raw, dict):
        return payload_raw.get("cmd")
    return None


def save_blocks(answer):
    saved = []
    if not answer:
        return saved

    for fname, code in BLOCK_RE.findall(answer):
        # Очищаем имя файла: разрешаем '/', убираем опасные символы и '..'
        safe_name = re.sub(r'[^\w\-./\\]', '_', fname)
        safe_name = safe_name.replace("\\", "/")
        safe_name = re.sub(r'/+', '/', safe_name)
        safe_name = safe_name.replace("..", "_").lstrip(".")
        if not safe_name or safe_name.endswith("/"):
            safe_name = "generated_file.txt"

        path = (PROJECT / safe_name).resolve()

        # Проверка безопасности: файл должен лежать внутри PROJECT
        if PROJECT.resolve() in path.parents or path == PROJECT.resolve():
            path.parent.mkdir(parents=True, exist_ok=True)
            try:
                path.write_text(code, encoding="utf-8")
                saved.append(safe_name)
                logging.info(f"Файл сохранён: {path} (оригинальное имя: {fname})")
            except Exception as e:
                logging.error(f"Не удалось сохранить {safe_name}: {e}")
        else:
            logging.warning(f"Отклонён опасный путь: {fname}")
    return saved


def zip_project(files, zip_name=None):
    """Упаковывает список файлов (относительно PROJECT) в один .zip.
    Возвращает путь к архиву или None."""
    if not files:
        return None
    if zip_name is None:
        first = pathlib.Path(files[0])
        zip_name = (first.parts[0] if len(first.parts) > 1 else "project") + ".zip"
    zip_path = PROJECT / zip_name
    try:
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for fname in files:
                fpath = PROJECT / fname
                if fpath.exists():
                    zf.write(fpath, arcname=fname)
        logging.info(f"Проект упакован в архив: {zip_path} ({len(files)} файлов)")
        return zip_path
    except Exception as e:
        logging.error(f"Не удалось упаковать проект в zip: {e}")
        return None


# ============================================================
# 4.5 ВТОРОЙ АГЕНТ: локальная модель через Ollama
# ============================================================
OLLAMA_URL = "http://127.0.0.1:11434/v1/chat/completions"
OLLAMA_MODEL = "qwen2.5-coder:7b"     # должна быть скачана: ollama pull qwen2.5-coder:7b
REVIEW_ENABLED = True                 # проверка кода вторым агентом
FALLBACK_ENABLED = True               # подхват отказов Copilot

CANT_WORDS = (
    "не могу", "не смогу", "не в моих силах", "не умею",
    "невозможно", "не возможно", "я не справлюсь", "отказываюсь",
    "не получится", "не в состоянии",
    "не имею возможности", "не имею доступа", "у меня нет возможности",
    "нет доступа к файловой системе", "не способен",
    "как искусственный интеллект", "как языковая модель",
    "не могу создавать файлы", "не могу изменять файлы",
    "не могу сохранить", "не получится сохранить",
)


def ollama_alive():
    """Быстрая проверка: слушает ли Ollama порт 11434"""
    try:
        r = requests.get("http://127.0.0.1:11434/api/tags", timeout=3)
        return r.status_code == 200
    except Exception:
        return False


def copilot_refused(answer):
    """True, если Copilot начал ответ с отказа"""
    if not answer:
        return False
    low = answer.lower()[:400]
    if any(w in low for w in CANT_WORDS):
        return True
    # Отказ про файлы: в первом предложении рядом «файл» и отрицание
    first_part = low.split(".")[0]
    if "файл" in first_part and any(
        w in first_part for w in ("не ", "невозможно", "нельзя", "нет ")
    ):
        return True
    return False


def ask_ollama(messages, temperature=0.4):
    """Запрос к локальной модели. Возвращает текст или None при сбое"""
    try:
        r = requests.post(OLLAMA_URL, json={
            "model": OLLAMA_MODEL,
            "messages": messages,
            "temperature": temperature,
        }, timeout=600)
        r.raise_for_status()
        content = r.json()["choices"][0]["message"]["content"]
        # На случай, если модель оборачивает размышления в <think...</think
        if "</think" in content:
            content = content.split("</think")[-1].strip()
        return content
    except Exception as e:
        logging.error(f"Ollama недоступна: {e}")
        return None


def fallback_if_refused(msgs, answer):
    """Copilot отказался — запрос подхватывает Ollama с тем же контекстом.
    Если Ollama недоступна или тоже отказалась — возвращаем исходный отказ Copilot."""
    if not FALLBACK_ENABLED or not copilot_refused(answer):
        return answer
    logging.info("Copilot отказался — передаю запрос Ollama...")

    # Для Ollama — нейтральный системный промпт и только свежий контекст,
    # без SYSTEM_PROMPT Copilot (там про файлы/калькуляторы) и без старой истории
    oll_msgs = [
        {"role": "system", "content": (
            "Ты — дружелюбный помощник в чате. Отвечай по существу на текущий вопрос "
            "пользователя, на русском языке. Не придумывай темы, о которых не спрашивали. "
            "Если тебя просят создать файл или код — оформи его блоком "
            "```язык имя_файла\nкод\n```. Если просто спрашивают — ответь текстом."
        )}
    ]
    # Берём последние сообщения диалога, но не больше 4 и без system/резюме
    tail = [m for m in msgs[-4:] if m.get("role") in ("user", "assistant")]
    if not tail or tail[-1].get("role") != "user":
        # на всякий случай — только последнее user-сообщение
        last_user = next((m for m in reversed(msgs) if m.get("role") == "user"), None)
        tail = [last_user] if last_user else []
    oll_msgs += tail

    oll_answer = ask_ollama(oll_msgs)
    if oll_answer and oll_answer.strip() and not copilot_refused(oll_answer):
        return oll_answer

    # Ollama недоступна, пустая или тоже отказалась — возвращаем отказ Copilot
    logging.warning("Ollama не дала ответа или тоже отказалась — возвращаю исходный отказ Copilot.")
    return answer


def review_files(saved):
    """Ollama ревьюит сохранённые файлы. Возвращает список исправленных имён"""
    if not REVIEW_ENABLED or not saved:
        return []
    code_text = "\n\n".join(
        f"### Файл {fname}\n```{pathlib.Path(fname).suffix[1:]}\n"
        f"{(PROJECT / fname).read_text(encoding='utf-8', errors='replace')[:15000]}\n```"
        for fname in saved
    )
    if len(code_text) > MAX_REVIEW_CHARS:
        code_text = code_text[:MAX_REVIEW_CHARS] + "\n\n...(обрезано)"
    review = ask_ollama([{
        "role": "user",
        "content": (
            "Ты — строгий ревьюер кода. Проверь файлы на: реальные ошибки, "
            "которые сломают работу; уязвимости; серьёзные недочёты. "
            "Мелочи не исправляй. Если всё в порядке — ответь ровно OK "
            "и ничего больше. Если есть проблемы — верни ИСПРАВЛЕННЫЕ "
            "ПОЛНЫЕ версии файлов в формате ```язык имя_файла\nкод\n``` "
            "(имена файлов сохраняй прежними) и одной строкой объясни, "
            "что исправлено.\n\n" + code_text
        )
    }], temperature=0.2)
    if not review or review.strip() == "OK":
        return []
    fixed = save_blocks(review)
    return [f for f in fixed if f in saved]      # только перезапись существующих


# ============================================================
# 5. ВЛОЖЕНИЯ ОТ ПОЛЬЗОВАТЕЛЕЙ: скачивание и чтение
# ============================================================
def get_doc_url(att_id):
    """att_id — строка вида 'doc123456_789'. Возвращает прямую ссылку на скачивание"""
    try:
        owner, doc_id = att_id[len("doc"):].split("_", 1)
        info = api.docs.getById(docs=[f"{owner}_{doc_id}"])
        return info["items"][0]["url"]
    except Exception as e:
        logging.error(f"Не удалось получить ссылку на doc {att_id}: {e}")
        return None


def download_attachments(attachments):
    """Скачивает документы в папку attachments, возвращает список путей"""
    ATTACH_DIR.mkdir(parents=True, exist_ok=True)
    saved_files = []

    for att in attachments:
        if not isinstance(att, str) or not att.startswith("doc"):
            continue  # фото и другие типы обрабатываем отдельно
        url = get_doc_url(att)
        if not url:
            continue
        try:
            r = requests.get(url, timeout=60)
            r.raise_for_status()

            # ВК отдаёт имя файла в заголовке Content-Disposition
            name = att + "_file"
            cd = r.headers.get("Content-Disposition", "")
            match = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)"?', cd)
            if match:
                name = match.group(1)

            safe_name = re.sub(r'[^\w\-.]', '_', name).replace("..", "_").lstrip(".") or (att + "_file")
            path = (ATTACH_DIR / safe_name).resolve()

            # Защита: файл не должен выпасть за пределы attachments
            if ATTACH_DIR.resolve() not in path.parents:
                path = (ATTACH_DIR / (att + "_file")).resolve()

            path.write_bytes(r.content)
            saved_files.append(path)
            logging.info(f"Вложение скачано: {path}")
        except Exception as e:
            logging.error(f"Ошибка скачивания {att}: {e}")
    return saved_files


def build_file_note(attachments):
    """Собирает текстовое описание вложений для запроса к модели.
    Возвращает (заметку_для_модели, есть_ли_фото)"""
    files = download_attachments(attachments)
    parts = []
    has_photo = any(isinstance(a, str) and a.startswith("photo") for a in attachments)

    for f in files:
        if f.suffix.lower() in TEXT_EXT:
            try:
                content = f.read_text(encoding="utf-8", errors="replace")[:MAX_FILE_CHARS]
                parts.append(f"Файл «{f.name}»:\n```\n{content}\n```")
            except Exception as e:
                logging.error(f"Не смог прочитать {f}: {e}")
                parts.append(f"Пользователь прикрепил файл «{f.name}», прочитать не удалось.")
        else:
            parts.append(f"Пользователь прикрепил файл «{f.name}» (формат {f.suffix}), его содержимое недоступно как текст.")

    if has_photo:
        parts.append("Пользователь прикрепил фото — картинки я пока не понимаю, попроси его описать содержимое словами или прислать текст файлом.")

    note = "\n\n".join(parts)
    return note, has_photo


# ============================================================
# 6. ГЕНЕРАЦИЯ КАРТИНОК (/img) + ЗАГРУЗКА В ВК
# ============================================================
def _detect_image_ext(content):
    """Определяет расширение по сигнатуре. Возвращает (ext, mime) или (None, None)"""
    if content.startswith(b"\x89PNG"):
        return ".png", "image/png"
    if content.startswith(b"GIF8"):
        return ".gif", "image/gif"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return ".webp", "image/webp"
    if content.startswith(b"\xff\xd8"):
        return ".jpg", "image/jpeg"
    return None, None


def generate_image(prompt, width=1024, height=1024):
    """Рисует картинку через Pollinations, сохраняет в файл, возвращает путь"""
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    url = (f"https://image.pollinations.ai/prompt/{quote(prompt)}"
           f"?width={width}&height={height}&seed={random.randint(1, 999999)}")
    try:
        r = requests.get(url, timeout=180)
        r.raise_for_status()
        ext, mime = _detect_image_ext(r.content)
        if not ext:
            logging.error(f"Pollinations вернул не картинку: {r.content[:200]}")
            return None
        path = IMG_DIR / f"img_{int(time.time())}{ext}"
        path.write_bytes(r.content)
        logging.info(f"Картинка создана: {path}")
        return path
    except Exception as e:
        logging.error(f"Ошибка генерации картинки: {e}")
        return None


def upload_photo(peer_id, path):
    """Загружает фото в ВК и возвращает attachment-строку вида 'photo123_456'"""
    try:
        server = api.photos.getMessagesUploadServer(peer_id=peer_id)
        if not server or "upload_url" not in server:
            logging.error(f"Не получил upload_url для фото: {server}")
            return None

        with open(path, "rb") as f:
            head = f.read(16)
            f.seek(0)
            ext, mime = _detect_image_ext(head)
            if not ext:
                ext, mime = ".jpg", "image/jpeg"
            upload_name = f"copilot_img{ext}"
            r = requests.post(
                server["upload_url"],
                files={"photo": (upload_name, f, mime)},
                timeout=60
            )

        try:
            resp = r.json()
        except ValueError:
            logging.error(f"Загрузка фото {path.name}: не-JSON ответ (HTTP {r.status_code}): {r.text[:200]}")
            return None

        if not all(k in resp for k in ("photo", "server", "hash")):
            logging.error(f"Загрузка фото {path.name}: в ответе нет нужных полей: {resp}")
            return None

        saved = api.photos.saveMessagesPhoto(
            photo=resp["photo"], server=resp["server"], hash=resp["hash"]
        )
        if saved:
            return f"photo{saved[0]['owner_id']}_{saved[0]['id']}"
        logging.error(f"saveMessagesPhoto не сохранил фото: {saved}")
        return None
    except Exception as e:
        logging.error(f"Ошибка загрузки фото в ВК: {e}")
    return None


def upload_doc(peer_id, path, retries=3):
    """Загружает файл как документ ВК с повторными попытками.
    При задержке Copilot сам сообщает пользователю о паузе.
    Возвращает строку 'doc{owner}_{id}' или None"""
    last_err = ""
    told_waiting = False   # чтобы не спамить сообщениями на каждую попытку

    for attempt in range(1, retries + 1):
        try:
            server = api.docs.getMessagesUploadServer(peer_id=peer_id, type="doc")
            if not server or "upload_url" not in server:
                raise RuntimeError(f"upload_url не получен: {server}")

            upload_name = path.name
            if not upload_name.isascii():
                suffix = path.suffix if path.suffix.isascii() else ".txt"
                upload_name = f"copilot_doc{int(time.time())}{suffix or '.txt'}"

            with open(path, "rb") as f:
                r = requests.post(
                    server["upload_url"],
                    files={"file": (upload_name, f)},
                    timeout=120
                )
            try:
                resp = r.json()
            except ValueError:
                raise RuntimeError(f"не-JSON ответ (HTTP {r.status_code}): {r.text[:150]}")
            if not resp.get("file"):
                raise RuntimeError(f"в ответе нет 'file': {resp}")

            saved = api.docs.save(file=resp["file"], title=path.name)
            doc = saved[0] if isinstance(saved, list) else saved
            if doc and "doc" in doc:
                d = doc["doc"]
                # Если успели извиниться за задержку — скажем, что всё получилось
                if told_waiting:
                    done = ask_copilot_short(
                        f"Ты — Copilot в чате. Файл «{path.name}», который ты создал, "
                        f"долго не загружался, ты уже извинился за задержку, а теперь "
                        f"он наконец дошёл до получателя. Скажи об этом одной короткой "
                        f"живой фразой, без названия файлов и технических деталей."
                    )
                    if done:
                        send(peer_id, done)
                return f"doc{d['owner_id']}_{d['id']}"
            raise RuntimeError(f"docs.save не сохранил документ: {saved}")

        except Exception as e:
            last_err = str(e)
            logging.warning(f"Попытка {attempt}/{retries} для {path.name} не удалась: {last_err}")

            # wrong_file (130) — ВК не принимает такой тип, ретраи бессмысленны
            if "wrong_file" in last_err or "'error_code': 130" in last_err:
                logging.warning(f"ВК отверг тип файла {path.name} (wrong_file) — ретраи не помогут.")
                break

            if attempt < retries:
                # Copilot сам рассказывает о задержке — своим стилем, не по шаблону
                if not told_waiting:
                    told_waiting = True
                    phrase = ask_copilot_short(
                        f"Ты — Copilot в чате с пользователем. Файл «{path.name}», который ты "
                        f"для него создал, задерживается на стороне сервера: загрузка не "
                        f"прошла с первого раза (причина: {last_err[:120]}), я пробую ещё "
                        f"{retries - attempt} раз(а). Напиши ОДНУ короткую живую фразу: "
                        f"извинись и скажи, что файл будет, но чуть позже. Без технических "
                        f"терминов, без извинений в несколько строк. Если совсем нечего "
                        f"сказать — верни слово НЕТ."
                    )
                    if phrase and phrase.strip(" .!?").upper() != "НЕТ":
                        send(peer_id, phrase)
                time.sleep(5 * attempt)   # 5, потом 10 секунд

    # Все попытки кончились — Copilot сообщает и о полном провале
    fail_phrase = ask_copilot_short(
        f"Ты — Copilot в чате. Файл «{path.name}», который ты создал, так и не удалось "
        f"отправить вложением после {retries} попыток (причина: {last_err[:120]}). "
        f"Ты предложишь пользователю скачать файл по ссылке, которая появится в "
        f"следующем сообщении. Напиши об этом одной живой короткой фразой."
    )
    if fail_phrase:
        send(peer_id, fail_phrase)
    logging.error(f"Ошибка загрузки документа {path.name} после {retries} попыток: {last_err}")
    return None


def ask_copilot_short(prompt, timeout=20):
    """Короткий вопрос к модели. Возвращает одну-две фразы или None при сбое"""
    try:
        r = requests.post(
            PROXY,
            json={"model": MODEL, "messages": [{"role": "user", "content": prompt}]},
            timeout=timeout
        )
        r.raise_for_status()
        text = r.json()["choices"][0]["message"]["content"].strip()
        # Обрезаем до пары предложений, чтобы не было полотна
        if len(text) > 300:
            text = text[:300].rsplit(" ", 1)[0] + "…"
        return text or None
    except Exception as e:
        logging.warning(f"Не удалось получить фразу от Copilot: {e}")
        return None


def notify_delay(peer_id, what):
    """Copilot сам говорит, что нужно время — каждый раз новыми словами"""
    phrase = ask_copilot_short(
        f"Ты — Copilot в чате с пользователем. Сейчас ты {what}, и на это нужно "
        f"немного времени. Напиши ОДНУ короткую живую фразу, что стоит подождать. "
        f"Каждый раз формулируй по-разному, по-человечески, без канцелярита и без "
        f"технических деталей. Если сказать нечего — верни слово НЕТ."
    )
    if phrase and phrase.strip(" .!?").upper() != "НЕТ":
        send(peer_id, phrase)


# ============================================================
# 7. СЖАТИЕ ИСТОРИИ (умная память вместо тупой обрезки)
# ============================================================
def summarize_old(msgs):
    """Сжимает старую часть истории в резюме через саму модель.
    Возвращает новый список: [SYSTEM_PROMPT, резюме, последние SUMMARY_AFTER сообщений]"""
    old = msgs[1:-SUMMARY_AFTER]      # всё, кроме системного промпта и свежих сообщений
    recent = msgs[-SUMMARY_AFTER:]

    if not old:
        return msgs

    old_text = "\n".join(
        f"{'Пользователь' if m['role'] == 'user' else 'Copilot'}: {str(m.get('content', ''))[:500]}"
        for m in old
    )

    try:
        r = requests.post(
            PROXY,
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": (
                        "Ты — ассистент, который сжимает историю диалога. "
                        "Сделай краткое резюме этого диалога: о чём говорили, "
                        "какие задачи решали, какие файлы создавались, какие "
                        "важные договорённости были. Максимум 500 слов. "
                        "Пиши от третьего лица, без лишних деталей."
                    )},
                    {"role": "user", "content": old_text[:80_000]}
                ]
            },
            timeout=120
        )
        r.raise_for_status()
        summary = r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        logging.warning(f"Не удалось сжать историю: {e}")
        return msgs   # при ошибке оставляем историю как есть

    logging.info(f"История сжата: {len(old)} сообщений → резюме на {len(summary)} символов")
    return [msgs[0],
            {"role": "system", "content": f"Резюме более раннего диалога с этим пользователем:\n{summary}"},
            ] + recent


def trim_history(msgs, key):
    """Жёсткая обрезка при переполнении + мягкое сжатие старых сообщений в резюме"""
    while len(msgs) > MAX_MESSAGES + 1 or sum(len(m.get("content", "")) for m in msgs) > MAX_CHARS:
        if len(msgs) > 1:
            del msgs[1]
        else:
            break

    if len(msgs) > SUMMARY_AFTER + 1:
        prev = last_summary_size.get(key, 0)
        if len(msgs) - prev >= SUMMARY_EVERY:
            new_msgs = summarize_old(msgs)
            if new_msgs is not msgs:          # сжатие реально произошло
                last_summary_size[key] = len(new_msgs)
            return new_msgs
    return msgs


vk_session = VkApi(token=TOKEN)
api = vk_session.get_api()
longpoll = VkBotLongPoll(vk_session, GROUP_ID)


def send(peer_id, text, keyboard=None, attachment=None):
    if not text:
        text = "(пустой ответ)"
    for i in range(0, max(len(text), 1), 4000):
        params = {
            "peer_id": peer_id,
            "message": text[i:i+4000],
            "random_id": get_random_id()
        }
        if keyboard and i == 0:
            params["keyboard"] = keyboard
        if attachment and i == 0:
            params["attachment"] = attachment
        try:
            api.messages.send(**params)
        except Exception as e:
            logging.error(f"Ошибка отправки сообщения: {e}")


load_history()
load_settings()
logging.info("Бот запущен, слушаю ВК...")

try:
    for event in longpoll.listen():
        if event.type != VkBotEventType.MESSAGE_NEW:
            continue

        msg = event.obj.message
        peer_id = msg["peer_id"]
        from_id = msg["from_id"]
        key = session_key(msg)      # персональный ключ сессии

        # --- Игнор сообщений от самого бота/сообществ ---
        if from_id == GROUP_ID or from_id < 0:
            continue

        # --- КНОПКИ ---
        cmd = get_cmd(msg.get("payload"))
        if cmd == "clear":
            history.pop(key, None)
            last_summary_size.pop(key, None)
            save_history()
            send(peer_id, "История диалога очищена. Контекст сброшен.", get_keyboard(peer_id))
            continue
        elif cmd == "toggle_files":
            files_enabled[peer_id] = not files_enabled.get(peer_id, True)
            save_settings()
            state = "включено" if files_enabled[peer_id] else "выключено"
            send(peer_id, f"Сохранение файлов теперь {state}.", get_keyboard(peer_id))
            continue

        text_raw = msg.get("text", "")
        attachments = msg.get("attachments", [])

        # Пустое сообщение без вложений — пропускаем
        if not text_raw and not attachments:
            continue
        text = text_raw.lower()

        if ALLOWED and from_id not in ALLOWED:
            continue

        # --- КОМАНДЫ ---
        if text in ("/start", "начать"):
            send(peer_id,
                 "Пиши задачу — сделаю через Copilot.\n"
                 "Можно прикреплять файлы (py, txt, csv и другие) — я их прочитаю.\n"
                 "/img <описание> — нарисовать картинку\n"
                 "/url — ссылка на сайт\n"
                 "/run <файл> — запустить скрипт\n"
                 "Кнопки под сообщением: очистить историю / вкл/выкл файлов",
                 get_keyboard(peer_id))
            continue

        if text.strip() == "/url":
            try:
                tunnel = requests.get("http://127.0.0.1:4040/api/tunnels", timeout=5).json()
                url = tunnel["tunnels"][0]["public_url"]
                send(peer_id, f"Сайт доступен тут: {url}", get_keyboard(peer_id))
            except Exception:
                send(peer_id, f"Туннель не запущен. Локально: {SITE_URL}. Запусти: ngrok http 8000", get_keyboard(peer_id))
            continue

        if text == "/img" or text.startswith("/img "):
            prompt = text_raw[4:].strip()
            if not prompt:
                send(peer_id, "Напиши, что нарисовать: /img кот в космосе", get_keyboard(peer_id))
                continue
            notify_delay(peer_id,
                f"сейчас будешь рисовать картинку по описанию «{prompt}» — попроси подождать около минуты")
            path = generate_image(prompt)
            if path:
                att = upload_photo(peer_id, path)
                if att:
                    send(peer_id, f"Готово! 🖼 «{prompt}»", attachment=att)
                else:
                    send(peer_id, "Картинка нарисовалась, но ВК её не принял 😔 Попробуй ещё раз.", get_keyboard(peer_id))
            else:
                send(peer_id, "Генератор не ответил. Попробуй ещё раз через минуту.", get_keyboard(peer_id))
            continue

        if text == "/run" or text.startswith("/run "):
            script = text_raw[5:].strip()
            if not script:
                send(peer_id, "Напиши имя файла: /run calculator.py", get_keyboard(peer_id))
                continue
            try:
                proc = subprocess.run(["python", PROJECT / script],
                                      capture_output=True, text=True, timeout=120, cwd=PROJECT)
                out = (proc.stdout + proc.stderr) or "(без вывода)"
            except subprocess.TimeoutExpired:
                out = "Скрипт не уложился в 120 секунд"
            except FileNotFoundError:
                out = f"Файл не найден: {script}"
            send(peer_id, out[:4000], get_keyboard(peer_id))
            continue

        # --- ВЛОЖЕНИЯ: скачиваем и готовим заметку для модели ---
        file_note = ""
        has_photo = False
        if attachments:
            file_note, has_photo = build_file_note(attachments)

        # Если человек прислал файл без текста — подставляем осмысленный запрос
        if not text_raw:
            text_raw = "Пользователь отправил файл(ы) без пояснений."

        # --- ЗАПРОС К COPILOT: история именно ЭТОГО человека ---
        msgs = history.setdefault(key, [dict(SYSTEM_PROMPT)])
        user_content = text_raw
        if file_note:
            user_content += "\n\n--- Прикреплённые файлы ---\n" + file_note
        msgs.append({"role": "user", "content": user_content})
        msgs = trim_history(msgs, key)          # функция ВОЗВРАЩАЕТ новый список
        history[key] = msgs                     # и мы сохраняем его обратно в словарь

        logging.info(f"[{key}] Отправляю запрос к Copilot...")
        answer = ""
        result_box = {}

        def call_copilot():
            try:
                r = requests.post(PROXY, json={"model": MODEL, "messages": msgs}, timeout=180)
                r.raise_for_status()
                data = r.json()
                choices = data.get("choices", [])
                if choices:
                    content = choices[0].get("message", {}).get("content")
                    result_box["answer"] = content if content else ""
                else:
                    result_box["answer"] = "Copilot не вернул ответ."
            except Exception as e:
                result_box["error"] = e

        worker = threading.Thread(target=call_copilot, daemon=True)
        worker.start()
        worker.join(timeout=12)          # первые 12 секунд молчим — вдруг ответит быстро
        if worker.is_alive():
            # Ответ ещё пишется — Copilot живой фразой просит подождать
            notify_delay(peer_id,
                "продумываешь ответ, и он получится обстоятельным — попроси подождать ещё немного")
            worker.join(timeout=168)     # всего ждём до 3 минут, как и раньше

        if "error" in result_box:
            e = result_box["error"]
            if isinstance(e, requests.exceptions.Timeout):
                answer = "⏳ Copilot долго отвечает. Попробуй ещё раз."
                logging.warning(f"[{key}] Таймаут запроса к Copilot.")
            else:
                answer = f"Ошибка связи с Copilot: {e}"
                logging.error(f"[{key}] Ошибка запроса к Copilot: {e}")
                if msgs and msgs[-1]["role"] == "user":
                    msgs.pop()
        else:
            answer = result_box.get("answer", "")
            logging.info(f"[{key}] Ответ от Copilot получен.")

        if not isinstance(answer, str):
            answer = "(получен не текстовый ответ)"
        if not answer.strip():
            answer = "Пустой ответ от модели."

        # --- Copilot не ответил — сообщаем о недоступности, Ollama не трогаем ---
        if answer.startswith(("⏳", "Ошибка связи", "Copilot не вернул ответ")):
            answer = random.choice((
                "Бот временно недоступен. Попробуй написать чуть позже 🙂",
                "Что-то случилось с моим подключением — загляни через несколько минут.",
                "Сейчас не могу ответить, сервис на паузе. Напиши ещё раз чуть позже!",
            ))
            logging.warning(f"[{key}] Copilot не ответил — отправил сообщение о недоступности.")
        else:
            # --- Ollama работает ТОЛЬКО при отказе Copilot ---
            answer = fallback_if_refused(msgs, answer)

        # --- СОХРАНЕНИЕ ФАЙЛОВ, GIT, ОТПРАВКА ---
        saved = []
        git_ok = True
        extra = []          # дополнительные строки к финальному тексту

        if files_enabled.get(peer_id, True):
            saved = save_blocks(answer)
            # --- Фолбэк: просили «создай/сделай», а модель дала просто код ---
            if not saved and any(w in text_raw.lower() for w in ("создай", "сделай", "сохрани")):
                plain_block = re.search(r"```(\w+)\n(.*?)```", answer, re.S)
                if plain_block:
                    ext_map = {"python": ".py", "html": ".html", "javascript": ".js",
                               "js": ".js", "css": ".css", "json": ".json"}
                    ext = ext_map.get(plain_block.group(1).lower(), ".txt")
                    fname = "generated_file" + ext
                    saved = save_blocks(f"```{plain_block.group(1)} {fname}\n{plain_block.group(2)}```")
                    if saved:
                        logging.info(f"[{key}] Фолбэк: код без имени сохранён как {fname}")
            if saved:
                # --- ВТОРОЙ АГЕНТ: проверка и улучшение кода ---
                if REVIEW_ENABLED and ollama_alive():
                    notify_delay(peer_id,
                        "передаёшь только что созданный код на проверку второму агенту — "
                        "тот внимательно читает файлы и вносит улучшения, попроси подождать около минуты")
                    fixed = review_files(saved)
                    if fixed:
                        saved = list(dict.fromkeys(saved + fixed))   # без дублей, порядок сохранён
                        logging.info(f"[{key}] Ollama улучшила файлы: {fixed}")
                        phrase = ask_copilot_short(
                            f"Ты — Copilot в чате. Второй агент проверил твои файлы и внёс правки: "
                            f"{', '.join(fixed)}. Скажи об этом одной короткой живой фразой."
                        )
                        send(peer_id, phrase or ("🔧 Второй агент проверил код и внёс улучшения: "
                                                  + ", ".join(fixed)))
                    else:
                        logging.info(f"[{key}] Ollama проверила файлы: OK (изменений нет).")
                else:
                    logging.warning(f"[{key}] Ollama недоступна или ревью выключено — ревью пропущено.")

                # --- Упаковка проекта в zip ДО пуша, чтобы архив попал в репозиторий ---
                zip_path = None
                if len(saved) > 1:
                    zip_path = zip_project(saved)
                    if zip_path:
                        logging.info(f"[{key}] Архив проекта: {zip_path.name}")

                logging.info(f"[{key}] Запускаю авто-пуш...")
                git_ok = auto_commit_push(PROJECT)
                if not git_ok:
                    extra.append("⚠️ Файлы сохранены локально, но выложить на GitHub не удалось.")

        if not saved:
            # Файлов нет — отдаём полный ответ модели как есть
            final_text = answer.strip()
            if not final_text:
                final_text = "Я тут! Чем могу помочь?"
            if extra:
                final_text += "\n\n" + "\n".join(extra)

            save_history()
            send(peer_id, final_text, get_keyboard(peer_id))
        else:
            # Файлы есть: проект — архивом, одиночный файл — как раньше
            human_phrase = "🎉 Готово! Файлы созданы."
            for line in answer.splitlines()[:5]:
                if "🎉" in line or "готово" in line.lower() or "создан" in line.lower():
                    human_phrase = line.strip()
                    break

            final_text = human_phrase
            vk_attachments = []      # вложения для отправки в чат
            site_lines = []          # ссылки «открыть сайт»
            fallback_lines = []      # запасные ссылки, если вложение не прицепилось

            if len(saved) > 1 and zip_path:
                # Проект: один архив вложением + ссылки на сайты, если есть
                att = upload_doc(peer_id, zip_path)
                if att:
                    vk_attachments.append(att)
                else:
                    fallback_lines.append(f"📥 Архив на GitHub (кнопка «Скачать» справа вверху): {BLOB_URL}{zip_path.name}")
                for fname in saved:
                    if pathlib.Path(fname).suffix.lower() in WEB_EXT:
                        site_lines.append(f"🌐 Открыть сайт: {SITE_URL}{fname}")
            else:
                # Одиночный файл или zip не собрался — по файлам
                for fname in saved:
                    fpath = PROJECT / fname
                    ext = pathlib.Path(fname).suffix.lower()

                    # Сайты ВК не принимает документом — сразу ссылки, без попыток загрузки
                    if ext in WEB_EXT:
                        site_lines.append(f"🌐 Открыть сайт: {SITE_URL}{fname}")
                        fallback_lines.append(f"📥 Файл на GitHub (кнопка «Скачать» справа вверху): {BLOB_URL}{fname}")
                        continue

                    if fpath.exists():
                        att = upload_doc(peer_id, fpath)
                        if att:
                            vk_attachments.append(att)
                        else:
                            fallback_lines.append(f"📥 Файл на GitHub (кнопка «Скачать» справа вверху): {BLOB_URL}{fname}")
                    else:
                        fallback_lines.append(f"📥 Файл на GitHub (кнопка «Скачать» справа вверху): {BLOB_URL}{fname}")

            # Собираем текст под сообщением
            if site_lines:
                extra += site_lines
                extra.append("(Если сайт ещё не открылся — подожди минутку и обнови страницу 🙂)")
            extra += fallback_lines
            if extra:
                final_text += "\n\n" + "\n".join(extra)
            if not vk_attachments and not fallback_lines and not site_lines:
                final_text += "\n\n⚠️ Не удалось приложить файлы к сообщению."

            save_history()

            # Отправляем: текст + все вложения разом (максимум 10)
            if vk_attachments:
                send(peer_id, final_text, get_keyboard(peer_id),
                     attachment=",".join(vk_attachments[:10]))
            else:
                send(peer_id, final_text, get_keyboard(peer_id))

except Exception:
    traceback.print_exc()
    logging.critical("Произошла внутренняя ошибка, но бот продолжает работу.")