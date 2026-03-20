# Skylanders .sky File Editor

A cross-platform GUI and CLI tool to edit .sky files for Skylanders characters used in the RPCS3 emulator.

## Features

- 🖥️ **Simple GUI** - Just click and edit
- ⚙️ **CLI mode** - For power users and scripting
- 💻 **Cross-platform** - Works on Windows, macOS, and Linux
- 📝 **Edit any .sky file** - Choose where to save (same location or new file)
- 📊 **View character stats** - XP, Money, HP
- 🔘 **Individual Max buttons** - Quickly max out individual stats
- 🎯 **Drag & Drop support** - Drag .sky files directly onto the window (optional, enhanced feature)
- ✅ **Input validation** - Automatically clamps values to allowed ranges
- ⚠️ **Safety disclaimer** - Requires acknowledgment before editing to prevent accidents

## Quick Start (Easiest Way)

### Windows

1. Make sure you have **Python 3.7 or higher** installed from [python.org](https://www.python.org/downloads/)
2. Download this tool as a ZIP file and extract it
3. Double-click `setup.bat` (Windows will run the setup automatically)
4. Double-click `run_gui.bat` to launch the editor

### macOS / Linux

1. Make sure you have **Python 3.7 or higher** installed:

   ```bash
   python3 --version
   ```

2. Download this tool and open a terminal in the extracted folder

3. Run the setup (one-time only):

   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```

4. Run the GUI:
   ```bash
   python3 skylanders-edit-tool.py
   ```

## Manual Installation (If the scripts don't work)

### Step 1: Install Python

Download from [python.org](https://www.python.org/downloads/) - make sure to **check "Add Python to PATH"** during installation.

### Step 2: Install Dependencies

Open a terminal/command prompt in the tool's folder and run:

```bash
pip install -r requirements.txt
```

### Step 3: Run the Tool

```bash
python3 skylanders-edit-tool.py
```

## Usage

### GUI Mode (Recommended)

Simply run:

```bash
python3 skylanders-edit-tool.py
```

Then:

1. Click **"Open .sky File"** to select a character file (or drag & drop a .sky file onto the window)
2. View the current stats
3. Edit values individually:
   - Enter custom values for Money, XP, or HP
   - Click the **"Max"** button next to any stat to instantly max out that stat
   - Check **"Max out everything"** to max all stats at once
4. **Important:** Scroll down and check the disclaimer box acknowledging you have a backup
5. Click **"Save Changes to File"** to overwrite the original, or **"Save As..."** to save a copy elsewhere

Values are automatically validated and will be clamped to the allowed range (Money: 0-65000, XP: 0-33000, HP: 0-100).

### CLI Mode (Advanced)

View stats of a file:

```bash
python3 skylanders-edit-tool.py info "Ninja Stealth Elf.sky"
```

Edit and save a file:

```bash
python3 skylanders-edit-tool.py edit "Ninja Stealth Elf.sky" --max
```

Edit with specific values:

```bash
python3 skylanders-edit-tool.py edit "Ninja Stealth Elf.sky" --money 65000 --xp 33000 --hp 100
```

Save to a different file:

```bash
python3 skylanders-edit-tool.py edit "original.sky" --max --output "edited.sky"
```

## Troubleshooting

### "Python not found" error

**Windows:**

- Reinstall Python and make sure to check ✓ "Add Python to PATH"

**macOS/Linux:**

- Try `python` instead of `python3`:
  ```bash
  python skylanders-edit-tool.py
  ```

### "pycryptodome not installed" error

Run:

```bash
pip install -r requirements.txt
```

Or manually install:

```bash
pip install pycryptodome
```

### File picker doesn't work

Some Linux systems may have issues with Tkinter. Install it:

```bash
# Ubuntu/Debian
sudo apt-get install python3-tk

# Fedora (standard)
sudo dnf install python3-tkinter

# Fedora Atomic / Bazzite (requires reboot!)
sudo rpm-ostree install python3-tkinter
systemctl reboot

# macOS (usually included, but if needed)
brew install python-tk
```

## Getting Started with RPCS3

1. Extract your character file from RPCS3 or download it online
2. Use this tool to edit it
3. Copy the edited .sky file back to your RPCS3 save location or wherever you need it

The tool doesn't require RPCS3 to be installed - it works with any .sky file!

## Requirements

- Python 3.7 or higher
- pycryptodome (automatically installed)

## License

Made for the Skylanders community ✨
