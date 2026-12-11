"""Desktop checkbox picker for the Arduino Nordic DK upload tool."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import sys
from typing import TYPE_CHECKING

from .common import AdapterError

if TYPE_CHECKING:
    from .dk_upload import DkTarget


def show_dk_picker(targets: list[DkTarget], current: str | None, *, toolchain_root: Path | None = None) -> list[str]:
    """Open a local picker only for an interactive selection; closing it cancels."""
    print(f"[NU54] 선택 가능한 보드 {len(targets)}대 · 대상 선택 창에서 기록할 보드를 체크하십시오.", flush=True)
    try:
        import tkinter as tk
        from tkinter import ttk
        # The macOS SDK Python is relocatable. Its Tcl paths can point at the build host.
        if (sys.platform == "darwin" and toolchain_root is not None
                and Path(sys.executable).resolve().is_relative_to(toolchain_root.resolve())):
            lib = toolchain_root / "lib"
            for key, name, marker in (("TCL_LIBRARY", f"tcl{tk.TclVersion}", "init.tcl"),
                                      ("TK_LIBRARY", f"tk{tk.TkVersion}", "tk.tcl")):
                if (lib / name / marker).is_file():
                    os.environ.setdefault(key, str(lib / name))
        root = tk.Tk()
    except (ImportError, RuntimeError, OSError) as error:
        raise picker_unavailable() from error
    except tk.TclError as error:
        raise picker_unavailable() from error

    selected: list[str] = []
    topmost_timer = None
    try:
        root.title("NUCODE · 업로드 대상 선택")
        root.resizable(False, False)
        frame = ttk.Frame(root, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="같은 펌웨어를 기록할 보드를 선택하세요.").pack(anchor="w")
        options = ttk.Frame(frame, padding=(0, 10))
        options.pack(fill="x")
        buttons = ttk.Frame(frame)
        states = [tk.BooleanVar(root, value=False) for _ in targets]

        def update_count():
            count = sum(state.get() for state in states)
            confirm.configure(text=f"선택한 {count}대에 업로드", state="normal" if count else "disabled")

        def accept():
            selected.extend(target.identity for target, state in zip(targets, states) if state.get())
            root.quit()

        checks = []
        for target, state in zip(targets, states):
            nordic = target.backend == "J-Link"
            model = "nRF54L15 DK" if nordic else "NU54VDK"
            port_type = "VCOM1" if nordic else "USB UART"
            port = f"{port_type}  {target.display_port}" if target.display_port else "UART 포트 없음"
            suffix = target.identity[-4:]
            label = f"{model}   ·   {target.backend} …{suffix}   ·   {port}"
            if sum(t.identity.endswith(suffix) and t.display_port == target.display_port for t in targets) > 1:
                label += f"   ·   ID {hashlib.sha256(target.identity.encode()).hexdigest()[:8]}"
            if target.identity == current:
                label += "   (IDE 선택 포트)"
            check = ttk.Checkbutton(options, text=label, variable=state, command=update_count)
            checks.append(check)

        # A page fits on a small display; selections survive paging.
        page_size = 8
        pages = (len(checks) + page_size - 1) // page_size

        def show_page(page):
            for check in checks:
                check.pack_forget()
            for check in checks[page * page_size:(page + 1) * page_size]:
                check.pack(anchor="w", pady=3)
            if pages > 1:
                previous.configure(state="normal" if page else "disabled", command=lambda: show_page(page - 1))
                following.configure(state="normal" if page + 1 < pages else "disabled", command=lambda: show_page(page + 1))
                page_label.configure(text=f"{page + 1} / {pages}")

        if pages > 1:
            navigation = ttk.Frame(frame)
            navigation.pack(pady=(0, 8))
            previous = ttk.Button(navigation, text="이전")
            following = ttk.Button(navigation, text="다음")
            page_label = ttk.Label(navigation, padding=(8, 0))
            for widget in (previous, page_label, following):
                widget.pack(side="left")
        show_page(0)
        buttons.pack(fill="x")
        confirm = ttk.Button(buttons, name="confirm", command=accept)
        confirm.pack(side="right")
        ttk.Button(buttons, text="취소", command=root.quit).pack(side="right", padx=8)
        update_count()
        root.protocol("WM_DELETE_WINDOW", root.quit)
        root.bind("<Escape>", lambda event: root.quit())
        root.update_idletasks()
        root.eval("tk::PlaceWindow . center")
        root.lift()
        root.attributes("-topmost", True)
        topmost_timer = root.after(350, lambda: root.attributes("-topmost", False))
        checks[0].focus_set()
        root.mainloop()
    finally:
        if topmost_timer is not None:
            root.after_cancel(topmost_timer)
        root.destroy()
    return selected


def picker_unavailable() -> AdapterError:
    return AdapterError("[NU54:E_DK_PICKER] DK 선택 창을 열 수 없습니다. 그래픽 세션에서 다시 시도하거나 "
                        "Upload probe에서 NU54VDK는 CMSIS-DAP, Nordic DK는 'one DK / selected port'로 한 대를 지정하십시오.")
