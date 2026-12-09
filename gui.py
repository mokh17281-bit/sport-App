"""Presentation tier: all Tkinter / CustomTkinter widgets.

No SQL and no business rules here - every action calls a method of
SportsService (service.py) and shows its result or its ValidationError.
"""

import glob
import os
import tkinter as tk
from datetime import date, datetime
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageOps, ImageTk

from models import FIRST_HOUR, LAST_HOUR, STAGES, ValidationError

try:
    from tkcalendar import DateEntry
except ImportError:  # date field becomes a normal text box (YYYY-MM-DD)
    DateEntry = None

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("green")

# ============ COLORS (night stadium) ============
BG = "#06131A"
SIDEBAR = "#040E12"
CARD = "#0C2027"
FIELD = "#081A20"
BORDER = "#1D4A45"
NEON = "#35F06B"
NEON_HOVER = "#86FFAA"
NEON_SOFT = "#113D2A"
TEXT = "#F4FFF8"
MUTED = "#8FB3AC"
DARK_TEXT = "#03150A"
RED = "#FF6B6B"
RED_HOVER = "#3A151A"

FORM_WIDTH = 340
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ============ IMAGE HELPERS ============
# def find_picture():
#     """Path of the AppSport picture (AppSport.png / .jpg / .jpeg ...) or None.
#     Looks next to this file first, then in the folder the program was started from."""
#     for folder in dict.fromkeys([BASE_DIR, os.getcwd()]):
#         try:
#             names = sorted(os.listdir(folder))
#         except OSError:
#             continue
#         for name in names:
#             stem, extension = os.path.splitext(name)
#             if stem.lower() == "appsport" and extension.lower() in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
#                 return os.path.join(folder, name)
#     return None


def find_picture():
    image_path = r"D:\AppSport\imge of app\Sport.jpeg"

    if os.path.exists(image_path):
        return image_path

    return None

def load_picture():
    path = find_picture()
    if path is None:
        print(f"[picture] no stadium.png/jpg found in {BASE_DIR} - drawing a pitch instead")
        # return draw_pitch(900, 1000)
    try:
        img = Image.open(path).convert("RGB")
        img.thumbnail((1920, 1920))
        print(f"[picture] loaded {path}")
        return img
    except Exception as error:
        print(f"[picture] could not open {path}: {error}")
        # return draw_pitch(900, 1000)

# def draw_pitch(w, h):
#     """Used only if there is no stadium image."""
#     img = Image.new("RGB", (w, h), BG)
#     d = ImageDraw.Draw(img)
#     for i in range(10):
#         d.rectangle([0, i * h // 10, w, (i + 1) * h // 10], fill="#0B3A24" if i % 2 == 0 else "#093220")
#     d.rectangle([80, 80, w - 80, h - 80], outline=NEON, width=5)
#     d.line([80, h // 2, w - 80, h // 2], fill=NEON, width=5)
#     d.ellipse([w // 2 - 130, h // 2 - 130, w // 2 + 130, h // 2 + 130], outline=NEON, width=5)
#     d.rectangle([w // 2 - 190, 80, w // 2 + 190, 230], outline=NEON, width=5)
#     d.rectangle([w // 2 - 190, h - 230, w // 2 + 190, h - 80], outline=NEON, width=5)
#     return img

def fade(img, side, ratio, strength=255):
    """Blends one edge of the image into the app background (left, right or bottom)."""
    w, h = img.size
    horizontal = side in ("left", "right")
    length = w if horizontal else h
    span = max(1, int(length * ratio))
    values = [0] * length
    for i in range(span):
        alpha = int(strength * (i + 1) / span)
        if side == "left":
            values[span - 1 - i] = alpha
        else:
            values[length - span + i] = alpha
    line = Image.new("L", (length, 1) if horizontal else (1, length))
    line.putdata(values)
    return Image.composite(Image.new("RGB", (w, h), BG), img, line.resize((w, h)))

# ============ IMAGE AREAS (resize with the window) ============
class ImageCanvas(tk.Canvas):
    def __init__(self, parent, height=1):
        super().__init__(parent, width=1, height=height, highlightthickness=0, bd=0, bg=BG)
        self.picture = load_picture()
        self.photo = None
        self.bind("<Configure>", self.redraw)

    def redraw(self, event):
        w, h = event.width, event.height
        if w < 10 or h < 10:
            return
        self.delete("all")
        self.photo = ImageTk.PhotoImage(self.compose(w, h))
        self.create_image(0, 0, image=self.photo, anchor="nw")
        self.write(w, h)

    def shadow_text(self, x, y, text, color, font, anchor="center"):
        self.create_text(x + 2, y + 2, text=text, fill="#000000", font=font, anchor=anchor)
        self.create_text(x, y, text=text, fill=color, font=font, anchor=anchor)

class SidePanel(ImageCanvas):
    """Left half of the login page."""

    def compose(self, w, h):
        img = ImageOps.fit(self.picture, (w, h), method=Image.LANCZOS)
        img = fade(img, "bottom", 0.40, 240)
        return fade(img, "right", 0.22)

    def write(self, w, h):
        self.shadow_text(w / 2, h - 105, "Book. Play. Win.", TEXT, ("Arial", 30, "bold"))
        self.create_line(w / 2 - 45, h - 70, w / 2 + 45, h - 70, fill=NEON, width=4, capstyle="round")
        self.shadow_text(w / 2, h - 40, "Fields & Tournaments System", NEON, ("Arial", 12, "bold"))

class Banner(ImageCanvas):
    """Big picture on top of the home page."""

    def __init__(self, parent, username):
        self.username = username
        super().__init__(parent, height=260)

    def compose(self, w, h):
        img = Image.new("RGB", (w, h), BG)
        pw = min(w, int(h * 1.6))  # picture sits on the right side of the banner
        part = ImageOps.fit(self.picture, (pw, h), method=Image.LANCZOS, centering=(0.4, 0.65))
        img.paste(fade(part, "left", 0.45), (w - pw, 0))
        return fade(img, "bottom", 0.20)

    def write(self, w, h):
        self.shadow_text(36, h / 2 - 45, "READY FOR THE MATCH?", NEON, ("Arial", 12, "bold"), "w")
        self.shadow_text(36, h / 2, f"Welcome, {self.username}", TEXT, ("Arial", 30, "bold"), "w")
        self.shadow_text(36, h / 2 + 42, "Fields & Tournaments System", MUTED, ("Arial", 13), "w")

# ============ SHARED WIDGETS ============
def make_field(parent, title, placeholder, show=""):
    ctk.CTkLabel(parent, text=title, anchor="w", text_color=TEXT, font=("Arial", 13, "bold")).pack(fill="x", pady=(8, 3))
    entry = ctk.CTkEntry(parent, placeholder_text=placeholder, show=show, width=FORM_WIDTH, height=44, corner_radius=12, border_width=2,
                         fg_color=FIELD, text_color=TEXT, border_color=BORDER, placeholder_text_color="#5F827D")
    entry.pack(fill="x")
    entry.bind("<FocusIn>", lambda e: entry.configure(border_color=NEON), add="+")
    entry.bind("<FocusOut>", lambda e: entry.configure(border_color=BORDER), add="+")
    return entry

def primary_button(parent, text, command, height=48):
    return ctk.CTkButton(parent, text=text, command=command, width=FORM_WIDTH, height=height, corner_radius=height // 2,
                         fg_color=NEON, hover_color=NEON_HOVER, text_color=DARK_TEXT, font=("Arial", 15, "bold"))

