import tkinter as tk
from tkinter import scrolledtext, ttk, Menu
import re
import sys
import io
import json
import os
import threading
from datetime import datetime
from tkinter import messagebox

from process_message import main1   # your external function


# ---------------------- DAILY COUNTER ----------------------
COUNTER_FILE = "daily_count.json"

def load_counter():
    if not os.path.exists(COUNTER_FILE):
        return {"date": str(datetime.today().date()), "count": 0}

    with open(COUNTER_FILE, "r") as f:
        data = json.load(f)

    today = str(datetime.today().date())

    if data.get("date") != today:
        data = {"date": today, "count": 0}

    return data

def save_counter(data):
    with open(COUNTER_FILE, "w") as f:
        json.dump(data, f)

daily_data = load_counter()


# ---------------------- CLEAN TEXT ----------------------
def clean_text(text):
    text = re.sub(r"#\w+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

# ---------------------- CAPTURE OUTPUT ----------------------
def capture_output(func, *args):
    buffer = io.StringIO()
    sys_stdout = sys.stdout
    sys.stdout = buffer
    try:
        func(*args)
    finally:
        sys.stdout = sys_stdout
    return buffer.getvalue()


def run_main1(cleaned_text):
    global daily_data

  
    output_text = capture_output(main1, cleaned_text)
    daily_data["count"] += 1
    save_counter(daily_data)

    root.after(0, lambda: update_output_ui(output_text))


def update_output_ui(text):
    processing_label.place_forget()

    counter_label.config(text=f"Function Calls Today: {daily_data['count']}")

    output_box.config(state="normal")
    output_box.delete("1.0", tk.END)
    output_box.insert(tk.END, text)
    output_box.config(state="disabled")


# ---------------------- SUBMIT HANDLER ----------------------
def on_submit():

    raw_text = input_box.get("1.0", tk.END)
    cleaned = clean_text(raw_text)

    if not cleaned:
        messagebox.showerror("Input Error", "Enter JD")
        input_box.focus_set()
        return

    input_box.delete("1.0", tk.END)
    output_box.config(state="normal")
    output_box.delete("1.0", tk.END)
    processing_label.place(relx=0.5, rely=0.92, anchor="center")

    t = threading.Thread(target=run_main1, args=(cleaned,))
    t.daemon = True
    t.start()


# ---------------------- RIGHT-CLICK CONTEXT MENU ----------------------
def show_context_menu(event, widget):
    menu = Menu(root, tearoff=0)
    menu.add_command(label="Cut", command=lambda: widget.event_generate("<<Cut>>"))
    menu.add_command(label="Copy", command=lambda: widget.event_generate("<<Copy>>"))
    menu.add_command(label="Paste", command=lambda: widget.event_generate("<<Paste>>"))
    menu.tk_popup(event.x_root, event.y_root)


# ----------------------  THEME ----------------------
def apply_modern_theme(root):
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(
        "TLabel",
        background="#BAF08D",
        foreground="#222623",
        font=("Segoe UI", 11)
    )

    style.configure(
        "TButton",
        background="#9fd673",
        foreground="#000000",
        font=("Segoe UI", 11),
        padding=8,
        borderwidth=0
    )

    style.map(
        "TButton",
        background=[("active", "#82c44c")]
    )

    style.configure(
        "Rounded.TButton",
        font=("Segoe UI", 12, "bold"),
        padding=10,
        relief="flat",
        borderwidth=0
    )


# ---------------------- GUI ----------------------
root = tk.Tk()
root.title("Email Automation Tool")
root.geometry("700x600")
root.configure(bg="#e7fce4")

apply_modern_theme(root)


title_label = ttk.Label(root, text="Email Automation ", font=("Segoe UI", 18, "bold"))
title_label.pack(pady=15)

counter_label = ttk.Label(root, text=f"Automated Mails Today: {daily_data['count']}", font=("Segoe UI", 11))
counter_label.pack(pady=5)

input_label = ttk.Label(root, text="Enter Job Description:")
input_label.pack(anchor="w", padx=20)

input_box = scrolledtext.ScrolledText(
    root, wrap=tk.WORD, height=6, font=("Segoe UI", 11),
    bg="#ffffff", fg="#000000", insertbackground="black"
)
input_box.pack(fill="both", expand=False, padx=20, pady=5)


input_box.bind("<Button-3>", lambda e: show_context_menu(e, input_box))


button_frame = ttk.Frame(root)
button_frame.pack(pady=15)

submit_btn = ttk.Button(button_frame, text="Submit", style="Rounded.TButton", command=on_submit)
submit_btn.pack(side="left", padx=10)

clear_btn = ttk.Button(button_frame, text="Clear", style="Rounded.TButton", command=lambda: [input_box.delete("1.0", tk.END), output_box.config(state="normal"), output_box.delete("1.0", tk.END), output_box.config(state="disabled")])
clear_btn.pack(side="left", padx=10)


output_label = ttk.Label(root, text="Mail Details:")
output_label.pack(anchor="w", padx=20)

output_box = scrolledtext.ScrolledText(
    root, wrap=tk.WORD, height=12, font=("Segoe UI", 11),
    bg="#fafafa", fg="#222623", insertbackground="black"
)
output_box.pack(fill="both", expand=True, padx=20, pady=10)
output_box.config(state="disabled")
output_box.bind("<Button-3>", lambda e: show_context_menu(e, output_box))

processing_label = ttk.Label(root, text="Your mail is on its way", font=("Segoe UI", 11, "italic"), foreground="#0078D4")


root.mainloop()
