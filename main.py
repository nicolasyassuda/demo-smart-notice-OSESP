from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from database import init_db, save_template, get_templates, get_template, log_button_click
from engine import render_template
from gateway import get_provider
import httpx
import os
from dotenv import load_dotenv

load_dotenv()
app = FastAPI(title="SHOW UP - Gestão de Lembretes MVP")
templates = Jinja2Templates(directory="templates")

@app.on_event("startup")
def startup():
    init_db()

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "templates": get_templates()})

def _fix_encoding(value: str) -> str:
    # Starlette decodes form data as latin-1 by default; re-decode if needed
    try:
        return value.encode("latin-1").decode("utf-8")
    except (UnicodeDecodeError, UnicodeEncodeError):
        return value

@app.post("/api/template")
async def create_template(
    concert_title: str = Form(...),
    stage: str = Form(...),
    content: str = Form(...)
):
    concert_title = _fix_encoding(concert_title)
    stage = _fix_encoding(stage)
    content = _fix_encoding(content)
    tid = save_template(concert_title, stage, content)
    return {"id": tid, "status": "created"}

@app.get("/api/template/{tid}/preview")
async def preview(tid: int):
    tpl = get_template(tid)
    if not tpl: raise HTTPException(404, "Template não encontrado")
    sample = {"nome": "Maria", "data": "15/06", "horario": "20h30", "local": "Sala São Paulo", "obra": "Sinfonia nº 5"}
    return render_template(tpl["content"], sample)

@app.post("/api/template/{tid}/test")
async def test_send(tid: int, chat_id: str = Form(...)):
    chat_id = _fix_encoding(chat_id)
    tpl = get_template(tid)
    if not tpl: raise HTTPException(404, "Template não encontrado")
    sample = {"nome": "Teste", "data": "15/06", "horario": "20h30", "local": "Sala São Paulo", "obra": "Sinfonia nº 5"}
    result = render_template(tpl["content"], sample)
    if result["error"]: return JSONResponse(status_code=400, content={"ok": False, "error": result["error"]})
    
    # Botões que aparecerão EXATAMENTE na mensagem do Telegram
    buttons = [
        {"text": "✅ Vou comparecer", "callback_data": f"CONFIRM:{tid}"},
        {"text": "❌ Não posso ir", "callback_data": f"CANCEL:{tid}"}
    ]
    
    provider = get_provider()
    res = await provider.send(chat_id, result["text"], buttons)
    log_button_click(tid, "telegram_test_sent", chat_id)
    return res

# 📡 Webhook oficial do Telegram (recebe cliques nos botões da mensagem)
@app.post("/webhook")
async def telegram_webhook(request: Request):
    data = await request.json()
    if "callback_query" in data:
        cb = data["callback_query"]
        chat_id = cb["message"]["chat"]["id"]
        callback_data = cb.get("data", "")
        cb_id = cb.get("id", "")
        
        # Ex: "CANCEL:5" → action="CANCEL", tid=5
        parts = callback_data.split(":")
        action = parts[0]
        tid = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
        
        if tid:
            log_button_click(tid, action, str(chat_id))
        
        # Responde ao Telegram para remover o ícone de "carregando"
        token = os.getenv("TELEGRAM_BOT_TOKEN")
        async with httpx.AsyncClient() as client:
            await client.post(
                f"https://api.telegram.org/bot{token}/answerCallbackQuery",
                json={"callback_query_id": cb_id, "text": "✅ Registro salvo. Obrigado!"}
            )
    return {"ok": True}

@app.post("/api/log-button")
async def log_ui_button(payload: dict):
    tid = payload.get("template_id")
    action = payload.get("action", "ui_click")
    if not tid: return JSONResponse(status_code=400, content={"status": "error"})
    log_button_click(tid, action, "web_dashboard")
    return {"status": "logged"}
