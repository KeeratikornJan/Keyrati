import time
import threading
import keyboard
from pynput.keyboard import Controller
import tkinter as tk
from tkinter import messagebox, ttk
import json
import os

kb = Controller()

running = False
recording = False
recorded_events = []
playing = False

# ===================================================
# Colors & Fonts
# ===================================================
BG        = "#0d0d0f"
BG2       = "#16161a"
BG3       = "#1c1c22"
BORDER    = "#2a2a35"
ACCENT    = "#7c3aed"
ACCENT2   = "#a855f7"
GREEN     = "#22c55e"
RED       = "#ef4444"
ORANGE    = "#f97316"
BLUE      = "#3b82f6"
CYAN      = "#06b6d4"
TEXT      = "#f1f5f9"
TEXT_DIM  = "#64748b"
FONT_MAIN = ("Consolas", 10)
FONT_BOLD = ("Consolas", 10, "bold")
FONT_BIG  = ("Consolas", 16, "bold")
FONT_SM   = ("Consolas", 9)

# ===================================================
# Main Logic
# ===================================================
def auto_press():
    global running
    while running:
        try:
            keys = entry_keys.get().split(',')
            interval = float(entry_interval.get())
            for k in keys:
                k = k.strip()
                if k:
                    kb.press(k)
                    kb.release(k)
            time.sleep(interval)
        except Exception as e:
            status_var.set(f"⚠ Error: {e}")
            running = False
            update_btn_states()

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

# ---------- Record ----------
def record():
    global recording, recorded_events
    recorded_events = []
    recording = True
    set_status("●  RECORDING", "#f43f5e")
    update_btn_states()

    def on_event(e):
        if recording:
            recorded_events.append((e.name, e.event_type, time.time()))

    keyboard.hook(on_event)

def stop_record():
    global recording
    recording = False
    keyboard.unhook_all()
    apply_hotkeys_silent()
    count = sum(1 for _, t, _ in recorded_events if t == 'down')
    set_status(f"✔  RECORDED  ({count} keystrokes)", CYAN)
    update_btn_states()

def toggle_record():
    if not recording:
        record()
    else:
        stop_record()

# ---------- Playback ----------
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
            loop_text = f" (Loop #{iteration})" if loop else ""
            set_status(f"▶  PLAYING{loop_text}", ORANGE)
            start_time = recorded_events[0][2]
            for key, event_type, t in recorded_events:
                if not playing:
                    break
                delay = t - start_time
                time.sleep(max(0, delay))
                try:
                    if event_type == 'down':
                        kb.press(key)
                    else:
                        kb.release(key)
                except:
                    pass
                start_time = t
            if not loop:
                break
        playing = False
        set_status("✔  PLAYBACK DONE", CYAN)
        update_btn_states()

    threading.Thread(target=playback_loop, daemon=True).start()

# ---------- Hotkeys ----------
hotkey_refs = []

def apply_hotkeys_silent():
    global hotkey_refs
    try:
        for ref in hotkey_refs:
            try:
                keyboard.remove_hotkey(ref)
            except:
                pass
        hotkey_refs.clear()
        hotkey_refs.append(keyboard.add_hotkey(entry_start_hotkey.get(), start_auto))
        hotkey_refs.append(keyboard.add_hotkey(entry_stop_hotkey.get(), stop_auto))
        hotkey_refs.append(keyboard.add_hotkey(entry_record_hotkey.get(), toggle_record))
        hotkey_refs.append(keyboard.add_hotkey(entry_play_hotkey.get(), play))
    except:
        pass

def apply_hotkeys():
    apply_hotkeys_silent()
    messagebox.showinfo("Hotkeys Applied", 
        f"Start : {entry_start_hotkey.get()}\n"
        f"Stop  : {entry_stop_hotkey.get()}\n"
        f"Record: {entry_record_hotkey.get()}\n"
        f"Play  : {entry_play_hotkey.get()}")

