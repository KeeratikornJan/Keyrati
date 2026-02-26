"""
AutoKey Pro v3.0
- ใช้ pynput ทั้งหมด ไม่ต้องรัน Admin
- Auto press, Record, Playback, Hotkeys, Slider interval, Presets
"""
import time
import threading
import json
import os
import tkinter as tk
from tkinter import messagebox

from pynput.keyboard import Controller, Listener, Key, KeyCode

kb = Controller()

running   = False
recording = False
playing   = False
recorded_events = []

_listener        = None
_hotkey_listener = None

# ── Key helpers ────────────────────────────────────
_SPECIAL = {
    "space": Key.space, "enter": Key.enter, "tab": Key.tab,
    "backspace": Key.backspace, "delete": Key.delete,
    "escape": Key.esc, "esc": Key.esc,
    "shift": Key.shift, "ctrl": Key.ctrl, "alt": Key.alt,
    "up": Key.up, "down": Key.down, "left": Key.left, "right": Key.right,
    "home": Key.home, "end": Key.end,
    "page_up": Key.page_up, "page_down": Key.page_down,
    "insert": Key.insert,
    "f1":Key.f1,"f2":Key.f2,"f3":Key.f3,"f4":Key.f4,
    "f5":Key.f5,"f6":Key.f6,"f7":Key.f7,"f8":Key.f8,
    "f9":Key.f9,"f10":Key.f10,"f11":Key.f11,"f12":Key.f12,
}

def str_to_key(s):
    s = s.strip().lower()
    if s in _SPECIAL:
        return _SPECIAL[s]
    if len(s) == 1:
        return KeyCode.from_char(s)
    return None

def key_to_str(key):
    try:
        c = key.char
        return c if c else str(key).replace("Key.", "")
    except AttributeError:
        return str(key).replace("Key.", "")

# ===================================================
# Auto Press
# ===================================================
def auto_press():
    global running
    while running:
        try:
            keys = entry_keys.get().split(',')
            interval = float(entry_interval.get())
            for k in keys:
                k = k.strip()
                if not k:
                    continue
                key_obj = str_to_key(k)
                if key_obj:
                    kb.press(key_obj)
                    kb.release(key_obj)
                else:
                    root.after(0, lambda k=k: set_status(f"⚠ Unknown key: {k}", RED))
            time.sleep(max(0.01, interval))
        except Exception as e:
            root.after(0, lambda e=e: set_status(f"⚠ {e}", RED))
            running = False
            root.after(0, update_btn_states)

def start_auto():
    global running
    if not running:
        running = True
        threading.Thread(target=auto_press, daemon=True).start()
        set_status("▶  RUNNING", GREEN)
        update_btn_states()

def stop_auto():
    global running, playing
    running = False
    playing = False
    set_status("■  STOPPED", RED)
    update_btn_states()

# ===================================================
# Record
# ===================================================
def record():
    global recording, recorded_events, _listener
    recorded_events = []
    recording = True
    set_status("●  RECORDING", "#f43f5e")
    update_btn_states()

    def on_press(key):
        if recording:
            recorded_events.append((key_to_str(key), "down", time.time()))

    def on_release(key):
        if recording:
            recorded_events.append((key_to_str(key), "up", time.time()))

    _listener = Listener(on_press=on_press, on_release=on_release)
    _listener.start()

def stop_record():
    global recording, _listener
    recording = False
    if _listener:
        _listener.stop()
        _listener = None
    count = sum(1 for _, t, _ in recorded_events if t == "down")
    set_status(f"✔  RECORDED  ({count} keystrokes)", CYAN)
    update_btn_states()
    apply_hotkeys_silent()

def toggle_record():
    if not recording:
        record()
    else:
        stop_record()

# ===================================================
# Playback
# ===================================================
def play():
    global playing
    if not recorded_events:
        messagebox.showwarning("Warning", "No recorded data.\nPlease record first.")
        return
    loop = loop_var.get()
    playing = True
    update_btn_states()

    def playback_loop():
        global playing
        iteration = 0
        while playing:
            iteration += 1
            lt = f" (Loop #{iteration})" if loop else ""
            root.after(0, lambda lt=lt: set_status(f"▶  PLAYING{lt}", ORANGE))
            start_time = recorded_events[0][2]
            for key_str, event_type, ts in recorded_events:
                if not playing:
                    break
                delay = ts - start_time
                time.sleep(max(0, delay))
                key_obj = str_to_key(key_str)
                if key_obj:
                    try:
                        kb.press(key_obj) if event_type == "down" else kb.release(key_obj)
                    except Exception:
                        pass
                start_time = ts
            if not loop:
                break
        playing = False
        root.after(0, lambda: set_status("✔  PLAYBACK DONE", CYAN))
        root.after(0, update_btn_states)

    threading.Thread(target=playback_loop, daemon=True).start()

