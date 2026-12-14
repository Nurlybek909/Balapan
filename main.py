from datetime import date
import sqlite3
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse

app = FastAPI(title="Balapan attendance")
DB = "balapan.sqlite3"

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def setup():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS groups(id INTEGER PRIMARY KEY, name TEXT);
        CREATE TABLE IF NOT EXISTS children(id INTEGER PRIMARY KEY, name TEXT, group_id INTEGER);
        CREATE TABLE IF NOT EXISTS attendance(id INTEGER PRIMARY KEY, child_id INTEGER, day TEXT, state TEXT, UNIQUE(child_id,day));
        """)
        if not con.execute("SELECT 1 FROM groups").fetchone():
            con.executemany("INSERT INTO groups(name) VALUES(?)", [("Балапан",),("Қарлығаш",),("Күншуақ",)])
            con.executemany("INSERT INTO children(name,group_id) VALUES(?,?)", [("Айару",1),("Әлихан",1),("Медина",2),("Али",3)])
setup()

def attendance_report(con, day):
    return con.execute("""SELECT g.id group_id,g.name,COUNT(c.id) total,
      SUM(CASE WHEN a.state='present' THEN 1 ELSE 0 END) present,
      SUM(CASE WHEN a.state='absent' THEN 1 ELSE 0 END) absent,
      SUM(CASE WHEN a.state='excused' THEN 1 ELSE 0 END) excused,
      SUM(CASE WHEN c.id IS NOT NULL AND a.state IS NULL THEN 1 ELSE 0 END) unmarked
      FROM groups g LEFT JOIN children c ON c.group_id=g.id
      LEFT JOIN attendance a ON a.child_id=c.id AND a.day=?
      GROUP BY g.id ORDER BY g.id""",(day,)).fetchall()

@app.get("/",response_class=HTMLResponse)
def home(day: str | None=None):
    day=day or date.today().isoformat()
    with db() as con:
        rows=con.execute("SELECT c.id,c.name,g.name group_name,COALESCE(a.state,'unmarked') state FROM children c JOIN groups g ON g.id=c.group_id LEFT JOIN attendance a ON a.child_id=c.id AND a.day=? ORDER BY g.id,c.name",(day,)).fetchall()
    cards=""
    for r in rows:
        cards += f"<form class='child' method='post' action='/attendance'><b>{r['name']}</b><span>{r['group_name']}</span><input type='hidden' name='child_id' value='{r['id']}'><input type='hidden' name='day' value='{day}'><select name='state'><option value='present'>Келді</option><option value='absent'>Келмеді</option><option value='excused'>Себепті</option></select><button>Сақтау</button></form>"
    return f"""<!doctype html><html lang='kk'><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>Balapan</title><style>body{{margin:0;background:#f5f7f4;color:#213d36;font:16px Arial}}main{{max-width:900px;margin:55px auto;padding:24px}}header,.card,.report{{background:white;border:1px solid #e4eae5;border-radius:14px;padding:24px;margin-bottom:18px}}h1{{margin:5px 0}}small,span{{color:#738078}}.child{{display:flex;align-items:center;gap:16px;padding:15px 0;border-top:1px solid #eee}}.child b{{min-width:110px}}button{{background:#36816a;color:white;border:0;border-radius:7px;padding:10px 15px}}select,input{{padding:9px;border:1px solid #ddd;border-radius:7px}}table{{width:100%;text-align:left;padding:12px}}</style><main><header><small>BALAPAN · КҮНДЕЛІК</small><h1>Топтардың қатысуы</h1><form><input type='date' name='day' value='{day}'><button>Күнді ашу</button></form></header><section class='card'>{cards}</section><section class='report'><h2>Күндік есеп</h2><button onclick="loadReport('{day}')">Есепті көрсету</button><div id='report'></div></section></main><script>async function loadReport(day){{let d=await (await fetch('/api/report?day='+day)).json();document.querySelector('#report').innerHTML='<table><tr><th>Топ</th><th>Барлығы</th><th>Келді</th><th>Келмеді</th><th>Белгісіз</th></tr>'+d.map(x=>'<tr><td>'+x.name+'</td><td>'+x.total+'</td><td>'+x.present+'</td><td>'+x.absent+'</td><td>'+x.unmarked+'</td></tr>').join('')+'</table>'}}</script></html>"""

@app.post("/attendance")
async def mark(request: Request):
    form=dict(await request.form())
    if form.get("state") not in {"present","absent","excused"}: return RedirectResponse("/",303)
    with db() as con:
        con.execute("INSERT INTO attendance(child_id,day,state) VALUES(?,?,?) ON CONFLICT(child_id,day) DO UPDATE SET state=excluded.state",(form["child_id"],form["day"],form["state"]))
    return RedirectResponse("/?day="+form["day"],303)

@app.get("/api/report")
def report(day: str | None=None):
    with db() as con: return [dict(r) for r in attendance_report(con,day or date.today().isoformat())]

@app.get("/health")
def health(): return {"status":"ok"}
