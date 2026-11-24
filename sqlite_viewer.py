#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地 SQLite 浏览器 —— 纯标准库，零依赖。

用法:
    python sqlite_viewer.py                          # 默认打开 端侧词库/out，并以独立窗口打开浏览器
    python sqlite_viewer.py --db path/to/lexicon.db  # 指定某个库
    python sqlite_viewer.py --dir path/to/folder     # 指定目录，目录下所有 .db 都可切换
    python sqlite_viewer.py --browser chrome --tab   # 指定浏览器 / 用普通标签页打开
    python sqlite_viewer.py --port 8770 --no-browser

特性:
    数据浏览（分页/排序/全字段搜索/CSV 导出）、SQL 查询、表结构与索引查看、只读/可写开关。
    仅监听 127.0.0.1，不对外暴露。自动探测 Edge / Chrome / Brave / Firefox 并以 app 模式独立开窗。
"""

import argparse
import csv
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DB_EXT = {".db", ".sqlite", ".sqlite3", ".db3", ".s3db"}
MAX_ROWS = 5000

# Chromium 系浏览器可用的 app 模式（无地址栏 / 无标签页，像独立桌面应用）
CHROMIUM = {
    "edge": [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ],
    "chrome": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe",
    ],
    "brave": [
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe",
    ],
}
OTHER = {
    "firefox": [
        r"C:\Program Files\Mozilla Firefox\firefox.exe",
        r"C:\Program Files (x86)\Mozilla Firefox\firefox.exe",
    ],
}
BROWSER_ORDER = ["edge", "chrome", "brave", "firefox"]
BROWSER_LABEL = {"edge": "Microsoft Edge", "chrome": "Google Chrome",
                 "brave": "Brave", "firefox": "Firefox"}

STATE = {
    "root": None,        # Path, 允许访问的目录
    "dbs": [],           # [Path]
    "readonly": True,
}
LOCK = threading.Lock()


# ---------------------------------------------------------------- db helpers
def db_files(root: Path):
    out = []
    try:
        for p in sorted(root.iterdir(), key=lambda x: x.name.lower()):
            if p.is_file() and p.suffix.lower() in DB_EXT:
                out.append(p)
    except OSError:
        pass
    return out


def resolve_db(name: str) -> Path:
    """把前端传来的库标识解析成受信任的绝对路径。"""
    if not name:
        raise ValueError("缺少 db 参数")
    target = Path(name)
    if not target.is_absolute():
        target = STATE["root"] / target
    target = target.resolve()
    allowed = [p.resolve() for p in STATE["dbs"]]
    if target not in allowed:
        raise ValueError("不在允许列表中的数据库文件")
    if not target.exists():
        raise ValueError("数据库文件不存在")
    return target


def connect(path: Path):
    if STATE["readonly"]:
        uri = path.as_uri() + "?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=5)
    else:
        conn = sqlite3.connect(str(path), timeout=5)
    conn.row_factory = sqlite3.Row
    conn.text_factory = lambda b: b.decode("utf-8", "replace")
    return conn


def q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def table_columns(conn, table):
    return [dict(r) for r in conn.execute(f"PRAGMA table_info({q(table)})")]


def list_objects(conn):
    rows = conn.execute(
        "SELECT name, type FROM sqlite_master "
        "WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' "
        "ORDER BY type DESC, name COLLATE NOCASE"
    ).fetchall()
    out = []
    for r in rows:
        name, typ = r["name"], r["type"]
        try:
            cnt = conn.execute(f"SELECT COUNT(*) FROM {q(name)}").fetchone()[0]
        except sqlite3.Error:
            cnt = None
        out.append({"name": name, "type": typ, "rows": cnt})
    return out


def jsonable(v):
    if isinstance(v, (bytes, bytearray, memoryview)):
        b = bytes(v)
        head = b[:48].hex()
        return {"__blob__": True, "bytes": len(b), "preview": head + ("…" if len(b) > 48 else "")}
    if isinstance(v, (int, float, str)) or v is None:
        return v
    return str(v)


def like_clause(cols, term):
    if not term:
        return "", []
    conds, params = [], []
    for c in cols:
        conds.append(f"CAST({q(c)} AS TEXT) LIKE ?")
        params.append("%" + term + "%")
    return " WHERE (" + " OR ".join(conds) + ")", params


def fetch_rows(db, table, page, size, sort, direction, term):
    conn = connect(db)
    try:
        cols = [c["name"] for c in table_columns(conn, table)]
        if not cols:
            raise ValueError("表不存在或没有字段")
        where, params = like_clause(cols, term)
        total = conn.execute(f"SELECT COUNT(*) FROM {q(table)}{where}", params).fetchone()[0]

        order = ""
        if sort and sort in cols:
            order = f" ORDER BY {q(sort)} {'DESC' if str(direction).lower() == 'desc' else 'ASC'}"
        elif "rowid" in [r[1] for r in conn.execute(f"PRAGMA table_info({q(table)})")]:
            order = " ORDER BY rowid"

        offset = max(0, (page - 1) * size)
        sql = f"SELECT * FROM {q(table)}{where}{order} LIMIT ? OFFSET ?"
        t0 = time.time()
        rows = conn.execute(sql, params + [size, offset]).fetchall()
        elapsed = (time.time() - t0) * 1000

        types = {c["name"]: (c["type"] or "").upper() for c in table_columns(conn, table)}
        return {
            "columns": cols,
            "column_types": types,
            "rows": [[jsonable(v) for v in r] for r in rows],
            "total": total,
            "page": page,
            "size": size,
            "elapsed_ms": round(elapsed, 1),
            "readonly": STATE["readonly"],
        }
    finally:
        conn.close()


def split_statements(sql: str):
    parts, buf = [], ""
    for ch in sql:
        buf += ch
        if ch == ";" and sqlite3.complete_statement(buf):
            parts.append(buf.strip())
            buf = ""
    if buf.strip():
        parts.append(buf.strip())
    return [p for p in parts if p.strip(" ;\n\t")]


READONLY_OK = re.compile(r"^\s*(select|with|pragma|explain|values)\b", re.I)


def run_sql(db, sql):
    stmts = split_statements(sql)
    if not stmts:
        raise ValueError("没有可执行的语句")
    if STATE["readonly"]:
        for s in stmts:
            if not READONLY_OK.match(s):
                raise ValueError("只读模式下仅允许 SELECT / WITH / PRAGMA / EXPLAIN / VALUES。"
                                 "如需写入，请关闭右上角「只读」开关。")
    conn = connect(db)
    try:
        results = []
        for s in stmts:
            t0 = time.time()
            cur = conn.execute(s)
            elapsed = (time.time() - t0) * 1000
            if cur.description:
                cols = [d[0] for d in cur.description]
                rows = cur.fetchmany(MAX_ROWS + 1)
                truncated = len(rows) > MAX_ROWS
                rows = rows[:MAX_ROWS]
                results.append({
                    "kind": "rows", "columns": cols,
                    "rows": [[jsonable(v) for v in r] for r in rows],
                    "count": len(rows), "truncated": truncated,
                    "elapsed_ms": round(elapsed, 1), "statement": s,
                })
            else:
                results.append({
                    "kind": "write", "affected": cur.rowcount,
                    "lastrowid": cur.lastrowid,
                    "elapsed_ms": round(elapsed, 1), "statement": s,
                })
        if not STATE["readonly"]:
            conn.commit()
        return {"results": results, "readonly": STATE["readonly"]}
    finally:
        conn.close()


def table_schema(db, table):
    conn = connect(db)
    try:
        cols = table_columns(conn, table)
        idx = [dict(r) for r in conn.execute(f"PRAGMA index_list({q(table)})")]
        for i in idx:
            i["columns"] = [r["name"] for r in conn.execute(f"PRAGMA index_info({q(i['name'])})")]
        fks = [dict(r) for r in conn.execute(f"PRAGMA foreign_key_list({q(table)})")]
        row = conn.execute("SELECT sql FROM sqlite_master WHERE name = ?", (table,)).fetchone()
        ddl = row["sql"] if row else ""
        try:
            cnt = conn.execute(f"SELECT COUNT(*) FROM {q(table)}").fetchone()[0]
        except sqlite3.Error:
            cnt = None
        return {"table": table, "columns": cols, "indexes": idx, "foreign_keys": fks,
                "ddl": ddl, "rows": cnt}
    finally:
        conn.close()


# ---------------------------------------------------------------- HTML
INDEX_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SQLite 浏览器</title>
<style>
  :root{
    --bg:#f5f6f8; --panel:#ffffff; --line:#e3e6ea; --line-soft:#eef0f3;
    --text:#1d2129; --muted:#6b7280; --accent:#2563eb; --accent-soft:#eaf1ff;
    --null:#9aa1ab; --hover:#f3f6fb; --stripe:#fafbfc;
    --mono:'JetBrains Mono','Cascadia Code',Consolas,'SF Mono',Menlo,monospace;
  }
  *{box-sizing:border-box}
  html,body{height:100%}
  body{margin:0;font:13px/1.5 -apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;
       color:var(--text);background:var(--bg);overflow:hidden}
  button,input,select,textarea{font:inherit;color:inherit}
  #app{display:flex;flex-direction:column;height:100vh}

  header{display:flex;align-items:center;gap:10px;padding:0 14px;height:48px;
         background:var(--panel);border-bottom:1px solid var(--line);flex:0 0 auto}
  .brand{font-weight:650;letter-spacing:.2px;display:flex;align-items:center;gap:7px}
  .brand i{width:8px;height:8px;border-radius:2px;background:var(--accent);display:inline-block}
  .brand small{color:var(--muted);font-weight:400;font-size:11px}
  select#dbSelect{max-width:280px;padding:5px 8px;border:1px solid var(--line);border-radius:6px;
                  background:#fff;outline:none}
  select#dbSelect:focus{border-color:var(--accent)}
  .spacer{flex:1}
  .tabs{display:flex;background:#f0f2f5;border-radius:8px;padding:2px}
  .tabs button{border:0;background:transparent;padding:5px 14px;border-radius:6px;cursor:pointer;color:var(--muted)}
  .tabs button.active{background:#fff;color:var(--text);font-weight:600;box-shadow:0 1px 2px rgba(0,0,0,.08)}
  .ro{display:flex;align-items:center;gap:6px;color:var(--muted);cursor:pointer;user-select:none;
      padding:4px 9px;border:1px solid var(--line);border-radius:6px;background:#fff}
  .ro input{accent-color:var(--accent);margin:0}
  .ro.on{color:#0f7b3f;border-color:#c9e8d5;background:#f2fbf5}

  .body{flex:1;display:flex;min-height:0}
  aside{width:250px;flex:0 0 auto;background:var(--panel);border-right:1px solid var(--line);
        display:flex;flex-direction:column;min-height:0}
  .side-head{padding:9px 10px;border-bottom:1px solid var(--line-soft)}
  .side-head input{width:100%;padding:6px 9px;border:1px solid var(--line);border-radius:6px;outline:none;background:#fff}
  .side-head input:focus{border-color:var(--accent)}
  #tableList{flex:1;overflow:auto;padding:6px 0 14px}
  .grp{padding:9px 12px 4px;font-size:11px;letter-spacing:.6px;color:var(--muted);text-transform:uppercase}
  .titem{display:flex;align-items:center;gap:8px;padding:5px 12px;cursor:pointer;border-left:2px solid transparent}
  .titem:hover{background:var(--hover)}
  .titem.active{background:var(--accent-soft);border-left-color:var(--accent);font-weight:600}
  .titem .nm{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-family:var(--mono);font-size:12px}
  .titem .ct{font-size:11px;color:var(--muted);font-variant-numeric:tabular-nums}
  .titem.active .ct{color:var(--accent)}

  main{flex:1;min-width:0;display:flex;flex-direction:column;min-height:0}
  section.panel{flex:1;display:none;flex-direction:column;min-height:0}
  section.panel.active{display:flex}

  .toolbar{display:flex;align-items:center;gap:8px;padding:8px 12px;background:var(--panel);
           border-bottom:1px solid var(--line);flex:0 0 auto;flex-wrap:wrap}
  .toolbar .title{font-weight:600;font-family:var(--mono);font-size:13px}
  .toolbar input.search{width:220px;padding:5px 9px;border:1px solid var(--line);border-radius:6px;outline:none}
  .toolbar input.search:focus{border-color:var(--accent)}
  .btn{border:1px solid var(--line);background:#fff;border-radius:6px;padding:5px 10px;cursor:pointer;
       display:inline-flex;align-items:center;gap:5px}
  .btn:hover{background:var(--hover)}
  .btn.primary{background:var(--accent);border-color:var(--accent);color:#fff}
  .btn.primary:hover{filter:brightness(1.06)}
  .btn:disabled{opacity:.5;cursor:not-allowed}
  .meta{color:var(--muted);font-size:12px;font-variant-numeric:tabular-nums}
  .grow{flex:1}

  .grid-wrap{flex:1;overflow:auto;background:var(--panel);min-height:0}
  table.grid{border-collapse:separate;border-spacing:0;font-size:12.5px;min-width:100%}
  table.grid thead th{position:sticky;top:0;z-index:3;background:#f7f9fb;border-bottom:1px solid var(--line);
      border-right:1px solid var(--line-soft);padding:7px 10px;text-align:left;white-space:nowrap;
      font-weight:600;cursor:pointer;user-select:none}
  table.grid thead th:hover{background:#eef2f8}
  table.grid thead th .ty{display:block;font-weight:400;font-size:10px;color:var(--muted);letter-spacing:.3px}
  table.grid thead th .srt{color:var(--accent);margin-left:4px}
  table.grid thead th.rn{width:56px;text-align:right;color:var(--muted);cursor:default}
  table.grid tbody td{border-bottom:1px solid var(--line-soft);border-right:1px solid var(--line-soft);
      padding:5px 10px;white-space:nowrap;max-width:520px;overflow:hidden;text-overflow:ellipsis;
      font-family:var(--mono);font-size:12px}
  table.grid tbody tr:nth-child(even){background:var(--stripe)}
  table.grid tbody tr:hover{background:var(--hover)}
  table.grid tbody td.rn{text-align:right;color:var(--muted);font-variant-numeric:tabular-nums;cursor:pointer}
  span.num{font-variant-numeric:tabular-nums;color:#0b5cad}
  .null{color:var(--null);font-style:italic}
  .blob{color:#8b5cf6}
  td.sticky{position:sticky;left:0;background:#fff;z-index:2;box-shadow:1px 0 0 var(--line-soft)}
  table.grid tbody tr:nth-child(even) td.sticky{background:var(--stripe)}
  table.grid tbody tr:hover td.sticky{background:var(--hover)}

  .pager{display:flex;align-items:center;gap:8px;padding:7px 12px;background:var(--panel);
         border-top:1px solid var(--line);flex:0 0 auto}
  .pager select{padding:4px 6px;border:1px solid var(--line);border-radius:6px;background:#fff}
  .pager .pg{font-variant-numeric:tabular-nums;color:var(--muted)}

  #panel-sql .sqlbox{padding:10px 12px;background:var(--panel);border-bottom:1px solid var(--line)}
  #sqlInput{width:100%;height:120px;resize:vertical;padding:10px 12px;border:1px solid var(--line);
      border-radius:8px;font-family:var(--mono);font-size:12.5px;line-height:1.6;outline:none;background:#fcfdfe}
  #sqlInput:focus{border-color:var(--accent);background:#fff}
  .sqlbar{display:flex;align-items:center;gap:8px;margin-top:8px;flex-wrap:wrap}
  .samples{display:flex;gap:6px;flex-wrap:wrap}
  .chip{border:1px solid var(--line);background:#fff;border-radius:999px;padding:3px 10px;cursor:pointer;
        font-size:11.5px;color:var(--muted);font-family:var(--mono)}
  .chip:hover{border-color:var(--accent);color:var(--accent);background:var(--accent-soft)}
  .err{margin:10px 12px;padding:10px 12px;border:1px solid #f5c2c0;background:#fdf3f2;color:#b42318;
       border-radius:8px;font-family:var(--mono);font-size:12px;white-space:pre-wrap}
  .ok{padding:10px 14px;color:#0f7b3f;font-size:12.5px}

  #panel-schema .schema-wrap{flex:1;overflow:auto;padding:16px 18px}
  .card{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin-bottom:14px;overflow:hidden}
  .card h3{margin:0;padding:10px 14px;font-size:12px;letter-spacing:.5px;text-transform:uppercase;
           color:var(--muted);border-bottom:1px solid var(--line-soft);background:#fafbfc}
  .card .in{padding:0}
  table.mini{width:100%;border-collapse:collapse;font-size:12.5px}
  table.mini th,table.mini td{text-align:left;padding:7px 14px;border-bottom:1px solid var(--line-soft)}
  table.mini th{color:var(--muted);font-weight:600;font-size:11.5px;background:#fcfdfe}
  table.mini tr:last-child td{border-bottom:0}
  table.mini td.mono,table.mini td code{font-family:var(--mono);font-size:12px}
  pre.ddl{margin:0;padding:14px;font-family:var(--mono);font-size:12px;line-height:1.65;
          white-space:pre-wrap;color:#334155;background:#fcfdfe}

  #drawer{position:fixed;right:0;top:48px;bottom:0;width:420px;background:var(--panel);
          border-left:1px solid var(--line);box-shadow:-8px 0 24px rgba(16,24,40,.08);
          transform:translateX(102%);transition:transform .18s ease;display:flex;flex-direction:column;z-index:20}
  #drawer.open{transform:none}
  #drawer .dh{display:flex;align-items:center;padding:10px 14px;border-bottom:1px solid var(--line)}
  #drawer .dh b{flex:1;font-size:12.5px}
  #drawer .dc{flex:1;overflow:auto;padding:10px 14px}
  .kv{margin-bottom:12px}
  .kv .k{font-family:var(--mono);font-size:11.5px;color:var(--muted);margin-bottom:2px}
  .kv .v{font-family:var(--mono);font-size:12.5px;white-space:pre-wrap;word-break:break-all;
         background:#fafbfc;border:1px solid var(--line-soft);border-radius:6px;padding:7px 9px}
  .empty{display:flex;flex-direction:column;align-items:center;justify-content:center;height:100%;
         color:var(--muted);gap:6px}
  .empty b{font-size:14px;color:#4b5563}
  .spin{width:14px;height:14px;border:2px solid #d8dde5;border-top-color:var(--accent);border-radius:50%;
        animation:sp .7s linear infinite;display:inline-block;vertical-align:-2px}
  @keyframes sp{to{transform:rotate(360deg)}}
  ::-webkit-scrollbar{width:11px;height:11px}
  ::-webkit-scrollbar-thumb{background:#cfd6df;border-radius:6px;border:3px solid transparent;background-clip:content-box}
  ::-webkit-scrollbar-thumb:hover{background:#b7c0cc;background-clip:content-box;border:3px solid transparent}
  ::-webkit-scrollbar-corner{background:transparent}
</style>
</head>
<body>
<div id="app">
  <header>
    <div class="brand"><i></i>SQLite 浏览器 <small id="ver"></small></div>
    <select id="dbSelect" title="切换数据库"></select>
    <label class="ro on" id="roWrap" title="关闭后可执行 UPDATE/INSERT/DELETE/DDL">
      <input type="checkbox" id="roToggle" checked> 只读
    </label>
    <div class="spacer"></div>
    <div class="tabs">
      <button data-tab="browse" class="active">数据</button>
      <button data-tab="sql">SQL</button>
      <button data-tab="schema">结构</button>
    </div>
  </header>

  <div class="body">
    <aside>
      <div class="side-head"><input id="tableFilter" placeholder="筛选表名…"></div>
      <div id="tableList"></div>
    </aside>

    <main>
      <!-- 数据浏览 -->
      <section class="panel active" id="panel-browse">
        <div class="toolbar">
          <span class="title" id="curTable">—</span>
          <input class="search" id="searchInput" placeholder="全字段搜索（回车）">
          <button class="btn" id="btnSearch">搜索</button>
          <button class="btn" id="btnClear">清除</button>
          <div class="grow"></div>
          <span class="meta" id="browseMeta"></span>
          <button class="btn" id="btnExport">导出 CSV</button>
          <button class="btn" id="btnReload">刷新</button>
        </div>
        <div class="grid-wrap" id="gridWrap"></div>
        <div class="pager">
          <button class="btn" id="btnFirst">« 首页</button>
          <button class="btn" id="btnPrev">‹ 上一页</button>
          <span class="pg" id="pgInfo">—</span>
          <button class="btn" id="btnNext">下一页 ›</button>
          <button class="btn" id="btnLast">末页 »</button>
          <div class="grow"></div>
          <span class="meta">每页</span>
          <select id="sizeSel">
            <option>50</option><option selected>100</option><option>200</option>
            <option>500</option><option>1000</option>
          </select>
        </div>
      </section>

      <!-- SQL -->
      <section class="panel" id="panel-sql">
        <div class="sqlbox">
          <textarea id="sqlInput" spellcheck="false" placeholder="在此输入 SQL，Ctrl/⌘ + Enter 执行"></textarea>
          <div class="sqlbar">
            <button class="btn primary" id="btnRun">▶ 执行</button>
            <span class="meta" id="sqlMeta"></span>
            <div class="grow"></div>
            <div class="samples" id="samples"></div>
          </div>
        </div>
        <div class="grid-wrap" id="sqlGrid"></div>
      </section>

      <!-- 结构 -->
      <section class="panel" id="panel-schema">
        <div class="schema-wrap" id="schemaWrap"></div>
      </section>
    </main>
  </div>

  <div id="drawer">
    <div class="dh"><b>行详情</b><button class="btn" id="drawerClose">关闭</button></div>
    <div class="dc" id="drawerBody"></div>
  </div>
</div>

<script>
const S = {
  dbs: [], db: null, tables: [], table: null,
  page: 1, size: 100, sort: null, dir: 'asc', q: '', total: 0,
  tab: 'browse', readonly: true, loading: false
};
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

async function api(path, opts) {
  const r = await fetch(path, Object.assign({headers:{'Content-Type':'application/json'}}, opts));
  const txt = await r.text();
  let data;
  try { data = JSON.parse(txt); } catch(e) { throw new Error(txt.slice(0,400) || ('HTTP ' + r.status)); }
  if (!r.ok || data.error) throw new Error(data.error || ('HTTP ' + r.status));
  return data;
}
const qs = (o) => Object.entries(o).filter(([k,v]) => v !== null && v !== undefined && v !== '')
  .map(([k,v]) => k + '=' + encodeURIComponent(v)).join('&');

/* ---------------- init ---------------- */
async function boot() {
  const d = await api('/api/dbs');
  S.dbs = d.dbs; S.readonly = d.readonly;
  $('ver').textContent = 'v1.0';
  $('roToggle').checked = S.readonly;
  syncRO();
  const sel = $('dbSelect');
  sel.innerHTML = S.dbs.map(x => `<option value="${esc(x.path)}">${esc(x.name)} · ${x.size}</option>`).join('');
  const initial = d.current || (S.dbs[0] && S.dbs[0].path);
  if (!initial) { $('gridWrap').innerHTML = '<div class="empty"><b>没有找到数据库</b><span>请用 --db 或 --dir 指定</span></div>'; return; }
  sel.value = initial;
  await selectDb(initial);
}

function syncRO() {
  const w = $('roWrap');
  w.classList.toggle('on', S.readonly);
  w.lastChild.textContent = S.readonly ? ' 只读' : ' 可写';
}

async function selectDb(path) {
  S.db = path; S.table = null; S.page = 1; S.q = ''; S.sort = null;
  $('searchInput').value = '';
  const d = await api('/api/tables?' + qs({db: S.db}));
  S.tables = d.tables;
  renderTableList();
  const first = S.tables.find(t => t.type === 'table') || S.tables[0];
  if (first) await openTable(first.name);
  else $('gridWrap').innerHTML = '<div class="empty"><b>这个库是空的</b></div>';
}

function renderTableList() {
  const f = $('tableFilter').value.trim().toLowerCase();
  const list = S.tables.filter(t => !f || t.name.toLowerCase().includes(f));
  const tables = list.filter(t => t.type === 'table');
  const views = list.filter(t => t.type === 'view');
  const item = t => `<div class="titem ${t.name===S.table?'active':''}" data-t="${esc(t.name)}" title="${esc(t.name)}">
      <span class="nm">${esc(t.name)}</span>
      <span class="ct">${t.rows===null?'—':t.rows.toLocaleString()}</span></div>`;
  let h = '';
  if (tables.length) h += '<div class="grp">表 · ' + tables.length + '</div>' + tables.map(item).join('');
  if (views.length) h += '<div class="grp">视图 · ' + views.length + '</div>' + views.map(item).join('');
  if (!h) h = '<div class="empty" style="height:120px">无匹配</div>';
  $('tableList').innerHTML = h;
  $('tableList').querySelectorAll('.titem').forEach(el => {
    el.onclick = () => openTable(el.dataset.t);
  });
}

/* ---------------- browse ---------------- */
async function openTable(name) {
  S.table = name; S.page = 1; S.sort = null; S.dir = 'asc';
  $('curTable').textContent = name;
  renderTableList();
  await loadRows();
  renderSamples();
  if (S.tab === 'schema') loadSchema();
}

async function loadRows() {
  if (!S.table) return;
  $('gridWrap').innerHTML = '<div class="empty"><span class="spin"></span><span>加载中…</span></div>';
  try {
    const d = await api('/api/rows?' + qs({
      db: S.db, table: S.table, page: S.page, size: S.size,
      sort: S.sort, dir: S.dir, q: S.q
    }));
    S.total = d.total; S.readonly = d.readonly;
    renderGrid($('gridWrap'), d, true);
    const pages = Math.max(1, Math.ceil(d.total / d.size));
    $('pgInfo').textContent = `第 ${d.page} / ${pages} 页`;
    $('browseMeta').textContent = `${d.total.toLocaleString()} 行 · ${d.elapsed_ms} ms`;
    $('btnPrev').disabled = $('btnFirst').disabled = d.page <= 1;
    $('btnNext').disabled = $('btnLast').disabled = d.page >= pages;
  } catch (e) {
    $('gridWrap').innerHTML = `<div class="err">${esc(e.message)}</div>`;
  }
}

function cellHTML(v, type) {
  if (v === null || v === undefined) return '<span class="null">NULL</span>';
  if (typeof v === 'object' && v.__blob__) return `<span class="blob">BLOB ${v.bytes}B</span>`;
  const s = String(v);
  const shown = s.length > 300 ? s.slice(0, 300) + '…' : s;
  const isNum = typeof v === 'number' || /^(INT|REAL|NUM|DEC)/.test(type || '');
  return `<span class="${isNum && typeof v === 'number' ? 'num' : ''}">${esc(shown)}</span>`;
}

function renderGrid(wrap, d, withIndex) {
  if (!d.columns.length) { wrap.innerHTML = '<div class="empty"><b>没有结果</b></div>'; return; }
  const arrow = (c) => S.sort === c ? `<span class="srt">${S.dir === 'asc' ? '▲' : '▼'}</span>` : '';
  let h = '<table class="grid"><thead><tr>';
  if (withIndex) h += '<th class="rn">#</th>';
  d.columns.forEach((c, i) => {
    const ty = (d.column_types && d.column_types[c]) || '';
    h += `<th data-c="${esc(c)}" data-i="${i}" title="${esc(c)} ${esc(ty)}">${esc(c)}<span class="ty">${esc(ty)}</span>${arrow(c)}</th>`;
  });
  h += '</tr></thead><tbody>';
  const start = (d.page - 1) * d.size;
  d.rows.forEach((row, ri) => {
    h += '<tr data-ri="' + ri + '">';
    if (withIndex) h += `<td class="rn">${start + ri + 1}</td>`;
    row.forEach((v, ci) => {
      const cls = ci === 0 ? ' class="sticky"' : '';
      h += `<td${cls} title="${esc(v === null ? 'NULL' : (typeof v === 'object' ? 'BLOB' : String(v))).slice(0,500)}">${cellHTML(v, d.column_types && d.column_types[d.columns[ci]])}</td>`;
    });
    h += '</tr>';
  });
  h += '</tbody></table>';
  wrap.innerHTML = h;

  wrap.querySelectorAll('thead th[data-c]').forEach(th => {
    th.onclick = () => {
      const c = th.dataset.c;
      if (S.sort === c) S.dir = S.dir === 'asc' ? 'desc' : 'asc';
      else { S.sort = c; S.dir = 'asc'; }
      loadRows();
    };
  });
  if (withIndex) {
    wrap.querySelectorAll('tbody tr').forEach(tr => {
      tr.querySelector('.rn').onclick = () => showRow(d, +tr.dataset.ri);
      tr.querySelectorAll('td:not(.rn)').forEach((td, ci) => {
        td.ondblclick = () => showRow(d, +tr.dataset.ri, ci);
      });
    });
  }
}

function showRow(d, ri, focusCol) {
  const row = d.rows[ri];
  let h = '';
  d.columns.forEach((c, i) => {
    let v = row[i];
    let text = v === null ? 'NULL' : (typeof v === 'object' && v.__blob__ ? 'BLOB ' + v.bytes + ' 字节\n' + v.preview : String(v));
    h += `<div class="kv"><div class="k">${esc(c)}</div><div class="v">${esc(text)}</div></div>`;
  });
  $('drawerBody').innerHTML = h;
  $('drawer').classList.add('open');
  if (focusCol !== undefined) {
    const el = $('drawerBody').children[focusCol];
    if (el) el.scrollIntoView({block:'center'});
  }
}

/* ---------------- sql ---------------- */
async function runSQL() {
  const sql = $('sqlInput').value.trim();
  if (!sql) return;
  $('sqlMeta').innerHTML = '<span class="spin"></span> 执行中…';
  $('sqlGrid').innerHTML = '';
  try {
    const d = await api('/api/query', {method:'POST', body: JSON.stringify({db: S.db, sql})});
    const last = d.results[d.results.length - 1];
    let html = '';
    d.results.forEach(r => {
      if (r.kind === 'write') {
        html += `<div class="ok">✓ 影响 ${r.affected} 行 · ${r.elapsed_ms} ms</div>`;
      } else {
        html += `<div class="ok" style="color:var(--muted)">返回 ${r.count} 行${r.truncated?'（已截断至 '+r.count+'）':''} · ${r.elapsed_ms} ms</div>`;
        const tmp = document.createElement('div');
        tmp.style.display = 'none';
        document.body.appendChild(tmp);
        const sub = {columns: r.columns, rows: r.rows, page: 1, size: r.count || 1, column_types: {}};
        renderGrid(tmp, sub, false);
        html += tmp.innerHTML;
        tmp.remove();
      }
    });
    $('sqlGrid').innerHTML = html;
    $('sqlMeta').textContent = (last && last.elapsed_ms ? last.elapsed_ms + ' ms' : '');
    if (!d.readonly) refreshTableCounts();
  } catch (e) {
    $('sqlMeta').textContent = '';
    $('sqlGrid').innerHTML = `<div class="err">${esc(e.message)}</div>`;
  }
}

async function refreshTableCounts() {
  try {
    const d = await api('/api/tables?' + qs({db: S.db}));
    S.tables = d.tables; renderTableList();
  } catch(e) {}
}

/* ---------------- schema ---------------- */
async function loadSchema() {
  if (!S.table) return;
  $('schemaWrap').innerHTML = '<div class="empty"><span class="spin"></span></div>';
  try {
    const d = await api('/api/schema?' + qs({db: S.db, table: S.table}));
    let h = '';
    h += `<div class="card"><h3>${esc(d.table)} · ${d.rows===null?'':d.rows.toLocaleString()+' 行'}</h3><div class="in">
      <table class="mini"><tr><th>#</th><th>字段</th><th>类型</th><th>非空</th><th>默认</th><th>主键</th></tr>`;
    d.columns.forEach((c, i) => {
      h += `<tr><td>${i+1}</td><td class="mono"><b>${esc(c.name)}</b></td><td class="mono">${esc(c.type||'')}</td>
        <td>${c.notnull?'是':''}</td><td class="mono">${c.dflt_value===null?'':esc(c.dflt_value)}</td>
        <td>${c.pk?('✓ '+c.pk):''}</td></tr>`;
    });
    h += '</table></div></div>';

    if (d.indexes.length) {
      h += '<div class="card"><h3>索引</h3><div class="in"><table class="mini"><tr><th>名称</th><th>字段</th><th>唯一</th><th>来源</th></tr>';
      d.indexes.forEach(i => {
        h += `<tr><td class="mono">${esc(i.name)}</td><td class="mono">${esc((i.columns||[]).join(', '))}</td>
          <td>${i.unique?'✓':''}</td><td>${esc(i.origin||'')}</td></tr>`;
      });
      h += '</table></div></div>';
    }
    if (d.foreign_keys.length) {
      h += '<div class="card"><h3>外键</h3><div class="in"><table class="mini"><tr><th>字段</th><th>引用表</th><th>引用字段</th></tr>';
      d.foreign_keys.forEach(f => {
        h += `<tr><td class="mono">${esc(f.from)}</td><td class="mono">${esc(f.table)}</td><td class="mono">${esc(f.to)}</td></tr>`;
      });
      h += '</table></div></div>';
    }
    h += `<div class="card"><h3>DDL</h3><pre class="ddl">${esc(d.ddl||'—')}</pre></div>`;
    $('schemaWrap').innerHTML = h;
  } catch (e) {
    $('schemaWrap').innerHTML = `<div class="err">${esc(e.message)}</div>`;
  }
}

/* ---------------- events ---------------- */
function setTab(t) {
  S.tab = t;
  document.querySelectorAll('.tabs button').forEach(b => b.classList.toggle('active', b.dataset.tab === t));
  document.querySelectorAll('section.panel').forEach(p => p.classList.toggle('active', p.id === 'panel-' + t));
  if (t === 'schema') loadSchema();
}
document.querySelectorAll('.tabs button').forEach(b => b.onclick = () => setTab(b.dataset.tab));

$('dbSelect').onchange = (e) => selectDb(e.target.value);
$('tableFilter').oninput = renderTableList;
$('searchInput').onkeydown = (e) => { if (e.key === 'Enter') { S.q = e.target.value.trim(); S.page = 1; loadRows(); } };
$('btnSearch').onclick = () => { S.q = $('searchInput').value.trim(); S.page = 1; loadRows(); };
$('btnClear').onclick = () => { $('searchInput').value = ''; S.q = ''; S.page = 1; S.sort = null; loadRows(); };
$('btnReload').onclick = () => { refreshTableCounts(); loadRows(); };
$('btnExport').onclick = () => {
  if (!S.table) return;
  location.href = '/api/export?' + qs({db: S.db, table: S.table, q: S.q, sort: S.sort, dir: S.dir});
};
$('sizeSel').onchange = (e) => { S.size = +e.target.value; S.page = 1; loadRows(); };
$('btnFirst').onclick = () => { S.page = 1; loadRows(); };
$('btnPrev').onclick = () => { if (S.page > 1) { S.page--; loadRows(); } };
$('btnNext').onclick = () => { S.page++; loadRows(); };
$('btnLast').onclick = () => { S.page = Math.max(1, Math.ceil(S.total / S.size)); loadRows(); };
$('btnRun').onclick = runSQL;
$('sqlInput').onkeydown = (e) => { if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); runSQL(); } };
$('drawerClose').onclick = () => $('drawer').classList.remove('open');
$('roToggle').onchange = async (e) => {
  try {
    const d = await api('/api/mode', {method:'POST', body: JSON.stringify({readonly: e.target.checked})});
    S.readonly = d.readonly; syncRO();
  } catch (err) { e.target.checked = !e.target.checked; alert(err.message); }
};
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') $('drawer').classList.remove('open');
});

function renderSamples() {
  const s = [
    ['表行数排行', `SELECT name, (SELECT COUNT(*) FROM pragma_table_info(name)) AS cols\nFROM sqlite_master WHERE type='table' ORDER BY name;`],
    ['质量面板', `SELECT * FROM v_quality_panel;`],
    ['随机 20 行', S.table ? `SELECT * FROM "${S.table}" ORDER BY RANDOM() LIMIT 20;` : 'SELECT 1;'],
    ['表清单', `SELECT type, name FROM sqlite_master WHERE type IN ('table','view') ORDER BY 1,2;`],
  ];
  $('samples').innerHTML = s.map(([k, v], i) => `<span class="chip" data-i="${i}">${esc(k)}</span>`).join('');
  $('samples').querySelectorAll('.chip').forEach(c => c.onclick = () => {
    $('sqlInput').value = s[+c.dataset.i][1];
    $('sqlInput').focus();
  });
}

boot().then(renderSamples).catch(e => {
  document.body.innerHTML = '<pre style="padding:20px;color:#b42318">' + esc(e.message) + '</pre>';
});
</script>
</body>
</html>
"""