# ===================================================
# Hotkeys  (pynput — ไม่ต้องการ admin)
# ===================================================
_registered_hotkeys = {}
_pressed_keys = set()

def _parse_hotkey(hk_str):
    parts = [p.strip().lower() for p in hk_str.split('+')]
    keys = set()
    for p in parts:
        k = str_to_key(p)
        if k:
            keys.add(k)
    return frozenset(keys)

def _hk_press(key):
    _pressed_keys.add(key)
    cur = frozenset(_pressed_keys)
    for combo, cb in _registered_hotkeys.items():
        if combo and combo.issubset(cur):
            root.after(0, cb)

def _hk_release(key):
    _pressed_keys.discard(key)

def apply_hotkeys_silent():
    global _hotkey_listener, _registered_hotkeys, _pressed_keys
    _registered_hotkeys = {}
    _pressed_keys = set()

    for widget, cb in [
        (entry_start_hotkey,  start_auto),
        (entry_stop_hotkey,   stop_auto),
        (entry_record_hotkey, toggle_record),
        (entry_play_hotkey,   play),
    ]:
        combo = _parse_hotkey(widget.get())
        if combo:
            _registered_hotkeys[combo] = cb

    if _hotkey_listener:
        try:
            _hotkey_listener.stop()
        except Exception:
            pass

    _hotkey_listener = Listener(on_press=_hk_press, on_release=_hk_release)
    _hotkey_listener.daemon = True
    _hotkey_listener.start()

def apply_hotkeys():
    apply_hotkeys_silent()
    messagebox.showinfo("Hotkeys Applied",
        f"Start : {entry_start_hotkey.get()}\n"
        f"Stop  : {entry_stop_hotkey.get()}\n"
        f"Record: {entry_record_hotkey.get()}\n"
        f"Play  : {entry_play_hotkey.get()}\n\n"
        "รองรับ combo เช่น ctrl+f6")

# ===================================================
# Save / Load Preset
# ===================================================
PRESET_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ak_preset.json")

def save_preset():
    data = {
        "keys": entry_keys.get(), "interval": entry_interval.get(),
        "start_hk": entry_start_hotkey.get(), "stop_hk": entry_stop_hotkey.get(),
        "record_hk": entry_record_hotkey.get(), "play_hk": entry_play_hotkey.get(),
        "loop": loop_var.get(),
    }
    with open(PRESET_FILE, "w") as f:
        json.dump(data, f)
    set_status("✔  PRESET SAVED", CYAN)

def load_preset():
    if not os.path.exists(PRESET_FILE):
        messagebox.showinfo("Load Preset", "No preset file found.")
        return
    with open(PRESET_FILE) as f:
        data = json.load(f)
    def se(w, v): w.delete(0, tk.END); w.insert(0, v)
    se(entry_keys,           data.get("keys",      "a"))
    se(entry_interval,       data.get("interval",  "1.0"))
    se(entry_start_hotkey,   data.get("start_hk",  "f6"))
    se(entry_stop_hotkey,    data.get("stop_hk",   "f7"))
    se(entry_record_hotkey,  data.get("record_hk", "f8"))
    se(entry_play_hotkey,    data.get("play_hk",   "f9"))
    loop_var.set(data.get("loop", False))
    on_entry_change()
    set_status("✔  PRESET LOADED", CYAN)

# ===================================================
# UI Theme
# ===================================================
BG      = "#0d0d0f"
BG2     = "#16161a"
BG3     = "#1c1c22"
BORDER  = "#2a2a35"
ACCENT  = "#7c3aed"
ACCENT2 = "#a855f7"
GREEN   = "#22c55e"
RED     = "#ef4444"
ORANGE  = "#f97316"
BLUE    = "#3b82f6"
CYAN    = "#06b6d4"
TEXT    = "#f1f5f9"
TEXT_DIM= "#64748b"
F_MAIN  = ("Consolas", 10)
F_BOLD  = ("Consolas", 10, "bold")
F_SM    = ("Consolas", 9)

def set_status(text, color=TEXT):
    status_var.set(text)
    status_label.configure(fg=color)

def update_btn_states():
    btn_start.configure( state="disabled" if running  else "normal", bg=BG3 if running  else GREEN)
    btn_stop.configure(  bg=RED  if (running or playing) else BG3)
    btn_record.configure(text="■  Stop Rec" if recording else "●  Record",
                         bg="#f43f5e" if recording else BLUE)
    btn_play.configure(  state="disabled" if playing else "normal", bg=BG3 if playing else ORANGE)

