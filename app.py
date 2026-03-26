from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox, ttk

from PIL import Image, ImageTk

from presets import CUSTOM_DEFAULTS, PRESET_STYLES, get_style
from qr_renderer import list_background_patterns, list_eye_shapes, list_module_shapes, render_qr


class QRDesignerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Beautiful QR Studio")
        self.root.geometry("1320x860")
        self.root.minsize(1200, 760)

        self.preview_size = 520
        self.render_size = 1200
        self.current_image = None
        self.preview_photo = None
        self.preview_job = None
        self.applying_preset = False

        self._build_state()
        self._build_layout()
        self.apply_preset("Mono Noir")
        self.update_preview()

    def _build_state(self) -> None:
        self.data_var = tk.StringVar(value="https://example.com")
        self.preset_var = tk.StringVar(value="Mono Noir")
        self.module_shape_var = tk.StringVar(value=CUSTOM_DEFAULTS["module_shape"])
        self.eye_shape_var = tk.StringVar(value=CUSTOM_DEFAULTS["eye_shape"])
        self.foreground_var = tk.StringVar(value=CUSTOM_DEFAULTS["foreground"])
        self.background_var = tk.StringVar(value=CUSTOM_DEFAULTS["background"])
        self.gradient_enabled_var = tk.BooleanVar(value=CUSTOM_DEFAULTS["gradient_enabled"])
        self.gradient_start_var = tk.StringVar(value=CUSTOM_DEFAULTS["gradient_start"])
        self.gradient_end_var = tk.StringVar(value=CUSTOM_DEFAULTS["gradient_end"])
        self.pattern_var = tk.StringVar(value=CUSTOM_DEFAULTS["background_pattern"])
        self.padding_var = tk.DoubleVar(value=CUSTOM_DEFAULTS["padding_modules"])
        self.scale_var = tk.DoubleVar(value=CUSTOM_DEFAULTS["module_scale"])
        self.status_var = tk.StringVar(value="Готово к генерации")

    def _build_layout(self) -> None:
        self.root.configure(bg="#F4EFE8")
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TFrame", background="#F4EFE8")
        style.configure("Card.TFrame", background="#FFFDF9")
        style.configure("TLabel", background="#F4EFE8", font=("Segoe UI", 10))
        style.configure("Title.TLabel", background="#F4EFE8", font=("Georgia", 26, "bold"), foreground="#2B2118")
        style.configure("Subtitle.TLabel", background="#F4EFE8", font=("Segoe UI", 11), foreground="#5D5348")
        style.configure("Section.TLabel", background="#FFFDF9", font=("Segoe UI Semibold", 12), foreground="#2F2A23")
        style.configure("TButton", font=("Segoe UI Semibold", 10))
        style.configure("TCombobox", padding=5)

        main = ttk.Frame(self.root, padding=18)
        main.pack(fill="both", expand=True)

        header = ttk.Frame(main)
        header.pack(fill="x", pady=(0, 14))
        ttk.Label(header, text="Beautiful QR Studio", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="10 дизайнерских пресетов, кастомизация цветов и форм, экспорт PNG в высоком качестве.",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        content = ttk.Frame(main)
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=0)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        controls = ttk.Frame(content, style="Card.TFrame", padding=18)
        controls.grid(row=0, column=0, sticky="nsw", padx=(0, 16))
        controls.configure(width=430)

        preview = ttk.Frame(content, style="Card.TFrame", padding=18)
        preview.grid(row=0, column=1, sticky="nsew")
        preview.columnconfigure(0, weight=1)
        preview.rowconfigure(1, weight=1)

        self._build_controls(controls)
        self._build_preview(preview)

    def _build_controls(self, parent: ttk.Frame) -> None:
        ttk.Label(parent, text="Контент", style="Section.TLabel").pack(anchor="w")
        data_entry = tk.Text(parent, height=5, wrap="word", font=("Segoe UI", 11), relief="flat", bd=0)
        data_entry.insert("1.0", self.data_var.get())
        data_entry.pack(fill="x", pady=(8, 14))
        data_entry.bind("<<Modified>>", lambda event: self._sync_text_widget(event.widget))
        self.data_text = data_entry

        ttk.Label(parent, text="Готовые дизайны", style="Section.TLabel").pack(anchor="w")
        preset_values = list(PRESET_STYLES.keys()) + ["Custom"]
        preset_combo = ttk.Combobox(parent, textvariable=self.preset_var, values=preset_values, state="readonly")
        preset_combo.pack(fill="x", pady=(8, 14))
        preset_combo.bind("<<ComboboxSelected>>", lambda event: self.on_preset_change())

        ttk.Label(parent, text="Форма модулей", style="Section.TLabel").pack(anchor="w")
        ttk.Combobox(parent, textvariable=self.module_shape_var, values=list(list_module_shapes()), state="readonly").pack(
            fill="x", pady=(8, 10)
        )

        ttk.Label(parent, text="Форма глаз", style="Section.TLabel").pack(anchor="w")
        ttk.Combobox(parent, textvariable=self.eye_shape_var, values=list(list_eye_shapes()), state="readonly").pack(
            fill="x", pady=(8, 10)
        )

        ttk.Label(parent, text="Цвета", style="Section.TLabel").pack(anchor="w", pady=(6, 0))
        self._add_color_row(parent, "Основной цвет", self.foreground_var)
        self._add_color_row(parent, "Фон", self.background_var)
        self._add_color_row(parent, "Градиент: старт", self.gradient_start_var)
        self._add_color_row(parent, "Градиент: финиш", self.gradient_end_var)

        ttk.Checkbutton(parent, text="Включить градиент", variable=self.gradient_enabled_var).pack(anchor="w", pady=(4, 14))

        ttk.Label(parent, text="Фоновый паттерн", style="Section.TLabel").pack(anchor="w")
        ttk.Combobox(parent, textvariable=self.pattern_var, values=list(list_background_patterns()), state="readonly").pack(
            fill="x", pady=(8, 10)
        )

        ttk.Label(parent, text="Отступы вокруг QR", style="Section.TLabel").pack(anchor="w", pady=(6, 0))
        ttk.Scale(parent, from_=2.0, to=7.0, variable=self.padding_var, orient="horizontal").pack(fill="x", pady=(8, 10))
        ttk.Label(parent, textvariable=tk.StringVar(value="")).pack_forget()

        ttk.Label(parent, text="Размер модулей", style="Section.TLabel").pack(anchor="w", pady=(6, 0))
        ttk.Scale(parent, from_=0.55, to=1.0, variable=self.scale_var, orient="horizontal").pack(fill="x", pady=(8, 14))

        actions = ttk.Frame(parent, style="Card.TFrame")
        actions.pack(fill="x", pady=(8, 0))
        ttk.Button(actions, text="Обновить превью", command=self.update_preview).pack(side="left")
        ttk.Button(actions, text="Сохранить PNG", command=self.save_image).pack(side="left", padx=(10, 0))

        ttk.Label(parent, textvariable=self.status_var, background="#FFFDF9", foreground="#6A5F51").pack(anchor="w", pady=(16, 0))

        for variable in (
            self.module_shape_var,
            self.eye_shape_var,
            self.foreground_var,
            self.background_var,
            self.gradient_enabled_var,
            self.gradient_start_var,
            self.gradient_end_var,
            self.pattern_var,
            self.padding_var,
            self.scale_var,
        ):
            variable.trace_add("write", lambda *_: self._touch_custom_state())

    def _build_preview(self, parent: ttk.Frame) -> None:
        ttk.Label(parent, text="Предпросмотр", style="Section.TLabel").grid(row=0, column=0, sticky="w")

        self.preview_label = tk.Label(parent, bg="#FFFDF9", bd=0, highlightthickness=0)
        self.preview_label.grid(row=1, column=0, sticky="nsew", pady=(16, 16))

        info = tk.Label(
            parent,
            text="Пресеты: Mono Noir, Sunset Bloom, Aurora Mint, Ocean Glass, Candy Pop,\n"
            "Forest Gold, Neon Pulse, Terracotta, Lavender Dream, Midnight Copper, плюс Custom.",
            justify="left",
            bg="#FFFDF9",
            fg="#6A5F51",
            font=("Segoe UI", 10),
        )
        info.grid(row=2, column=0, sticky="w")

    def _add_color_row(self, parent: ttk.Frame, title: str, variable: tk.StringVar) -> None:
        row = ttk.Frame(parent, style="Card.TFrame")
        row.pack(fill="x", pady=4)
        ttk.Label(row, text=title, background="#FFFDF9").pack(side="left")
        entry = ttk.Entry(row, textvariable=variable)
        entry.pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(row, text="Выбрать", command=lambda var=variable: self.pick_color(var)).pack(side="right")

    def _sync_text_widget(self, widget: tk.Text) -> None:
        if widget.edit_modified():
            self.data_var.set(widget.get("1.0", "end").strip())
            widget.edit_modified(False)
            self.schedule_preview()

    def _touch_custom_state(self) -> None:
        if self.applying_preset:
            return
        if self.preset_var.get() != "Custom":
            self.preset_var.set("Custom")
        self.schedule_preview()

    def on_preset_change(self) -> None:
        preset_name = self.preset_var.get()
        if preset_name == "Custom":
            self.apply_preset("Custom")
            self.update_preview()
            return
        self.apply_preset(preset_name)
        self.update_preview()

    def apply_preset(self, preset_name: str) -> None:
        style = get_style(preset_name)
        self.applying_preset = True
        self.module_shape_var.set(style["module_shape"])
        self.eye_shape_var.set(style["eye_shape"])
        self.foreground_var.set(style["foreground"])
        self.background_var.set(style["background"])
        self.gradient_enabled_var.set(style["gradient_enabled"])
        self.gradient_start_var.set(style["gradient_start"])
        self.gradient_end_var.set(style["gradient_end"])
        self.pattern_var.set(style["background_pattern"])
        self.padding_var.set(style["padding_modules"])
        self.scale_var.set(style["module_scale"])
        self.preset_var.set(preset_name)
        self.applying_preset = False

    def schedule_preview(self) -> None:
        if self.preview_job is not None:
            self.root.after_cancel(self.preview_job)
        self.preview_job = self.root.after(220, self.update_preview)

    def pick_color(self, variable: tk.StringVar) -> None:
        result = colorchooser.askcolor(color=variable.get(), title="Выберите цвет")
        if result[1]:
            variable.set(result[1].upper())
            self.update_preview()

    def current_style(self) -> dict:
        return {
            "module_shape": self.module_shape_var.get(),
            "eye_shape": self.eye_shape_var.get(),
            "foreground": self.foreground_var.get().strip(),
            "background": self.background_var.get().strip(),
            "gradient_enabled": self.gradient_enabled_var.get(),
            "gradient_start": self.gradient_start_var.get().strip(),
            "gradient_end": self.gradient_end_var.get().strip(),
            "background_pattern": self.pattern_var.get(),
            "padding_modules": float(self.padding_var.get()),
            "module_scale": float(self.scale_var.get()),
        }

    def update_preview(self) -> None:
        self.preview_job = None
        data = self.data_var.get().strip()
        if not data:
            self.status_var.set("Введите ссылку, текст или любой контент для QR-кода")
            return
        try:
            image = render_qr(data, self.current_style(), image_size=self.render_size)
        except Exception as exc:
            messagebox.showerror("Ошибка генерации", str(exc))
            self.status_var.set("Не удалось обновить превью")
            return

        self.current_image = image
        preview = image.resize((self.preview_size, self.preview_size), Image.LANCZOS)
        self.preview_photo = ImageTk.PhotoImage(preview)
        self.preview_label.configure(image=self.preview_photo)
        self.status_var.set(f"Превью обновлено. Активный стиль: {self.preset_var.get()}")

    def save_image(self) -> None:
        if self.current_image is None:
            self.update_preview()
        if self.current_image is None:
            return

        target = filedialog.asksaveasfilename(
            title="Сохранить QR-код",
            defaultextension=".png",
            initialfile="beautiful_qr.png",
            filetypes=[("PNG image", "*.png")],
        )
        if not target:
            return

        output_path = Path(target)
        self.current_image.save(output_path, format="PNG")
        self.status_var.set(f"Изображение сохранено: {output_path.name}")
        messagebox.showinfo("Сохранено", f"QR-код сохранен в:\n{output_path}")


def main() -> None:
    root = tk.Tk()
    QRDesignerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