def outline_button(parent, text, command):
    return ctk.CTkButton(parent, text=text, command=command, width=FORM_WIDTH, height=46, corner_radius=23, border_width=2,
                         fg_color=CARD, hover_color=NEON_SOFT, border_color=NEON, text_color=NEON, font=("Arial", 14, "bold"))

# ============ (A) LOGIN + REGISTER ============
class LoginPage:
    def __init__(self, parent, service, on_login):
        self.parent = parent
        self.service = service
        self.on_login = on_login
        self.build_login()

    def clear(self):
        for w in self.parent.winfo_children():
            w.destroy()

    def build_layout(self):
        """Splits the page into two equal halves and returns the form inside a card."""
        self.clear()
        main = ctk.CTkFrame(self.parent, fg_color=BG, corner_radius=0)
        main.pack(fill="both", expand=True)
        main.grid_columnconfigure((0, 1), weight=1, uniform="half")
        main.grid_rowconfigure(0, weight=1)

        SidePanel(main).grid(row=0, column=0, sticky="nsew")

        right = ctk.CTkFrame(main, fg_color=BG, corner_radius=0)
        right.grid(row=0, column=1, sticky="nsew")
        card = ctk.CTkFrame(right, fg_color=CARD, corner_radius=24, border_width=1, border_color=BORDER)
        card.place(relx=0.5, rely=0.5, anchor="center")
        form = ctk.CTkFrame(card, fg_color=CARD)
        form.pack(padx=34, pady=28)
        return form

    def build_login(self):
        form = self.build_layout()

        ctk.CTkLabel(form, text="⚽", width=68, height=68, corner_radius=34, fg_color=NEON_SOFT, text_color=NEON,
                     font=("Segoe UI Symbol", 32)).pack(pady=(0, 8))
        ctk.CTkLabel(form, text="SPORT APP", font=("Arial", 32, "bold"), text_color=TEXT).pack()
        ctk.CTkLabel(form, text="Welcome Back", font=("Arial", 15), text_color=MUTED).pack(pady=(0, 10))

        self.user_entry = make_field(form, "Username", "Enter username")
        self.pass_entry = make_field(form, "Password", "Enter password", show="*")
        self.pass_entry.bind("<Return>", lambda event: self.do_login(), add="+")

        primary_button(form, "Login", self.do_login).pack(fill="x", pady=(24, 14))

        signup_row = ctk.CTkFrame(form, fg_color=CARD)
        signup_row.pack()
        ctk.CTkLabel(signup_row, text="Don't have an account?", font=("Arial", 13), text_color=MUTED).pack(side="left", padx=(0, 8))
        signup_link = ctk.CTkLabel(signup_row, text="Create an Account", font=("Arial", 13, "bold"), text_color=NEON, cursor="hand2")
        signup_link.pack(side="left")
        signup_link.bind("<Button-1>", lambda event: self.build_register())
        signup_link.bind("<Enter>", lambda event: signup_link.configure(text_color=NEON_HOVER))
        signup_link.bind("<Leave>", lambda event: signup_link.configure(text_color=NEON))

    def do_login(self):
        try:
            user = self.service.login(self.user_entry.get(), self.pass_entry.get())
        except ValidationError as error:
            messagebox.showerror("Error", str(error))
            return
        self.on_login(user)

    def build_register(self):
        form = self.build_layout()

        ctk.CTkLabel(form, text="Create Account", font=("Arial", 28, "bold"), text_color=TEXT).pack()
        ctk.CTkLabel(form, text="Join the game", font=("Arial", 14), text_color=NEON).pack(pady=(0, 6))

        self.reg_user = make_field(form, "Username", "New username")
        self.reg_phone = make_field(form, "Phone Number", "Enter phone number")
        self.reg_pass = make_field(form, "Password", "New password", show="*")

        primary_button(form, "Register", self.do_register).pack(fill="x", pady=(22, 10))
        outline_button(form, "Back to Login", self.build_login).pack(fill="x")

    def do_register(self):
        try:
            self.service.register(self.reg_user.get(), self.reg_phone.get(), self.reg_pass.get())
        except ValidationError as error:
            messagebox.showwarning("Register", str(error))
            return

        messagebox.showinfo("Done", "Account created, you can login now")
        self.build_login()



# ============ PAGE HELPERS (shared by all pages) ============
LIGHT_RED = "#3A2028"
AMBER = "#FBBF24"
AMBER_BG = "#3A2D12"
BLUE = "#60A5FA"
BLUE_BG = "#10304A"
ROW_COLOR = "#102B34"
HOVER_COLOR = "#17414A"


def hour_label(hour):
    """8 -> '08:00 AM', 26 -> '02:00 AM'"""
    return datetime.strptime(f"{int(hour) % 24:02d}:00", "%H:%M").strftime("%I:%M %p")


TIME_HOURS = {hour_label(h): h for h in range(FIRST_HOUR, LAST_HOUR + 1)}
HOUR_LABELS = list(TIME_HOURS.keys())


def page_title(parent, text):
    ctk.CTkLabel(parent, text=text, font=("Arial", 28, "bold"), text_color=NEON).pack(
        anchor="w", padx=28, pady=(22, 12))


def panel(parent, **extra):
    return ctk.CTkFrame(parent, fg_color=CARD, corner_radius=16, border_width=1, border_color=BORDER, **extra)


def form_label(parent, text, row, column, pady=(8, 8)):
    ctk.CTkLabel(parent, text=text, text_color=TEXT, font=("Arial", 13, "bold")).grid(
        row=row, column=column, padx=(20, 10), pady=pady, sticky="w")


def tool_entry(parent, placeholder, width=220):
    return ctk.CTkEntry(parent, placeholder_text=placeholder, width=width, height=40, corner_radius=10,
                        fg_color=FIELD, text_color=TEXT, placeholder_text_color="#5F827D",
                        border_color=BORDER, font=("Arial", 13))


def tool_combo(parent, values, width=220, command=None):
    return ctk.CTkComboBox(parent, values=values, width=width, height=40, corner_radius=10,
                           fg_color=FIELD, text_color=TEXT, border_color=BORDER, button_color=NEON_SOFT,
                           dropdown_fg_color=CARD, dropdown_text_color=TEXT, dropdown_hover_color=NEON_SOFT,
                           font=("Arial", 13), state="readonly", command=command)


# colour kinds of the small action buttons: (fill, hover, border)
BUTTON_KINDS = {
    "green": ("#166534", "#15803D", NEON),
    "amber": ("#854D0E", "#A16207", "#EAB308"),
    "red": ("#991B1B", "#B91C1C", "#EF4444"),
    "gray": ("#475569", "#64748B", "#64748B"),
}


def tool_button(parent, text, kind, command, width=0, height=40):
    fill, hover, border = BUTTON_KINDS[kind]
    return ctk.CTkButton(parent, text=text, command=command, width=width or 140, height=height,
                         corner_radius=12, fg_color=fill, hover_color=hover, border_width=1,
                         border_color=border, text_color="#FFFFFF", font=("Arial", 13, "bold"))


def table_header(parent, headers, weights, padx=(12, 12)):
    header = ctk.CTkFrame(parent, fg_color=NEON_SOFT, corner_radius=10, height=48)
    header.pack(fill="x", padx=padx, pady=(12, 6))
    for col, (text, weight) in enumerate(zip(headers, weights)):
        header.grid_columnconfigure(col, weight=weight, uniform="cols")
        ctk.CTkLabel(header, text=text, font=("Arial", 12, "bold"), text_color="#86EFAC").grid(
            row=0, column=col, sticky="ew", padx=3, pady=12)
    return header


