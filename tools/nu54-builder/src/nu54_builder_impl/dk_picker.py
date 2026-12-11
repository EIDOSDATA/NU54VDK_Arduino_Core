"""Desktop checkbox picker for the Arduino Nordic DK upload tool."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import sys
from typing import TYPE_CHECKING

from .board_aliases import alias_key, read_aliases, save_aliases
from .common import AdapterError

if TYPE_CHECKING:
    from .dk_upload import DkTarget


def picker_window(toolchain_root: Path | None):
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
    return tk, ttk, root


def show_debug_retry(target: DkTarget, toolchain_root: Path) -> None:
    """Tell the user to start a new native adapter with the staged board ELF."""
    try:
        alias = read_aliases().get(alias_key(target))
    except AdapterError:
        alias = None
    label = alias or (
        ("nRF54L15 DK" if target.backend == "J-Link" else "NU54VDK") + " …" + target.identity[-4:]
    )
    message = (f"{label}에 업로드한 펌웨어의 디버그 심볼을 준비했습니다.\n\n"
               "이 창을 닫고 Arduino IDE의 디버그 버튼을 한 번 더 누르세요. "
               "다음 실행은 같은 보드에 바로 연결합니다.")
    print("[NU54] " + message.replace("\n", " "), flush=True)
    try:
        tk, _, root = picker_window(toolchain_root)
    except AdapterError:
        return  # The same instructions are visible in the GDB server console.
    try:
        from tkinter import messagebox
        root.withdraw()
        root.attributes("-topmost", True)
        messagebox.showinfo("Arduino 디버그 · 심볼 준비 완료", message, parent=root)
    except tk.TclError:
        pass
    finally:
        root.destroy()


def show_dk_picker(targets: list[DkTarget], current: str | None, *, toolchain_root: Path | None = None,
                   manage_aliases: bool = False, retry_status: dict[str, str] | None = None,
                   debug: bool = False) -> list[str]:
    """Open a local picker only for an interactive selection; closing it cancels."""
    names = read_aliases()
    retry = retry_status is not None
    title = "보드 별칭 관리" if manage_aliases else ("업로드 재시도" if retry else "업로드 대상 선택")
    if debug:
        title = "Arduino 디버그 대상"
    print(f"[NU54] {title} · 보드 {len(targets)}대", flush=True)
    tk, ttk, root = picker_window(toolchain_root)

    selected: list[str] = []
    aliases_saved = False
    topmost_timer = None
    try:
        root.title("NUCODE · " + title)
        root.resizable(False, False)
        frame = ttk.Frame(root, padding=18)
        frame.pack(fill="both", expand=True)
        prompt = "같은 펌웨어를 기록할 보드를 선택하세요."
        if manage_aliases:
            prompt = "이 컴퓨터에 표시할 별칭을 입력하세요. 비우고 저장하면 삭제됩니다.\n펌웨어를 올리려면 Upload probe에서 choose boards를 다시 선택하세요."
        elif debug:
            prompt = "디버그할 보드 한 대를 선택하세요. ↑·↓로 선택하고 Enter로 시작합니다. Esc는 취소입니다."
        elif retry:
            prompt = "USB 연결을 확인하고 다시 시도할 보드를 선택하세요. 표시된 포트는 처음 선택했을 때의 값입니다."
        ttk.Label(frame, text=prompt).pack(anchor="w")
        options = ttk.Frame(frame, padding=(0, 10))
        options.pack(fill="x")
        buttons = ttk.Frame(frame)
        states = [tk.BooleanVar(root, value=retry) for _ in targets]
        debug_target = tk.StringVar(root, value="") if debug else None
        entries = {}
        warning = tk.StringVar(root, value="")
        ttk.Label(frame, textvariable=warning).pack(anchor="w")

        def update_count():
            if manage_aliases:
                confirm.configure(text="별칭 저장")
                return
            if debug:
                confirm.configure(text="디버그 시작", state="normal" if debug_target.get() else "disabled")
                return
            count = sum(state.get() for state in states)
            action = "재시도" if retry else "업로드"
            confirm.configure(text=f"선택한 {count}대에 {action}", state="normal" if count else "disabled")

        def accept():
            nonlocal aliases_saved
            if manage_aliases:
                changes = {key: entry.get() for key, entry in entries.items() if entry.get() != names.get(key, "")}
                try:
                    save_aliases(changes)
                except AdapterError as error:
                    warning.set(str(error))
                    return
                aliases_saved = True
            elif debug:
                if not debug_target.get():
                    return
                selected.append(debug_target.get())
            else:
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
            key = alias_key(target)
            alias = names.get(key, "")
            if manage_aliases:
                row = ttk.Frame(options)
                ttk.Label(row, text=label).pack(side="left")
                entry = ttk.Entry(row, width=24)
                entry.insert(0, alias)
                entry.pack(side="right", padx=6)
                entries[key] = entry
            else:
                if alias:
                    label = f"{alias}  ·  {label}"
                if retry_status is not None:
                    label = f"[{retry_status[target.identity]}]  {label}"
                if debug:
                    row = ttk.Radiobutton(options, text=label, variable=debug_target, value=target.identity, command=update_count)
                else:
                    row = ttk.Checkbutton(options, text=label, variable=state, command=update_count)
            checks.append(row)

        # A page fits on a small display; selections survive paging.
        page_size = 8
        pages = (len(checks) + page_size - 1) // page_size

        def show_page(page):
            for check in checks:
                check.pack_forget()
            for check in checks[page * page_size:(page + 1) * page_size]:
                check.pack(fill="x", anchor="w", pady=3)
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
        cancel = ttk.Button(buttons, text="취소", command=root.quit)
        cancel.pack(side="right", padx=8)
        update_count()
        root.protocol("WM_DELETE_WINDOW", root.quit)
        root.bind("<Escape>", lambda event: root.quit())
        if debug:
            ids = [target.identity for target in targets]

            def handle_debug_key(event):
                if event.keysym in ("Down", "Up"):
                    delta = 1 if event.keysym == "Down" else -1
                    current_id = debug_target.get()
                    if current_id:
                        index = (ids.index(current_id) + delta) % len(ids)
                    else:
                        index = 0 if delta == 1 else len(ids) - 1
                    show_page(index // page_size)
                    checks[index].focus_set()
                    checks[index].invoke()
                elif event.keysym == "Escape":
                    root.quit()
                else:
                    accept()
                return "break"

            # Handle a key once, before any platform-specific Tk radio or button
            # binding can move focus, invoke a second row, or accept implicitly.
            tag = "Nu54DebugPicker"
            for key in ("Up", "Down", "Return", "KP_Enter", "Escape"):
                root.bind_class(tag, "<" + key + ">", handle_debug_key)
            widgets = [root, *checks, confirm, cancel]
            if pages > 1:
                widgets.extend((previous, following))
            for widget in widgets:
                widget.bindtags((tag, *widget.bindtags()))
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
    if manage_aliases:
        result = "별칭 저장 완료" if aliases_saved else "별칭 관리 취소"
        print(f"[NU54] {result} · 펌웨어 기록 0대 · 업로드하려면 Upload probe에서 choose boards를 선택하세요.", flush=True)
    return selected


def picker_unavailable() -> AdapterError:
    return AdapterError("[NU54:E_DK_PICKER] DK 선택 창을 열 수 없습니다. 그래픽 세션에서 다시 시도하거나 "
                        "Upload probe에서 NU54VDK는 CMSIS-DAP, Nordic DK는 'one DK / selected port'로 한 대를 지정하십시오.")
