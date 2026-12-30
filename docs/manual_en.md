# GuíaBox manual

Version 0.1.0. December 2026.

GuíaBox reads the screen of a VirtualBox virtual machine aloud and lets you control it with the keyboard. It is designed so that a blind person can install an operating system without sighted help.

## What you should know before you start

* GuíaBox recognises text from the image. It can make mistakes or miss something.
* When it works out which option is active, it says "probably". It is a hint, not a certainty.
* This version only reads the image of the screen. It does not use the virtual serial port.
* GuíaBox never decides for you. On screens where you could erase data, it asks for your confirmation.
* It does not recognise every risky screen: that depends on reading the text correctly. Before you erase a disk, read the whole screen.

## Requirements

* Windows 10 version 1809 or later, or Windows 11, 64-bit.
* VirtualBox. GuíaBox is tested with the 7.2 series.
* Recommended: NVDA. Without NVDA, GuíaBox speaks with the Windows voice.

## Install GuíaBox

1. Open the file `GuiaBox-0.1.0-instalador.exe`.
2. If Windows shows a protection warning, that is because the installer is not signed. Continue only if you downloaded it from the project's official site: choose More info and then Run anyway.
3. Accept the licence and go on with the Next button.

You do not need administrator rights.

## Prepare a machine in VirtualBox

GuíaBox does not create machines. Create one in VirtualBox and check these points:

* The installation image, an ISO file, is in the optical drive.
* To click from GuíaBox, the pointing device is "USB Tablet".
* To use an installer's own speech, the machine has audio.
* The machine is not connected to physical disks or folders of your computer, unless you need them. GuíaBox warns you if it is.

## Start a machine and connect

1. Open GuíaBox. Focus is on the Virtual machines list.
2. Choose a machine with the arrow keys.
3. Press Enter, or the Start and connect button. If the machine was already running, the button is called Connect.

GuíaBox announces that the machine started and reads the first screen. The machine starts without a window of its own, so nothing takes the keyboard away from GuíaBox. If a sighted person wants to look at the screen, they can open it from VirtualBox with the Show button.

## The two modes

**Reading mode.** This is the initial mode. The arrow keys explore the text of the screen by lines, words and letters. None of that reaches the machine.

**Control mode.** What you press goes to the machine: Tab, arrows, Space, Enter and the text you type.

F12 switches between the two. That key is never sent to the machine. When you leave control mode, GuíaBox releases every key in the machine.

## Keys

These keys work in both modes and are never sent to the machine.

| Key | What it does |
|---|---|
| F12 | Switches between reading and control |
| Control + Shift + L | Reads the whole screen |
| Control + Shift + U | Reads again what changed last |
| Control + Shift + O | Says the option that is probably active |
| Control + Shift + E | Spells the word at the cursor |
| Control + Shift + R | Repeats the last announcement |
| Control + Shift + D | Asks for an AI description |
| Control + Shift + P | Turns private mode on or off |
| Control + Shift + N | Changes the level of detail |
| Control + Shift + S | Says the machine's status |
| Control + Shift + C | Clicks the word at the cursor |
| Control + Shift + H | Opens the list of keys |

In reading mode, F1 also opens the list of keys.

### Send special keys

Windows keeps some keys for itself. To send them to the machine, open the Machine menu, Special keys. There you will find Control+Alt+Delete, the Windows key, F12, Alt+Tab and others.

## Level of detail

* **Guided.** This is the initial level. It announces the new screen, its options and buttons, explains the step and gives hints about keys.
* **Brief.** It announces the title, the content and the active option, without explanations.

Change it with Control + Shift + N or in Tools, Settings.

## Install Debian in text mode

1. Connect to the machine with the Debian image.
2. Press F12 to enter control mode. Do it soon: if you press nothing, the boot menu starts an installation with speech by itself.
3. Move down to "Install" and press Enter. "Graphical install" is harder to use with the keyboard.
4. On each screen, move through the list with the arrow keys and press Enter. Tab moves to the buttons. Space checks the boxes.
5. On the disk screens, GuíaBox reads the content to you and asks for confirmation before sending Enter or Space.
6. In "Write the changes to disks?", the initial answer is No. Move to Yes with Tab, check that GuíaBox says so and press Enter.