def scroll_table(parent, weights):
    table = ctk.CTkScrollableFrame(parent, fg_color="transparent", corner_radius=10,
                                   scrollbar_button_color="#64748B", scrollbar_button_hover_color=NEON)
    table.pack(fill="both", expand=True, padx=12, pady=(0, 12))
    for col, weight in enumerate(weights):
        table.grid_columnconfigure(col, weight=weight, uniform="cols")
    return table


def table_row(table, row, weights, selected, on_click):
    """A clickable, hover-aware row frame inside a scroll_table."""
    frame = ctk.CTkFrame(table, fg_color=NEON_SOFT if selected else ROW_COLOR, corner_radius=10, height=54)
    frame.grid(row=row, column=0, columnspan=len(weights), sticky="ew", pady=4, padx=2)
    frame.grid_propagate(False)
    for col, weight in enumerate(weights):
        frame.grid_columnconfigure(col, weight=weight, uniform="cols")

    frame.bind("<Button-1>", lambda event: on_click())
    frame.bind("<Enter>", lambda event: frame.configure(fg_color=HOVER_COLOR))
    frame.bind("<Leave>", lambda event: frame.configure(fg_color=NEON_SOFT if selected else ROW_COLOR))
    return frame


def row_label(frame, col, text, color, on_click, anchor="center"):
    label = ctk.CTkLabel(frame, text=str(text), font=("Arial", 12, "bold"), text_color=color)
    label.grid(row=0, column=col, sticky="ew", padx=3, pady=10)
    label.bind("<Button-1>", lambda event: on_click())
    return label


def ensure_tree_style():
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Sport.Treeview", rowheight=30, font=("Arial", 10), borderwidth=0,
                    background=CARD, fieldbackground=CARD, foreground=TEXT)
    style.configure("Sport.Treeview.Heading", font=("Arial", 10, "bold"), relief="flat",
                    background=NEON_SOFT, foreground=NEON)
    style.map("Sport.Treeview", background=[("selected", "#194B36")], foreground=[("selected", TEXT)])


def make_tree(parent, headers, widths, height=8, select=False):
    """A ttk table with the app colours. widths are relative weights."""
    ensure_tree_style()
    tree = ttk.Treeview(parent, columns=headers, show="headings", height=height,
                        selectmode="browse" if select else "none", style="Sport.Treeview")
    for column, (head, weight) in enumerate(zip(headers, widths)):
        tree.heading(head, text=head)
        tree.column(head, width=int(weight * 60), minwidth=40, stretch=True,
                    anchor="w" if column == 1 else "center")
    tree.tag_configure("alt", background=FIELD)
    return tree


def fill_tree(tree, rows, empty_text="Nothing yet"):
    tree.delete(*tree.get_children())
    if not rows:
        blanks = [""] * (len(tree["columns"]) - 2)
        tree.insert("", "end", values=["", empty_text, *blanks])
    for index, values in enumerate(rows, 1):
        tree.insert("", "end", values=values, tags=("alt",) if index % 2 == 0 else ())


def card(parent, title, icon="", fill="x", pady=(0, 8)):
    """A titled card. Returns its body frame."""
    outer = ctk.CTkFrame(parent, fg_color=CARD, border_width=1, border_color=BORDER, corner_radius=12)
    outer.pack(fill=fill, expand=(fill == "both"), pady=pady)
    heading = ctk.CTkFrame(outer, fg_color=NEON_SOFT, corner_radius=9, height=34)
    heading.pack(fill="x", padx=1, pady=(1, 0))
    heading.pack_propagate(False)
    ctk.CTkLabel(heading, text=f"{icon}  {title}", font=("Arial", 14, "bold"), text_color=NEON).pack(
        side="left", padx=14)
    body = ctk.CTkFrame(outer, fg_color=CARD)
    body.pack(fill=fill, expand=(fill == "both"), padx=10, pady=8)
    return body


# ============ (ADMIN) MANAGE STADIUMS ============
PITCH_WEIGHTS = [1, 3, 3, 2, 2, 2]


