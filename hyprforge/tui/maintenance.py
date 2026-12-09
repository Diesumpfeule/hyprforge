"""Apps (installed + find & install), cleanup and the drive wiper – pages of the settings app."""
from __future__ import annotations

import os
import shlex

from rich.markup import escape
from rich.text import Text
from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Checkbox, ContentSwitcher, DataTable, Input, Label, Select, Static

from .. import apps, catalog, cleanup, finder, mounts, render, update
from ..system import have
from .common import HOLD
from .panels import Panel


# ── Apps: what's installed + find & install ─────────────────────────
class AppsPanel(Panel):
    TITLE = "Apps"
    NEEDS = ("rpm",)
    DEFAULT_CSS = """
    AppsPanel #ap_views, AppsPanel #ap_view_inst, AppsPanel #ap_view_find { height: auto; }
    AppsPanel #fd_detail { margin-top: 1; }
    """

    def body(self) -> ComposeResult:
        yield Horizontal(Button("Installed", id="ap_tab_inst", variant="primary"),
                         Button("Find & install", id="ap_tab_find"), classes="btnrow")
        with ContentSwitcher(initial="ap_view_inst", id="ap_views"):
            with Vertical(id="ap_view_inst"):
                yield from self.installed_body()
            with Vertical(id="ap_view_find"):
                yield from self.find_body()

    def installed_body(self) -> ComposeResult:
        yield Static("Grouped like the installer. [b]Other[/b] = what you installed yourself (dnf/Flatpak). "
                     "Size = the app's own packages, shared libraries not counted. Uninstalling opens a "
                     "terminal and dnf/flatpak ask once more.", classes="hint")
        yield Horizontal(Input(placeholder="filter …", id="ap_filter"),
                         Select([], prompt="all groups", id="ap_group"),
                         Button("↻", id="ap_refresh", classes="small"), classes="btnrow")
        yield Static("loading …", id="ap_sum", classes="hint")
        table = DataTable(id="ap_table", cursor_type="row", zebra_stripes=True)
        yield table
        yield Static("", id="ap_detail", classes="hint")
        yield Horizontal(Button("Uninstall …", id="ap_remove", disabled=True),
                         Button("Install more (installer)", id="ap_installer"), classes="btnrow")

    def find_body(self) -> ComposeResult:
        yield Static("Type a name (steam, fastfetch, discord …) or a few words and press Enter. Results follow the "
                     "repo order [b]Fedora → COPR → RPM Fusion → Flathub[/b] – take the topmost one that has it, "
                     "native packages fit the system best. The exact command is shown before anything runs; "
                     "installing opens a terminal where dnf/flatpak ask once more.", classes="hint")
        yield Horizontal(Input(placeholder="what do you want to install?", id="fd_term"),
                         Button("Search", id="fd_go", variant="primary"), classes="btnrow")
        yield Static("", id="fd_status", classes="hint")
        yield DataTable(id="fd_table", cursor_type="row", zebra_stripes=True)
        yield Static("", id="fd_detail", classes="hint")
        yield Horizontal(Button("Install in terminal", id="fd_install", disabled=True),
                         Button("Copy command", id="fd_copy", disabled=True), classes="btnrow")

    def on_mount(self) -> None:
        t = self.query_one("#ap_table", DataTable)
        t.add_column("App", key="app", width=34)
        t.add_column("Source", key="src", width=20)
        t.add_column("Size", key="size", width=10)
        self.entries: list[apps.Entry] = []
        self.loaded = False
        self.cat = catalog.load()
        self.labels = {g.id: g.label for g in self.cat.groups} | {apps.OTHER: "Other (yours)"}
        f = self.query_one("#fd_table", DataTable)
        f.add_column("App", key="app", width=30)
        f.add_column("Source", key="src", width=18)
        f.add_column("What it is", key="desc", width=54)
        self.hits: list[finder.Hit] = []
        self.hit: finder.Hit | None = None
        self.search_id = 0
        self.partial: dict[str, list[finder.Hit]] = {}
        self.installed_sets: tuple[set[str], set[str]] = (set(), set())

    def on_show(self) -> None:
        if not self.loaded:
            self.refresh_data()

    @work(thread=True, exclusive=True, group="apps")
    def refresh_data(self) -> None:
        entries = apps.inventory(self.cat)
        self.app.call_from_thread(self._loaded, entries)

    def _loaded(self, entries: list[apps.Entry]) -> None:
        self.entries, self.loaded = entries, True
        groups = [g for g in list(self.labels) if any(e.group == g for e in entries)]
        sel = self.query_one("#ap_group", Select)
        with self.prevent(Select.Changed):
            sel.set_options([(self.labels[g], g) for g in groups])
        self.fill()

    def fill(self) -> None:
        t = self.query_one("#ap_table", DataTable)
        t.clear()
        q = self.query_one("#ap_filter", Input).value.strip().lower()
        gsel = self.query_one("#ap_group", Select).value
        total, n = 0, 0
        for g, glabel in self.labels.items():
            if isinstance(gsel, str) and g != gsel:
                continue
            rows = [e for e in self.entries if e.group == g and (
                not q or q in f"{e.label} {e.source} {' '.join(e.rpms + e.flatpaks)}".lower())]
            if not rows:
                continue
            gsize = sum(e.size for e in rows)
            t.add_row(Text(f"▾ {glabel}  ({len(rows)})", style="bold"), "",
                      Text(apps.human(gsize), style="bold"), key=f"hdr:{g}")
            for e in sorted(rows, key=lambda e: (-e.size if g == apps.OTHER else 0, e.label.lower())):
                src = Text(e.source, style="yellow" if "Flatpak" in e.source else
                           "cyan" if e.source in ("COPR", "RPM Fusion") else "")
                name = Text("  " + e.label) + (Text("  base", style="dim") if e.locked else Text(""))
                t.add_row(name, src, apps.human(e.size), key=e.id)
                total += e.size
                n += 1
        self.query_one("#ap_sum", Static).update(f"{n} apps · {apps.human(total)}")
        self.current = None
        self._show(None)

    def _show(self, e: apps.Entry | None) -> None:
        btn = self.query_one("#ap_remove", Button)
        det = self.query_one("#ap_detail", Static)
        if not e:
            btn.disabled = True
            det.update("Pick an app with ↑↓ or a click.")
            return
        what = ", ".join(e.rpms + e.flatpaks)
        if e.locked:
            det.update(f"[b]{e.label}[/b] – part of the hyprforge desktop base ({what}). "
                       "Removing it would break Hyprland, so it can't be uninstalled here.")
            btn.disabled = True
        else:
            det.update(f"[b]{e.label}[/b] · {e.source} · {apps.human(e.size)} · packages: {what}")
            btn.disabled = False

    @on(DataTable.RowHighlighted, "#ap_table")
    def highlighted(self, ev: DataTable.RowHighlighted) -> None:
        key = ev.row_key.value if ev.row_key else None
        self.current = next((e for e in self.entries if e.id == key), None)
        self._show(self.current)

    @on(Input.Changed, "#ap_filter")
    @on(Select.Changed, "#ap_group")
    def refilter(self, ev) -> None:
        ev.stop()
        if self.loaded:
            self.fill()

    @on(Button.Pressed, "#ap_refresh, #ap_remove, #ap_installer")
    def buttons(self, ev: Button.Pressed) -> None:
        ev.stop()
        if ev.button.id == "ap_refresh":
            self.loaded = False
            self.query_one("#ap_sum", Static).update("loading …")
            self.refresh_data()
        elif ev.button.id == "ap_installer":
            self.app.spawn_term(f"{shlex.quote(render.LAUNCHER)} install")   # type: ignore[attr-defined]
        elif self.current and not self.current.locked:
            hold = HOLD
            self.app.spawn_term(f"{self.current.remove_cmd()}; {hold}")      # type: ignore[attr-defined]
            self.app.notify(f"Uninstalling {self.current.label} in a terminal – press ↻ afterwards")

    # ── tabs ──
    @on(Button.Pressed, "#ap_tab_inst, #ap_tab_find")
    def switch_tab(self, ev: Button.Pressed) -> None:
        ev.stop()
        find = ev.button.id == "ap_tab_find"
        self.query_one("#ap_views", ContentSwitcher).current = "ap_view_find" if find else "ap_view_inst"
        self.query_one("#ap_tab_find", Button).variant = "primary" if find else "default"
        self.query_one("#ap_tab_inst", Button).variant = "default" if find else "primary"
        if find:
            self.query_one("#fd_term", Input).focus()
        elif not self.loaded:
            self.refresh_data()

    # ── find & install ──
    @on(Button.Pressed, "#fd_go")
    @on(Input.Submitted, "#fd_term")
    def start_search(self, ev) -> None:
        ev.stop()
        term = self.query_one("#fd_term", Input).value.strip()
        if len(term) < 2:
            self.query_one("#fd_status", Static).update("Type at least two letters.")
            return
        self.search_id += 1
        self.partial = {}
        self.hits, self.hit = [], None
        self.fill_find([], {})
        self._find_status({}, set(src for src, _l, _f in finder.STEPS))
        self.run_search(term, self.search_id)

    @work(thread=True, exclusive=True, group="find")
    def run_search(self, term: str, sid: int) -> None:
        rpms, flats = set(apps.rpm_db()), set(apps.flatpak_db())
        errors: dict[str, str] = {}
        waiting = set(src for src, _l, _f in finder.STEPS)

        def done(source: str, hits: list[finder.Hit], err: str) -> None:
            finder.mark_installed(hits, rpms, flats)
            waiting.discard(source)
            if err:
                errors[source] = err
            self.app.call_from_thread(self._partial, sid, source, hits, dict(errors), set(waiting))

        res = finder.search_all(term, on_done=done)
        finder.mark_installed(res.hits, rpms, flats)
        self.app.call_from_thread(self._finished, sid, res)

    def _find_status(self, errors: dict[str, str], waiting: set[str], count: int | None = None) -> None:
        marks = []
        for src, label, _f in finder.STEPS:
            if src in waiting:
                marks.append(f"{label} …")
            elif src in errors:
                marks.append(f"[red]{label} ✗[/]")
            else:
                marks.append(f"[green]{label} ✓[/]")
        tail = "" if count is None else f"   ·   {count} found" if count else "   ·   nothing found"
        self.query_one("#fd_status", Static).update("  ".join(marks) + tail)

    def _partial(self, sid: int, source: str, hits: list[finder.Hit], errors: dict, waiting: set) -> None:
        if sid != self.search_id:
            return
        self.partial[source] = hits
        merged = sorted((h for hs in self.partial.values() for h in hs), key=lambda h: h.key)
        self.fill_find(merged, errors)
        self._find_status(errors, waiting)

    def _finished(self, sid: int, res: finder.Result) -> None:
        if sid != self.search_id:
            return
        self.fill_find(res.hits, res.errors)
        self._find_status(res.errors, set(), len(res.hits))
        if res.errors:
            detail = "  ".join(f"{k}: {v}" for k, v in res.errors.items())
            self.query_one("#fd_detail", Static).update(f"[yellow]Not everything answered – {escape(detail)}[/]")

    def fill_find(self, hits: list[finder.Hit], errors: dict) -> None:
        t = self.query_one("#fd_table", DataTable)
        t.clear()
        self.hits = hits
        last = None
        for i, h in enumerate(hits):
            if h.source != last:
                n = sum(1 for x in hits if x.source == h.source)
                t.add_row(Text(f"▾ {h.source}  ({n})", style="bold"), "", "", key=f"hdr:{h.source}")
                last = h.source
            name = Text("  " + h.name) + (Text("  installed", style="green") if h.installed else Text(""))
            t.add_row(name, Text(h.source, style="yellow" if h.source == "Flathub" else
                                 "cyan" if h.tier else ""), h.summary, key=f"hit:{i}")
        self.hit = None
        self._show_hit(None)

    def _show_hit(self, h: finder.Hit | None) -> None:
        det = self.query_one("#fd_detail", Static)
        inst, cp = self.query_one("#fd_install", Button), self.query_one("#fd_copy", Button)
        inst.disabled = cp.disabled = h is None
        if h is None:
            if not self.hits:
                det.update("")
            return
        extra = f"\n[dim]{escape(h.note)}[/]" if h.note and h.source != "Flathub" else ""
        state = "[green]already installed[/] · " if h.installed else ""
        det.update(f"[b]{escape(h.name)}[/b] · {state}{escape(h.source)}\n[b]$[/b] {escape(h.cmd)}{extra}")
        inst.label = "Reinstall in terminal" if h.installed else "Install in terminal"

    @on(DataTable.RowHighlighted, "#fd_table")
    def hit_highlighted(self, ev: DataTable.RowHighlighted) -> None:
        key = ev.row_key.value if ev.row_key else ""
        if key and key.startswith("hit:") and key[4:].isdigit() and int(key[4:]) < len(self.hits):
            self.hit = self.hits[int(key[4:])]
        else:
            self.hit = None
        self._show_hit(self.hit)

    @on(Button.Pressed, "#fd_install, #fd_copy")
    def hit_action(self, ev: Button.Pressed) -> None:
        ev.stop()
        h = self.hit
        if not h:
            return
        if ev.button.id == "fd_copy":
            tool = next((c for c in (["wl-copy"], ["xclip", "-selection", "clipboard"]) if have(c[0])), None)
            if tool:
                import subprocess
                subprocess.run(tool, input=h.cmd, text=True)
                self.app.notify("Command copied")
            else:
                self.app.notify(h.cmd, timeout=15)
            return
        self.app.spawn_term(f"{h.cmd}; {HOLD}")                          # type: ignore[attr-defined]
        self.loaded = False                                               # Installed tab reloads next time
        self.app.notify(f"Installing {h.name} in a terminal – check the Installed tab afterwards")


