"""Compact Windows desktop controls; all setup lives in a separate window."""
from __future__ import annotations

from datetime import datetime
import logging
import queue
import sys
import time
import tkinter as tk
from tkinter import colorchooser, messagebox, ttk

from PIL import Image, ImageDraw, ImageTk

from . import settings
from .backend import Worker, validate_target
from .notifications import NotificationEngine, clean_config, FIELDS, TITLES
from .protocol import DirectBluetoothAdapter
from .i18n import LANGUAGES, get_language, set_language, tr, number, localize_number
from .tray import Tray, icon_image, icon_path

# Palette follows the supplied slate cup icon. Warm color is reserved for heat.
BG = '#F1F4F6'
PAPER = '#FFFFFF'
INK = '#20313C'
MUTED = '#526773'
LINE = '#D6DFE4'
SLATE = '#354B59'
DEEP = '#293D49'
SOFT = '#E4EBEF'
STEP_BG = '#EDF2F5'
PRESET_BG = '#F1F4F6'
PRIMARY = '#345E72'
HOVER = '#254B5E'
HEAT = '#F6D3A1'
GREEN = '#216747'
ERROR = '#9B392A'
FONT = 'Segoe UI' if sys.platform == 'win32' else 'DejaVu Sans'
STATES = {0:'Standby', 1:'Mug is empty', 2:'Filling', 3:'Cold · heating off',
          4:'Cooling down', 5:'Heating', 6:'At temperature', 7:'Warm · heating off'}


def label(parent, text='', *, variable=None, size=10, color=INK, bold=False, bg=BG, anchor='w', **kw):
    widget = tk.Label(parent, text=text, textvariable=variable, bg=bg, fg=color,
                      font=(FONT, size, 'bold' if bold else 'normal'), anchor=anchor, **kw)
    wrap = kw.get('wraplength', 0)
    if wrap and getattr(parent.winfo_toplevel(), '_ember_settings_window', False):
        # Respect the design's maximum line length, but wrap sooner in a narrow settings window.
        def fit_text(event):
            width = max(60, min(wrap, event.width - 4))
            if int(widget.cget('wraplength')) != width:
                widget.configure(wraplength=width)
        widget.bind('<Configure>', fit_text, add='+')
    return widget


def frame(parent, bg=BG, **kw):
    return tk.Frame(parent, bg=bg, **kw)


def rule(parent, *, bg=LINE, pady=10):
    frame(parent, bg, height=1).pack(fill='x', pady=pady)


def celsius(value, digits=None):
    return number(value, digits)


def window_icon(window, photo):
    # WM_SETICON through Tk supplies the actual multi-resolution ICO on Windows.
    if sys.platform == 'win32':
        try:
            window.iconbitmap(default=str(icon_path()))
            window.iconbitmap(str(icon_path()))
            return
        except tk.TclError:
            logging.exception('Could not set native ICO')
    window.iconphoto(True, photo)


def _surface_photo(root, fill, border=None, *, size=30, radius=8, backdrop=None):
    """Nine-slice assets, drawn from the palette; transparent, anti-aliased corners."""
    factor = 4
    im = Image.new('RGBA', (size*factor, size*factor), backdrop or (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, size*factor-1, size*factor-1), radius=radius*factor,
                                          fill=fill, outline=border or fill, width=factor)
    photo = ImageTk.PhotoImage(im.resize((size, size), Image.Resampling.LANCZOS), master=root)
    root._style_photos.append(photo)
    return photo


