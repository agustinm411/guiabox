# GuíaBox for NVDA

* Requires: the GuíaBox application open on the same computer, and NVDA 2026.1 or later.
* License: GPL version 2.

This add-on controls GuíaBox from any window. GuíaBox reads the screen of a VirtualBox virtual machine aloud, for example while you install an operating system.

The add-on does not recognise text or control the machine by itself: the application does all of that.

## Commands

No command has a gesture assigned, so that they do not clash with yours. To assign them:

1. Open the NVDA menu, Preferences, Input gestures.
2. Find the GuíaBox category.
3. Choose a command, press Add and then the gesture you prefer.

| Command | What it does |
|---|---|
| Reads the virtual machine's screen | Reads all the recognised text |
| Repeats the last GuíaBox announcement | Says again the last thing the application announced |
| Switches the level of detail | Switches between guided and brief |
| Asks for an AI description | Sends the current screenshot to Anthropic. It requires that you gave permission and set up the key in the application, and it does not work while private mode is on |
| Says the virtual machine's status | Name, whether it is running, working mode and private mode |

## Settings

In the NVDA menu, Preferences, Settings, GuíaBox category:

* **Show the machine's screen in a window to explore it.** When reading the screen, the text opens in a window that you can explore with the arrow keys. Escape closes it. It is off by default.

## Privacy

The add-on does not use the internet. It talks to the application through an internal Windows channel that only your own user account can access. It does not store anything it reads.

## Frequent messages

* **GuíaBox is not open:** open the application and repeat the command.
* **No machine is connected:** in the application, choose a machine and connect.
* **GuíaBox is not responding yet:** the application is busy. NVDA keeps working normally.

## Limitations

* It does not work on the lock screen or in Windows security prompts.
* It only talks to a GuíaBox opened in your same Windows session.

## Changes

### 0.1.0

First version.
