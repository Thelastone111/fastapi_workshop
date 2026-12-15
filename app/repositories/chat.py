import re
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.chat import Session, Message

# Правила ответов бота техподдержки игры
BOT_RULES: list[tuple[list[str], str]] = [
    (
        ["баг", "текстур", "квест", "застрял", "провалил", "глитч", "дюп", "не срабатывает"],
        "Баг-репорт зафиксирован. Укажите локацию или задание, где возникла ошибка — мы передадим информацию разработчикам для исправления в ближайшем патче.",
    ),
    (
        ["репорт", "читер", "читы", "читерств", "жалоб", "оскорб", "наруш", "токсик", "софт", "жульнич"],
        "Жалоба принята. Напишите никнейм нарушителя и примерное время матча — модераторы проверят логи игры и заблокируют нарушителя.",
    ),
    (
        ["бан", "забанили", "блокировк", "разбан", "заблокир"],
        "Для проверки блокировки укажите ваш игровой ник и код причины бана с экрана входа. Заявка будет передана отделу игровой безопасности.",
    ),
    (
        ["взлом", "взломали", "украли", "аккаунт", "пароль", "почт", "восстанов", "угнали", "доступ"],
        "При взломе аккаунта сразу смените пароль от привязанной почты. Укажите ваш игровой логин или ID — мы временно заморозим профиль и вернем вам доступ.",
    ),
    (
        ["вылет", "вылетает", "не запускается", "краш", "ошибк", "черный экран", "зависает", "лаунчер", "клиент"],
        "При ошибке запуска или вылетах запустите проверку целостности файлов игры в лаунчере, обновите драйвер видеокарты и откройте клиент от имени администратора.",
    ),
    (
        ["лаг", "лагает", "фпс", "fps", "фриз", "тормоз", "просадк"],
        "При лагах и падении FPS снизьте настройки теней и сглаживания в игре, отключите вертикальную синхронизацию и закройте лишние фоновые программы.",
    ),
    (
        ["сервер", "пинг", "ping", "подключ", "выкидывает", "соединен", "дисконнект", "сеть"],
        "При потере соединения с игровым сервером или высоком пинге перезагрузите роутер, проверьте антивирус/брандмауэр и смените регион сервера в настройках.",
    ),
    (
        ["пропал", "исчез", "предмет", "инвентар", "скин", "прогресс", "сохранен", "персонаж"],
        "Если после сбоя пропал игровой предмет или прогресс, перезайдите в игру. Если предмет не появился, укажите его название — мы восстановим его по логам сервера.",
    ),
    (
        ["привет", "здравствуй", "добрый день", "доброе утро", "добрый вечер", "хай", "/start"],
        "Здравствуйте! Я бот технической поддержки игры. Опишите проблему: баг, репорт на игрока, взлом аккаунта, вылет или ошибка запуска.",
    ),
    (
        ["помощь", "помоги", "что ты умеешь", "команды", "меню"],
        "Я помогаю решать игровые проблемы: принимаю баг-репорты, жалобы на читеров, заявки при взломе или бане аккаунта, а также помогаю с вылетами, ошибками запуска и лагами.",
    ),
    (
        ["спасибо", "благодар", "до свидания", "до встречи", "всего доброго", "помогло"],
        "Пожалуйста! Рад помочь. Если снова столкнетесь с багом или ошибкой в игре — обращайтесь.",
    ),
]

DEFAULT_REPLY = (
    "Извините, я не совсем понял описание проблемы. Уточните, с какой именно ошибкой игры вы столкнулись: "
    "баг, репорт на игрока, взлом аккаунта, вылет или ошибка подключения?"
)

GREETING = (
    "Здравствуйте! Я бот технической поддержки игры. "
    "Опишите проблему: баг, репорт на игрока, взлом аккаунта, вылет или ошибка запуска."
)


# Логика ответа бота
def generate_bot_reply(user_text: str) -> str:
    lower_text = user_text.lower().strip()

    ticket_match = re.search(r"(?:тикет|репорт|обращени|заявк)[а-я]*\s*№?\s*(\d+)", lower_text)
    if ticket_match:
        num = ticket_match.group(1)
        return f"Обращение №{num} найдено: специалисты техподдержки уже проверяют игровые логи по вашей проблеме."

    for keywords, response in BOT_RULES:
        if any(keyword in lower_text for keyword in keywords):
            return response

    return DEFAULT_REPLY


async def create_chat_session(db: AsyncSession, user_id: int) -> Session:
    chat_session = Session(user_id=user_id)
    db.add(chat_session)
    await db.commit()
    await db.refresh(chat_session)

    # Первое сообщение бота
    greeting = Message(session_id=chat_session.id, sender="bot", text=GREETING)
    db.add(greeting)
    await db.commit()
    return chat_session


async def get_chat_session(db: AsyncSession, session_id: int) -> Session | None:
    return await db.get(Session, session_id)


async def get_user_sessions(db: AsyncSession, user_id: int) -> list[Session]:
    result = await db.execute(
        select(Session).where(Session.user_id == user_id).order_by(Session.id.desc())
    )
    return list(result.scalars().all())


# Сохранение пары сообщений
async def add_message_pair(
    db: AsyncSession, session_id: int, user_text: str
) -> tuple[Message, Message]:
    user_message = Message(session_id=session_id, sender="user", text=user_text)
    bot_text = generate_bot_reply(user_text)
    bot_message = Message(session_id=session_id, sender="bot", text=bot_text)

    db.add_all([user_message, bot_message])
    await db.commit()
    await db.refresh(user_message)
    await db.refresh(bot_message)
    return user_message, bot_message


async def get_session_messages(db: AsyncSession, session_id: int) -> list[Message]:
    result = await db.execute(
        select(Message).where(Message.session_id == session_id).order_by(Message.id.asc())
    )
    return list(result.scalars().all())


async def clear_session_messages(db: AsyncSession, session_id: int) -> None:
    await db.execute(delete(Message).where(Message.session_id == session_id))
    await db.commit()
