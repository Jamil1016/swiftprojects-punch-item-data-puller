import tkinter as tk
from tkinter import ttk

def checkui(choices):
    """
    Opens a window with:
      - search box (case-insensitive contains),
      - scrollable single-select (radio buttons),
      - Submit / Cancel buttons.
    Returns all the selected items, or None if cancelled/no selection.
    """
    root = tk.Tk()
    root.title("Select Items")

    var_by_item = {item: tk.BooleanVar(value=False) for item in choices}
    filtered_items = list(choices)

    search_frame = ttk.Frame(root, padding=(10, 10, 10, 5))
    search_frame.pack(fill="x")
    ttk.Label(search_frame, text="Search:").pack(side="left")
    search_var = tk.StringVar()
    search_entry = ttk.Entry(search_frame, textvariable=search_var)
    search_entry.pack(side="left", fill="x", expand=True, padx=(6, 0))

    list_frame = ttk.Frame(root, padding=(10, 0, 10, 0))
    list_frame.pack(fill="both", expand=True)

    canvas = tk.Canvas(list_frame, highlightthickness=0)
    scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    inner = ttk.Frame(canvas)
    inner_id = canvas.create_window((0, 0), window=inner, anchor="nw")

    def on_configure(event=None):
        canvas.configure(scrollregion=canvas.bbox("all"))
        canvas.itemconfig(inner_id, width=canvas.winfo_width())
    inner.bind("<Configure>", on_configure)
    canvas.bind("<Configure>", on_configure)

    checkbutton_widgets = []
    def build_checkbuttons(items):
        for w in checkbutton_widgets:
            w.destroy()
        checkbutton_widgets.clear()
        for item in items:
            cb = ttk.Checkbutton(inner, text=item, variable=var_by_item[item])
            cb.pack(anchor="w", pady=2)
            checkbutton_widgets.append(cb)
        on_configure()

    def apply_filter(*_):
        s = search_var.get().strip().lower()
        filtered_items[:] = [x for x in choices if s in x.lower()] if s else choices
        build_checkbuttons(filtered_items)

    def select_all_filtered():
        for item in filtered_items:
            var_by_item[item].set(True)

    def clear_filtered():
        for item in filtered_items:
            var_by_item[item].set(False)

    def submit_and_close():
        selected = [item for item, v in var_by_item.items() if v.get()]
        root.selected_items = selected
        root.destroy()

    actions = ttk.Frame(root, padding=(10, 5, 10, 10))
    actions.pack(fill="x")
    ttk.Button(actions, text="Select All (filtered)", command=select_all_filtered).pack(side="left")
    ttk.Button(actions, text="Clear (filtered)", command=clear_filtered).pack(side="left", padx=(6, 0))
    ttk.Button(actions, text="Submit", command=submit_and_close).pack(side="right")

    search_var.trace_add("write", apply_filter)
    build_checkbuttons(filtered_items)
    search_entry.focus()
    root.mainloop()
    return getattr(root, "selected_items", [])

import tkinter as tk
from tkinter import ttk

def select_one(choices, title="Select One"):
    """
    Opens a window with:
      - search box (case-insensitive contains),
      - scrollable single-select (radio buttons),
      - Submit / Cancel buttons.
    Returns the selected string, or None if cancelled/no selection.
    """
    root = tk.Tk()
    root.title(title)

    # ---- State ----
    selected = tk.StringVar(value="")   # only one value allowed
    filtered = list(choices)            # current view

    # ---- Search ----
    top = ttk.Frame(root, padding=(10, 10, 10, 5))
    top.pack(fill="x")
    ttk.Label(top, text="Search:").pack(side="left")
    q = tk.StringVar()
    ent = ttk.Entry(top, textvariable=q)
    ent.pack(side="left", fill="x", expand=True, padx=(6, 0))

    # ---- Scrollable container ----
    mid = ttk.Frame(root, padding=(10, 0, 10, 0))
    mid.pack(fill="both", expand=True)

    canvas = tk.Canvas(mid, highlightthickness=0)
    vs = ttk.Scrollbar(mid, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=vs.set)
    vs.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)

    inner = ttk.Frame(canvas)
    inner_id = canvas.create_window((0, 0), window=inner, anchor="nw")

    def on_configure(_=None):
        canvas.configure(scrollregion=canvas.bbox("all"))
        canvas.itemconfig(inner_id, width=canvas.winfo_width())

    inner.bind("<Configure>", on_configure)
    canvas.bind("<Configure>", on_configure)

    radio_widgets = []

    def rebuild(items):
        # remember current selection
        current = selected.get()
        for w in radio_widgets:
            w.destroy()
        radio_widgets.clear()
        for item in items:
            rb = ttk.Radiobutton(inner, text=item, value=item, variable=selected)
            rb.pack(anchor="w", pady=2)
            radio_widgets.append(rb)
        # restore selection if still visible
        if current in items:
            selected.set(current)
        on_configure()

    def apply_filter(*_):
        s = q.get().strip().lower()
        if not s:
            filtered[:] = choices
        else:
            filtered[:] = [x for x in choices if s in x.lower()]
        rebuild(filtered)

    # ---- Actions ----
    bottom = ttk.Frame(root, padding=(10, 5, 10, 10))
    bottom.pack(fill="x")

    def submit():
        root.result = selected.get() or None
        root.destroy()

    def cancel():
        root.result = None
        root.destroy()

    ttk.Button(bottom, text="Cancel", command=cancel).pack(side="right", padx=(0, 6))
    ttk.Button(bottom, text="Submit", command=submit).pack(side="right")

    # init
    q.trace_add("write", apply_filter)
    rebuild(filtered)
    ent.focus()

    root.mainloop()
    return getattr(root, "result", None)