class ClCheck(Checkbox):
    BUTTON_INNER = "✓"


# ── Cleanup & drives ─────────────────────────────────────────────────
class WipeConfirm(ModalScreen[bool]):
    """Last stop before a wipe: shows the drive and wants its name typed."""
    CSS = """
    WipeConfirm { align: center middle; }
    #wc_box { width: 72; height: auto; border: thick $error; background: $panel; padding: 1 2; }
    #wc_box Static { margin-bottom: 1; }
    #wc_box .btnrow { height: auto; }
    """

    def __init__(self, d: dict, mode: str, fs: str, label: str) -> None:
        super().__init__()
        self.d, self.mode, self.fs, self.label = d, mode, fs, label

    def compose(self) -> ComposeResult:
        d = self.d
        with Vertical(id="wc_box"):
            yield Static("[b $error]Wipe this drive? Everything on it will be gone – no undo.[/]")
            yield Static(f"[b]{d['path']}[/b]   {d['model']} · {apps.human(d['size'])} · {d['kind']}\n"
                         f"partitions: {', '.join(d['parts']) or 'none'}\n"
                         f"{cleanup.MODES[self.mode]}\n"
                         + ("[yellow]no discard support → zero-fill instead[/]\n"
                            if self.mode == "discard" and not d["discard"] else "") +
                         f"then: {cleanup.FILESYSTEMS[self.fs]}")
            yield Static(f"Type [b]{d['name']}[/b] to confirm:")
            yield Input(id="wc_name")
            yield Horizontal(Button("Cancel", id="wc_no"),
                             Button("Wipe", id="wc_yes", variant="error", disabled=True), classes="btnrow")

    @on(Input.Changed, "#wc_name")
    def typed(self, ev: Input.Changed) -> None:
        self.query_one("#wc_yes", Button).disabled = ev.value.strip() != self.d["name"]

    @on(Input.Submitted, "#wc_name")
    def submitted(self, ev: Input.Submitted) -> None:
        if ev.value.strip() == self.d["name"]:
            self.dismiss(True)

    @on(Button.Pressed)
    def pressed(self, ev: Button.Pressed) -> None:
        ev.stop()
        self.dismiss(ev.button.id == "wc_yes")

    def key_escape(self) -> None:
        self.dismiss(False)