def mk_entry(parent, default=""):
    e = tk.Entry(parent, bg=BG3, fg=TEXT, insertbackground=ACCENT2,
                 relief="flat", font=F_MAIN,
                 highlightthickness=1, highlightbackground=BORDER,
                 highlightcolor=ACCENT2)
    e.insert(0, default)
    return e

def mk_label(parent, text, color=TEXT_DIM):
    return tk.Label(parent, text=text, bg=BG, fg=color, font=F_SM, anchor="w")

def mk_btn(parent, text, cmd, bg):
    return tk.Button(parent, text=text, command=cmd, bg=bg, fg=TEXT,
                     activebackground=bg, activeforeground=TEXT,
                     relief="flat", font=F_BOLD, padx=10, pady=7,
                     cursor="hand2", bd=0)

def mk_section(parent, title):
    frame = tk.Frame(parent, bg=BG)
    tk.Label(frame, text=title, bg=BG, fg=ACCENT2,
             font=("Consolas", 9, "bold")).pack(anchor="w", pady=(8, 2))
    tk.Frame(frame, bg=BORDER, height=1).pack(fill="x", pady=(0, 6))
    return frame

# ===================================================
# Build UI
# ===================================================
root = tk.Tk()
root.title("AutoKey Pro")
root.geometry("460x760")
root.configure(bg=BG)
root.resizable(False, False)
loop_var = tk.BooleanVar()

# Header
header = tk.Frame(root, bg=BG2)
header.pack(fill="x")
tk.Label(header, text="AUTO",    bg=BG2, fg=ACCENT2, font=("Consolas", 22, "bold")).pack(side="left", padx=(16,0), pady=12)
tk.Label(header, text="KEY PRO", bg=BG2, fg=TEXT,    font=("Consolas", 22, "bold")).pack(side="left", pady=12)
tk.Label(header, text="v3.0",    bg=BG2, fg=TEXT_DIM, font=F_SM).pack(side="left", padx=(6,0), pady=16)
tk.Label(header, text="● no admin", bg=BG2, fg=GREEN, font=F_SM).pack(side="left", padx=(10,0), pady=16)

pulse_canvas = tk.Canvas(header, width=10, height=10, bg=BG2, highlightthickness=0)
pulse_canvas.pack(side="right", padx=16, pady=16)
pulse_dot = pulse_canvas.create_oval(1, 1, 9, 9, fill=TEXT_DIM, outline="")

def pulse_anim(on=True):
    color = GREEN if running else ("#f43f5e" if recording else TEXT_DIM)
    pulse_canvas.itemconfigure(pulse_dot, fill=color if on else BG2)
    root.after(500, lambda: pulse_anim(not on))
pulse_anim()

body = tk.Frame(root, bg=BG, padx=16)
body.pack(fill="both", expand=True)

# ── AUTO PRESS ─────────────────────────────────────
sec1 = mk_section(body, "AUTO PRESS")
sec1.pack(fill="x")

row1 = tk.Frame(sec1, bg=BG)
row1.pack(fill="x")

c1 = tk.Frame(row1, bg=BG)
c1.pack(side="left", fill="x", expand=True, padx=(0, 6))
mk_label(c1, "Keys  (คั่นด้วย ,  เช่น  a, space, f1)").pack(anchor="w")
entry_keys = mk_entry(c1, "a, space")
entry_keys.pack(fill="x", ipady=5)

c2 = tk.Frame(row1, bg=BG, width=120)
c2.pack(side="right")
c2.pack_propagate(False)
mk_label(c2, "Interval (sec)").pack(anchor="w")
entry_interval = mk_entry(c2, "1.0")
entry_interval.pack(fill="x", ipady=5)

slider_frame = tk.Frame(sec1, bg=BG)
slider_frame.pack(fill="x", pady=(6, 0))

interval_ms_var = tk.StringVar(value="= 1000 ms")
tk.Label(slider_frame, textvariable=interval_ms_var,
         bg=BG, fg=ACCENT2, font=F_SM, anchor="w").pack(anchor="w")

def on_slider(val):
    v = float(val)
    v = round(v, 3 if v < 0.1 else 2 if v < 1 else 1)
    entry_interval.delete(0, tk.END)
    entry_interval.insert(0, str(v))
    interval_ms_var.set(f"= {int(v * 1000)} ms")

interval_slider = tk.Scale(
    slider_frame, from_=0.05, to=10.0, resolution=0.05,
    orient="horizontal", command=on_slider,
    bg=BG, fg=TEXT_DIM, troughcolor=BG3,
    highlightthickness=0, sliderrelief="flat",
    activebackground=ACCENT2, bd=0, length=420)
interval_slider.set(1.0)
interval_slider.pack(fill="x")

def on_entry_change(*_):
    try:
        v = max(0.05, min(10.0, float(entry_interval.get())))
        interval_slider.set(v)
        interval_ms_var.set(f"= {int(v * 1000)} ms")
    except Exception:
        pass