If a screen asks for a password, turn on private mode first.

## Install Windows 11

The Windows installer is graphical. GuíaBox uses the same method, but this version has not been tested with a complete Windows 11 installation.

1. When the machine starts, some images ask you to press a key to boot from the disc. Enter control mode and press Space.
2. Use Tab to move between controls, the arrow keys to choose and Space to check.
3. If a control does not respond to the keyboard, return to reading mode, move the cursor to its text and press Control + Shift + C to click.
4. The machine restarts by itself several times. GuíaBox tells you when it recognises a restart.

Windows Narrator also works during installation if the machine has audio. Turn it on from Machine, Special keys, Control+Windows+Enter.

## Confirm a risky action

If the screen talks about erasing, formatting or partitioning, GuíaBox does not immediately send the keys that confirm. It reads the screen again and opens a dialog with its content, the option that is probably active and two buttons:

* **Do not send.** This is the initial answer.
* **Send to the machine.**

It also asks when:

* it could not read the screen;
* the screen keeps changing;
* the previous key has not produced any visible change yet.

When it opens, the dialog briefly ignores what you were already typing. Wait until you hear it before you answer. If the screen changes while you decide, GuíaBox does not send the key and tells you.

There is a gap of tenths of a second between the last check and the key being sent. If a screen is changing by itself, wait until it stops.

## Private mode

Turn it on with Control + Shift + P before typing a password. While it is on:

* GuíaBox does not announce what you type. For a field you already filled in it only says "Text field". It does announce buttons, options and new screens.
* No screenshot is sent to the AI.

The reading commands still work, because you are the one asking. If the password is visible, reading the whole screen will say it.

## Describe the screen with AI

It is useful for screens without recognisable text. It is optional and uses your own Anthropic account, which is a paid service.

1. In the Artificial intelligence menu, choose Set up the key. An assistant explains each step.
2. Press Control + Shift + D. The first time, GuíaBox tells you what is sent and asks for your permission.
3. Keep reading while the answer arrives. It starts with "AI description, it may contain mistakes".

GuíaBox does not use that description to confirm risky actions.

To delete the key, choose Delete the key in the same menu. To withdraw the permission, clear the checkbox in Tools, Settings.

## Pause, power off and disconnect

In the Machine menu:

* **Disconnect** leaves the machine running and returns to the list.
* **Resume if paused** sets it going again.
* **Press the power button** asks for a normal shutdown. Many installers ignore it.
* **Cut the power** is like unplugging the computer. It asks for confirmation.

If you close GuíaBox, the machine keeps running.

## Settings

In Tools, Settings: level of detail, language, voice, speed of the Windows voice, text recognition, seconds without changes before a warning, error log and permission for the AI.

## Use it from other windows with NVDA

The "GuíaBox" NVDA add-on reads the screen, repeats the last announcement and more, from any window. Its commands have no gesture assigned: assign them in NVDA, Preferences, Input gestures, GuíaBox category.

## Your data

* Screenshots are read on your computer and are not kept.
* What you type is not kept.
* The settings are in the `%APPDATA%\GuiaBox` folder.
* The Anthropic key is in the Windows Credential Manager.
* The error log is off by default. If you turn it on, it stores technical failures in `%APPDATA%\GuiaBox\errores.log`, without screen text, keystrokes or keys.

## Frequent problems

**"VirtualBox was not found".** Install VirtualBox and press Refresh.

**It does not say which option is active.** Some screens do not highlight anything, for example text fields. Read the whole screen.

**"I do not recognise any text on the screen".** Wait a few seconds: it may be starting up. If nothing changes, ask for an AI description.

**"The screen has not changed for 2 minutes".** It is not always a failure: copying files can take a while. Read the screen to find out what it is doing.

**It reads the wrong letters.** Try the other engine in Settings, Text recognition. The Windows engine needs the language of the text to be installed.

**The click does not work.** Power off the machine and change its pointing device to "USB Tablet" in the VirtualBox settings.

## Help

Report problems at <https://github.com/agustinm411/guiabox/issues>. Do not include keys or passwords.
