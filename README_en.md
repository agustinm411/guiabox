# GuíaBox

GuíaBox reads the screen of a VirtualBox virtual machine aloud, so that a blind person can install an operating system without sighted help. It is a Windows application, with an optional NVDA add-on.

[Versión en español](README.md)

**Status: version 0.1.0, in development.** Blind people have not yet validated it in a complete installation. See what is tested and what is not in the [test report](docs/informe-comprobaciones.md) (in Spanish).

## What it does

* Captures the machine's screen, recognises the text and announces what changes, in speech and braille.
* Says which option is "probably" active.
* Sends your keys to the machine, and asks for confirmation before those that could erase data.
* Works with NVDA or, if it is missing, with the Windows voice.
* Describes the screen with AI only if you ask, with your own Anthropic key.

## Requirements

* Windows 10 version 1809 or later, 64-bit.
* VirtualBox 7.2.
* Optional: NVDA 2026.1 or later for the add-on.

## Use

The [manual](docs/manual_en.md) explains installation, modes, keys and frequent problems.

## Development

You need Python 3.13 and, on Windows, 7-Zip.

```bash
pip install . pytest pefile ruff
```

```bash
python empaquetar/preparar.py
```

```bash
python -m guiabox
```

Run the tests with `python -m pytest`. GitHub Actions also drives a real VirtualBox 7.2, builds the installer and walks through it with a real NVDA.

## Licence

GPL version 2 or later. See [LICENSE](LICENSE) and the [third-party software](docs/terceros.md).

GuíaBox is not affiliated with Oracle, NV Access or Anthropic. VirtualBox is a trademark of Oracle.