class PitchesPage:
    def __init__(self, parent, service):
        self.parent = parent
        self.service = service
        self.selected_name = None
        self.selected_image = None
        self.pitch_images = []

        page_title(parent, "Manage Stadiums")

        # ---- form
        form = panel(parent)
        form.pack(fill="x", padx=28, pady=(0, 12))
        form.grid_columnconfigure((1, 3), weight=1)

        form_label(form, "Stadium Name", 0, 0, (18, 8))
        self.name_entry = tool_entry(form, "Enter stadium name")
        self.name_entry.grid(row=0, column=1, padx=(0, 20), pady=(18, 8), sticky="ew")

        form_label(form, "Address", 0, 2, (18, 8))
        self.address_entry = tool_entry(form, "Enter address")
        self.address_entry.grid(row=0, column=3, padx=(0, 20), pady=(18, 8), sticky="ew")

        form_label(form, "Price / hour", 1, 0)
        self.price_entry = tool_entry(form, "Enter price")
        self.price_entry.grid(row=1, column=1, padx=(0, 20), pady=8, sticky="ew")

        form_label(form, "Pitch Image", 1, 2)
        self.image_button = tool_button(form, "Choose Image", "green", self.choose_image, height=40)
        self.image_button.grid(row=1, column=3, padx=(0, 20), pady=8, sticky="ew")

        form_label(form, "Date", 2, 0, (8, 18))
        self.date_entry = tool_entry(form, "YYYY-MM-DD")
        self.date_entry.grid(row=2, column=1, padx=(0, 20), pady=(8, 18), sticky="ew")

        form_label(form, "Open Hours", 2, 2, (8, 18))
        hours = ctk.CTkFrame(form, fg_color="transparent")
        hours.grid(row=2, column=3, padx=(0, 20), pady=(8, 18), sticky="ew")
        hours.grid_columnconfigure((0, 2), weight=1)
        self.from_combo = tool_combo(hours, HOUR_LABELS, width=100)
        self.from_combo.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(hours, text="to", text_color=MUTED).grid(row=0, column=1, padx=8)
        self.to_combo = tool_combo(hours, HOUR_LABELS, width=100)
        self.to_combo.grid(row=0, column=2, sticky="ew")

        # ---- action buttons
        buttons = ctk.CTkFrame(parent, fg_color="transparent")
        buttons.pack(fill="x", padx=28, pady=(0, 12))
        for text, kind, command in (("+ Add Pitch", "green", self.add_pitch),
                                    ("+ Add Slots", "green", self.add_slots),
                                    ("Update Pitch", "amber", self.update_pitch),
                                    ("✕ Delete Pitch", "red", self.delete_pitch),
                                    ("Close / Open", "amber", self.toggle_pitch_status)):
            tool_button(buttons, text, kind, command).pack(side="left", padx=(0, 8))

        # ---- table
        table_frame = panel(parent)
        table_frame.pack(fill="both", expand=True, padx=28, pady=(0, 22))

        search_row = ctk.CTkFrame(table_frame, fg_color="transparent")
        search_row.pack(fill="x", padx=12, pady=(12, 0))
        tool_button(search_row, "Search", "green", self.search_pitch, width=90).pack(side="right")
        self.search_entry = tool_entry(search_row, "Search by name", width=210)
        self.search_entry.pack(side="right", padx=(0, 8))
        ctk.CTkLabel(search_row, text="Click a pitch to edit it, close it or add more slots",
                     text_color=MUTED, font=("Arial", 12)).pack(side="left")

        table_header(table_frame, ["#", "Pitch Name", "Address", "Price / hour", "Status", "Image"], PITCH_WEIGHTS)
        self.table = scroll_table(table_frame, PITCH_WEIGHTS)

        self.clear_fields()
        self.display_pitches()

    # ------------------------------------------------------------ helpers
    def hours(self):
        return TIME_HOURS[self.from_combo.get()], TIME_HOURS[self.to_combo.get()]

    def choose_image(self):
        image_path = filedialog.askopenfilename(
            title="Choose Pitch Image", filetypes=[("Image Files", "*.png *.jpg *.jpeg")])
        if image_path:
            self.selected_image = image_path
            self.image_button.configure(text=os.path.basename(image_path))

    def clear_fields(self):
        for entry in (self.name_entry, self.address_entry, self.price_entry, self.date_entry):
            entry.delete(0, "end")
        self.date_entry.insert(0, date.today().strftime("%Y-%m-%d"))
        self.from_combo.set("04:00 PM")
        self.to_combo.set("12:00 AM")
        self.selected_image = None
        self.image_button.configure(text="Choose Image")

    # ------------------------------------------------------------- table
    def display_pitches(self, pitches=None):
        for widget in self.table.winfo_children():
            widget.destroy()
        self.pitch_images = []

        if pitches is None:
            pitches = self.service.list_pitches()

        for row, pitch in enumerate(pitches):
            def select(name=pitch.name):
                self.select_pitch(name)

            frame = table_row(self.table, row, PITCH_WEIGHTS, pitch.name == self.selected_name, select)
            status_color = "#4ADE80" if pitch.status == "Available" else "#FB923C"
            values = [row + 1, pitch.name, pitch.address, f"{pitch.price:g} EGP", pitch.status]
            for col, value in enumerate(values):
                row_label(frame, col, value, status_color if col == 4 else TEXT, select)

            image_label = None
            image_path = self.service.image_path(pitch.image)
            if image_path:
                try:
                    img = Image.open(image_path)
                    pitch_image = ctk.CTkImage(light_image=img, dark_image=img, size=(55, 35))
                    image_label = ctk.CTkLabel(frame, text="", image=pitch_image)
                    self.pitch_images.append(pitch_image)
                except Exception:
                    image_label = None
            if image_label is None:
                image_label = ctk.CTkLabel(frame, text="No Image", text_color=MUTED)
            image_label.grid(row=0, column=5, pady=5)

    def search_pitch(self):
        self.display_pitches(self.service.list_pitches(self.search_entry.get()))

    def select_pitch(self, name):
        pitch = self.service.get_pitch(name)
        if pitch is None:
            return
        self.selected_name = name
        self.clear_fields()
        self.name_entry.insert(0, pitch.name)
        self.address_entry.insert(0, pitch.address)
        self.price_entry.insert(0, f"{pitch.price:g}")
        self.image_button.configure(text="Change Image" if pitch.image else "Choose Image")
        self.display_pitches()

    def require_selection(self):
        if self.selected_name is None:
            messagebox.showwarning("Warning", "Select a pitch first")
            return False
        return True

    def finish(self):
        self.selected_name = None
        self.clear_fields()
        self.display_pitches()

    # ----------------------------------------------------------- actions
    def add_pitch(self):
        try:
            start, end = self.hours()
            self.service.add_pitch(self.name_entry.get(), self.address_entry.get(), self.price_entry.get(),
                                   self.date_entry.get(), start, end, self.selected_image)
        except ValidationError as error:
            messagebox.showwarning("Warning", str(error))
            return
        self.finish()
        messagebox.showinfo("Success", "Pitch added with its time slots")

    def add_slots(self):
        if not self.require_selection():
            return
        try:
            start, end = self.hours()
            added = self.service.add_slots(self.selected_name, self.date_entry.get(), start, end)
        except ValidationError as error:
            messagebox.showwarning("Warning", str(error))
            return
        self.display_pitches()
        messagebox.showinfo("Success", f"{added} time slots added")

    def update_pitch(self):
        if not self.require_selection():
            return
        try:
            self.service.update_pitch(self.selected_name, self.name_entry.get(), self.address_entry.get(),
                                      self.price_entry.get(), self.selected_image)
        except ValidationError as error:
            messagebox.showwarning("Warning", str(error))
            return
        self.finish()

    def delete_pitch(self):
        if not self.require_selection():
            return
        count = self.service.count_future_bookings(self.selected_name)
        if not messagebox.askyesno(
                "Delete Pitch",
                f"Are you sure you want to delete {self.selected_name}?\n\n{count} future booked hours will be cancelled."):
            return
        try:
            self.service.delete_pitch(self.selected_name)
        except ValidationError as error:
            messagebox.showwarning("Warning", str(error))
            return
        self.finish()

    def toggle_pitch_status(self):
        if not self.require_selection():
            return
        pitch = self.service.get_pitch(self.selected_name)
        if pitch and pitch.status != "Maintenance":
            if not messagebox.askyesno(
                    "Maintenance",
                    "Close this pitch for maintenance?\nFuture confirmed bookings will be cancelled."):
                return
        try:
            new_status, cancelled = self.service.toggle_pitch_status(self.selected_name)
        except ValidationError as error:
            messagebox.showwarning("Warning", str(error))
            return

        if new_status == "Maintenance":
            messagebox.showinfo("Maintenance", f"Pitch closed successfully.\n{cancelled} booked hours cancelled.")
        else:
            messagebox.showinfo("Success", "Pitch is available now.")
        self.finish()


# ============ (ADMIN) ALL BOOKINGS ============
BOOKING_WEIGHTS = [1, 1, 1, 1, 1, 1, 1, 1]