# ---------- Save / Load Preset ----------
PRESET_FILE = "ak_preset.json"

def save_preset():
    data = {
        "keys": entry_keys.get(),
        "interval": entry_interval.get(),
        "start_hk": entry_start_hotkey.get(),
        "stop_hk": entry_stop_hotkey.get(),
        "record_hk": entry_record_hotkey.get(),
        "play_hk": entry_play_hotkey.get(),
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
    entry_keys.delete(0, tk.END); entry_keys.insert(0, data.get("keys", "a"))
    entry_interval.delete(0, tk.END); entry_interval.insert(0, data.get("interval", "1"))
    entry_start_hotkey.delete(0, tk.END); entry_start_hotkey.insert(0, data.get("start_hk", "f6"))
    entry_stop_hotkey.delete(0, tk.END); entry_stop_hotkey.insert(0, data.get("stop_hk", "f7"))
    entry_record_hotkey.delete(0, tk.END); entry_record_hotkey.insert(0, data.get("record_hk", "f8"))
    entry_play_hotkey.delete(0, tk.END); entry_play_hotkey.insert(0, data.get("play_hk", "f9"))
    loop_var.set(data.get("loop", False))
    set_status("✔  PRESET LOADED", CYAN)

# ===================================================
# UI Helpers
# ===================================================
def set_status(text, color=TEXT):
    status_var.set(text)
    status_label.configure(fg=color)

def update_btn_states():
    if running:
        btn_start.configure(state="disabled", bg=BG3)
        btn_stop.configure(state="normal", bg=RED)
    else:
        btn_start.configure(state="normal", bg=GREEN)
        btn_stop.configure(state="normal", bg=BG3)

    if recording:
        btn_record.configure(text="■  Stop Rec", bg="#f43f5e")
    else:
        btn_record.configure(text="●  Record", bg=BLUE)

    if playing:
        btn_play.configure(state="disabled", bg=BG3)
    else:
        btn_play.configure(state="normal", bg=ORANGE)

def mk_entry(parent, default=""):
    e = tk.Entry(parent, bg=BG3, fg=TEXT, insertbackground=ACCENT2,
                 relief="flat", font=FONT_MAIN,
                 highlightthickness=1, highlightbackground=BORDER,
                 highlightcolor=ACCENT2)
    e.insert(0, default)
    return e

def mk_label(parent, text, color=TEXT_DIM):
    return tk.Label(parent, text=text, bg=BG, fg=color, font=FONT_SM, anchor="w")

def mk_btn(parent, text, cmd, bg):
    return tk.Button(parent, text=text, command=cmd, bg=bg, fg=TEXT,
                     activebackground=bg, activeforeground=TEXT,
                     relief="flat", font=FONT_BOLD, padx=10, pady=7,
                     cursor="hand2", bd=0)

def mk_section(parent, title):
    frame = tk.Frame(parent, bg=BG)
    tk.Label(frame, text=title, bg=BG, fg=ACCENT2,
             font=("Consolas", 9, "bold")).pack(anchor="w", pady=(8, 2))
    sep = tk.Frame(frame, bg=BORDER, height=1)
    sep.pack(fill="x", pady=(0, 6))
    return frame

# ===================================================
# Build UI
# ===================================================
root = tk.Tk()
root.title("AutoKey Pro")
root.geometry("460x740")
root.configure(bg=BG)
root.resizable(False, False)
loop_var = tk.BooleanVar()

# ---- Header ----
header = tk.Frame(root, bg=BG2, pady=0)
header.pack(fill="x")
tk.Label(header, text="AUTO", bg=BG2, fg=ACCENT2,
         font=("Consolas", 22, "bold")).pack(side="left", padx=(16, 0), pady=12)
tk.Label(header, text="KEY PRO", bg=BG2, fg=TEXT,
         font=("Consolas", 22, "bold")).pack(side="left", pady=12)
tk.Label(header, text="v2.0", bg=BG2, fg=TEXT_DIM,
         font=FONT_SM).pack(side="left", padx=(6, 0), pady=16)

# Pulse indicator
pulse_canvas = tk.Canvas(header, width=10, height=10, bg=BG2, highlightthickness=0)
pulse_canvas.pack(side="right", padx=16, pady=16)
pulse_dot = pulse_canvas.create_oval(1, 1, 9, 9, fill=TEXT_DIM, outline="")

def pulse_anim(on=True):
    color = GREEN if running else (RED if recording else TEXT_DIM)
    pulse_canvas.itemconfigure(pulse_dot, fill=color if on else BG2)
    root.after(500, lambda: pulse_anim(not on))

pulse_anim()

# ---- Scrollable body ----
body = tk.Frame(root, bg=BG, padx=16)
body.pack(fill="both", expand=True)

# ---- Auto Press Section ----
sec1 = mk_section(body, "AUTO PRESS")
sec1.pack(fill="x")

row1 = tk.Frame(sec1, bg=BG)
row1.pack(fill="x")
c1 = tk.Frame(row1, bg=BG)
c1.pack(side="left", fill="x", expand=True, padx=(0, 6))
mk_label(c1, "Keys (comma separated)").pack(anchor="w")
entry_keys = mk_entry(c1, "a, space")
entry_keys.pack(fill="x", ipady=5)

c2 = tk.Frame(row1, bg=BG, width=120)
c2.pack(side="right")
c2.pack_propagate(False)
mk_label(c2, "Interval (sec)").pack(anchor="w")
entry_interval = mk_entry(c2, "1.0")
entry_interval.pack(fill="x", ipady=5)

# ---- Interval Slider & Presets ----
slider_frame = tk.Frame(sec1, bg=BG)
slider_frame.pack(fill="x", pady=(6, 0))

interval_ms_var = tk.StringVar(value="= 1000 ms")
ms_label = tk.Label(slider_frame, textvariable=interval_ms_var,
                    bg=BG, fg=ACCENT2, font=FONT_SM, anchor="w")
ms_label.pack(anchor="w")

def on_slider(val):
    v = float(val)
    # round nicely
    if v < 0.1:
        v = round(v, 3)
    elif v < 1:
        v = round(v, 2)
    else:
        v = round(v, 1)
    entry_interval.delete(0, tk.END)
    entry_interval.insert(0, str(v))
    ms = int(v * 1000)
    interval_ms_var.set(f"= {ms} ms")

interval_slider = tk.Scale(
    slider_frame, from_=0.05, to=10.0, resolution=0.05,
    orient="horizontal", command=on_slider,
    bg=BG, fg=TEXT_DIM, troughcolor=BG3,
    highlightthickness=0, sliderrelief="flat",
    activebackground=ACCENT2, bd=0, length=420
)
interval_slider.set(1.0)
interval_slider.pack(fill="x")

def on_entry_change(*_):
    try:
        v = float(entry_interval.get())
        v = max(0.05, min(10.0, v))
        interval_slider.set(v)
        ms = int(v * 1000)
        interval_ms_var.set(f"= {ms} ms")
    except:
        pass

entry_interval.bind("<KeyRelease>", on_entry_change)

# Preset buttons
preset_row = tk.Frame(sec1, bg=BG)
preset_row.pack(fill="x", pady=(4, 0))
mk_label(preset_row, "Quick Preset:").pack(side="left")
for p in [0.1, 0.25, 0.5, 1.0, 2.0, 5.0]:
    label_txt = f"{int(p*1000)}ms" if p < 1 else f"{p}s"
    def make_preset(val=p, txt=label_txt):
        def fn():
            entry_interval.delete(0, tk.END)
            entry_interval.insert(0, str(val))
            interval_slider.set(val)
            interval_ms_var.set(f"= {int(val*1000)} ms")
        return fn
    tk.Button(preset_row, text=label_txt, command=make_preset(),
              bg=BG3, fg=ACCENT2, relief="flat", font=FONT_SM,
              padx=6, pady=2, cursor="hand2",
              activebackground=ACCENT, activeforeground=TEXT
              ).pack(side="left", padx=2)

# ---- Control Buttons ----
sec2 = mk_section(body, "CONTROLS")
sec2.pack(fill="x")

btn_row = tk.Frame(sec2, bg=BG)
btn_row.pack(fill="x")
for i in range(4):
    btn_row.columnconfigure(i, weight=1)

btn_start  = mk_btn(btn_row, "▶  Start",       start_auto,     GREEN)
btn_stop   = mk_btn(btn_row, "■  Stop",        stop_auto,      BG3)
btn_record = mk_btn(btn_row, "●  Record",      toggle_record,  BLUE)
btn_play   = mk_btn(btn_row, "▷  Play",        play,           ORANGE)

btn_start .grid(row=0, column=0, padx=3, pady=2, sticky="ew")
btn_stop  .grid(row=0, column=1, padx=3, pady=2, sticky="ew")
btn_record.grid(row=0, column=2, padx=3, pady=2, sticky="ew")
btn_play  .grid(row=0, column=3, padx=3, pady=2, sticky="ew")

# Loop
loop_check = tk.Checkbutton(
    sec2, text="⟳  Loop Playback", variable=loop_var,
    bg=BG, fg=ACCENT2, selectcolor=BG3,
    activebackground=BG, activeforeground=ACCENT2,
    font=FONT_SM, cursor="hand2"
)
loop_check.pack(anchor="w", pady=4)

# ---- Hotkeys Section ----
sec3 = mk_section(body, "HOTKEYS")
sec3.pack(fill="x")

hk_frame = tk.Frame(sec3, bg=BG)
hk_frame.pack(fill="x")
for i in range(2):
    hk_frame.columnconfigure(i * 2, weight=1)
    hk_frame.columnconfigure(i * 2 + 1, weight=1)

hotkey_defs = [
    ("Start",  "f6"),
    ("Stop",   "f7"),
    ("Record", "f8"),
    ("Play",   "f9"),
]
hk_entries = {}
for idx, (name, default) in enumerate(hotkey_defs):
    col = (idx % 2) * 2
    row = idx // 2
    lf = tk.Frame(hk_frame, bg=BG)
    lf.grid(row=row, column=col, columnspan=2 if col == 0 else 2,
            padx=(0 if col == 0 else 8, 0), pady=2, sticky="ew")
    mk_label(lf, f"Hotkey · {name}").pack(anchor="w")
    e = mk_entry(lf, default)
    e.pack(fill="x", ipady=4)
    hk_entries[name] = e

entry_start_hotkey  = hk_entries["Start"]
entry_stop_hotkey   = hk_entries["Stop"]
entry_record_hotkey = hk_entries["Record"]
entry_play_hotkey   = hk_entries["Play"]

# Apply hotkeys + preset row
btn_row2 = tk.Frame(body, bg=BG)
btn_row2.pack(fill="x", pady=(6, 0))
for i in range(3):
    btn_row2.columnconfigure(i, weight=1)

mk_btn(btn_row2, "⚙  Apply Hotkeys", apply_hotkeys, ACCENT).grid(row=0, column=0, padx=3, sticky="ew", ipady=4)
mk_btn(btn_row2, "💾  Save Preset",  save_preset,   BG3  ).grid(row=0, column=1, padx=3, sticky="ew", ipady=4)
mk_btn(btn_row2, "📂  Load Preset",  load_preset,   BG3  ).grid(row=0, column=2, padx=3, sticky="ew", ipady=4)

# ---- Status Bar ----
status_frame = tk.Frame(root, bg=BG2, pady=0)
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
