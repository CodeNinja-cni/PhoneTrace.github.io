"""
phone_locator.py — Beautiful UI rebuild
────────────────────────────────────────
Same lookup.py logic, completely redesigned interface.

Run:  python phone_locator.py
Need: pip install customtkinter phonenumbers
"""

import threading
import tkinter as tk
import tkinter.font as tkfont

import customtkinter as ctk

from lookup import LookupResult, PhoneLookupError, lookup_number

# ══════════════════════════════════════════════════════
#  PALETTE
# ══════════════════════════════════════════════════════
BG          = "#0B0F1A"   # deep navy-black
SURFACE     = "#111827"   # card background
SURFACE2    = "#1A2235"   # raised rows inside cards
SURFACE3    = "#1F2A40"   # hover / active tint
BORDER      = "#1E2D45"
BORDER_H    = "#2E4268"

GREEN       = "#00E5A0"   # signal lock — success
GREEN_DIM   = "#052E20"
GREEN_MID   = "#00B87E"
BLUE        = "#4EA8FF"   # accent — country / region field
PURPLE      = "#A78BFA"   # accent — carrier field
AMBER       = "#FFC107"   # accent — warning / unconfirmed
RED         = "#FF4D6D"   # error
RED_DIM     = "#2A0E18"
CYAN        = "#38BDF8"   # timezone accent
GOLD        = "#F59E0B"   # E.164 / format row accent

TEXT        = "#EEF2FF"
TEXT_MUTED  = "#8896A9"
TEXT_FAINT  = "#3D5068"

# ══════════════════════════════════════════════════════
#  FONTS  (safe cross-platform fallbacks)
# ══════════════════════════════════════════════════════
HEAD  = "Segoe UI"     # Windows; falls back gracefully on Mac/Linux
MONO  = "Consolas"     # Windows; "Courier New" on others if missing

# Per-row accent colours & icons for the result fields
FIELD_META = {
    "COUNTRY / REGION": (BLUE,   "🌍"),
    "CARRIER":          (PURPLE, "📡"),
    "NUMBER TYPE":      (GREEN,  "📱"),
    "COUNTRY CODE":     (CYAN,   "🔢"),
    "TIMEZONE":         (CYAN,   "🕐"),
    "E.164 FORMAT":     (GOLD,   "🔗"),
}


# ══════════════════════════════════════════════════════
#  HELPER — draw a canvas radial ring (radar)
# ══════════════════════════════════════════════════════
def _make_radar_canvas(parent, size=110):
    """Return a tk.Canvas with a layered radar-ring graphic."""
    c = tk.Canvas(parent, width=size, height=size,
                  bg=SURFACE, highlightthickness=0)
    cx = cy = size // 2
    rings = [
        (cx - 8,  cy - 8,  cx + 8,  cy + 8,  GREEN,   2.5),
        (cx - 22, cy - 22, cx + 22, cy + 22, GREEN,   1.5),
        (cx - 38, cy - 38, cx + 38, cy + 38, GREEN_MID, 1.0),
        (cx - 50, cy - 50, cx + 50, cy + 50, BORDER_H, 0.8),
    ]
    for x0, y0, x1, y1, col, w in rings:
        c.create_oval(x0, y0, x1, y1, outline=col, width=w)
    # crosshair lines
    c.create_line(cx, cy - 50, cx, cy - 8,  fill=GREEN, width=1)
    c.create_line(cx, cy + 8,  cx, cy + 50, fill=GREEN, width=1)
    c.create_line(cx - 50, cy, cx - 8,  cy, fill=GREEN, width=1)
    c.create_line(cx + 8,  cy, cx + 50, cy, fill=GREEN, width=1)
    return c