class AllBookingsPage:
    def __init__(self, parent, service):
        self.parent = parent
        self.service = service
        self.selected_booking_id = None
        self.filters = {}
        self.displayed = []

        page_title(parent, "All Bookings")

        # ---- filters
        filters = panel(parent)
        filters.pack(fill="x", padx=28, pady=(0, 14))
        for col in (1, 3, 5):
            filters.grid_columnconfigure(col, weight=1)

        form_label(filters, "Pitch Name", 0, 0, (18, 8))
        self.pitch_entry = tool_combo(filters, ["All Pitches"], width=170)
        self.pitch_entry.set("All Pitches")
        self.pitch_entry.grid(row=0, column=1, padx=(0, 12), pady=(18, 8), sticky="ew")

        form_label(filters, "Date From", 0, 2, (18, 8))
        self.from_entry = tool_entry(filters, "YYYY-MM-DD", width=170)
        self.from_entry.grid(row=0, column=3, padx=(0, 12), pady=(18, 8), sticky="ew")

        form_label(filters, "Start Time", 0, 4, (18, 8))
        self.start_entry = tool_entry(filters, "HH:MM", width=170)
        self.start_entry.grid(row=0, column=5, padx=(0, 12), pady=(18, 8), sticky="ew")

        form_label(filters, "User / Team", 1, 0, (8, 18))
        self.user_entry = tool_entry(filters, "User or team name", width=170)
        self.user_entry.grid(row=1, column=1, padx=(0, 12), pady=(8, 18), sticky="ew")

        form_label(filters, "Date To", 1, 2, (8, 18))
        self.to_entry = tool_entry(filters, "YYYY-MM-DD", width=170)
        self.to_entry.grid(row=1, column=3, padx=(0, 12), pady=(8, 18), sticky="ew")

        tool_button(filters, "Search", "green", self.search_bookings, width=110).grid(
            row=0, column=6, padx=(8, 20), pady=(18, 8))
        tool_button(filters, "Reset", "gray", self.reset_filters, width=110).grid(
            row=1, column=6, padx=(8, 20), pady=(8, 18))

        # ---- table
        table_frame = panel(parent)
        table_frame.pack(fill="both", expand=True, padx=28, pady=(0, 10))
        table_header(table_frame,
                     ["ID", "User / Team", "Pitch", "Date", "Start", "End", "Price", "Status"],
                     BOOKING_WEIGHTS, padx=(12, 28))
        self.table = scroll_table(table_frame, BOOKING_WEIGHTS)

        tool_button(parent, "Cancel Booking", "red", self.cancel_booking, width=170).pack(
            anchor="e", padx=28, pady=(4, 20))

        self.refresh_pitch_options()
        self.display_bookings(self.service.list_bookings())
        self.parent.after(60000, self.auto_refresh)     # finished bookings become Completed

    def refresh_pitch_options(self):
        names = [pitch.name for pitch in self.service.list_pitches()]
        self.pitch_entry.configure(values=["All Pitches"] + names)
        if self.pitch_entry.get() not in names:
            self.pitch_entry.set("All Pitches")

    def display_bookings(self, bookings):
        self.displayed = bookings
        for widget in self.table.winfo_children():
            widget.destroy()

        colors = {"Confirmed": "#4ADE80", "Completed": BLUE}
        for row, booking in enumerate(bookings):
            def select(booking_id=booking.id):
                self.selected_booking_id = booking_id
                self.display_bookings(self.displayed)

            frame = table_row(self.table, row, BOOKING_WEIGHTS, booking.id == self.selected_booking_id, select)
            values = [booking.id, booking.user, booking.pitch, booking.date, booking.start, booking.end,
                      f"{booking.price:g} EGP", booking.status]
            for col, value in enumerate(values):
                row_label(frame, col, value, colors.get(booking.status, TEXT) if col == 7 else TEXT, select)

    def search_bookings(self):
        self.refresh_pitch_options()
        filters = {
            "date_from": self.from_entry.get(),
            "date_to": self.to_entry.get(),
            "pitch_name": self.pitch_entry.get(),
            "user_text": self.user_entry.get(),
            "start_text": self.start_entry.get(),
        }
        try:
            bookings = self.service.list_bookings(**filters)
        except ValidationError as error:
            messagebox.showerror("Invalid Input", str(error))
            return
        self.filters = filters
        self.selected_booking_id = None
        self.display_bookings(bookings)

    def reset_filters(self):
        for entry in (self.from_entry, self.to_entry, self.user_entry, self.start_entry):
            entry.delete(0, "end")
        self.pitch_entry.set("All Pitches")
        self.filters = {}
        self.selected_booking_id = None
        self.display_bookings(self.service.list_bookings())

    def cancel_booking(self):
        booking = next((b for b in self.displayed if b.id == self.selected_booking_id), None)
        if booking is None:
            messagebox.showwarning("Warning", "Please select a booking first")
            return

        try:
            self.service.ensure_cancellable(booking)
        except ValidationError as error:
            messagebox.showinfo("Information", str(error))
            return
        if not messagebox.askyesno("Confirm Cancellation", "Are you sure you want to cancel this booking?"):
            return

        try:
            self.service.cancel_booking(booking)
        except ValidationError as error:
            messagebox.showwarning("Warning", str(error))
            return
        self.selected_booking_id = None
        self.display_bookings(self.service.list_bookings(**self.filters))
        messagebox.showinfo("Success", "Booking cancelled successfully")

    def auto_refresh(self):
        try:
            if self.table.winfo_exists():
                self.display_bookings(self.service.list_bookings(**self.filters))
                self.parent.after(60000, self.auto_refresh)
        except Exception:
            pass


# ============ (USER) PITCH BOOKING ============
SLOT_STYLE = {                      # status: (card colour, text colour)
    "Available": (NEON_SOFT, NEON),
    "Booked": (LIGHT_RED, RED),
    "Your booking": (BLUE_BG, BLUE),
    "Maintenance": (AMBER_BG, AMBER),
    "Passed": (FIELD, MUTED),
    "Not open": (FIELD, MUTED),
}