class CleanupPanel(Panel):
    TITLE = "Cleanup & drives"

    def body(self) -> ComposeResult:
        yield Static("System cleanup", classes="section")
        yield Static("Tick what you want gone, then Clean. Everything runs in a terminal with the plain "
                     "command shown, so you see what happens (sudo asks for your password).", classes="hint")
        yield Vertical(Static("measuring …", classes="hint"), id="cl_items")
        yield Horizontal(Button("Clean selected", id="cl_run", variant="primary"),
                         Button("↻", id="cl_refresh", classes="small"),
                         Button("What uses my disk? (ncdu)", id="cl_ncdu"),
                         Button("BleachBit", id="cl_bleach"), classes="btnrow")
        yield Static("Wipe a USB stick, SD card or external SSD", classes="section")
        yield Static("Only removable drives that hold nothing of the running system are listed – your "
                     "internal disks never show up here. Quick = new and empty in seconds. Secure = every "
                     "block overwritten or discarded, for giving a drive away.", classes="hint")
        yield Horizontal(Label("Drive", classes="flabel flabelbox"),
                         Select([], prompt="pick a drive …", id="wp_drive"),
                         Button("↻", id="wp_refresh", classes="small"), classes="frow")
        yield Horizontal(Label("Erase", classes="flabel flabelbox"),
                         Select([(v, k) for k, v in cleanup.MODE_SHORT.items()], value="quick",
                                allow_blank=False, id="wp_mode"), classes="frow")
        yield Horizontal(Label("Then format as", classes="flabel flabelbox"),
                         Select([(v, k) for k, v in cleanup.FS_SHORT.items()], value="exfat",
                                allow_blank=False, id="wp_fs"), classes="frow")
        yield Horizontal(Label("Name", classes="flabel flabelbox"),
                         Input("USB", id="wp_label", max_length=11), classes="frow")
        yield Static("", id="wp_info", classes="hint")
        yield Horizontal(Button("Wipe drive …", id="wp_go", variant="error", disabled=True),
                         Button("nwipe (advanced)", id="wp_nwipe"), classes="btnrow")

    def on_mount(self) -> None:
        self.items: list[cleanup.Item] = []
        self.drives: list[dict] = []

    def on_show(self) -> None:
        self.refresh_data()

    def refresh_data(self) -> None:
        self.measure()
        self.scan_drives()

    @work(thread=True, exclusive=True, group="cleanup")
    def measure(self) -> None:
        items = cleanup.items(measure=True)
        self.app.call_from_thread(self._items, items)

    def _items(self, items: list[cleanup.Item]) -> None:
        old = {cb.id[3:]: cb.value for cb in self.query("#cl_items Checkbox")}
        self.items = items
        box = self.query_one("#cl_items", Vertical)
        box.remove_children()
        rows = []
        for it in items:
            default = it.id not in ("coredumps",) and (it.size != 0)
            rows.append(Horizontal(ClCheck(cleanup.describe(it), value=old.get(it.id, default),
                                            id=f"cl_{it.id}", classes="clcheck"),
                                   Static(f"[dim]{it.desc}[/]", classes="cldesc"), classes="clrow"))
        known = sum(i.size for i in items if i.size > 0)
        rows.append(Static(f"[b]≈ {apps.human(known)}[/b] can be freed (plus what can't be measured "
                           "without root)", classes="hint"))
        box.mount_all(rows)

    @work(thread=True, exclusive=True, group="drives")
    def scan_drives(self) -> None:
        drives = cleanup.wipeable_drives()
        self.app.call_from_thread(self._drives, drives)

    def _drives(self, drives: list[dict]) -> None:
        self.drives = drives
        sel = self.query_one("#wp_drive", Select)
        prev = sel.value
        with self.prevent(Select.Changed):
            sel.set_options([(cleanup.drive_label(d), d["name"]) for d in drives])
            if prev in [d["name"] for d in drives]:
                sel.value = prev
        sel.disabled = not drives
        self._drive_info()

    def _drive(self) -> dict | None:
        v = self.query_one("#wp_drive", Select).value
        return next((d for d in self.drives if d["name"] == v), None)

    def _drive_info(self) -> None:
        d = self._drive()
        info = self.query_one("#wp_info", Static)
        self.query_one("#wp_go", Button).disabled = d is None
        if not d:
            info.update("No removable drive found – plug one in and press ↻." if not self.drives
                        else f"{len(self.drives)} removable drive(s) – pick one.")
            return
        mode = self.query_one("#wp_mode", Select).value
        fs = self.query_one("#wp_fs", Select).value
        txt = (f"{cleanup.MODES.get(str(mode), '')}\nthen {cleanup.FILESYSTEMS.get(str(fs), '')}\n"
               f"{d['path']} · partitions: {', '.join(d['parts']) or 'none'}")
        if d["mounted"]:
            txt += f" · mounted at {', '.join(d['mounted'])} (will be unmounted)"
        if mode == "discard" and not d["discard"]:
            txt += "\n[yellow]This drive doesn't report discard support – it will be zero-filled instead.[/]"
        if mode == "zero":
            txt += (f"\nZero-fill of {apps.human(d['size'])} takes a while. On flash memory wear levelling can "
                    "keep stray old blocks – for secrets, encrypt from the start.")
        info.update(txt)

    @on(Select.Changed, "#wp_drive, #wp_mode, #wp_fs")
    def drive_changed(self, ev: Select.Changed) -> None:
        ev.stop()
        self._drive_info()

    @on(Checkbox.Changed, ".clcheck")
    @on(Input.Changed, "#wp_label")
    def local(self, ev) -> None:
        ev.stop()

    @on(Button.Pressed, "#cl_run, #cl_refresh, #cl_ncdu, #cl_bleach, #wp_refresh, #wp_go, #wp_nwipe")
    def buttons(self, ev: Button.Pressed) -> None:
        ev.stop()
        bid = ev.button.id
        app = self.app
        hold = HOLD
        if bid == "cl_run":
            chosen = [it for it in self.items if self.query_one(f"#cl_{it.id}", Checkbox).value]
            if not chosen:
                app.notify("Nothing ticked", severity="warning")
                return
            script = "; ".join(f"echo; echo '── {it.label}: {it.cmd.replace(chr(39), '')}'; {it.cmd}" for it in chosen)
            app.spawn_term(f"{script}; {hold}")                                   # type: ignore[attr-defined]
            app.notify("Cleaning in a terminal – press ↻ afterwards to re-measure")
        elif bid == "cl_refresh":
            self.measure()
        elif bid == "cl_ncdu":
            if not have("ncdu"):
                app.notify("ncdu isn't installed – installer → System → Cleanup tools", severity="warning")
                return
            app.spawn_term("ncdu ~")                                              # type: ignore[attr-defined]
        elif bid == "cl_bleach":
            if not have("bleachbit"):
                app.notify("BleachBit isn't installed – installer → System → Cleanup tools", severity="warning")
                return
            import subprocess
            subprocess.Popen(["bleachbit"], start_new_session=True, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        elif bid == "wp_refresh":
            self.scan_drives()
        elif bid == "wp_nwipe":
            if not have("nwipe"):
                app.notify("nwipe isn't installed – installer → USB & SD → Drive wiping", severity="warning")
                return
            app.spawn_term(f"sudo nwipe; {hold}")                                 # type: ignore[attr-defined]
        elif bid == "wp_go":
            d = self._drive()
            if not d:
                return
            mode = str(self.query_one("#wp_mode", Select).value)
            fs = str(self.query_one("#wp_fs", Select).value)
            label = self.query_one("#wp_label", Input).value.strip() or "USB"

            def go(ok: bool | None) -> None:
                if not ok:
                    app.notify("Cancelled – nothing changed")
                    return
                L = shlex.quote(render.LAUNCHER)
                app.spawn_term(f"{L} wipe {shlex.quote(d['name'])} --mode {mode} --fs {fs} "  # type: ignore[attr-defined]
                               f"--label {shlex.quote(label)} --size {d['size']} --serial {shlex.quote(d['serial'])} --confirm {shlex.quote(d['name'])}; "
                               f"{hold}")
                app.notify(f"Wiping {d['name']} in a terminal")
            app.push_screen(WipeConfirm(d, mode, fs, label), go)


# ── Mount drives permanently ─────────────────────────────────────────
class MountsPanel(Panel):
    TITLE = "Mount drives"

    def body(self) -> ComposeResult:
        yield Static("Pick a drive, give it a name, Mount: it appears at /mnt/NAME and in Thunar's sidebar, "
                     "now and after every reboot. Internal SSDs and external drives both work. A missing "
                     "drive never blocks booting, and /etc/fstab is backed up and checked first – "
                     "a broken line is undone automatically.", classes="hint")
        yield Static("Add a drive", classes="section")
        yield Horizontal(Label("Drive", classes="flabel flabelbox"),
                         Select([], prompt="pick a drive …", id="mt_drive"),
                         Button("↻", id="mt_refresh", classes="small"), classes="frow")
        yield Horizontal(Label("Name", classes="flabel flabelbox"),
                         Input(id="mt_name", max_length=32, placeholder="e.g. games, data, backup"),
                         classes="frow")
        yield Static("", id="mt_info", classes="hint")
        yield Horizontal(Button("Mount permanently", id="mt_add", variant="primary", disabled=True),
                         classes="btnrow")
        yield Static("Mounted by hyprforge", classes="section")
        yield Vertical(id="mt_list")

    def on_mount(self) -> None:
        self.cands: list[dict] = []

    def on_show(self) -> None:
        self.refresh_data()

    @work(thread=True, exclusive=True, group="mounts")
    def refresh_data(self) -> None:
        c, e = mounts.candidates(), mounts.entries()
        self.app.call_from_thread(self._loaded, c, e)

    def _loaded(self, cands: list[dict], ents: list[dict]) -> None:
        self.cands = cands
        sel = self.query_one("#mt_drive", Select)
        with self.prevent(Select.Changed):
            sel.set_options([(mounts.describe(c), c["name"]) for c in cands])
        sel.disabled = not cands
        self._info()
        box = self.query_one("#mt_list", Vertical)
        box.remove_children()
        if not ents:
            box.mount(Static("none yet", classes="hint"))
        for e in ents:
            state = "[green]● mounted[/]" if e["mounted"] else "[yellow]○ not mounted[/]"
            box.mount(Horizontal(Static(f"{state}  [b]{e['target']}[/b]  {e['label']} · {e['fstype']}",
                                        classes="mtrow"),
                                 Button("Open", name=f"mt_open:{e['target']}"),
                                 Button("Remove", name=f"mt_rm:{e['target']}"),
                                 classes="btnrow"))

    def _cand(self) -> dict | None:
        v = self.query_one("#mt_drive", Select).value
        return next((c for c in self.cands if c["name"] == v), None)

    def _info(self) -> None:
        c = self._cand()
        name = mounts.clean_name(self.query_one("#mt_name", Input).value)
        info = self.query_one("#mt_info", Static)
        self.query_one("#mt_add", Button).disabled = not (c and name)
        if not c:
            info.update("Nothing new to mount – every drive with a file system is already set up."
                        if not self.cands else "")
            return
        line = mounts.fstab_line(c, name or "NAME", os.getuid(), os.getgid())
        extra = ""
        if c["fstype"] == "ntfs":
            extra = "\nWindows drive: works read/write; turn off Windows “Fast Startup” or it stays locked."
        info.update(f"→ /mnt/{name or 'NAME'}\nfstab: {line}{extra}")

    @on(Select.Changed, "#mt_drive")
    def picked(self, ev: Select.Changed) -> None:
        ev.stop()
        c = self._cand()
        inp = self.query_one("#mt_name", Input)
        if c and not inp.value.strip():
            inp.value = mounts.default_name(c)
        self._info()

    @on(Input.Changed, "#mt_name")
    def named(self, ev: Input.Changed) -> None:
        ev.stop()
        self._info()

    @on(Button.Pressed)
    def buttons(self, ev: Button.Pressed) -> None:
        bid, name = ev.button.id or "", ev.button.name or ""
        if not (bid.startswith("mt_") or name.startswith("mt_")):
            return
        ev.stop()
        app = self.app
        L = shlex.quote(render.LAUNCHER)
        hold = HOLD
        if bid == "mt_refresh":
            self.refresh_data()
        elif bid == "mt_add":
            c = self._cand()
            n = mounts.clean_name(self.query_one("#mt_name", Input).value)
            if c and n:
                app.spawn_term(f"{L} mount add {shlex.quote(c['name'])} {shlex.quote(n)}; {hold}")  # type: ignore[attr-defined]
                app.notify("Mounting in a terminal – press ↻ afterwards")
        elif name.startswith("mt_rm:"):
            app.spawn_term(f"{L} mount remove {shlex.quote(name[6:])}; {hold}")                   # type: ignore[attr-defined]
            app.notify("Removing in a terminal – the data on the drive stays")
        elif name.startswith("mt_open:"):
            import subprocess
            subprocess.Popen(["xdg-open", name[8:]], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ── About + updates ──────────────────────────────────────────────────
class AboutPanel(Panel):
    TITLE = "About & updates"

    def body(self) -> ComposeResult:
        yield Static("", id="ab_versions")
        yield Horizontal(Button("Update from GitHub", id="ab_update", variant="primary"),
                         Button("Check again", id="ab_check"),
                         Button("hyprforge on GitHub", id="ab_gh_sf"),
                         Button("wolfforge on GitHub", id="ab_gh_wf"), classes="btnrow")
        yield Static("Update pulls the newest hyprforge and wolfforge from GitHub, installs them and applies "
                     "your settings again – your settings, themes and tweaks stay. It runs in a terminal; "
                     "when it worked, this app restarts by itself with the new version.", classes="hint")
        yield Static("Crash reports", classes="section")
        yield Static("", id="ab_crashes", classes="hint")
        yield Horizontal(Button("Open newest report", id="ab_crash_open"),
                         Button("Open crash folder", id="ab_crash_dir"), classes="btnrow")
        yield Static("About", classes="section")
        yield Static("hyprforge – Hyprland on Fedora: installer and settings. wolfforge – LibreWolf overhaul. "
                     "Proof of concept, written by Claude (Anthropic). Provided as is, without any warranty; "
                     "use at your own risk. Not accepting outside code. MIT licence.", classes="hint")

    def on_show(self) -> None:
        self.refresh_data()

    def show_crashes(self) -> None:
        from .. import crash
        reps = crash.recent()
        if not reps:
            txt = "No crashes recorded. If an app ever crashes, the report lands here."
        else:
            txt = "\n".join(f"{r.stem[:8]}  {r.stem[9:11]}:{r.stem[11:13]}  {r.stem[16:]}  –  "
                            f"{(r.read_text(errors='replace').strip().splitlines() or ['?'])[-1][:90]}"
                            for r in reps)
        self.query_one("#ab_crashes", Static).update(txt)

    @work(thread=True, exclusive=True, group="about")
    def refresh_data(self) -> None:
        self.app.call_from_thread(self.show_crashes)
        self.app.call_from_thread(self.query_one("#ab_versions", Static).update,
                                  "\n".join(update.describe(n, update.local(n), "", "unknown")
                                            .split("  [")[0] + "  [dim]checking GitHub …[/]"
                                            for n in update.APPS))
        lines = [update.describe(n, *update.status(n)) for n in update.APPS]
        self.app.call_from_thread(self.query_one("#ab_versions", Static).update, "\n".join(lines))

    @on(Button.Pressed, "#ab_update, #ab_check, #ab_gh_sf, #ab_gh_wf, #ab_crash_open, #ab_crash_dir")
    def buttons(self, ev: Button.Pressed) -> None:
        ev.stop()
        bid = ev.button.id
        if bid in ("ab_crash_open", "ab_crash_dir"):
            from .. import crash
            reps = crash.recent(1)
            if bid == "ab_crash_open" and reps:
                self.app.spawn_term(f"less {shlex.quote(str(reps[0]))}")         # type: ignore[attr-defined]
            elif bid == "ab_crash_dir":
                crash.CRASH_DIR.mkdir(parents=True, exist_ok=True)
                import subprocess
                subprocess.Popen(["xdg-open", str(crash.CRASH_DIR)], start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                self.app.notify("No crash reports – good.")
        elif bid == "ab_check":
            self.refresh_data()
        elif bid == "ab_update":
            self.app.start_update()                                              # type: ignore[attr-defined]
        else:
            import subprocess
            subprocess.Popen(["xdg-open", update.url("hyprforge" if bid == "ab_gh_sf" else "wolfforge")],
                             start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