# ---------------------------------------------------------------- http
class Handler(BaseHTTPRequestHandler):
    server_version = "SQLiteViewer/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    # ---- low level
    def _host_ok(self):
        host = (self.headers.get("Host") or "").split(":")[0].strip("[]").lower()
        return host in ("127.0.0.1", "localhost", "::1", "")

    def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False, default=str))

    def _err(self, msg, code=400):
        self._json({"error": str(msg)}, code)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception:
            return {}

    # ---- routing
    def do_GET(self):
        if not self._host_ok():
            return self._err("forbidden host", 403)
        u = urllib.parse.urlparse(self.path)
        p = u.path
        a = urllib.parse.parse_qs(u.query)
        g = lambda k, d=None: (a.get(k) or [d])[0]
        try:
            if p in ("/", "/index.html"):
                return self._send(200, INDEX_HTML, "text/html; charset=utf-8")

            if p == "/api/dbs":
                dbs = [{"name": x.name, "path": str(x),
                        "size": f"{x.stat().st_size/1048576:.1f} MB"} for x in STATE["dbs"]]
                cur = dbs[0]["path"] if dbs else None
                return self._json({"dbs": dbs, "current": cur, "readonly": STATE["readonly"],
                                   "root": str(STATE["root"])})

            if p == "/api/tables":
                db = resolve_db(g("db"))
                conn = connect(db)
                try:
                    return self._json({"tables": list_objects(conn), "readonly": STATE["readonly"]})
                finally:
                    conn.close()

            if p == "/api/rows":
                db = resolve_db(g("db"))
                table = g("table")
                if not table:
                    return self._err("缺少 table 参数")
                page = max(1, int(g("page", "1")))
                size = min(1000, max(1, int(g("size", "100"))))
                return self._json(fetch_rows(db, table, page, size, g("sort"), g("dir", "asc"), g("q", "")))

            if p == "/api/schema":
                db = resolve_db(g("db"))
                return self._json(table_schema(db, g("table")))

            if p == "/api/export":
                return self._export(g)

            return self._err("not found", 404)
        except (ValueError, sqlite3.Error) as e:
            return self._err(e)
        except Exception as e:  # noqa
            return self._err(f"{type(e).__name__}: {e}", 500)

    def do_POST(self):
        if not self._host_ok():
            return self._err("forbidden host", 403)
        u = urllib.parse.urlparse(self.path)
        try:
            if u.path == "/api/query":
                b = self._body()
                db = resolve_db(b.get("db"))
                return self._json(run_sql(db, b.get("sql", "")))
            if u.path == "/api/mode":
                b = self._body()
                with LOCK:
                    STATE["readonly"] = bool(b.get("readonly", True))
                return self._json({"readonly": STATE["readonly"]})
            return self._err("not found", 404)
        except (ValueError, sqlite3.Error) as e:
            return self._err(e)
        except Exception as e:  # noqa
            return self._err(f"{type(e).__name__}: {e}", 500)

    # ---- csv export
    def _export(self, g):
        db = resolve_db(g("db"))
        table = g("table")
        if not table:
            return self._err("缺少 table 参数")
        conn = connect(db)
        try:
            cols = [c["name"] for c in table_columns(conn, table)]
            where, params = like_clause(cols, g("q", ""))
            order = ""
            if g("sort") and g("sort") in cols:
                order = f" ORDER BY {q(g('sort'))} {'DESC' if g('dir','asc').lower()=='desc' else 'ASC'}"
            sql = f"SELECT * FROM {q(table)}{where}{order}"
            buf = io.StringIO()
            w = csv.writer(buf, lineterminator="\n")
            w.writerow(cols)
            n = 0
            for r in conn.execute(sql, params):
                w.writerow([("" if v is None else (bytes(v).hex() if isinstance(v, (bytes, bytearray, memoryview)) else v))
                            for v in r])
                n += 1
            data = ("\ufeff" + buf.getvalue()).encode("utf-8")
            fname = f"{table}.csv"
            return self._send(200, data, "text/csv; charset=utf-8",
                              {"Content-Disposition": f'attachment; filename="{fname}"'})
        finally:
            conn.close()


