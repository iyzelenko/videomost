print("MAIN FILE UPDATED")

import uuid

from fastapi import FastAPI, Request, Form, WebSocket
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.database import engine, SessionLocal
from app.models import Base, User, Meeting

app = FastAPI()

# =====================================
# DATABASE
# =====================================

Base.metadata.create_all(bind=engine)

# =====================================
# STATIC + TEMPLATES
# =====================================

app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

# =====================================
# HOME
# =====================================

@app.get("/")
async def home(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="index.html"
    )

# =====================================
# REGISTER
# =====================================

@app.get("/register")
async def register_page(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="register.html"
    )


@app.post("/register")
async def register_user(
        username: str = Form(...),
        email: str = Form(...),
        password: str = Form(...)
):
    db = SessionLocal()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:

        db.close()

        return """
        <html>
        <body style="
            background:#0f172a;
            color:white;
            font-family:Arial;
            text-align:center;
            padding-top:100px;
        ">

            <h1>Пользователь уже существует</h1>

            <a href="/register">
                <button style="
                    padding:15px 30px;
                    background:#ef4444;
                    color:white;
                    border:none;
                    border-radius:10px;
                    cursor:pointer;
                ">
                    Назад
                </button>
            </a>

        </body>
        </html>
        """

    new_user = User(
        username=username,
        email=email,
        password=password
    )

    db.add(new_user)

    db.commit()

    db.close()

    return RedirectResponse(
        url="/login",
        status_code=302
    )

# =====================================
# LOGIN
# =====================================

@app.get("/login")
async def login_page(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="login.html"
    )


@app.post("/login")
async def login_user(
        email: str = Form(...),
        password: str = Form(...)
):
    db = SessionLocal()

    user = db.query(User).filter(
        User.email == email,
        User.password == password
    ).first()

    db.close()

    if not user:

        return """
        <html>
        <body style="
            background:#0f172a;
            color:white;
            font-family:Arial;
            text-align:center;
            padding-top:100px;
        ">

            <h1>Неверный email или пароль</h1>

            <a href="/login">
                <button style="
                    padding:15px 30px;
                    background:#ef4444;
                    color:white;
                    border:none;
                    border-radius:10px;
                    cursor:pointer;
                ">
                    Назад
                </button>
            </a>

        </body>
        </html>
        """

    return RedirectResponse(
        url="/dashboard",
        status_code=302
    )

# =====================================
# DASHBOARD
# =====================================

@app.get("/dashboard")
async def dashboard(request: Request):

    db = SessionLocal()

    meetings = db.query(Meeting).all()

    db.close()

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "meetings": meetings
        }
    )

# =====================================
# CREATE MEETING
# =====================================

@app.post("/create-meeting")
async def create_meeting(
        title: str = Form(...)
):
    db = SessionLocal()

    code = str(uuid.uuid4())[:8]

    meeting = Meeting(
        title=title,
        code=code
    )

    db.add(meeting)

    db.commit()

    db.close()

    return RedirectResponse(
        url=f"/meeting/{code}",
        status_code=302
    )

# =====================================
# ROOM
# =====================================

@app.get("/meeting/{code}")
async def meeting_room(
        request: Request,
        code: str
):
    db = SessionLocal()

    meeting = db.query(Meeting).filter(
        Meeting.code == code
    ).first()

    db.close()

    if not meeting:

        return """
        <html>
        <body style="
            background:#0f172a;
            color:white;
            font-family:Arial;
            text-align:center;
            padding-top:100px;
        ">

            <h1>Встреча не найдена</h1>

        </body>
        </html>
        """

    return templates.TemplateResponse(
        request=request,
        name="room.html",
        context={
            "meeting": meeting
        }
    )

# =====================================
# WEBSOCKET ROOMS
# =====================================

rooms = {}


@app.websocket("/ws/{room_code}")
async def websocket_endpoint(
        websocket: WebSocket,
        room_code: str
):

    await websocket.accept()

    print(f"NEW CONNECTION: {room_code}")

    # создаем комнату
    if room_code not in rooms:
        rooms[room_code] = []

    # добавляем клиента
    rooms[room_code].append(websocket)

    # уведомляем о подключении
    for client in rooms[room_code]:

        try:

            await client.send_text(
                "🟢 Новый участник подключился"
            )

        except:
            pass

    try:

        while True:

            data = await websocket.receive_text()

            print("MESSAGE:", data)

            # рассылаем всем
            for client in rooms[room_code]:

                try:

                    await client.send_text(data)

                except:
                    pass

    except Exception as e:

        print("DISCONNECT:", e)

        # удаляем клиента
        if websocket in rooms[room_code]:

            rooms[room_code].remove(websocket)

        # уведомляем остальных
        for client in rooms[room_code]:

            try:

                await client.send_text(
                    "🔴 Участник покинул встречу"
                )

            except:
                pass

# =====================================
# TEST
# =====================================

@app.get("/test")
async def test():

    return RedirectResponse(
        url="/dashboard",
        status_code=302
    )