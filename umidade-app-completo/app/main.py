from fastapi import FastAPI, Form, File, UploadFile, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import sqlite3, os, shutil

app = FastAPI()

app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.mount("/fotos", StaticFiles(directory="app/fotos"), name="fotos")
templates = Jinja2Templates(directory="app/templates")

DB_PATH = "app/fotos/app.db"
os.makedirs("app/fotos", exist_ok=True)

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS planos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome TEXT,
                    media REAL
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS amostras (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    plano_id INTEGER,
                    valor INTEGER,
                    foto TEXT,
                    FOREIGN KEY(plano_id) REFERENCES planos(id)
                )''')
    conn.commit()
    conn.close()

init_db()

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/novo", response_class=HTMLResponse)
async def novo_plano(request: Request):
    return templates.TemplateResponse("novo.html", {"request": request})

@app.post("/salvar")
async def salvar_plano(request: Request, nome: str = Form(...), 
                       valores: list[int] = Form(...), fotos: list[UploadFile] = File(...)):
    media = sum(valores) / len(valores)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO planos (nome, media) VALUES (?, ?)", (nome, media))
    plano_id = c.lastrowid

    for i, valor in enumerate(valores):
        foto_path = None
        if i < len(fotos):
            filename = f"{plano_id}_{i}_{fotos[i].filename}"
            foto_path = os.path.join("app/fotos", filename)
            with open(foto_path, "wb") as buffer:
                shutil.copyfileobj(fotos[i].file, buffer)
        c.execute("INSERT INTO amostras (plano_id, valor, foto) VALUES (?, ?, ?)", (plano_id, valor, foto_path))

    conn.commit()
    conn.close()
    return RedirectResponse(f"/relatorio/{plano_id}", status_code=303)

@app.get("/relatorio/{plano_id}", response_class=HTMLResponse)
async def relatorio(request: Request, plano_id: int):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT nome, media FROM planos WHERE id=?", (plano_id,))
    plano = c.fetchone()
    c.execute("SELECT valor FROM amostras WHERE plano_id=?", (plano_id,))
    amostras = [row[0] for row in c.fetchall()]
    conn.close()
    return templates.TemplateResponse("relatorio.html", {"request": request, "plano": plano, "amostras": amostras})

@app.get("/historico", response_class=HTMLResponse)
async def historico(request: Request):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, nome, media FROM planos")
    planos = c.fetchall()
    conn.close()
    return templates.TemplateResponse("historico.html", {"request": request, "planos": planos})

@app.get("/excluir/{plano_id}")
async def excluir_plano(plano_id: int):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM amostras WHERE plano_id=?", (plano_id,))
    c.execute("DELETE FROM planos WHERE id=?", (plano_id,))
    conn.commit()
    conn.close()
    return RedirectResponse("/historico", status_code=303)