entry_interval.bind("<KeyRelease>", on_entry_change)

preset_row = tk.Frame(sec1, bg=BG)
preset_row.pack(fill="x", pady=(4, 0))
mk_label(preset_row, "Preset:").pack(side="left")
for p in [0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0]:
    lbl = f"{int(p*1000)}ms" if p < 1 else f"{p}s"
    def _cb(val=p, ms=int(p*1000)):
        entry_interval.delete(0, tk.END)
        entry_interval.insert(0, str(val))
        interval_slider.set(val)
        interval_ms_var.set(f"= {ms} ms")
    tk.Button(preset_row, text=lbl, command=_cb,
              bg=BG3, fg=ACCENT2, relief="flat", font=F_SM,
              padx=5, pady=2, cursor="hand2",
              activebackground=ACCENT, activeforeground=TEXT
              ).pack(side="left", padx=2)

# ── CONTROLS ───────────────────────────────────────
sec2 = mk_section(body, "CONTROLS")
sec2.pack(fill="x")

btn_row = tk.Frame(sec2, bg=BG)
btn_row.pack(fill="x")
for i in range(4):
    btn_row.columnconfigure(i, weight=1)

btn_start  = mk_btn(btn_row, "▶  Start",  start_auto,    GREEN)
btn_stop   = mk_btn(btn_row, "■  Stop",   stop_auto,     BG3)
btn_record = mk_btn(btn_row, "●  Record", toggle_record, BLUE)
btn_play   = mk_btn(btn_row, "▷  Play",   play,          ORANGE)

btn_start .grid(row=0, column=0, padx=3, pady=2, sticky="ew")
btn_stop  .grid(row=0, column=1, padx=3, pady=2, sticky="ew")
btn_record.grid(row=0, column=2, padx=3, pady=2, sticky="ew")
btn_play  .grid(row=0, column=3, padx=3, pady=2, sticky="ew")

tk.Checkbutton(
    sec2, text="⟳  Loop Playback", variable=loop_var,
    bg=BG, fg=ACCENT2, selectcolor=BG3,
    activebackground=BG, activeforeground=ACCENT2,
    font=F_SM, cursor="hand2"
).pack(anchor="w", pady=4)

# ── HOTKEYS ────────────────────────────────────────
sec3 = mk_section(body, "HOTKEYS  (รองรับ combo เช่น ctrl+f6)")
sec3.pack(fill="x")

hk_frame = tk.Frame(sec3, bg=BG)
hk_frame.pack(fill="x")
hk_frame.columnconfigure(0, weight=1)
hk_frame.columnconfigure(1, weight=1)

hk_entries = {}
for idx, (name, default) in enumerate([("Start","f6"),("Stop","f7"),("Record","f8"),("Play","f9")]):
    col = idx % 2
    row = idx // 2
    lf = tk.Frame(hk_frame, bg=BG)
    lf.grid(row=row, column=col, padx=(0 if col==0 else 8, 0), pady=2, sticky="ew")
    mk_label(lf, f"Hotkey · {name}").pack(anchor="w")
    e = mk_entry(lf, default)
    e.pack(fill="x", ipady=4)
    hk_entries[name] = e

entry_start_hotkey  = hk_entries["Start"]
entry_stop_hotkey   = hk_entries["Stop"]
entry_record_hotkey = hk_entries["Record"]
entry_play_hotkey   = hk_entries["Play"]

btn_row2 = tk.Frame(body, bg=BG)
btn_row2.pack(fill="x", pady=(6, 0))
for i in range(3):
    btn_row2.columnconfigure(i, weight=1)

mk_btn(btn_row2, "⚙  Apply Hotkeys", apply_hotkeys, ACCENT).grid(row=0, column=0, padx=3, sticky="ew", ipady=4)
mk_btn(btn_row2, "💾  Save Preset",  save_preset,   BG3  ).grid(row=0, column=1, padx=3, sticky="ew", ipady=4)
mk_btn(btn_row2, "📂  Load Preset",  load_preset,   BG3  ).grid(row=0, column=2, padx=3, sticky="ew", ipady=4)

# Status Bar
status_frame = tk.Frame(root, bg=BG2)
status_frame.pack(fill="x", side="bottom")
tk.Frame(status_frame, bg=BORDER, height=1).pack(fill="x")
status_var = tk.StringVar(value="○  IDLE")
status_label = tk.Label(status_frame, textvariable=status_var,
                        bg=BG2, fg=TEXT_DIM,
                        font=("Consolas", 10, "bold"), anchor="w", padx=16, pady=8)
status_label.pack(fill="x")

# ===================================================
# Init
# ===================================================
update_btn_states()
apply_hotkeys_silent()
root.mainloop()