class BookingPage:
    """User page: book a pitch by the hour and manage my own bookings."""

    def __init__(self, parent, service, current_user):
        self.parent = parent
        self.service = service
        self.user = current_user
        self.photo = None
        self.my_list = {}
        self.pitches = self.service.list_pitches()

        self.page = tk.Frame(parent, bg=BG, padx=20, pady=14)
        self.page.pack(fill="both", expand=True)
        tk.Label(self.page, text="Pitch Booking", font=("Arial", 23, "bold"), bg=BG, fg=NEON).pack(
            anchor="w", pady=(0, 10))

        if not self.pitches:
            tk.Label(self.page, text="No pitches are available for booking right now.",
                     font=("Arial", 13), bg=BG, fg=MUTED).pack(anchor="w")
            return

        self.setup_styles()
        self.build_controls()
        self.build_content()
        self.build_bookings_table()
        self.bind_events()

        self.update_pitch()
        self.show_bookings()

    # ------------------------------------------------------------ styles
    def setup_styles(self):
        ensure_tree_style()
        style = ttk.Style()
        style.configure("Book.TCombobox", fieldbackground=FIELD, background="#24443D", foreground=TEXT,
                        arrowcolor=NEON, bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER, padding=5)
        style.map("Book.TCombobox",
                  fieldbackground=[("readonly", FIELD)], foreground=[("readonly", TEXT)],
                  selectbackground=[("readonly", FIELD)], selectforeground=[("readonly", TEXT)])

    # ---------------------------------------------------------- controls
    def build_controls(self):
        controls = tk.Frame(self.page, bg=CARD, padx=14, pady=12, highlightthickness=1,
                            highlightbackground=BORDER)
        controls.pack(fill="x")
        for col, weight in enumerate((14, 13, 15, 12, 12, 13, 15)):
            controls.columnconfigure(col, weight=weight)

        def caption(text, col):
            tk.Label(controls, text=text, bg=CARD, fg=TEXT, font=("Arial", 9, "bold")).grid(
                row=0, column=col, sticky="w", padx=(0, 7), pady=(0, 5))

        caption("Select Pitch", 0)
        self.pitch = ttk.Combobox(controls, values=[p.name for p in self.pitches], state="readonly",
                                  font=("Arial", 10), style="Book.TCombobox")
        self.pitch.grid(row=1, column=0, sticky="ew", padx=(0, 7))
        self.pitch.set(self.pitches[0].name)

        caption("Location", 1)
        locations = list(dict.fromkeys(p.address for p in self.pitches))
        self.location = ttk.Combobox(controls, values=locations, state="readonly",
                                     font=("Arial", 10), style="Book.TCombobox")
        self.location.grid(row=1, column=1, sticky="ew", padx=(0, 7))
        self.location.set(self.pitches[0].address)

        caption("Date", 2)
        if DateEntry is not None:
            self.date_entry = DateEntry(
                controls, width=12, date_pattern="yyyy-mm-dd", mindate=date.today(),
                background="#000000", foreground=TEXT, normalbackground="#000000", normalforeground=TEXT,
                weekendbackground="#000000", weekendforeground=TEXT, selectbackground=NEON_SOFT,
                selectforeground=TEXT, othermonthbackground="#000000", othermonthforeground=MUTED,
                headersbackground="#000000", headersforeground=NEON, borderwidth=1, font=("Arial", 10))
        else:
            self.date_entry = ttk.Entry(controls, width=12, font=("Arial", 10))
            self.date_entry.insert(0, date.today().strftime("%Y-%m-%d"))
        self.date_entry.grid(row=1, column=2, sticky="ew", padx=(0, 7))

        caption("Start Time", 3)
        self.start = ttk.Combobox(controls, values=HOUR_LABELS, state="readonly", font=("Arial", 10),
                                  style="Book.TCombobox")
        self.start.grid(row=1, column=3, sticky="ew", padx=(0, 7))
        self.start.set("04:00 PM")

        caption("End Time", 4)
        self.end = ttk.Combobox(controls, values=HOUR_LABELS, state="readonly", font=("Arial", 10),
                                style="Book.TCombobox")
        self.end.grid(row=1, column=4, sticky="ew", padx=(0, 7))
        self.end.set("06:00 PM")

        caption("Total Price", 5)
        self.price_label = tk.Label(controls, text="0.00 EGP", font=("Arial", 10, "bold"),
                                    bg=NEON_SOFT, fg=NEON, padx=8, pady=9)
        self.price_label.grid(row=1, column=5, sticky="ew", padx=(0, 7))

        tk.Button(controls, text="Confirm\nBooking", command=self.book, bg=NEON, fg=BG,
                  activebackground=NEON_HOVER, activeforeground=BG, relief="flat",
                  font=("Arial", 10, "bold"), padx=9, pady=7, cursor="hand2").grid(row=1, column=6, sticky="ew")

    # ----------------------------------------------------------- content
    def build_content(self):
        content = tk.Frame(self.page, bg=BG, height=330)
        content.pack(fill="both", expand=True, pady=(12, 0))
        content.grid_propagate(False)
        content.columnconfigure((0, 1), weight=1)
        content.rowconfigure(0, weight=1)

        self.image_box = tk.Frame(content, bg=FIELD, highlightthickness=1, highlightbackground=BORDER)
        self.image_box.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        self.image_box.pack_propagate(False)
        self.image_label = tk.Label(self.image_box, bg=FIELD, fg=NEON, font=("Arial", 18, "bold"),
                                    justify="center")
        self.image_label.pack(fill="both", expand=True)
        self.image_box.bind("<Configure>", lambda event: self.show_pitch_image())

        section = tk.Frame(content, bg=CARD, padx=10, pady=8, highlightthickness=1,
                           highlightbackground=BORDER)
        section.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        tk.Label(section, text="Pitch Availability", font=("Arial", 16, "bold"), bg=CARD, fg=NEON).pack(
            anchor="w", pady=(0, 3))
        self.slots_info = tk.Label(section, text=" ", font=("Arial", 9), bg=CARD, fg=MUTED)
        self.slots_info.pack(anchor="w", pady=(0, 5))
        self.slots_frame = tk.Frame(section, bg=CARD)
        self.slots_frame.pack(fill="both", expand=True)

    def show_pitch_image(self):
        pitch = self.service.get_pitch(self.pitch.get())
        width, height = self.image_box.winfo_width() - 2, self.image_box.winfo_height() - 2
        if width < 20 or height < 20:
            return

        path = self.service.image_path(pitch.image) if pitch else None
        if path:
            try:
                img = Image.open(path).convert("RGB")
                self.photo = ImageTk.PhotoImage(ImageOps.fit(img, (width, height), method=Image.LANCZOS))
                self.image_label.config(image=self.photo, text="")
                return
            except Exception:
                pass

        self.photo = None
        self.image_label.config(image="", text=f"{pitch.name if pitch else ''}\n\nNo image yet")

    # ------------------------------------------------- my bookings table
    def build_bookings_table(self):
        section = tk.Frame(self.page, bg=CARD, padx=12, pady=8, highlightthickness=1,
                           highlightbackground=BORDER)
        section.pack(fill="both", expand=True, pady=(12, 0))
        tk.Label(section, text="My Bookings", font=("Arial", 16, "bold"), bg=CARD, fg=NEON).pack(
            anchor="w", pady=(0, 6))

        columns = ("The Book Num", "Pitch", "Location", "Date", "Time", "Price", "Status", "Cancel")
        widths = (95, 110, 100, 100, 190, 100, 90, 80)

        table_frame = tk.Frame(section, bg=CARD)
        table_frame.pack(fill="both", expand=True)
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings", height=4,
                                  style="Sport.Treeview")
        for col, width in zip(columns, widths):
            self.table.heading(col, text=col)
            self.table.column(col, anchor="center", width=width, minwidth=60)
        self.table.tag_configure("completed", foreground=MUTED)

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def bind_events(self):
        self.table.bind("<ButtonRelease-1>", self.on_table_click)
        self.start.bind("<<ComboboxSelected>>", self.calculate_price)
        self.end.bind("<<ComboboxSelected>>", self.calculate_price)
        self.pitch.bind("<<ComboboxSelected>>", self.update_pitch)
        self.location.bind("<<ComboboxSelected>>", self.update_location)
        if DateEntry is not None:
            self.date_entry.bind("<<DateEntrySelected>>", self.show_availability)
        else:
            self.date_entry.bind("<Return>", self.show_availability)
            self.date_entry.bind("<FocusOut>", self.show_availability)

    # ------------------------------------------------------------- logic
    def calculate_price(self, event=None):
        try:
            total = self.service.quote_price(self.pitch.get(), self.date_entry.get().strip(),
                                             TIME_HOURS[self.start.get()], TIME_HOURS[self.end.get()])
        except (ValidationError, KeyError) as error:
            text = "Not open" if str(error) == "Not open" else "Invalid Time"
            self.price_label.config(text=text, fg=RED)
            return
        self.price_label.config(text=f"{total:.2f} EGP", fg=NEON)

    def update_pitch(self, event=None):
        pitch = self.service.get_pitch(self.pitch.get())
        if pitch:
            self.location.set(pitch.address)
        self.show_availability()
        self.show_pitch_image()

    def update_location(self, event=None):
        for pitch in self.pitches:
            if pitch.address == self.location.get():
                self.pitch.set(pitch.name)
                break
        self.update_pitch()

    def show_availability(self, event=None):
        for widget in self.slots_frame.winfo_children():
            widget.destroy()

        pitch_name = self.pitch.get()
        day = self.date_entry.get().strip()
        try:
            datetime.strptime(day, "%Y-%m-%d")
        except ValueError:
            self.slots_info.config(text="Enter the date as YYYY-MM-DD")
            return

        statuses = self.service.day_slots(pitch_name, day, self.user.id)
        for index, hour in enumerate(range(FIRST_HOUR, LAST_HOUR)):
            status = statuses[hour]
            bg_color, status_color = SLOT_STYLE[status]
            slot = tk.Frame(self.slots_frame, bg=bg_color, padx=4, pady=2, highlightthickness=1,
                            highlightbackground=BORDER)
            slot.grid(row=index // 3, column=index % 3, sticky="nsew", padx=3, pady=2)
            tk.Label(slot, text=f"{hour_label(hour)} - {hour_label(hour + 1)}", bg=bg_color, fg=TEXT,
                     font=("Arial", 8, "bold")).pack()
            tk.Label(slot, text=status, bg=bg_color, fg=status_color, font=("Arial", 9, "bold")).pack(
                pady=(1, 0))

        for col in range(3):
            self.slots_frame.columnconfigure(col, weight=1)
        for row in range(6):
            self.slots_frame.rowconfigure(row, weight=1)

        self.slots_info.config(text=f"{pitch_name}  |  {day}")
        self.calculate_price()

    def show_bookings(self):
        bookings = self.service.my_bookings(self.user.id)
        self.my_list = {b.id: b for b in bookings}
        self.table.delete(*self.table.get_children())

        for b in bookings:
            self.table.insert("", "end", tags=("completed",) if b.status == "Completed" else (), values=(
                b.id, b.pitch, b.address, b.date,
                f"From {hour_label(b.start_hour)} to {hour_label(b.end_hour)}",
                f"{b.price:.2f} EGP", b.status, "Cancel" if b.status == "Confirmed" else "-"))

    def book(self):
        pitch_name = self.pitch.get()
        day = self.date_entry.get().strip()
        start_hour, end_hour = TIME_HOURS[self.start.get()], TIME_HOURS[self.end.get()]

        try:
            total = self.service.validate_booking(self.user.id, pitch_name, day, start_hour, end_hour)
        except ValidationError as error:
            messagebox.showwarning("Error", str(error))
            return

        if not messagebox.askyesno("Confirm Booking", f"Total price: {total:.2f} EGP\nConfirm this booking?"):
            return

        try:
            self.service.create_booking(self.user.id, pitch_name, day, start_hour, end_hour)
        except ValidationError as error:
            messagebox.showwarning("Error", str(error))
            return

        self.show_bookings()
        self.show_availability()
        messagebox.showinfo("Success", "Booking confirmed successfully!")

    def cancel_booking(self, booking):
        try:
            self.service.ensure_cancellable(booking)
        except ValidationError as error:
            messagebox.showinfo("Information", str(error))
            return

        if not messagebox.askyesno("Cancel Booking", f"Are you sure you want to cancel booking #{booking.id}?"):
            return
        try:
            self.service.cancel_booking(booking, self.user.id)
        except ValidationError as error:
            messagebox.showwarning("Error", str(error))
            return
        self.show_bookings()
        self.show_availability()
        messagebox.showinfo("Success", "Booking cancelled.")

    def on_table_click(self, event):
        item = self.table.identify_row(event.y)
        column = self.table.identify_column(event.x)
        if item and column == "#8":
            booking = self.my_list.get(int(self.table.item(item, "values")[0]))
            if booking and booking.status == "Confirmed":
                self.cancel_booking(booking)


# ============ TOURNAMENTS ============
class TournamentsPage:
    """Teams of the tournament with their stage and points.
    Every user can add a team; the admin sets points / stage and removes teams."""

    def __init__(self, parent, service, current_user):
        self.parent = parent
        self.service = service
        self.is_admin = current_user.role == "admin"

        page = ctk.CTkFrame(parent, fg_color=BG)
        page.pack(fill="both", expand=True)
        main = ctk.CTkFrame(page, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=28, pady=8)

        title_row = ctk.CTkFrame(main, fg_color="transparent")
        title_row.pack(anchor="w", pady=(14, 10))
        ctk.CTkLabel(title_row, text="🏆", font=("Arial", 30), text_color=NEON).pack(side="left", padx=(0, 12))
        titles = ctk.CTkFrame(title_row, fg_color="transparent")
        titles.pack(side="left")
        ctk.CTkLabel(titles, text="Tournaments", font=("Arial", 24, "bold"), text_color=TEXT).pack(anchor="w")
        ctk.CTkLabel(titles, text="Teams, stages and points", font=("Arial", 12),
                     text_color=MUTED).pack(anchor="w")

        body = ctk.CTkFrame(main, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=3, uniform="content")
        body.grid_columnconfigure(1, weight=2, uniform="content")
        body.grid_rowconfigure(0, weight=1)
        left = ctk.CTkFrame(body, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        # ---- standings
        table_body = card(left, "Tournament Standings", "▥", fill="both")
        self.tree = make_tree(table_body, ["#", "Team", "Stage", "Points"], [0.5, 2.5, 1.6, 0.8],
                              height=14, select=True)
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        # ---- add team (everyone)
        add_body = card(right, "Add Team", "＋")
        self.team_entry = tool_entry(add_body, "Enter team name...", width=100)
        self.team_entry.pack(fill="x", pady=(0, 8))
        tool_button(add_body, "＋  Add Team", "green", self.add_team, width=100).pack(fill="x")

        # ---- admin tools
        if self.is_admin:
            ctk.CTkLabel(right, text="🛡  Admin Tools", fg_color=NEON_SOFT, text_color=NEON, corner_radius=7,
                         font=("Arial", 12, "bold"), height=26).pack(anchor="w", pady=(2, 6))
            admin_body = card(right, "Manage Team", "⚙")

            self.team_combo = tool_combo(admin_body, ["No teams yet"], width=100)
            self.team_combo.pack(fill="x", pady=(0, 8))

            self.points_entry = tool_entry(admin_body, "New points", width=100)
            self.points_entry.pack(fill="x", pady=(0, 6))
            tool_button(admin_body, "Set Points", "amber", self.set_points, width=100).pack(fill="x", pady=(0, 10))

            self.stage_combo = tool_combo(admin_body, STAGES, width=100)
            self.stage_combo.set(STAGES[0])
            self.stage_combo.pack(fill="x", pady=(0, 6))
            tool_button(admin_body, "Set Stage", "amber", self.set_stage, width=100).pack(fill="x", pady=(0, 10))

            tool_button(admin_body, "✕  Delete Team", "red", self.delete_team, width=100).pack(fill="x")

        self.refresh()

    def refresh(self):
        teams = self.service.list_teams()
        fill_tree(self.tree, [[i, t.name, t.stage, t.points] for i, t in enumerate(teams, 1)], "No teams yet")
        if self.is_admin:
            names = [t.name for t in teams]
            self.team_combo.configure(values=names or ["No teams yet"])
            if self.team_combo.get() not in names:
                self.team_combo.set(names[0] if names else "No teams yet")

    def selected_team(self):
        name = self.team_combo.get()
        return "" if name == "No teams yet" else name

    def on_select(self, event=None):
        selection = self.tree.selection()
        if not (self.is_admin and selection):
            return
        values = self.tree.item(selection[0], "values")
        if values[1]:
            self.team_combo.set(values[1])
            self.stage_combo.set(values[2])
            self.points_entry.delete(0, "end")
            self.points_entry.insert(0, values[3])

    def add_team(self):
        try:
            self.service.add_team(self.team_entry.get())
        except ValidationError as error:
            messagebox.showwarning("Warning", str(error))
            return
        self.team_entry.delete(0, "end")
        self.refresh()

    def set_points(self):
        try:
            self.service.set_score(self.selected_team(), self.points_entry.get())
        except ValidationError as error:
            messagebox.showwarning("Warning", str(error))
            return
        self.refresh()

    def set_stage(self):
        try:
            self.service.set_stage(self.selected_team(), self.stage_combo.get())
        except ValidationError as error:
            messagebox.showwarning("Warning", str(error))
            return
        self.refresh()

    def delete_team(self):
        name = self.selected_team()
        if name and not messagebox.askyesno("Delete Team", f"Delete {name} from the tournament?"):
            return
        try:
            self.service.delete_team(name)
        except ValidationError as error:
            messagebox.showwarning("Warning", str(error))
            return
        self.refresh()


# ============ (ADMIN) USERS ============
class UsersPage:
    def __init__(self, parent, service):
        self.parent = parent
        self.service = service

        page_title(parent, "Users")
        body = panel(parent)
        body.pack(fill="both", expand=True, padx=28, pady=(0, 12))
        self.tree = make_tree(body, ["ID", "Username", "Phone", "Role"], [0.6, 2, 2, 1],
                              height=16, select=True)
        self.tree.pack(fill="both", expand=True, padx=12, pady=12)

        tool_button(parent, "✕ Delete User", "red", self.delete_user, width=170).pack(
            anchor="e", padx=28, pady=(0, 20))
        self.refresh()

    def refresh(self):
        fill_tree(self.tree, [[u.id, u.username, u.phone, u.role] for u in self.service.list_users()])

    def delete_user(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Select a user first")
            return
        user_id, username = self.tree.item(selection[0], "values")[:2]
        if not messagebox.askyesno("Delete User",
                                   f"Delete the account {username}?\nHis booked hours become free again."):
            return
        try:
            self.service.delete_user(int(user_id))
        except ValidationError as error:
            messagebox.showwarning("Warning", str(error))
            return
        self.refresh()


# ============ (ADMIN) REPORTS ============
class ReportsPage:
    def __init__(self, parent, service):
        self.parent = parent
        report = service.report()

        page_title(parent, "Reports")

        stats = ctk.CTkFrame(parent, fg_color="transparent")
        stats.pack(fill="x", padx=28, pady=(0, 14))
        for column, (title, value) in enumerate((("Users", report["users"]),
                                                 ("Booked Hours", report["hours"]),
                                                 ("Total Revenue", f"{report['revenue']:g} EGP"))):
            stats.grid_columnconfigure(column, weight=1, uniform="stat")
            box = panel(stats)
            box.grid(row=0, column=column, sticky="nsew", padx=6)
            ctk.CTkLabel(box, text=str(value), font=("Arial", 30, "bold"), text_color=NEON).pack(pady=(16, 0))
            ctk.CTkLabel(box, text=title, font=("Arial", 13), text_color=MUTED).pack(pady=(0, 16))

        tables = ctk.CTkFrame(parent, fg_color="transparent")
        tables.pack(fill="both", expand=True, padx=22, pady=(0, 20))
        tables.grid_columnconfigure((0, 1), weight=1, uniform="tables")
        tables.grid_rowconfigure(0, weight=1)

        for column, (title, icon, headers, rows) in enumerate((
                ("Revenue by Month", "▤", ["Month", "Booked Hours", "Revenue"], report["by_month"]),
                ("Revenue by Pitch", "⚽", ["Pitch", "Booked Hours", "Revenue"], report["by_pitch"]))):
            holder = ctk.CTkFrame(tables, fg_color="transparent")
            holder.grid(row=0, column=column, sticky="nsew", padx=6)
            body = card(holder, title, icon, fill="both")
            tree = make_tree(body, headers, [2, 1.5, 1.5], height=12)
            tree.pack(fill="both", expand=True)
            fill_tree(tree, [[name, hours, f"{money:g} EGP"] for name, hours, money in rows], "No bookings yet")


# ============ MAIN WINDOW + NAVIGATION ============
class App(ctk.CTk):
    def __init__(self, service):
        super().__init__()
        self.service = service
        self.title("SPORT APP - Fields & Tournaments System")
        self.geometry("1280x800")
        self.minsize(1100, 720)
        self.configure(fg_color=BG)
        self.nav_buttons = {}
        self.show_login()

    def show_login(self):
        for w in self.winfo_children():
            w.destroy()
        LoginPage(self, self.service, on_login=self.show_dashboard)

    # ---- sidebar menu per role: (key, text)
    @staticmethod
    def menu_for(role):
        if role == "admin":
            return [("home", "Home"),
                    ("pitches", "Manage Stadiums"),
                    ("all_bookings", "All Bookings"),
                    ("tournaments", "Tournaments"),
                    ("users", "Users"),
                    ("reports", "Reports")]
        return [("home", "Home"),
                ("booking", "Book Field"),
                ("tournaments", "Tournaments")]

    def nav_button(self, parent, key, text):
        button = ctk.CTkButton(parent, text=text, command=lambda: self.navigate(key), height=46,
                               corner_radius=23, anchor="w", fg_color="transparent",
                               hover_color=NEON_SOFT, text_color=TEXT, font=("Arial", 13, "bold"))
        button.pack(fill="x", padx=14, pady=5)
        self.nav_buttons[key] = button

    def set_active(self, active_key):
        for key, button in self.nav_buttons.items():
            if key == active_key:
                button.configure(fg_color=NEON, hover_color=NEON_HOVER, text_color=DARK_TEXT)
            else:
                button.configure(fg_color="transparent", hover_color=NEON_SOFT, text_color=TEXT)

    def show_dashboard(self, user):
        self.user = user
        for w in self.winfo_children():
            w.destroy()
        self.nav_buttons = {}

        sidebar = ctk.CTkFrame(self, fg_color=SIDEBAR, width=240, corner_radius=0)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        ctk.CTkLabel(sidebar, text="⚽ SPORT APP", font=("Arial", 22, "bold"), text_color=NEON).pack(pady=(30, 4))
        ctk.CTkLabel(sidebar, text=f"Hi, {user.username} ({user.role})", font=("Arial", 13),
                     text_color=MUTED).pack(pady=(0, 26))

        for key, text in self.menu_for(user.role):
            self.nav_button(sidebar, key, text)

        ctk.CTkButton(sidebar, text="Logout", fg_color="transparent", hover_color=RED_HOVER, border_width=2,
                      border_color=RED, text_color=RED, height=44, corner_radius=22, font=("Arial", 13, "bold"),
                      command=self.show_login).pack(side="bottom", fill="x", padx=14, pady=22)

        self.content = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.content.pack(side="right", fill="both", expand=True)
        self.navigate("home")

    def navigate(self, key):
        """Open a page inside the content area."""
        for w in self.content.winfo_children():
            w.destroy()

        if key == "home":
            self.show_home(self.user)
        elif key == "pitches":
            PitchesPage(self.content, self.service)
        elif key == "all_bookings":
            AllBookingsPage(self.content, self.service)
        elif key == "booking":
            BookingPage(self.content, self.service, self.user)
        elif key == "tournaments":
            TournamentsPage(self.content, self.service, self.user)
        elif key == "users":
            UsersPage(self.content, self.service)
        elif key == "reports":
            ReportsPage(self.content, self.service)

        self.set_active(key)

    def show_home(self, user):
        Banner(self.content, user.username).pack(fill="x")

        cards = ctk.CTkFrame(self.content, fg_color=BG)
        cards.pack(fill="x", padx=17, pady=18)

        if user.role == "admin":
            items = [("⚽", "Stadiums", "Pitches and hours", "pitches"),
                     ("▤", "All Bookings", "Search and cancel", "all_bookings"),
                     ("★", "Tournaments", "Teams and points", "tournaments"),
                     ("☺", "Users", "Accounts", "users"),
                     ("▦", "Reports", "Revenue and stats", "reports")]
        else:
            items = [("▦", "Book Field", "Reserve your hour", "booking"),
                     ("★", "Tournaments", "Teams and points", "tournaments")]

        for column, (icon, title, desc, key) in enumerate(items):
            cards.grid_columnconfigure(column, weight=1, uniform="card")
            f = ctk.CTkFrame(cards, fg_color=CARD, corner_radius=20, border_width=1, border_color=BORDER)
            f.grid(row=0, column=column, sticky="nsew", padx=8)
            ctk.CTkLabel(f, text=icon, width=54, height=54, corner_radius=27, fg_color=NEON_SOFT, text_color=NEON,
                         font=("Segoe UI Symbol", 24)).pack(pady=(20, 8))
            ctk.CTkLabel(f, text=title, font=("Arial", 18, "bold"), text_color=TEXT).pack()
            ctk.CTkLabel(f, text=desc, font=("Arial", 12), text_color=MUTED).pack()
            primary_button(f, "Open", lambda k=key: self.navigate(k), height=38).pack(fill="x", padx=18, pady=(14, 18))