# ---------------------------------------------------------------- browser
def find_browser(name="auto"):
    """返回 (key, exe_path)。name='auto' 时按 Edge→Chrome→Brave→Firefox 顺序探测。"""
    order = BROWSER_ORDER if name in ("auto", "", None) else [name]
    for key in order:
        for cand in CHROMIUM.get(key, []) + OTHER.get(key, []):
            p = Path(os.path.expandvars(cand))
            if p.is_file():
                return key, str(p)
    # 兜底：PATH 里找
    for exe in ("msedge", "chrome", "brave", "firefox"):
        hit = shutil.which(exe)
        if hit:
            return exe.replace(".exe", ""), hit
    return None, None


def profile_dir():
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    p = Path(base) / "SQLiteViewer" / "browser-profile"
    p.mkdir(parents=True, exist_ok=True)
    return p


def open_browser(url, browser="auto", app=True, size="1480,940"):
    """用独立窗口(app 模式)或普通标签页打开 url，返回实际使用的浏览器名称。"""
    key, exe = find_browser(browser)
    if not exe:
        webbrowser.open(url)
        return "系统默认浏览器"

    prof = str(profile_dir())
    common = ["--no-first-run", "--no-default-browser-check",
              "--disable-features=Translate,MediaRouter", f"--window-size={size}"]
    if key in CHROMIUM:
        if app:
            args = [exe, f"--app={url}", f"--user-data-dir={prof}"] + common
        else:
            args = [exe, url, f"--user-data-dir={prof}"] + common
    else:  # firefox：没有 app 模式，开新窗口
        args = [exe, "-new-window", url]

    flags = 0
    if os.name == "nt":
        flags = 0x00000008  # DETACHED_PROCESS，父进程退出后浏览器不受影响
    try:
        subprocess.Popen(args, close_fds=True, creationflags=flags,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        webbrowser.open(url)
        return "系统默认浏览器"
    return f"{BROWSER_LABEL.get(key, key)}（{'独立窗口' if app and key in CHROMIUM else '标签页'}）"


def probe_existing(port, timeout=0.8):
    """探测端口上是否已有本工具的实例在跑。"""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/dbs", timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
            return data if "dbs" in data else None
    except Exception:
        return None


def default_root():
    here = Path(__file__).resolve().parent
    cand = here / "端侧词库" / "out"
    return cand if cand.is_dir() else here


def main():
    ap = argparse.ArgumentParser(description="本地 SQLite 浏览器")
    ap.add_argument("--db", help="要打开的 .db 文件")
    ap.add_argument("--dir", help="数据库所在目录（可切换目录内所有库）")
    ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--browser", default="auto",
                    choices=["auto", "edge", "chrome", "brave", "firefox"],
                    help="指定浏览器，默认自动探测")
    ap.add_argument("--tab", action="store_true", help="用普通标签页打开，而非独立窗口")
    ap.add_argument("--no-browser", action="store_true", help="只起服务，不打开浏览器")
    ap.add_argument("--force-new", action="store_true", help="忽略已运行的实例，强制新起一个")
    ap.add_argument("--write", action="store_true", help="启动即可写模式（默认只读）")
    args = ap.parse_args()

    # 已有实例 → 直接复用，只开窗口，避免端口漂移出多个服务
    if not args.force_new:
        ex = probe_existing(args.port)
        if ex:
            url = f"http://127.0.0.1:{args.port}/"
            print(f"检测到已运行的实例，直接复用: {url}")
            print(f"  数据库: {', '.join(d['name'] for d in ex.get('dbs', []))}")
            if not args.no_browser:
                who = open_browser(url, args.browser, not args.tab)
                print(f"  已在 {who} 中打开")
            return

    if args.db:
        p = Path(args.db).expanduser().resolve()
        if not p.exists():
            sys.exit(f"文件不存在: {p}")
        STATE["root"] = p.parent
        STATE["dbs"] = [p]
    else:
        root = Path(args.dir).expanduser().resolve() if args.dir else default_root()
        if not root.is_dir():
            sys.exit(f"目录不存在: {root}")
        STATE["root"] = root
        STATE["dbs"] = db_files(root)
    STATE["readonly"] = not args.write

    if not STATE["dbs"]:
        sys.exit(f"目录 {STATE['root']} 下没有 .db/.sqlite 文件")

    port = args.port
    for attempt in range(20):
        try:
            srv = ThreadingHTTPServer((args.host, port), Handler)
            break
        except OSError:
            port += 1
    else:
        sys.exit("找不到可用端口")

    url = f"http://127.0.0.1:{port}/"
    print("SQLite 浏览器已启动")
    print(f"  地址: {url}")
    print(f"  目录: {STATE['root']}")
    print(f"  数据库: {', '.join(p.name for p in STATE['dbs'])}")
    print(f"  模式: {'只读' if STATE['readonly'] else '可写'}")
    print("  Ctrl+C 停止")
    if not args.no_browser:
        threading.Timer(0.7, lambda: open_browser(url, args.browser, not args.tab)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
        srv.shutdown()



if __name__ == "__main__":
    main()