def _button_elements(root, style):
    for key, default, edge, hover, pressed, focused in (
        ('TButton', PAPER, LINE, '#EAF0F3', '#D6E1E6', PRIMARY),
        ('Primary.TButton', PRIMARY, PRIMARY, HOVER, DEEP, INK),
        ('Quiet.TButton', BG, BG, SOFT, SOFT, PRIMARY),
        ('Step.TButton', PAPER, '#D9E3E8', '#DCE7EC', '#D1DFE5', PRIMARY),
        ('Preset.TButton', PRESET_BG, PRESET_BG, '#E0E9EE', '#D1DFE5', PRIMARY),
        ('PresetSelected.TButton', '#DCE8EE', '#91AAB7', '#D0E0E7', '#C4D7E0', PRIMARY),
        ('Off.TButton', PAPER, LINE, '#F1F4F6', SOFT, PRIMARY),
    ):
        name = 'Ember.' + key + '.border'
        backdrop = STEP_BG if key == 'Step.TButton' else BG if key == 'Quiet.TButton' else PAPER
        disabled = STEP_BG if key == 'Step.TButton' else BG if key == 'Quiet.TButton' else PAPER if key == 'Primary.TButton' else SOFT
        disabled_edge = LINE if key == 'Primary.TButton' else disabled
        images = [_surface_photo(root, fill, border, size=24, radius=7, backdrop=backdrop) for fill, border in (
            (default, edge), (disabled, disabled_edge), (pressed, focused), (hover, edge), (default, focused))]
        style.element_create(name, 'image', images[0], ('disabled', images[1]), ('pressed', images[2]),
                             ('focus', images[4]), ('active', images[3]), border=8, padding=0, sticky='nsew')
        style.layout(key, [(name, {'sticky':'nswe', 'children': [
            ('Button.padding', {'sticky':'nswe', 'children': [('Button.label', {'sticky':'nswe'})]})]})])
    for key, fill, border in (('Readout.TFrame', SLATE, SLATE), ('Control.TFrame', PAPER, LINE),
                              ('Summary.TFrame', SOFT, SOFT), ('Stepper.TFrame', STEP_BG, STEP_BG)):
        name = 'Ember.' + key + '.surface'
        style.element_create(name, 'image', _surface_photo(root, fill, border, size=36, radius=11, backdrop=PAPER if key == 'Stepper.TFrame' else BG), border=13, padding=0, sticky='nsew')
        style.layout(key, [(name, {'sticky':'nswe', 'children': [('Frame.padding', {'sticky':'nswe'})]})])

    def check_photo(selected, disabled=False, active=False):
        from tkinter import font
        px = max(17, int(font.Font(root=root, family=FONT, size=10).metrics('linespace')*.95))
        scale = 4
        im = Image.new('RGBA', ((px+7)*scale, px*scale), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        fg = '#91A4AF' if disabled else PRIMARY
        d.rounded_rectangle((1*scale, 1*scale, (px-2)*scale, (px-2)*scale), radius=4*scale,
                            fill=fg if selected else '#EAF0F3' if active else PAPER,
                            outline=fg if selected or active else '#80949F', width=scale)
        if selected:
            d.line([(int(px*.25)*scale, int(px*.49)*scale), (int(px*.43)*scale, int(px*.66)*scale),
                    (int(px*.75)*scale, int(px*.31)*scale)], fill='white', width=2*scale, joint='curve')
        photo = ImageTk.PhotoImage(im.resize((px+7, px), Image.Resampling.LANCZOS), master=root)
        root._style_photos.append(photo)
        return photo
    style.element_create('Ember.Check.indicator', 'image', check_photo(False),
                         ('disabled', 'selected', check_photo(True, True)), ('disabled', check_photo(False, True)),
                         ('selected', check_photo(True)), ('active', check_photo(False, active=True)), sticky='w')
    style.layout('TCheckbutton', [('Checkbutton.padding', {'sticky':'nswe', 'children': [
        ('Ember.Check.indicator', {'side':'left', 'sticky':'w'}),
        ('Checkbutton.focus', {'side':'left', 'sticky':'w', 'children': [('Checkbutton.label', {'sticky':'nswe'})]})]})])


def configure_styles(root):
    style = ttk.Style(root)
    style.theme_use('clam')
    root._style_photos = []
    style.configure('.', font=(FONT, 10), background=BG, foreground=INK)
    style.configure('TButton', font=(FONT, 10), padding=(10, 7), background=PAPER,
                    foreground=INK, bordercolor=LINE, lightcolor=PAPER, darkcolor=PAPER,
                    relief='flat', focuscolor=PRIMARY, focusthickness=1)
    style.map('TButton', background=[('disabled', SOFT), ('pressed', '#D6E1E6'), ('active', '#EAF0F3')],
              foreground=[('disabled', '#687A85')], bordercolor=[('focus', PRIMARY)])
    style.configure('Primary.TButton', background=PRIMARY, foreground='white', bordercolor=PRIMARY,
                    lightcolor=PRIMARY, darkcolor=PRIMARY, focuscolor='white')
    style.map('Primary.TButton', background=[('disabled', SOFT), ('pressed', HOVER), ('active', HOVER)],
              foreground=[('disabled', '#687A85'), ('!disabled', 'white')], bordercolor=[('focus', INK)])
    style.configure('Quiet.TButton', background=BG, bordercolor=BG, lightcolor=BG, darkcolor=BG,
                    foreground=PRIMARY, padding=(4, 2), font=(FONT, 9))
    style.map('Quiet.TButton', background=[('disabled', BG), ('active', SOFT), ('pressed', SOFT)],
              foreground=[('disabled', '#687A85')], bordercolor=[('focus', PRIMARY)])
    for name, background, foreground in (
        ('Step.TButton', PAPER, PRIMARY),
        ('Preset.TButton', PRESET_BG, MUTED),
        ('PresetSelected.TButton', '#DCE8EE', '#254B5E'),
        ('Off.TButton', PAPER, MUTED),
    ):
        style.configure(name, background=background, foreground=foreground,
                        padding=(7, 7), font=(FONT, 10), focuscolor=PRIMARY)
        style.map(name, foreground=[('disabled', '#687A85')])
    style.configure('Step.TButton', padding=(8, 7))
    style.configure('PresetSelected.TButton', font=(FONT, 10, 'bold'))
    for name in ('TCombobox', 'TSpinbox', 'TEntry'):
        style.configure(name, padding=(8, 6), fieldbackground=PAPER, foreground=INK,
                        bordercolor=LINE, arrowsize=15, insertcolor=INK, selectbackground=PRIMARY,
                        selectforeground='white')
        style.map(name, fieldbackground=[('disabled', SOFT), ('readonly', PAPER)],
                  foreground=[('disabled', '#687A85'), ('readonly', INK)], bordercolor=[('focus', PRIMARY)])
    style.configure('TCheckbutton', background=PAPER, foreground=INK, font=(FONT, 10, 'bold'),
                    padding=(0, 3), focuscolor=PRIMARY, indicatorcolor=PAPER)
    style.map('TCheckbutton', background=[('active', PAPER)], indicatorcolor=[('selected', PRIMARY), ('!selected', PAPER)])
    style.configure('TNotebook', background=BG, borderwidth=0, bordercolor=LINE, lightcolor=PAPER, darkcolor=PAPER, tabmargins=(0, 0, 0, 0))
    style.configure('TNotebook.Tab', padding=(17, 10), background=SOFT, foreground=MUTED, borderwidth=0,
                    font=(FONT, 10), lightcolor=SOFT, darkcolor=SOFT, bordercolor=SOFT)
    style.map('TNotebook.Tab', background=[('selected', PAPER), ('active', '#E2E9ED')],
              foreground=[('selected', INK)], lightcolor=[('selected', PAPER), ('!selected', SOFT)],
              darkcolor=[('selected', PAPER), ('!selected', SOFT)], bordercolor=[('selected', PAPER), ('!selected', SOFT)],
              padding=[('selected', (17, 10)), ('!selected', (17, 10))], expand=[('selected', (0, 0, 0, 0))])
    style.configure('TSpinbox', arrowcolor=MUTED, background=PAPER, lightcolor=PAPER, darkcolor=PAPER)
    style.configure('Vertical.TScrollbar', background='#B7C7CF', troughcolor=PAPER, bordercolor=PAPER,
                    lightcolor='#B7C7CF', darkcolor='#B7C7CF', arrowcolor=MUTED, arrowsize=11)
    _button_elements(root, style)
    root.option_add('*TCombobox*Listbox.font', (FONT, 10))


def step_icon(root, plus, disabled=False):
    """Draw a consistent stroke icon rather than using a font glyph."""
    from tkinter import font
    size = max(19, round(font.Font(root=root, family=FONT, size=10).metrics('linespace') * 1.05))
    scale = 4
    im = Image.new('RGBA', (size*scale, size*scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    center = size*scale//2
    half = round(size*scale*.31)
    color = '#82949F' if disabled else PRIMARY
    width = max(5, round(size*scale*.105))
    d.line((center-half, center, center+half, center), fill=color, width=width)
    if plus:
        d.line((center, center-half, center, center+half), fill=color, width=width)
    photo = ImageTk.PhotoImage(im.resize((size, size), Image.Resampling.LANCZOS), master=root)
    root._style_photos.append(photo)
    return photo


def edit_temperature(value):
    if not value:
        return tr('Off')
    text = f'{value:.2f}'.rstrip('0')
    if text.endswith('.'):
        text += '0'
    return localize_number(text)


class ScrollPage(tk.Frame):
    """A settings page that still fits on smaller/high-DPI Windows displays."""
    def __init__(self, parent):
        super().__init__(parent, bg=PAPER)
        self.canvas = tk.Canvas(self, bg=PAPER, highlightthickness=0, borderwidth=0)
        self.scroll = ttk.Scrollbar(self, orient='vertical', command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.canvas.pack(side='left', fill='both', expand=True)
        self.body = frame(self.canvas, PAPER, padx=20, pady=16)
        self.item = self.canvas.create_window((0, 0), window=self.body, anchor='nw')
        self.canvas.bind('<Configure>', self._resize)
        self.body.bind('<Configure>', self._resize)

    def _resize(self, _event=None):
        self.canvas.itemconfigure(self.item, width=self.canvas.winfo_width())
        self.canvas.configure(scrollregion=self.canvas.bbox('all'))
        need = self.body.winfo_reqheight() > self.canvas.winfo_height() + 1
        if need and not self.scroll.winfo_ismapped():
            self.scroll.pack(side='right', fill='y')
        elif not need and self.scroll.winfo_ismapped():
            self.scroll.pack_forget()
            self.canvas.yview_moveto(0)

    def wheel(self, amount):
        if self.scroll.winfo_ismapped():
            self.canvas.yview_scroll(amount, 'units')


class SettingsWindow:
    def __init__(self, app, first=False):
        self.app = app
        self.first = first
        self.window = w = tk.Toplevel(app.root)
        w._ember_settings_window = True
        w.title(tr('EmberDesk · Settings'))
        w.configure(bg=BG)
        window_icon(w, app.photo)
        w.protocol('WM_DELETE_WINDOW', self.close)
        w.bind('<Escape>', lambda _: self.close())
        shell = frame(w, padx=20, pady=16)
        shell.pack(fill='both', expand=True)
        label(shell, tr('Settings'), size=19, bold=True).pack(fill='x')
        label(shell, tr('Pair your mug, choose notifications and configure EmberDesk.'), color=MUTED, size=10, wraplength=540, justify='left').pack(fill='x', pady=(3, 14))
        footer = frame(shell)
        footer.pack(side='bottom', fill='x')
        ttk.Button(footer, text=tr('Close'), command=self.close).pack(side='left')
        ttk.Button(footer, text=tr('Save'), style='Primary.TButton', command=self.save).pack(side='right')
        self.notice = tk.StringVar(value='')
        self.notice_label = label(shell, variable=self.notice, color=MUTED, size=9, justify='left', wraplength=500)
        self.notice_label.pack(side='bottom', fill='x', pady=(10, 4))
        self.tabs = ttk.Notebook(shell)
        self.tabs.pack(fill='both', expand=True)
        self.pages = []
        for title in (tr('Mug'), tr('Notifications'), tr('General')):
            page = ScrollPage(self.tabs)
            self.pages.append(page)
            self.tabs.add(page, text=title)
        self._device(self.pages[0].body, first)
        self._notifications(self.pages[1].body)
        self._general(self.pages[2].body)
        w.bind('<MouseWheel>', lambda e: self.pages[self.tabs.index('current')].wheel(-1 if e.delta > 0 else 1))
        w.bind('<Button-4>', lambda e: self.pages[self.tabs.index('current')].wheel(-1))
        w.bind('<Button-5>', lambda e: self.pages[self.tabs.index('current')].wheel(1))
        # Use the requested font pixel size to keep the form usable at high DPI.
        from tkinter import font
        scale = max(1.0, font.Font(root=w, family=FONT, size=10).metrics('linespace') / 17)
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
        width = min(int(610 * scale), sw - 50)
        height = min(int(765 * scale), sh - 90)
        w.minsize(min(480, width), min(420, height))
        w.geometry(f'{width}x{height}+{max(0,(sw-width)//2)}+{max(0,(sh-height)//2-20)}')
        self.sync()
        w.lift()
        w.focus_force()

    def _heading(self, parent, title, description=None):
        label(parent, title, size=13, bold=True, bg=PAPER).pack(fill='x')
        if description:
            label(parent, description, color=MUTED, size=9, bg=PAPER, wraplength=460, justify='left').pack(fill='x', pady=(3, 10))

    def _device(self, body, first):
        a = self.app
        self._heading(body, tr('Your Ember Mug'), tr('Pair your mug once. EmberDesk remembers your choice and connects automatically afterwards.'))
        saved = ttk.Frame(body, style='Summary.TFrame', padding=(12, 10))
        saved.pack(fill='x', pady=(0, 14))
        self.saved_text = tk.StringVar(value=tr('No mug paired yet'))
        label(saved, variable=self.saved_text, bg=SOFT, bold=True, wraplength=440, justify='left').pack(fill='x')
        label(saved, variable=a.status_text, bg=SOFT, color=MUTED, size=9).pack(fill='x', pady=(3, 0))
        label(body, tr('Available mugs'), bold=True, bg=PAPER).pack(fill='x')
        row = frame(body, PAPER)
        row.pack(fill='x', pady=(6, 0))
        self.choice = tk.StringVar(value=tr('Search for an Ember Mug'))
        self.combo = ttk.Combobox(row, textvariable=self.choice, state='disabled', width=25)
        self.combo.pack(side='left', fill='x', expand=True)
        self.combo.bind('<<ComboboxSelected>>', lambda _: self.sync())
        self.scan_button = ttk.Button(row, text=tr('Search'), command=a.scan)
        self.scan_button.pack(side='right', padx=(8, 0))
        label(body, tr('Turn on the mug. Disconnect it from your phone if necessary.'), bg=PAPER, size=9, color=MUTED, wraplength=460, justify='left').pack(fill='x', pady=(6, 9))
        actions = frame(body, PAPER)
        actions.pack(fill='x')
        self.connect_button = ttk.Button(actions, text=tr('Pair mug'), style='Primary.TButton', command=self.connect)
        self.connect_button.pack(side='left')
        self.forget_button = ttk.Button(actions, text=tr('Forget mug'), command=self.forget)
        self.forget_button.pack(side='right')
        rule(body, pady=18)
        self._heading(body, tr('Appearance'), tr('Change the identification LED color on your mug, if supported by your model.'))
        led = frame(body, PAPER)
        led.pack(fill='x')
        self.swatch = tk.Canvas(led, width=26, height=26, bg=PAPER, highlightthickness=0)
        self.swatch.pack(side='left', padx=(0, 8))
        self.swatch_id = self.swatch.create_oval(3, 3, 23, 23, fill=SOFT, outline=LINE)
        label(led, tr('LED color'), bg=PAPER).pack(side='left')
        self.led_button = ttk.Button(led, text=tr('Change color'), command=lambda: a.led(self.window))
        self.led_button.pack(side='right')
        if first:
            label(body, tr('Start by selecting Search, then choose Pair mug.'), bg=PAPER, color=PRIMARY, bold=True, wraplength=450, justify='left').pack(fill='x', pady=(18, 0))

    def _notifications(self, body):
        a = self.app
        heading = frame(body, PAPER)
        heading.pack(fill='x')
        label(heading, tr('Windows notifications'), size=13, bold=True, bg=PAPER).pack(side='left')
        ttk.Button(heading, text=tr('Test notification'), command=self.test).pack(side='right')
        label(body, tr('These work even when EmberDesk runs in the system tray. Enable the notifications you want to receive.'), color=MUTED, size=9, bg=PAPER, wraplength=460, justify='left').pack(fill='x', pady=(3, 10))
        cfg = a.engine.config
        self.enabled = {}
        self.fields = {}
        self.field_widgets = {}
        descriptions = {
            'drink': tr('Remind me about a filled mug that is off the charging coaster.'),
            'battery': tr('Warn me when the battery is low and the mug is off the charging coaster.'),
            'ready': tr('Notify me once when the drink reaches the set temperature.'),
            'cold': tr('Warn me when a filled mug off the charger stays cold for too long.'),
            'connection_lost': tr('Warn me if the connection to my mug is lost.'),
        }
        field_specs = {
            'drink': [('minutes', tr('After'), 'min'), ('repeat', tr('Repeat after'), tr('min (0 = off)'))],
            'battery': [('percent', tr('At or below'), '%')],
            'ready': [('tolerance', tr('Tolerance'), '°C')],
            'cold': [('temperature', tr('At or below'), '°C'), ('minutes', tr('For'), 'min')],
            'connection_lost': [('repeat', tr('Repeat after'), tr('min (0 = once)'))],
        }
        for i, key in enumerate(FIELDS):
            if i:
                rule(body, pady=7)
            v = self.enabled[key] = tk.BooleanVar(value=cfg[key]['enabled'])
            ttk.Checkbutton(body, text=tr(TITLES[key]), variable=v, command=lambda k=key: self.toggle_rule(k)).pack(anchor='w')
            label(body, descriptions[key], bg=PAPER, color=MUTED, size=9, wraplength=465, justify='left').pack(fill='x', pady=(0, 4))
            row = frame(body, PAPER)
            row.pack(fill='x')
            self.field_widgets[key] = []
            groups = []
            for field, title, unit in field_specs[key]:
                default, lo, hi, integer = FIELDS[key][field]
                value = self.fields[key, field] = tk.StringVar(value=str(cfg[key][field]))
                group = frame(row, PAPER)
                group.pack(side='left')
                groups.append(group)
                label(group, title, bg=PAPER, size=9).pack(side='left', padx=(0, 4))
                widget = ttk.Spinbox(group, from_=lo, to=hi, increment=1 if integer else .1,
                                     textvariable=value, width=5, font=(FONT, 10))
                widget.pack(side='left')
                self.field_widgets[key].append(widget)
                label(group, unit, bg=PAPER, color=MUTED, size=9).pack(side='left', padx=(4, 13))
            if len(groups) > 1:
                row._stacked = False
                def fit_fields(event, items=tuple(groups), container=row):
                    stacked = event.width < sum(item.winfo_reqwidth() for item in items)
                    if stacked != container._stacked:
                        container._stacked = stacked
                        for item in items:
                            item.pack_forget()
                            item.pack(side='top' if stacked else 'left', anchor='w', pady=(0, 3) if stacked else 0)
                row.bind('<Configure>', fit_fields, add='+')
            self.toggle_rule(key)
        rule(body, pady=10)
        label(body, tr('Except for connection loss, notifications require fresh mug readings. Windows may suppress notifications.'), bg=PAPER, size=9, color=MUTED, wraplength=465, justify='left').pack(fill='x')

    def _general(self, body):
        self._heading(body, tr('Startup'), tr('EmberDesk can start automatically in the background when you sign in to Windows.'))
        self.autostart = tk.BooleanVar(value=settings.startup_enabled())
        check = ttk.Checkbutton(body, text=tr('Start with Windows'), variable=self.autostart)
        check.pack(anchor='w')
        if sys.platform != 'win32':
            check.state(['disabled'])
        rule(body, pady=18)
        self._heading(body, tr('Language'), tr('Choose the language used by EmberDesk.'))
        self.language_combo = ttk.Combobox(body, state='readonly', width=22,
                                           values=(tr('English'), tr('Dutch')))
        self.language_combo.current(LANGUAGES.index(get_language()))
        self.language_combo.pack(anchor='w')
        rule(body, pady=18)
        self._heading(body, tr('Connection'))
        label(body, tr('Direct Bluetooth LE connection'), bg=PAPER, color=MUTED).pack(fill='x')
        label(body, tr('All data stays on your PC. No cloud account is required.'), bg=PAPER, color=MUTED, size=9, wraplength=460, justify='left').pack(fill='x', pady=(7, 0))
        rule(body, pady=18)
        from . import __version__
        label(body, f'EmberDesk {__version__}', bg=PAPER, bold=True).pack(fill='x')

    def toggle_rule(self, key):
        for widget in self.field_widgets[key]:
            widget.state(['!disabled'] if self.enabled[key].get() else ['disabled'])

    def show(self, tab=None):
        if tab is not None:
            self.tabs.select(tab)
        self.window.deiconify()
        self.window.lift()
        self.window.focus_force()

    def info(self, message, error=False):
        self.notice.set(message)
        self.notice_label.configure(fg=ERROR if error else MUTED)

    def update_devices(self):
        devices = self.app.devices
        self.combo['values'] = [f'{d.name} · {d.address[-8:]}' for d in devices]
        if devices:
            self.combo.current(0)
        else:
            self.choice.set(tr('No mug found') if self.app.status != 'scanning' else tr('Searching…'))
        self.sync()

    def sync(self):
        a = self.app
        busy = a.status in ('scanning', 'connecting') or a.writing
        saved = a.cfg.get('name') if a.cfg.get('address') else None
        self.saved_text.set(tr('Paired: {name}', name=saved or 'Ember Mug') if a.cfg.get('address') else tr('No mug paired yet'))
        self.scan_button.state(['disabled'] if busy else ['!disabled'])
        self.combo.configure(state='readonly' if a.devices and not busy else 'disabled')
        can_connect = not busy and 0 <= self.combo.current() < len(a.devices)
        if can_connect and a.connected and a.devices[self.combo.current()].address == a.address:
            can_connect = False
        self.connect_button.state(['!disabled'] if can_connect else ['disabled'])
        self.forget_button.state(['!disabled'] if (a.address or a.cfg.get('address')) and not busy else ['disabled'])
        self.led_button.state(['!disabled'] if a.connected and a.reading and a.reading.led and not a.writing else ['disabled'])
        self.swatch.itemconfigure(self.swatch_id, fill=(a.reading.led if a.reading and a.reading.led else SOFT))

    def connect(self):
        idx = self.combo.current()
        if 0 <= idx < len(self.app.devices):
            self.app.select_device(self.app.devices[idx])

    def forget(self):
        if messagebox.askyesno(tr('Forget mug'), tr('Remove the saved pairing? You can pair your mug again later.'), parent=self.window):
            self.app.disconnect()

    def form_config(self):
        raw = {key: {'enabled': self.enabled[key].get(), **{f: self.fields[key, f].get() for f in FIELDS[key]}} for key in FIELDS}
        # Disabled controls should never block saving; preserve valid values, use defaults for invalid ones.
        normalized = clean_config(raw)
        for key in FIELDS:
            if raw[key]['enabled']:
                normalized[key] = clean_config({key: raw[key]}, strict=True)[key]
        return normalized

    def selected_language(self):
        index = self.language_combo.current()
        return LANGUAGES[index] if 0 <= index < len(LANGUAGES) else get_language()

    def save(self):
        try:
            config = self.form_config()
        except ValueError as exc:
            self.tabs.select(1)
            self.info(str(exc), True)
            return
        a = self.app
        if sys.platform == 'win32':
            try:
                settings.set_startup(self.autostart.get())
            except OSError:
                self.info(tr('Could not save the Windows startup setting.'), True)
                return
        old = a.cfg.copy()
        language = self.selected_language()
        a.cfg.update(notifications=config, language=language)
        if not a.persist():
            a.cfg.clear()
            a.cfg.update(old)
            self.info(tr('Save failed. Check the log file.'), True)
            return
        a.engine.configure(config)
        if language != get_language():
            a.change_language(language)
        a.info(tr('Settings saved.'))

    def test(self):
        if self.app.send_notification(tr('Test notification'), tr('Your Windows notifications are set up.')):
            self.info(tr('Test notification sent to Windows. Check the notification center.'))
        else:
            self.info(tr('System tray notifications are unavailable. Check that EmberDesk is running in the system tray.'), True)

    def close(self):
        # Form edits are explicit-save; device selection is saved when connection succeeds.
        try:
            changed = self.form_config() != self.app.engine.config
        except ValueError:
            changed = True
        if sys.platform == 'win32':
            changed = changed or self.autostart.get() != settings.startup_enabled()
        changed = changed or self.selected_language() != get_language()
        if changed and not messagebox.askyesno(tr('Unsaved changes'), tr('Close without saving changes to notifications, startup or language?'), parent=self.window):
            return
        self.app.settings_view = None
        self.window.destroy()
        self.app.resume_saved_after_scan()
        if self.first and self.app.connected:
            self.app.show()


class App:
    def __init__(self, root, *, hidden=False):
        self.root = root
        self.events = queue.Queue()
        self.cfg = settings.load()
        self.cfg['language'] = set_language(self.cfg.get('language'))
        self.address = self.cfg.get('address')
        self.name = self.cfg.get('name') or 'Ember Mug'
        self.devices = []
        self.reading = self.last_read = None
        self.connected = self.writing = self.quitting = False
        self.last_target = 57.0
        self.drain_id = self.refresh_id = None
        self.status = 'idle'
        self.status_detail = 'Waiting for the mug'
        self.last_updated_at = None
        self.outer = None
        self.tray = self.settings_view = None
        self.engine = NotificationEngine(self.cfg.get('notifications'))
        self._build()
        if sys.platform == 'win32':
            try:
                self.tray = Tray(self.publish)
            except Exception:
                logging.exception('Tray unavailable; keeping window visible')
                self.info(tr('System tray unavailable. The window will remain open.'), True)
        self.worker = Worker(DirectBluetoothAdapter(), self.publish, self.address)
        self.worker.start()
        if self.address:
            self._status('connecting', 'Connecting…')
        self.root.protocol('WM_DELETE_WINDOW', self.hide)
        self.root.bind('<Escape>', lambda _: self.hide())
        self.drain_id = self.root.after(100, self.drain)
        if (hidden or not self.address) and self.tray:
            root.withdraw()
        else:
            self.show()
        if not self.address:
            self.open_settings(first=True)

    def publish(self, event, value):
        if event == 'reading':
            value = (value, time.monotonic())
        self.events.put((event, value))

    def _build(self):
        r = self.root
        r.title('EmberDesk')
        r.configure(bg=BG)
        r.resizable(False, False)
        if self.outer is None:
            self.photo = ImageTk.PhotoImage(icon_image())
            self.logo = ImageTk.PhotoImage(icon_image().resize((32, 32)))
            window_icon(r, self.photo)
            configure_styles(r)
            self.style_photo_count = len(r._style_photos)
        outer = self.outer = frame(r, padx=16, pady=14)
        outer.pack(fill='both', expand=True)
        header = frame(outer)
        header.pack(fill='x', pady=(0, 14))
        tk.Label(header, image=self.logo, bg=BG, borderwidth=0).pack(side='left', padx=(0, 9))
        title = frame(header)
        title.pack(side='left')
        label(title, 'EmberDesk', size=14, bold=True).pack(fill='x')
        self.name_text = tk.StringVar(value=self.name if self.address else tr('No mug paired'))
        label(title, variable=self.name_text, size=9, color=MUTED, wraplength=170, justify='left').pack(fill='x')
        connection = frame(header)
        connection.pack(side='right', padx=(10, 0))
        self.status_text = tk.StringVar(value=tr('Not connected'))
        self.dot = tk.Canvas(connection, width=10, height=10, bg=BG, highlightthickness=0)
        self.dot.pack(side='left', padx=(0, 4))
        self.dot_id = self.dot.create_oval(2, 2, 8, 8, fill=MUTED, outline='')
        self.status_label = label(connection, variable=self.status_text, size=9, color=MUTED, wraplength=110, justify='left')
        self.status_label.pack(side='left')

        # Current reading and thermal status share a single, quiet surface.
        readout = ttk.Frame(outer, style='Readout.TFrame', padding=(16, 13))
        readout.pack(fill='x')
        readings = frame(readout, SLATE)
        readings.pack(fill='x')
        readings.columnconfigure(0, weight=1)
        from tkinter import font
        scale = max(1.0, font.Font(root=r, family=FONT, size=10).metrics('linespace') / 17)
        live = frame(readings, SLATE)
        live.grid(row=0, column=0, sticky='nsew')
        label(live, tr('Current temperature'), color='#E0EAF0', bg=SLATE, size=9).pack(fill='x')
        live_line = frame(live, SLATE)
        live_line.pack(fill='x', pady=(3, 0))
        self.temp_text = tk.StringVar(value='—')
        self.unit_text = tk.StringVar(value='')
        label(live_line, variable=self.temp_text, size=34, color='white', bg=SLATE, bold=True).pack(side='left')
        label(live_line, variable=self.unit_text, size=13, color='#D5E3EB', bg=SLATE).pack(side='left', anchor='s', pady=(0, 9))
        self.liquid_text = tk.StringVar(value=tr('Waiting for the mug'))
        self.liquid_label = label(live, variable=self.liquid_text, color=HEAT, bg=SLATE, size=9,
                                  wraplength=round(174 * scale), justify='left')
        self.liquid_label.pack(fill='x', pady=(3, 0))

        battery = frame(readings, SLATE)
        battery.grid(row=0, column=1, sticky='ne', padx=(14, 0))
        label(battery, tr('Battery'), color='#E0EAF0', bg=SLATE, size=9, anchor='e').pack(fill='x')
        self.battery_text = tk.StringVar(value='—')
        label(battery, variable=self.battery_text, color='white', bg=SLATE, size=20, bold=True,
              anchor='e').pack(fill='x', pady=(9, 6))
        self.battery_bar = tk.Canvas(battery, width=round(96*scale), height=6,
                                     bg=SLATE, highlightthickness=0, bd=0)
        self.battery_bar.pack(anchor='e')
        self.battery_level = None
        self.battery_bar.bind('<Configure>', lambda _: self._draw_battery())
        self.charging_text = tk.StringVar(value=tr('Unknown'))
        label(battery, variable=self.charging_text, size=8, color='#D5E3EB', bg=SLATE,
              anchor='e', justify='right', wraplength=round(96 * scale)).pack(fill='x', pady=(7, 0))

        target_box = ttk.Frame(outer, style='Control.TFrame', padding=(14, 13))
        target_box.pack(fill='x', pady=(12, 0))
        target_header = frame(target_box, PAPER)
        target_header.pack(fill='x')
        label(target_header, tr('Target temperature'), size=11, bold=True, bg=PAPER).pack(side='left')
        self.target_text = tk.StringVar(value='—')
        label(target_header, variable=self.target_text, size=9, color=MUTED, bg=PAPER).pack(side='right')

        # One shared control surface: subtract, edit, add. Explicit confirmation
        # avoids a Bluetooth write for every step while choosing a temperature.
        controls = frame(target_box, PAPER)
        controls.pack(fill='x', pady=(10, 0))
        stepper = ttk.Frame(controls, style='Stepper.TFrame', padding=(4, 4))
        stepper.pack(side='left', fill='x', expand=True)
        self.minus = ttk.Button(stepper, text=tr('Decrease by 0.5 °C'), style='Step.TButton',
                                image=(step_icon(r, False), 'disabled', step_icon(r, False, True)),
                                compound='image', command=lambda: self.step_target(-.5))
        self.minus.pack(side='left')
        self.edit = tk.StringVar(value='—')
        center = frame(stepper, STEP_BG)
        center.pack(side='left', fill='both', expand=True)
        value_row = frame(center, STEP_BG)
        value_row.pack(expand=True)
        self.target_entry = tk.Entry(value_row, textvariable=self.edit, font=(FONT, 16, 'bold'),
                                     justify='center', width=5, bg=STEP_BG, fg=INK, relief='flat', bd=0,
                                     highlightthickness=1, highlightbackground=STEP_BG, highlightcolor=PRIMARY,
                                     disabledbackground=STEP_BG, disabledforeground=MUTED,
                                     insertbackground=INK, selectbackground=PRIMARY, selectforeground='white')
        self.target_entry.pack(side='left', pady=2)
        self.target_entry.bind('<Return>', lambda _: self.apply())
        self.target_entry.bind('<Up>', lambda _: self._keyboard_step(.5))
        self.target_entry.bind('<Down>', lambda _: self._keyboard_step(-.5))
        self.edit_unit = label(value_row, '°C', size=10, color=MUTED, bg=STEP_BG, width=2)
        self.edit_unit.pack(side='left', padx=(0, 4))
        self.plus = ttk.Button(stepper, text=tr('Increase by 0.5 °C'), style='Step.TButton',
                               image=(step_icon(r, True), 'disabled', step_icon(r, True, True)),
                               compound='image', command=lambda: self.step_target(.5))
        self.plus.pack(side='right')
        self.apply_button = ttk.Button(controls, text=tr('Apply'), style='Primary.TButton', width=8, command=self.apply)
        self.apply_button.pack(side='right', fill='y', padx=(8, 0))

        presets = frame(target_box, PAPER)
        presets.pack(fill='x', pady=(10, 0))
        for col in range(5):
            presets.columnconfigure(col, weight=1, uniform='presets')
        self.presets = []
        for col, value in enumerate((52, 55, 57, 60)):
            button = ttk.Button(presets, text=f'{value}°', style='Preset.TButton', width=3,
                                command=lambda t=value: self.preset(t))
            button.grid(row=0, column=col, sticky='ew', padx=(0, 4))
            self.presets.append((value, button))
        self.off = ttk.Button(presets, text=tr('Off'), style='Off.TButton', width=3, command=lambda: self.preset(0))
        self.off.grid(row=0, column=4, sticky='ew', padx=(4, 0))
        label(target_box, tr('49–63 °C · Off stops heating'), color=MUTED, size=8, bg=PAPER).pack(fill='x', pady=(9, 0))

        rule(outer, pady=(13, 5))
        footer = frame(outer)
        footer.pack(fill='x')
        self.updated = tk.StringVar(value=tr('No reading yet'))
        label(footer, variable=self.updated, color=MUTED, size=8).pack(side='left')
        ttk.Button(footer, text=tr('Settings'), style='Quiet.TButton', command=self.open_settings).pack(side='right')
        self.refresh_button = ttk.Button(footer, text=tr('Refresh'), style='Quiet.TButton', command=self.refresh)
        self.refresh_button.pack(side='right', padx=(0, 3))
        self.message = tk.StringVar(value='')
        self.message_label = label(outer, variable=self.message, size=9, color=MUTED, wraplength=350, justify='left')
        self.message_label.pack(fill='x', pady=(3, 0))
        self.message_label.pack_forget()
        self.edit.trace_add('write', lambda *_: self._target_controls())
        self._controls()
        r.update_idletasks()
        self.main_width = max(int(370 * scale), r.winfo_reqwidth())

    def open_settings(self, first=False):
        if self.settings_view:
            self.settings_view.show()
        else:
            self.settings_view = SettingsWindow(self, first=first)
            if self.devices:
                self.settings_view.update_devices()

    def change_language(self, language):
        """Recreate localized widgets without reconnecting or replaying a sample."""
        if language == get_language():
            return
        raw_draft = self.edit.get()
        try:
            draft = self._draft_value()
        except ValueError:
            draft = None
        view = self.settings_view
        tab = view.tabs.index('current') if view else None
        selection = view.combo.current() if view else -1
        geometry = view.window.geometry() if view else None
        first = view.first if view else False
        if view:
            view.window.destroy()
            self.settings_view = None
        # Remove the old variable trace before deleting the widgets it references.
        for _, name in self.edit.trace_info():
            self.edit.trace_remove('write', name)
        self.outer.destroy()
        del self.root._style_photos[self.style_photo_count:]
        set_language(language)
        self._build()
        self._status(self.status, self.status_detail)
        if self.connected and self.reading is not None:
            self._render_reading(self.reading)
            self.edit.set(edit_temperature(draft) if draft is not None else raw_draft)
        if self.tray:
            self.tray.refresh_language(self.reading)
        if view:
            self.open_settings(first=first)
            if 0 <= selection < len(self.devices):
                self.settings_view.combo.current(selection)
                self.settings_view.sync()
            self.settings_view.window.geometry(geometry)
            self.settings_view.show(tab)
        self._fit_if_needed()

    def _status(self, status, text):
        self.status, self.connected = status, status == 'connected'
        self.engine.connection_status(status)
        self.status_detail = text
        main_status = {'connected': tr('Connected'), 'connecting': tr('Connecting to mug…'), 'scanning': tr('Searching…'),
                       'idle': tr('Not connected'), 'offline': tr('Offline')}
        self.status_text.set(main_status.get(status, tr(text)))
        self.status_label.configure(fg=GREEN if self.connected else MUTED)
        self.dot.itemconfigure(self.dot_id, fill=GREEN if self.connected else MUTED)
        if not self.connected:
            self.reading = None
            self.engine.pause()
            self.temp_text.set('—')
            self.unit_text.set('')
            self.target_text.set('—')
            self.edit.set('—')
            self.liquid_text.set(tr(text))
            self.liquid_label.configure(fg='#E0EAF0')
            self.battery_text.set('—')
            self.battery_level = None
            self._draw_battery()
            self.charging_text.set(tr('Unknown'))
            self.updated.set(tr('No current reading'))
            if self.tray:
                self.tray.update(None)
        self._controls()

    def _draw_battery(self):
        bar = self.battery_bar
        bar.delete('all')
        width = max(6, bar.winfo_width())
        bar.create_line(3, 3, width-3, 3, width=5, fill='#5B7180', capstyle='round')
        if self.battery_level is not None and self.battery_level > 0:
            end = 3 + (width-6) * min(100, self.battery_level) / 100
            fill = HEAT if self.battery_level <= 25 else '#C1DBE7'
            bar.create_line(3, 3, max(4, end), 3, width=5, fill=fill, capstyle='round')

    def _draft_value(self):
        text = self.edit.get().strip()
        if text.casefold() in ('off', 'uit'):
            return 0.0
        return validate_target(float(text.replace(',', '.')))

    def _target_controls(self):
        active = self.connected and not self.writing and self.reading is not None
        self.target_entry.configure(state='normal' if active else 'disabled')
        draft = None
        try:
            draft = self._draft_value()
        except ValueError:
            pass
        changed = active and (draft is None or abs(draft-self.reading.target) > .005)
        self.apply_button.state(['!disabled'] if changed else ['disabled'])
        for widget, enabled in ((self.minus, active and (draft is None or draft != 49)),
                                (self.plus, active and (draft is None or draft != 63))):
            widget.state(['!disabled'] if enabled else ['disabled'])
        for value, button in self.presets:
            selected = self.connected and self.reading is not None and abs(self.reading.target-value) < .05
            button.configure(style='PresetSelected.TButton' if selected else 'Preset.TButton')
            button.state(['!disabled'] if active else ['disabled'])
        off_selected = self.connected and self.reading is not None and self.reading.target == 0
        self.off.configure(style='PresetSelected.TButton' if off_selected else 'Off.TButton')
        self.off.state(['!disabled'] if active else ['disabled'])
        self.edit_unit.configure(text='' if self.edit.get().strip().casefold() in ('off', 'uit', '—') else '°C')

    def _controls(self):
        self._target_controls()
        busy = self.status in ('scanning', 'connecting') or self.writing
        self.refresh_button.state(['!disabled'] if self.address and not busy else ['disabled'])
        if self.settings_view:
            self.settings_view.sync()

    def display_reading(self, reading, sample_time=None):
        now = time.monotonic()
        sample_time = now if sample_time is None else sample_time
        if now - sample_time > self.engine.MAX_GAP:
            return  # Do not present or notify on samples queued before sleep.
        previous = self.reading
        self.reading = reading
        self.last_read = sample_time
        self.last_updated_at = datetime.now().strftime('%H:%M:%S')
        self._status('connected', 'Connected')
        self._render_reading(reading, previous)
        if self.tray:
            self.tray.update(reading)
        alerts = self.engine.observe(reading, self.last_read)
        if alerts:
            self._notify_alerts(reading, alerts)

    def _render_reading(self, reading, previous=None):
        """Render an existing sample without changing its age or reminder state."""
        empty = reading.liquid_state == 1
        self.temp_text.set(tr('Empty') if empty else celsius(reading.current, 1))
        self.unit_text.set('' if empty else ' °C')
        self.target_text.set(tr('Active: off') if not reading.target else tr('Active: {temperature} °C', temperature=celsius(reading.target)))
        self.liquid_text.set(tr(STATES.get(reading.liquid_state, 'Unknown status')))
        self.liquid_label.configure(fg=HEAT if reading.liquid_state in (4, 5, 6, 7) else '#E0EAF0')
        self.battery_text.set('—' if reading.battery is None else f'{reading.battery}%')
        self.battery_level = reading.battery
        self._draw_battery()
        self.charging_text.set(tr('On charging coaster') if reading.charging else tr('Off charger') if reading.charging is False else tr('Unknown'))
        if 49 <= reading.target <= 63:
            self.last_target = reading.target
        if previous is None or previous.target != reading.target:
            self.edit.set(edit_temperature(reading.target))
        self.updated.set(tr('Updated {time}', time=self.last_updated_at))
        self._controls()

    def _notify_alerts(self, reading, alerts):
        # Native notifications share one tray icon. Combine simultaneous
        # triggers instead of immediately replacing the first balloon.
        if len(alerts) == 1:
            title, body = alerts[0].title, alerts[0].message
        else:
            title = tr('{count} notifications', count=len(alerts))
            body = '\n'.join(f'{alert.title}: ' + ({'drink':tr('Time for a sip.'), 'battery':tr('{percent}% remaining.', percent=reading.battery), 'ready':f'{celsius(reading.current)} °C.', 'cold':f'{celsius(reading.current)} °C.'}[alert.key]) for alert in alerts)
        if not self.send_notification(title, body):
            logging.info('Notification not delivered through tray: %s', title)
            self.info(tr('A notification could not be sent to Windows.'), True)

    def send_notification(self, title, body):
        return bool(self.tray and self.tray.notify(title, body))

    def info(self, text, error=False):
        text = tr(text)
        self.message.set(text)
        self.message_label.configure(fg=ERROR if error else MUTED)
        if text and not self.message_label.winfo_manager():
            self.message_label.pack(fill='x', pady=(5, 0))
        elif not text:
            self.message_label.pack_forget()
        if self.settings_view:
            self.settings_view.info(text, error)

    def drain(self):
        if self.quitting:
            return
        while True:
            try:
                event, value = self.events.get_nowait()
            except queue.Empty:
                break
            if event == 'status':
                self._status(*value)
                if value[0] in ('connecting', 'scanning'):
                    self.info('')
            elif event == 'devices':
                self.devices = value
                if self.settings_view:
                    self.settings_view.update_devices()
                self._controls()
            elif event == 'connected':
                if value != self.address:
                    continue
                self.cfg.update(address=value, name=self.name)
                self.persist()
                self.name_text.set(self.name)
                self.info('')
            elif event == 'reading':
                if self.address and self.status != 'scanning':
                    self.display_reading(*value)
            elif event == 'notice':
                self.info(value)
            elif event == 'error':
                self.info(value, error=True)
            elif event == 'write_done':
                self.writing = False
                self._controls()
            elif event == 'show':
                self.show()
            elif event == 'settings':
                self.open_settings()
            elif event == 'refresh':
                self.refresh()
            elif event == 'quit':
                self.quit()
                return
        if self.connected and self.last_read and time.monotonic()-self.last_read > self.engine.MAX_GAP:
            self._status('offline', 'Reading expired')
            self.info(tr('Waiting for a fresh reading.'))
        # Evaluate independently of BLE samples, including while reconnecting.
        alerts = self.engine.observe_connection(time.monotonic())
        if alerts:
            self._notify_alerts(None, alerts)  # Only the single connection rule can fire here.
        self._fit_if_needed()
        self.drain_id = self.root.after(100, self.drain)

    def persist(self):
        try:
            settings.save(self.cfg)
            return True
        except OSError:
            logging.exception('Could not save settings')
            self.info(tr('Could not save settings.'), error=True)
            return False

    def scan(self):
        if self.writing or self.status in ('scanning', 'connecting'):
            return
        self.address = None
        self.devices = []
        if self.settings_view:
            self.settings_view.choice.set(tr('Searching…'))
            self.settings_view.combo['values'] = []
        self.info('')
        self._status('scanning', 'Searching for mugs…')
        self.worker.send('scan')

    def resume_saved_after_scan(self):
        # A scan pauses the existing link. Closing setup without selecting a new
        # mug resumes the previously stored address, including after an empty scan.
        if self.address is None and self.cfg.get('address'):
            self.address, self.name = self.cfg['address'], self.cfg.get('name') or 'Ember Mug'
            self._status('connecting', 'Reconnecting…')
            self.worker.send('connect', self.address)

    def select_device(self, device):
        if self.writing or self.status in ('scanning', 'connecting'):
            return
        if device.address != self.cfg.get('address'):
            self.engine.reset()
        self.address, self.name = device.address, device.name
        self.name_text.set(self.name)
        self.info('')
        self._status('connecting', 'Connecting…')
        self.worker.send('connect', device.address)

    def disconnect(self):
        self.address = None
        self.cfg.pop('address', None)
        self.cfg.pop('name', None)
        self.persist()
        self.engine.reset()
        self.name_text.set(tr('No mug paired'))
        self._status('idle', 'Mug not paired')
        self.info(tr('Mug forgotten. Search again to pair.'))
        self.worker.send('disconnect')

    def refresh(self):
        if self.address and self.status not in ('scanning', 'connecting') and not self.writing:
            self.worker.send('refresh')
            self.info(tr('Refreshing reading…'))
            if self.refresh_id is not None:
                self.root.after_cancel(self.refresh_id)
            self.refresh_id = self.root.after(4000, self._clear_refresh_message)

    def _clear_refresh_message(self):
        self.refresh_id = None
        if self.message.get() == tr('Refreshing reading…'):
            self.info('')

    def step_target(self, delta):
        if not self.connected or self.writing or not self.reading:
            return
        try:
            value = self._draft_value()
        except ValueError:
            value = self.reading.target
        if not value:
            value = self.last_target
        else:
            value = min(63, max(49, round(value + delta, 2)))
        self.edit.set(edit_temperature(value))

    def _keyboard_step(self, delta):
        self.step_target(delta)
        return 'break'

    def apply(self):
        if not self.connected or self.writing or not self.reading:
            return
        try:
            value = self._draft_value()
        except ValueError:
            self.info(tr('Enter a temperature between 49 and 63 °C, or choose Off.'), True)
            return
        if abs(value-self.reading.target) <= .005:
            return
        self.write('target', value)

    def preset(self, temp):
        if not self.connected or self.writing or not self.reading:
            return
        self.edit.set(edit_temperature(temp))
        if abs(self.reading.target-temp) > .005:
            self.write('target', temp)

    def led(self, parent):
        if self.connected and self.reading and self.reading.led and not self.writing:
            _, colour = colorchooser.askcolor(color=self.reading.led, title=tr('Choose LED color'), parent=parent)
            if colour:
                self.write('led', colour)

    def write(self, command, value):
        if self.connected and not self.writing and self.reading:
            self.writing = True
            self._controls()
            self.info(tr('Sending change…'))
            self.worker.send(command, value)

    def _fit_if_needed(self):
        r = self.root
        if r.state() == 'withdrawn':
            return
        r.update_idletasks()
        width, height = max(self.main_width, r.winfo_reqwidth()), r.winfo_reqheight()
        if (width, height) != (r.winfo_width(), r.winfo_height()):
            # Resize only; do not jump back to the taskbar after the user moves it.
            r.geometry(f'{width}x{height}')

    def _fit(self):
        r = self.root
        r.update_idletasks()
        width, height = max(self.main_width, r.winfo_reqwidth()), r.winfo_reqheight()
        right, bottom = r.winfo_screenwidth(), r.winfo_screenheight()
        if sys.platform == 'win32':
            import ctypes
            from ctypes import wintypes
            rect = wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(rect), 0):
                right, bottom = rect.right, rect.bottom
        r.geometry(f'{width}x{height}+{max(0,right-width-16)}+{max(0,bottom-height-44)}')

    def show(self):
        self.root.deiconify()
        self._fit()
        self.root.lift()
        self.root.focus_force()

    def hide(self):
        if self.tray:
            self.root.withdraw()
        else:
            self.quit()

    def quit(self):
        if self.quitting:
            return
        self.quitting = True
        for callback_id in (self.drain_id, self.refresh_id):
            if callback_id is not None:
                self.root.after_cancel(callback_id)
        self.worker.stop()
        self.worker.thread.join(timeout=6)
        if self.tray:
            self.tray.stop()
        self.root.destroy()
