import tkinter as tk
import random, os
from collections import deque
from PIL import Image, ImageTk

rows, cols = 11, 15
cell, wall, step_ms = 50, 5, 110
p_follow, p_wander = 0.57, 0.25
pad = 14
col_bg, col_wall, col_path = "#ffffff", "#000000", "#22c55e"

dirs = [("N", (-1, 0)), ("S", (1, 0)), ("W", (0, -1)), ("E", (0, 1))]
opp  = {"N": "S", "S": "N", "W": "E", "E": "W"}

grid = []
start, finish = (0, 0), (rows - 1, cols - 1)
root = cv = btn = None
running = False
stack, seen = [], set()
short_next, short_path = {}, []
bug_img = bug_id = None

def rm_bg(im, thr=245):
    if im.mode != "RGBA": im = im.convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if r >= thr and g >= thr and b >= thr:
                px[x, y] = (r, g, b, 0)
    return im

def load_bug():
    global bug_img
    f = next((n for n in ("roach.png","roach.jpg","roach.jpeg") if os.path.exists(n)), None)
    if not f: print("Положите рядом roach.png"); return
    im = Image.open(f)
    if im.mode != "RGBA": im = rm_bg(im)
    t = int(cell * 0.95)
    k = min(t / im.width, t / im.height)
    im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
    bug_img = ImageTk.PhotoImage(im)

def make_maze():
    global grid
    grid = [[{"N":1,"S":1,"W":1,"E":1,"v":0} for _ in range(cols)] for __ in range(rows)]
    r0, c0 = start
    grid[r0][c0]["v"] = 1
    st = [(r0, c0)]
    while st:
        r, c = st[-1]
        opts = [(d, r+dr, c+dc) for d,(dr,dc) in dirs
                if 0<=r+dr<rows and 0<=c+dc<cols and not grid[r+dr][c+dc]["v"]]
        if opts:
            d, nr, nc = random.choice(opts)
            grid[r][c][d] = 0
            grid[nr][nc][opp[d]] = 0
            grid[nr][nc]["v"] = 1
            st.append((nr, nc))
        else: st.pop()
    grid[start[0]][start[1]]["W"] = 0
    grid[finish[0]][finish[1]]["E"] = 0

def bfs():
    sr, sc = start
    fr, fc = finish
    q = deque([(sr, sc)])
    parent = {(sr, sc): None}
    while q:
        r, c = q.popleft()
        if (r, c) == (fr, fc): break
        for d, (dr, dc) in dirs:
            if not grid[r][c][d]:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in parent:
                    parent[(nr, nc)] = (r, c)
                    q.append((nr, nc))
    path, cur = [], (fr, fc)
    while cur is not None:
        path.append(cur)
        cur = parent.get(cur)
    path.reverse()
    return path

def draw_maze():
    cv.delete("all")
    for r in range(rows):
        for c in range(cols):
            x, y = pad + c*cell, pad + r*cell
            ce = grid[r][c]
            if ce["N"]: cv.create_line(x, y, x+cell, y, fill=col_wall, width=wall)
            if ce["W"]: cv.create_line(x, y, x, y+cell, fill=col_wall, width=wall)
            if r==rows-1 and ce["S"]: cv.create_line(x, y+cell, x+cell, y+cell, fill=col_wall, width=wall)
            if c==cols-1 and ce["E"]: cv.create_line(x+cell, y, x+cell, y+cell, fill=col_wall, width=wall)

def center(r, c):
    return pad + c*cell + cell//2, pad + r*cell + cell//2

def draw_path():
    a = cell // 3
    for r, c in short_path:
        x, y = center(r, c)
        cv.create_rectangle(x-a//2, y-a//2, x+a//2, y+a//2, fill=col_path, outline="")

def put_bug(r, c):
    global bug_id
    if bug_img is None: return
    x, y = center(r, c)
    if bug_id is None: bug_id = cv.create_image(x, y, image=bug_img)
    else: cv.coords(bug_id, x, y)
    cv.tag_raise(bug_id)

def step():
    global running, stack
    if not running: return
    r, c = stack[-1]
    if (r, c) == finish:
        running = False; btn.config(text="Старт"); draw_path(); return
    opts = []
    for d,(dr,dc) in dirs:
        if not grid[r][c][d]:
            nr, nc = r+dr, c+dc
            if 0<=nr<rows and 0<=nc<cols and (nr, nc) not in seen:
                opts.append((nr, nc))
    nxt = short_next.get((r, c))
    use_best = (nxt in opts) and (random.random()<p_follow) and (random.random()>p_wander)
    if use_best: choice = nxt
    elif opts: choice = random.choice(opts)
    else:
        stack.pop()
        if stack: put_bug(*stack[-1])
        root.after(step_ms, step); return
    stack.append(choice); seen.add(choice)
    put_bug(*choice); root.after(step_ms, step)

def new_maze():
    global short_path, short_next, stack, seen, bug_id, running
    make_maze(); draw_maze()
    short_path = bfs()
    short_next = {short_path[i]: short_path[i+1] for i in range(len(short_path)-1)}
    stack = [start]; seen = {start}; bug_id = None
    put_bug(*start); running = False; btn.config(text="Старт")

def toggle():
    global running
    running = not running
    btn.config(text="Пауза" if running else "Старт")
    if running: step()

root = tk.Tk(); root.title("Лабиринт")
cv = tk.Canvas(root, width=pad*2+cols*cell, height=pad*2+rows*cell, bg=col_bg, highlightthickness=0)
cv.pack()
p = tk.Frame(root); p.pack(fill="x")
tk.Button(p, text="Новый", command=new_maze).pack(side="left", padx=4, pady=4)
btn = tk.Button(p, text="Старт", command=toggle); btn.pack(side="left", padx=4, pady=4)
load_bug(); new_maze(); root.mainloop()
