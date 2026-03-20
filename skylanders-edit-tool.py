#!/usr/bin/env python3
"""
skyedit.py — Skylanders .sky file editor

Usage:
  python3 skyedit.py                                      (launches GUI)
  python3 skyedit.py --gui                               (launches GUI)
  python3 skyedit.py info <file.sky>
  python3 skyedit.py edit <file.sky> [--money N] [--xp N] [--hp N] [--max] [--output <file>]

Commands:
  (no args)  Launch the GUI editor
  info       Print current stats of a figure (read-only)
  edit       Edit stats and save the file

Examples:
  python3 skyedit.py                          (run GUI)
  python3 skyedit.py info "Ninja Stealth Elf.sky"
  python3 skyedit.py edit "Ninja Stealth Elf.sky" --max
  python3 skyedit.py edit "Ninja Stealth Elf.sky" --money 65000 --xp 33000 --output "edited.sky"
"""

import argparse
import hashlib
import sys
import tkinter as tk
from pathlib import Path
from tkinter import Tk, filedialog, messagebox, scrolledtext, ttk

try:
    from Crypto.Cipher import AES
except ImportError:
    print("Error: pycryptodome not installed. Run:")
    print("  pip install pycryptodome")
    sys.exit(1)

try:
    from tkinterdnd2 import DND_FILES, DND_TEXT
except ImportError:
    DND_FILES = None
    DND_TEXT = None

# ── Constants ─────────────────────────────────────────────────────────────────

HASH_CONST = b" Copyright (C) 2010 Activision. All Rights Reserved. "

# ── Crypto ────────────────────────────────────────────────────────────────────


def should_encrypt(i):
    return i >= 8 and (i % 4) != 3


def compute_key(sec0, idx):
    return hashlib.md5(sec0[:0x20] + bytes([idx]) + HASH_CONST).digest()


def crypt_all(raw, encrypt=False):
    sec0 = bytes(raw[:0x20])
    out = bytearray(raw)
    for i in range(64):
        if should_encrypt(i):
            key = compute_key(sec0, i)
            cipher = AES.new(key, AES.MODE_ECB)
            block = bytes(raw[i * 16 : i * 16 + 16])
            out[i * 16 : i * 16 + 16] = (
                cipher.encrypt(block) if encrypt else cipher.decrypt(block)
            )
    return out


# ── Checksums ─────────────────────────────────────────────────────────────────


def _ccitt(crc, byte):
    n = byte << 8
    for _ in range(8):
        if (crc ^ n) > 0x7FFF:
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF
        else:
            crc = (crc << 1) & 0xFFFF
        n = (n << 1) & 0xFFFF
    return crc


def crc16(data):
    crc = 0xFFFF
    for b in data:
        crc = _ccitt(crc, b)
    return crc


def update_checksums(buf, area):
    ab = 0x08 if area == 0 else 0x24
    base = ab * 16

    # Type 3: relative blocks 5-8 (skipping ACBs), padded with zeroes to relative 0x1B
    crc3 = 0xFFFF
    for r in range(5, 9):
        if (r % 4) != 3:
            for byte in buf[(ab + r) * 16 : (ab + r + 1) * 16]:
                crc3 = _ccitt(crc3, byte)
    for r in range(9, 0x1C):
        if (r % 4) != 3:
            for _ in range(16):
                crc3 = _ccitt(crc3, 0)
    _s16(buf, base + 0x0A, crc3)

    # Type 2: relative blocks 1-4 (skipping ACBs)
    crc2 = 0xFFFF
    for r in range(1, 5):
        if (r % 4) != 3:
            for byte in buf[(ab + r) * 16 : (ab + r + 1) * 16]:
                crc2 = _ccitt(crc2, byte)
    _s16(buf, base + 0x0C, crc2)

    # Increment sequence number
    buf[base + 0x09] = (buf[base + 0x09] + 1) & 0xFF

    # Type 1: CRC of header block with bytes 14-15 replaced by 0x05, 0x00
    header = bytearray(buf[base : base + 16])
    header[14] = 5
    header[15] = 0
    _s16(buf, base + 0x0E, crc16(header))