class PhoneLocatorApp(ctk.CTk):

    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")

        self.title("PhoneTrace — Number Intelligence")
        self.geometry("540x820")
        self.minsize(480, 720)
        self.resizable(True, True)
        self.configure(fg_color=BG)

        self._scan_job   = None
        self._reveal_job = None
        self._sweep_angle = 0
        self._result_rows = []

        self._build_fonts()
        self._build_ui()

    # ─────────────────────────────────────────
    #  FONTS
    # ─────────────────────────────────────────
    def _build_fonts(self):
        self.fnt_hero    = ctk.CTkFont(family=HEAD, size=26, weight="bold")
        self.fnt_sub     = ctk.CTkFont(family=HEAD, size=12)
        self.fnt_tag     = ctk.CTkFont(family=HEAD, size=10, weight="bold")
        self.fnt_label   = ctk.CTkFont(family=HEAD, size=10, weight="bold")
        self.fnt_value   = ctk.CTkFont(family=MONO, size=13, weight="bold")
        self.fnt_value_lg= ctk.CTkFont(family=MONO, size=18, weight="bold")
        self.fnt_entry   = ctk.CTkFont(family=MONO, size=17)
        self.fnt_btn     = ctk.CTkFont(family=HEAD, size=14, weight="bold")
        self.fnt_status  = ctk.CTkFont(family=HEAD, size=11, weight="bold")
        self.fnt_footer  = ctk.CTkFont(family=HEAD, size=9)
        self.fnt_number  = ctk.CTkFont(family=MONO, size=22, weight="bold")
        self.fnt_badge   = ctk.CTkFont(family=HEAD, size=11, weight="bold")
        self.fnt_empty   = ctk.CTkFont(family=HEAD, size=13)

    # ─────────────────────────────────────────
    #  TOP LEVEL LAYOUT
    # ─────────────────────────────────────────
    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # scrollable outer container
        self.scroll = ctk.CTkScrollableFrame(
            self, fg_color=BG, scrollbar_button_color=BORDER,
            scrollbar_button_hover_color=BORDER_H
        )
        self.scroll.grid(row=0, column=0, sticky="nsew")
        self.scroll.grid_columnconfigure(0, weight=1)

        self._build_hero(self.scroll)
        self._build_search(self.scroll)
        self._build_status(self.scroll)
        self._build_results_area(self.scroll)
        self._build_footer(self.scroll)

    # ─────────────────────────────────────────
    #  HERO BANNER
    # ─────────────────────────────────────────
    def _build_hero(self, parent):
        hero = ctk.CTkFrame(parent, fg_color=SURFACE, corner_radius=16,
                            border_width=1, border_color=BORDER)
        hero.grid(row=0, column=0, sticky="ew", padx=18, pady=(18, 10))
        hero.grid_columnconfigure(1, weight=1)

        # radar graphic on the left
        radar_wrap = ctk.CTkFrame(hero, fg_color=SURFACE, width=110)
        radar_wrap.grid(row=0, column=0, rowspan=2, padx=(18, 0), pady=18, sticky="n")
        self._radar_canvas = _make_radar_canvas(radar_wrap, size=110)
        self._radar_canvas.pack()

        # title + subtitle on the right
        right = ctk.CTkFrame(hero, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=18, pady=18)
        right.grid_columnconfigure(0, weight=1)

        # "LIVE" pill badge
        pill = ctk.CTkFrame(right, fg_color=GREEN_DIM, corner_radius=50,
                            border_width=1, border_color=GREEN)
        pill.grid(row=0, column=0, sticky="w", pady=(0, 10))
        self._live_dot = ctk.CTkLabel(
            pill, text="●", font=ctk.CTkFont(size=9),
            text_color=GREEN, width=10
        )
        self._live_dot.pack(side="left", padx=(8, 2), pady=4)
        ctk.CTkLabel(
            pill, text="SIGNAL ACTIVE", font=self.fnt_tag,
            text_color=GREEN
        ).pack(side="left", padx=(0, 10), pady=4)

        ctk.CTkLabel(
            right, text="PhoneTrace",
            font=self.fnt_hero, text_color=TEXT, anchor="w"
        ).grid(row=1, column=0, sticky="w")

        ctk.CTkLabel(
            right,
            text="Number Intelligence System\nCountry · Carrier · Timezone · Type",
            font=self.fnt_sub, text_color=TEXT_MUTED,
            anchor="w", justify="left"
        ).grid(row=2, column=0, sticky="w", pady=(4, 0))

        # start live-dot blink
        self._blink_live_dot(True)
        # start slow radar sweep
        self._sweep_radar()

    def _blink_live_dot(self, on: bool):
        self._live_dot.configure(text_color=GREEN if on else GREEN_DIM)
        self.after(700, self._blink_live_dot, not on)

    def _sweep_radar(self):
        """Animate a sweeping line on the radar canvas."""
        c = self._radar_canvas
        c.delete("sweep")
        cx = cy = 55
        import math
        angle_rad = math.radians(self._sweep_angle)
        x_end = cx + 48 * math.cos(angle_rad)
        y_end = cy - 48 * math.sin(angle_rad)
        # fading trail: draw 3 lines with decreasing alpha approximated by colour
        trail_colors = ["#052E20", "#083D28", "#0A5236"]
        for i, col in enumerate(trail_colors):
            trail_angle = math.radians(self._sweep_angle - (i + 1) * 18)
            tx = cx + 48 * math.cos(trail_angle)
            ty = cy - 48 * math.sin(trail_angle)
            c.create_line(cx, cy, tx, ty, fill=col, width=2, tags="sweep")
        c.create_line(cx, cy, x_end, y_end, fill=GREEN, width=2, tags="sweep")
        self._sweep_angle = (self._sweep_angle + 6) % 360
        self.after(30, self._sweep_radar)

    # ─────────────────────────────────────────
    #  SEARCH CARD
    # ─────────────────────────────────────────
    def _build_search(self, parent):
        card = ctk.CTkFrame(parent, fg_color=SURFACE, corner_radius=16,
                            border_width=1, border_color=BORDER)
        card.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 10))
        card.grid_columnconfigure(0, weight=1)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.grid(row=0, column=0, sticky="ew", padx=20, pady=20)
        inner.grid_columnconfigure(0, weight=1)

        # label + country code hint row
        lbl_row = ctk.CTkFrame(inner, fg_color="transparent")
        lbl_row.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        lbl_row.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            lbl_row, text="ENTER PHONE NUMBER",
            font=self.fnt_label, text_color=TEXT_MUTED, anchor="w"
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            lbl_row, text="Include + and country code",
            font=self.fnt_footer, text_color=TEXT_FAINT, anchor="e"
        ).grid(row=0, column=1, sticky="e")

        # entry
        self.entry = ctk.CTkEntry(
            inner,
            placeholder_text="+234 801 234 5678",
            font=self.fnt_entry,
            height=52,
            corner_radius=12,
            fg_color=SURFACE2,
            border_color=BORDER,
            border_width=1.5,
            text_color=TEXT,
            placeholder_text_color=TEXT_FAINT,
        )
        self.entry.grid(row=1, column=0, sticky="ew")
        self.entry.bind("<Return>",   lambda e: self._on_locate())
        self.entry.bind("<FocusIn>",  lambda e: self.entry.configure(border_color=GREEN))
        self.entry.bind("<FocusOut>", lambda e: self.entry.configure(border_color=BORDER))

        # quick-dial chips row
        chips_row = ctk.CTkFrame(inner, fg_color="transparent")
        chips_row.grid(row=2, column=0, sticky="w", pady=(10, 0))
        ctk.CTkLabel(
            chips_row, text="Try:", font=self.fnt_footer,
            text_color=TEXT_FAINT
        ).pack(side="left", padx=(0, 6))
        for sample in ["+1 202 555 0164", "+44 7911 123456", "+234 801 234 5678"]:
            ctk.CTkButton(
                chips_row, text=sample,
                font=self.fnt_footer,
                height=24, corner_radius=50,
                fg_color=SURFACE3, hover_color=BORDER_H,
                text_color=TEXT_MUTED, border_width=1, border_color=BORDER,
                command=lambda s=sample: self._fill_sample(s)
            ).pack(side="left", padx=(0, 6))

        # locate button
        self.locate_btn = ctk.CTkButton(
            inner,
            text="▶  Locate Number",
            font=self.fnt_btn,
            height=50,
            corner_radius=12,
            fg_color=GREEN,
            hover_color=GREEN_MID,
            text_color="#030F09",
            command=self._on_locate,
        )
        self.locate_btn.grid(row=3, column=0, sticky="ew", pady=(14, 0))

    def _fill_sample(self, number: str):
        self.entry.delete(0, "end")
        self.entry.insert(0, number)
        self.entry.configure(border_color=GREEN)

    # ─────────────────────────────────────────
    #  STATUS BAR
    # ─────────────────────────────────────────
    def _build_status(self, parent):
        self.status_card = ctk.CTkFrame(
            parent, fg_color=SURFACE2, corner_radius=10,
            border_width=1, border_color=BORDER
        )
        self.status_card.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 10))
        self.status_card.grid_columnconfigure(1, weight=1)

        self.status_icon = ctk.CTkLabel(
            self.status_card, text="○", font=ctk.CTkFont(size=14),
            text_color=TEXT_FAINT, width=24
        )
        self.status_icon.grid(row=0, column=0, padx=(14, 0), pady=10)

        self.status_txt = ctk.CTkLabel(
            self.status_card, text="Ready — paste or type a number above.",
            font=self.fnt_status, text_color=TEXT_FAINT, anchor="w"
        )
        self.status_txt.grid(row=0, column=1, sticky="w", padx=(8, 14), pady=10)

    # ─────────────────────────────────────────
    #  RESULTS AREA
    # ─────────────────────────────────────────
    def _build_results_area(self, parent):
        self.results_outer = ctk.CTkFrame(parent, fg_color="transparent")
        self.results_outer.grid(row=3, column=0, sticky="ew", padx=18)
        self.results_outer.grid_columnconfigure(0, weight=1)
        self._show_idle()

    # ─── idle / empty state ───────────────────
    def _show_idle(self):
        self._clear_results()
        idle = ctk.CTkFrame(
            self.results_outer, fg_color=SURFACE, corner_radius=16,
            border_width=1, border_color=BORDER
        )
        idle.grid(row=0, column=0, sticky="ew")
        idle.grid_columnconfigure(0, weight=1)

        inner = ctk.CTkFrame(idle, fg_color="transparent")
        inner.pack(pady=36)

        ctk.CTkLabel(
            inner, text="📡", font=ctk.CTkFont(size=36),
            text_color=TEXT_FAINT
        ).pack()
        ctk.CTkLabel(
            inner, text="Signal results appear here",
            font=self.fnt_empty, text_color=TEXT_FAINT
        ).pack(pady=(8, 2))
        ctk.CTkLabel(
            inner, text="Enter a phone number and press Locate.",
            font=self.fnt_footer, text_color=TEXT_FAINT
        ).pack()

    # ─── error state ──────────────────────────
    def _show_error(self, message: str):
        self._clear_results()
        card = ctk.CTkFrame(
            self.results_outer, fg_color=RED_DIM, corner_radius=14,
            border_width=1, border_color=RED
        )
        card.grid(row=0, column=0, sticky="ew")
        card.grid_columnconfigure(0, weight=1)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=18, pady=16)

        ctk.CTkLabel(
            inner, text="✕  Signal not found",
            font=self.fnt_badge, text_color=RED, anchor="w"
        ).pack(anchor="w")
        ctk.CTkLabel(
            inner, text=message, font=self.fnt_sub,
            text_color=TEXT_MUTED, anchor="w", justify="left", wraplength=440
        ).pack(anchor="w", pady=(6, 0))

    # ─── success state ────────────────────────
    def _show_results(self, result: LookupResult):
        self._clear_results()
        valid    = result.is_valid
        v_color  = GREEN if valid else AMBER
        v_bg     = GREEN_DIM if valid else "#2D1F00"
        v_border = GREEN if valid else AMBER
        v_icon   = "✓" if valid else "!"
        v_text   = "Valid · Allocated Number" if valid else "Possible · Not Confirmed Valid"

        # ── top badge ──────────────────────────────
        badge_card = ctk.CTkFrame(
            self.results_outer, fg_color=v_bg, corner_radius=12,
            border_width=1, border_color=v_border
        )
        badge_card.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        badge_card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            badge_card, text=v_icon, font=ctk.CTkFont(size=18),
            text_color=v_color, width=36
        ).grid(row=0, column=0, padx=(14, 0), pady=14)
        ctk.CTkLabel(
            badge_card, text=v_text, font=self.fnt_badge,
            text_color=v_color, anchor="w"
        ).grid(row=0, column=1, sticky="w", padx=8, pady=14)

        # ── formatted number display ───────────────
        num_card = ctk.CTkFrame(
            self.results_outer, fg_color=SURFACE, corner_radius=14,
            border_width=1, border_color=BORDER
        )
        num_card.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        num_card.grid_columnconfigure(0, weight=1)

        num_inner = ctk.CTkFrame(num_card, fg_color="transparent")
        num_inner.pack(fill="x", padx=18, pady=16)

        ctk.CTkLabel(
            num_inner, text="IDENTIFIED NUMBER",
            font=self.fnt_label, text_color=TEXT_FAINT, anchor="w"
        ).pack(anchor="w", pady=(0, 6))

        num_row = ctk.CTkFrame(num_inner, fg_color="transparent")
        num_row.pack(fill="x")
        ctk.CTkLabel(
            num_row, text=result.international_format,
            font=self.fnt_number, text_color=GREEN, anchor="w"
        ).pack(side="left")

        # national format pill
        nat_pill = ctk.CTkFrame(num_row, fg_color=SURFACE2, corner_radius=50,
                                border_width=1, border_color=BORDER)
        nat_pill.pack(side="left", padx=(14, 0))
        ctk.CTkLabel(
            nat_pill, text=result.national_format,
            font=self.fnt_footer, text_color=TEXT_MUTED
        ).pack(padx=10, pady=4)

        # ── data rows ─────────────────────────────
        rows_card = ctk.CTkFrame(
            self.results_outer, fg_color=SURFACE, corner_radius=14,
            border_width=1, border_color=BORDER
        )
        rows_card.grid(row=2, column=0, sticky="ew")
        rows_card.grid_columnconfigure(0, weight=1)

        rows_inner = ctk.CTkFrame(rows_card, fg_color="transparent")
        rows_inner.pack(fill="x", padx=14, pady=14)
        rows_inner.grid_columnconfigure(0, weight=1)

        data = [
            ("COUNTRY / REGION", result.region_description or "—"),
            ("CARRIER",          result.carrier_name),
            ("NUMBER TYPE",      result.number_type),
            ("COUNTRY CODE",     f"+{result.country_code}" +
                                 (f"  ({result.region_code})" if result.region_code else "")),
            ("TIMEZONE",         ", ".join(result.timezones) if result.timezones else "Not available"),
            ("E.164 FORMAT",     result.e164),
        ]

        self._result_rows = []
        for i, (label, value) in enumerate(data):
            accent, icon = FIELD_META.get(label, (BLUE, "·"))
            row = self._make_data_row(rows_inner, i, icon, label, value, accent)
            self._result_rows.append(row)

        # staggered reveal
        self._reveal_rows(0)

    def _make_data_row(self, parent, idx, icon, label, value, accent):
        row = ctk.CTkFrame(
            parent, fg_color=SURFACE2, corner_radius=10
        )
        row.grid(row=idx, column=0, sticky="ew", pady=(0, 7))
        row.grid_columnconfigure(1, weight=1)
        row.configure(fg_color=SURFACE2)  # start visible; reveal animates opacity via colour

        # coloured left bar
        bar = tk.Frame(row, width=3, bg=accent)
        bar.grid(row=0, column=0, sticky="ns", padx=(0, 0), pady=0, ipady=0)

        # icon
        ctk.CTkLabel(
            row, text=icon, font=ctk.CTkFont(size=16), width=32, anchor="center"
        ).grid(row=0, column=1, padx=(8, 0), pady=12)

        # label
        ctk.CTkLabel(
            row, text=label, font=self.fnt_label,
            text_color=TEXT_FAINT, width=120, anchor="w"
        ).grid(row=0, column=2, sticky="w", padx=(4, 8), pady=12)

        # value
        ctk.CTkLabel(
            row, text=value, font=self.fnt_value,
            text_color=TEXT, anchor="w", justify="left", wraplength=230
        ).grid(row=0, column=3, sticky="w", padx=(0, 14), pady=12)

        # right accent dot
        ctk.CTkLabel(
            row, text="●", font=ctk.CTkFont(size=7),
            text_color=accent, width=16, anchor="e"
        ).grid(row=0, column=4, padx=(0, 12), pady=12)

        row.grid_remove()  # hidden until stagger reveal
        return row

    def _reveal_rows(self, idx: int):
        if idx >= len(self._result_rows):
            return
        self._result_rows[idx].grid()
        self.after(80, self._reveal_rows, idx + 1)

    # ─────────────────────────────────────────
    #  FOOTER
    # ─────────────────────────────────────────
    def _build_footer(self, parent):
        ctk.CTkLabel(
            parent,
            text="⚡ Derived from public numbering-plan data only · No GPS · No live carrier ping · No address lookup",
            font=self.fnt_footer, text_color=TEXT_FAINT,
            wraplength=480, justify="center"
        ).grid(row=4, column=0, pady=(14, 20))

    # ─────────────────────────────────────────
    #  HELPERS
    # ─────────────────────────────────────────
    def _clear_results(self):
        for w in self.results_outer.winfo_children():
            w.destroy()
        self._result_rows = []

    def _set_status(self, icon, text, color):
        self.status_icon.configure(text=icon, text_color=color)
        self.status_txt.configure(text=text, text_color=color)
        self.status_card.configure(
            border_color=color if color != TEXT_FAINT else BORDER
        )

    # ─────────────────────────────────────────
    #  SCAN ANIMATION
    # ─────────────────────────────────────────
    def _start_scan(self):
        self._scan_frame = 0
        self._tick_scan()

    def _tick_scan(self):
        frames = ["◜", "◝", "◞", "◟", "○", "◔", "◑", "◕"]
        f = frames[self._scan_frame % len(frames)]
        dots = "." * ((self._scan_frame % 3) + 1)
        self._set_status(f, f"Scanning{dots}  Signal lock in progress", GREEN)
        self._scan_frame += 1
        self._scan_job = self.after(130, self._tick_scan)

    def _stop_scan(self):
        if self._scan_job:
            self.after_cancel(self._scan_job)
            self._scan_job = None

    # ─────────────────────────────────────────
    #  LOOKUP
    # ─────────────────────────────────────────
    def _on_locate(self):
        raw = self.entry.get().strip()
        if not raw:
            self._show_error("Paste or type a phone number first.")
            self._set_status("✕", "No number entered.", RED)
            return

        self.locate_btn.configure(state="disabled", text="Scanning…")
        self._start_scan()
        self._show_idle()

        threading.Thread(
            target=self._run_lookup, args=(raw,), daemon=True
        ).start()

    def _run_lookup(self, raw: str):
        try:
            result = lookup_number(raw, default_region="US")
            self.after(0, self._on_success, result)
        except PhoneLookupError as exc:
            self.after(0, self._on_failure, str(exc))
        except Exception as exc:
            self.after(0, self._on_failure, f"Unexpected error: {exc}")

    def _on_success(self, result: LookupResult):
        self._stop_scan()
        self.locate_btn.configure(state="normal", text="▶  Locate Number")
        self._show_results(result)
        msg = "Signal locked." if result.is_valid else "Signal locked (unconfirmed)."
        self._set_status("●", msg, GREEN if result.is_valid else AMBER)

    def _on_failure(self, message: str):
        self._stop_scan()
        self.locate_btn.configure(state="normal", text="▶  Locate Number")
        self._show_error(message)
        self._set_status("✕", "No signal — check the number and try again.", RED)


if __name__ == "__main__":
    app = PhoneLocatorApp()
    app.mainloop()