# ── Data helpers ──────────────────────────────────────────────────────────────


def _g16(b, o):
    return b[o] | (b[o + 1] << 8)


def _s16(b, o, v):
    b[o] = v & 0xFF
    b[o + 1] = (v >> 8) & 0xFF


def _g24(b, o):
    return b[o] | (b[o + 1] << 8) | (b[o + 2] << 16)


def _s24(b, o, v):
    b[o] = v & 0xFF
    b[o + 1] = (v >> 8) & 0xFF
    b[o + 2] = (v >> 16) & 0xFF


def read_name(buf):
    try:
        name = ""
        for blk in [0x0A, 0x0C]:
            b = buf[blk * 16 : (blk + 1) * 16]
            for i in range(0, 16, 2):
                code = b[i] | (b[i + 1] << 8)
                if not code:
                    return name or None
                name += chr(code)
        return name or None
    except Exception:
        return None


def load_sky(path):
    raw = bytearray(Path(path).read_bytes())
    if len(raw) != 1024:
        raise ValueError(f"Expected 1024 bytes, got {len(raw)}")
    return crypt_all(raw, encrypt=False)


def get_stats(buf):
    seq0 = buf[0x08 * 16 + 9]
    seq1 = buf[0x24 * 16 + 9]
    area = 0 if seq0 >= seq1 else 1
    hdr = (0x08 if area == 0 else 0x24) * 16
    xtra = (0x0D if area == 0 else 0x29) * 16
    return {
        "name": read_name(buf),
        "area": area,
        "seq0": seq0,
        "seq1": seq1,
        "xp": _g24(buf, hdr),
        "money": _g16(buf, hdr + 3),
        "hp": _g16(buf, xtra + 0x0A),
    }


def apply_edits(buf, money=None, xp=None, hp=None):
    for area in [0, 1]:
        hdr = (0x08 if area == 0 else 0x24) * 16
        xtra = (0x0D if area == 0 else 0x29) * 16
        if xp is not None:
            _s24(buf, hdr, min(xp, 33000))
        if money is not None:
            _s16(buf, hdr + 3, min(money, 65000))
        if hp is not None:
            _s16(buf, xtra + 0x0A, min(hp, 100))
        update_checksums(buf, area)


# ── Commands ──────────────────────────────────────────────────────────────────


def cmd_info(args):
    buf = load_sky(args.file)
    s = get_stats(buf)
    name = s["name"] or Path(args.file).stem
    print(f"  Figure : {name}")
    print(f"  XP     : {s['xp']:,}  (max 33,000)")
    print(f"  Money  : {s['money']:,}  (max 65,000)")
    print(f"  HP     : {s['hp']}  (max 100)")
    print(f"  Area   : {s['area']} (seq {s['seq0']} / {s['seq1']})")


def cmd_edit(args):
    money = 65000 if args.max else args.money
    xp = 33000 if args.max else args.xp
    hp = 100 if args.max else args.hp

    if not any([money, xp, hp]):
        print("Nothing to do — specify --money, --xp, --hp, or --max")
        sys.exit(1)

    buf = load_sky(args.file)
    s = get_stats(buf)
    name = s["name"] or Path(args.file).stem
    print(f"Loaded: {name}")
    print(f"  Before — XP: {s['xp']:,}  Money: {s['money']:,}  HP: {s['hp']}")

    apply_edits(buf, money=money, xp=xp, hp=hp)

    out = crypt_all(buf, encrypt=True)
    dest = Path(args.output or args.file)
    dest.write_bytes(out)

    after = get_stats(crypt_all(bytearray(out), encrypt=False))
    print(
        f"  After  — XP: {after['xp']:,}  Money: {after['money']:,}  HP: {after['hp']}"
    )
    print(f"Saved: {dest}")


# ── GUI ───────────────────────────────────────────────────────────────────────


class SkylandersGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Skylanders .sky File Editor")
        self.root.geometry("700x700")
        self.current_file = None
        self.current_buf = None

        # File selection
        frame_file = ttk.LabelFrame(root, text="File Selection", padding=10)
        frame_file.pack(fill="x", padx=10, pady=5)

        self.file_label = ttk.Label(
            frame_file, text="No file selected", foreground="gray"
        )
        self.file_label.pack(side="left", fill="x", expand=True)

        ttk.Button(frame_file, text="Open .sky File", command=self.open_file).pack(
            side="right"
        )

        # Setup drag & drop only if both package and Tk backend support are available
        if (
            DND_FILES is not None
            and hasattr(self.root, "drop_target_register")
            and hasattr(self.root, "dnd_bind")
        ):
            self.root.drop_target_register(DND_FILES)
            self.root.dnd_bind("<<Drop>>", self.drop_file)

        # View stats
        frame_stats = ttk.LabelFrame(root, text="Current Stats", padding=10)
        frame_stats.pack(fill="x", padx=10, pady=5)

        self.stats_text = ttk.Label(
            frame_stats, text="Load a file to see stats", foreground="gray"
        )
        self.stats_text.pack(anchor="w")

        # Edit controls
        frame_edit = ttk.LabelFrame(root, text="Edit Stats", padding=10)
        frame_edit.pack(fill="x", padx=10, pady=5)

        # Money
        ttk.Label(frame_edit, text="Money (0-65000):").grid(
            row=0, column=0, sticky="w", pady=5
        )
        self.money_var = tk.StringVar()
        ttk.Entry(frame_edit, textvariable=self.money_var, width=12).grid(
            row=0, column=1, sticky="w", padx=5
        )
        ttk.Button(
            frame_edit, text="Max", command=lambda: self.money_var.set("65000"), width=5
        ).grid(row=0, column=2, padx=2)

        # XP
        ttk.Label(frame_edit, text="XP (0-33000):").grid(
            row=1, column=0, sticky="w", pady=5
        )
        self.xp_var = tk.StringVar()
        ttk.Entry(frame_edit, textvariable=self.xp_var, width=12).grid(
            row=1, column=1, sticky="w", padx=5
        )
        ttk.Button(
            frame_edit, text="Max", command=lambda: self.xp_var.set("33000"), width=5
        ).grid(row=1, column=2, padx=2)

        # HP
        ttk.Label(frame_edit, text="HP (0-100):").grid(
            row=2, column=0, sticky="w", pady=5
        )
        self.hp_var = tk.StringVar()
        ttk.Entry(frame_edit, textvariable=self.hp_var, width=12).grid(
            row=2, column=1, sticky="w", padx=5
        )
        ttk.Button(
            frame_edit, text="Max", command=lambda: self.hp_var.set("100"), width=5
        ).grid(row=2, column=2, padx=2)

        self.max_var = tk.BooleanVar()
        ttk.Checkbutton(
            frame_edit, text="Max out everything", variable=self.max_var
        ).grid(row=3, column=0, columnspan=2, sticky="w", pady=10)

        # Disclaimer checkbox
        frame_disclaimer = ttk.LabelFrame(
            root, text="⚠️  Safety & Disclaimer", padding=10
        )
        frame_disclaimer.pack(fill="x", padx=10, pady=5)

        self.disclaimer_var = tk.BooleanVar()
        disclaimer_text = (
            "I made a backup of my original Skylander and understand that this tool "
            "might break my Skylander file. This is at my own risk and I will not "
            "get angry at the creator."
        )
        ttk.Label(
            frame_disclaimer,
            text=disclaimer_text,
            wraplength=640,
            justify="left",
        ).pack(anchor="w", pady=(0, 6))
        ttk.Checkbutton(
            frame_disclaimer,
            text="I understand and accept this risk",
            variable=self.disclaimer_var,
        ).pack(anchor="w")

        # Action buttons
        frame_buttons = ttk.Frame(root, padding=10)
        frame_buttons.pack(fill="x", padx=10, pady=5)

        ttk.Button(frame_buttons, text="View Stats", command=self.cmd_info_gui).pack(
            side="left", padx=5
        )
        ttk.Button(
            frame_buttons, text="Save Changes to File", command=self.cmd_edit_gui
        ).pack(side="left", padx=5)
        ttk.Button(
            frame_buttons, text="Save As...", command=self.cmd_edit_gui_saveas
        ).pack(side="left", padx=5)

        # Output/Log
        frame_output = ttk.LabelFrame(root, text="Output", padding=10)
        frame_output.pack(fill="both", expand=True, padx=10, pady=5)

        self.output_text = scrolledtext.ScrolledText(
            frame_output, height=10, width=70, state="disabled"
        )
        self.output_text.pack(fill="both", expand=True)

    def log(self, message):
        """Add message to output log."""
        self.output_text.config(state="normal")
        self.output_text.insert("end", message + "\n")
        self.output_text.see("end")
        self.output_text.config(state="disabled")
        self.root.update()

    def clear_log(self):
        """Clear output log."""
        self.output_text.config(state="normal")
        self.output_text.delete("1.0", "end")
        self.output_text.config(state="disabled")

    def open_file(self):
        """Open a .sky file."""
        file_path = filedialog.askopenfilename(
            title="Select a .sky file",
            filetypes=[(".sky files", "*.sky"), ("All files", "*.*")],
        )
        if file_path:
            self.current_file = Path(file_path)
            self.file_label.config(text=str(self.current_file.name), foreground="black")
            self.clear_log()
            self.log(f"Loaded: {self.current_file.name}")
            self.cmd_info_gui()

    def drop_file(self, event):
        """Handle drag & drop file."""
        file_path = event.data.strip("{}")
        if file_path.endswith(".sky"):
            self.current_file = Path(file_path)
            self.file_label.config(text=str(self.current_file.name), foreground="black")
            self.clear_log()
            self.log(f"Loaded: {self.current_file.name}")
            self.cmd_info_gui()
        else:
            messagebox.showwarning("Invalid File", "Please drop a .sky file")

    def validate_input(self):
        """Validate input values and clamp to limits."""
        limit_data = {
            "money": (0, 65000, self.money_var),
            "xp": (0, 33000, self.xp_var),
            "hp": (0, 100, self.hp_var),
        }

        for field_name, (min_val, max_val, var) in limit_data.items():
            value_str = var.get().strip()
            if not value_str:
                continue
            try:
                value = int(value_str)
                if value < min_val or value > max_val:
                    messagebox.showwarning(
                        "Invalid Value",
                        f"{field_name.upper()} must be between {min_val} and {max_val}.\nValue will be clamped to {max(min_val, min(max_val, value))}",
                    )
                    var.set(str(max(min_val, min(max_val, value))))
            except ValueError:
                messagebox.showerror(
                    "Invalid Input", f"{field_name.upper()} must be a number"
                )
                var.set("")

    def check_disclaimer(self):
        """Check if disclaimer is accepted."""
        if not self.disclaimer_var.get():
            messagebox.showwarning(
                "Disclaimer Required",
                "Please check the disclaimer box before editing your Skylander file.\n\n"
                "This tool might break your file - always keep a backup!",
            )
            return False
        return True

    def cmd_info_gui(self):
        """Display current stats."""
        if not self.current_file or not self.current_file.exists():
            messagebox.showerror("Error", "No file selected or file not found")
            return

        try:
            self.clear_log()
            buf = load_sky(self.current_file)
            s = get_stats(buf)
            name = s["name"] or self.current_file.stem

            self.log(f"Figure: {name}")
            self.log(f"XP:     {s['xp']:,}  (max 33,000)")
            self.log(f"Money:  {s['money']:,}  (max 65,000)")
            self.log(f"HP:     {s['hp']}  (max 100)")
            self.log(f"Area:   {s['area']} (seq {s['seq0']} / {s['seq1']})")

            # Update stats display
            self.stats_text.config(
                text=f"XP: {s['xp']:,} | Money: {s['money']:,} | HP: {s['hp']}",
                foreground="black",
            )

            self.current_buf = buf
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file: {e}")
            self.log(f"ERROR: {e}")

    def cmd_edit_gui(self):
        """Edit and save the file to its current location."""
        if not self.check_disclaimer():
            return

        if not self.current_file or not self.current_file.exists():
            messagebox.showerror("Error", "No file selected or file not found")
            return

        self._do_edit(self.current_file)

    def cmd_edit_gui_saveas(self):
        """Edit and save to a new location."""
        if not self.check_disclaimer():
            return

        if not self.current_file or not self.current_file.exists():
            messagebox.showerror("Error", "No file selected or file not found")
            return

        save_path = filedialog.asksaveasfilename(
            title="Save edited file as...",
            defaultextension=".sky",
            filetypes=[(".sky files", "*.sky"), ("All files", "*.*")],
            initialfile=self.current_file.name,
        )

        if save_path:
            self._do_edit(Path(save_path))

    def _do_edit(self, output_path):
        """Perform the edit operation to the given output path."""
        # Validate inputs first
        self.validate_input()

        try:
            money = None
            xp = None
            hp = None

            if self.max_var.get():
                money = 65000
                xp = 33000
                hp = 100
            else:
                if self.money_var.get():
                    money = int(self.money_var.get())
                if self.xp_var.get():
                    xp = int(self.xp_var.get())
                if self.hp_var.get():
                    hp = int(self.hp_var.get())

            if not any([money, xp, hp]):
                messagebox.showwarning(
                    "No Changes", "Specify values or check 'Max out everything'"
                )
                return

            self.clear_log()
            buf = load_sky(self.current_file)
            s = get_stats(buf)
            name = s["name"] or self.current_file.stem

            self.log(f"Loaded: {name}")
            self.log(f"Before — XP: {s['xp']:,}  Money: {s['money']:,}  HP: {s['hp']}")

            apply_edits(buf, money=money, xp=xp, hp=hp)

            out = crypt_all(buf, encrypt=True)
            output_path.write_bytes(out)

            after = get_stats(crypt_all(bytearray(out), encrypt=False))
            self.log(
                f"After  — XP: {after['xp']:,}  Money: {after['money']:,}  HP: {after['hp']}"
            )
            self.log(f"Saved: {output_path}")

            messagebox.showinfo("Success", "File saved successfully!")
            self.current_buf = buf
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid input: {e}")
            self.log(f"ERROR: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to edit file: {e}")
            self.log(f"ERROR: {e}")


# ── Entry point ───────────────────────────────────────────────────────────────


def main():
    # Check if GUI should be launched
    if len(sys.argv) == 1 or (len(sys.argv) == 2 and sys.argv[1] == "--gui"):
        # Launch GUI
        root = Tk()
        SkylandersGUI(root)
        root.mainloop()
        return

    # CLI mode
    parser = argparse.ArgumentParser(
        description="Skylanders .sky file editor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="command")

    # info
    p_info = sub.add_parser("info", help="Print figure stats (read-only)")
    p_info.add_argument("file", help=".sky file path")

    # edit
    p_edit = sub.add_parser("edit", help="Edit stats and save")
    p_edit.add_argument("file", help=".sky file path")
    p_edit.add_argument("--money", type=int, help="Set money (0-65000)")
    p_edit.add_argument("--xp", type=int, help="Set XP (0-33000)")
    p_edit.add_argument("--hp", type=int, help="Set hero points (0-100)")
    p_edit.add_argument("--max", action="store_true", help="Max out everything")
    p_edit.add_argument("--output", help="Output file (default: overwrite input)")

    args = parser.parse_args()

    if args.command == "info":
        cmd_info(args)
    elif args.command == "edit":
        cmd_edit(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
