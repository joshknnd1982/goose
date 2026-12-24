---
name: screen-reader-scripts
description: Write an add-on or a script for a screen reader and say how it is installed - NVDA add-ons, scripts for JAWS for Windows (Freedom Scientific), and scripts for the SandFly and SReader screen readers on Android. Use whenever the task is to make a screen reader say, name or do something in a program.
---

# Add-ons and scripts for screen readers

The person who asks is most likely blind and works with the screen reader you write for. Whatever you write runs inside their screen reader: a mistake can take their speech away. So:

- Find out first which screen reader it is for. Each has its own language, its own files and its own way of being installed. Never mix them, and never guess: ask where the words do not say.
- Every command says what it did, in words. Nothing happens in silence, nothing depends on sight, on a colour or on a place on the screen.
- Never take away a key or a gesture the screen reader itself uses. Choose a key that is free, and say which one you chose.
- Never switch the screen reader's speech off, and never loop or wait for long inside a script: the screen reader stops while your code runs.
- Never install anything into the screen reader yourself, and never restart it. Write the files into the project folder, then tell the person the steps, and how it is taken out again.
- Say what you could not try. You cannot run these screen readers, so say plainly that the script was not tried in one.

## NVDA (Windows): an add-on, written in Python

- An add-on is a folder with a file `manifest.ini` and code in `globalPlugins` (works everywhere) or `appModules` (one program; the file is named after the program's executable, as `notepad.py`).
- `manifest.ini` has `name`, `summary`, `description`, `author`, `version`, `minimumNVDAVersion` and `lastTestedNVDAVersion`. Texts stand in double quotes.
- A global plugin is a class `GlobalPlugin(globalPluginHandler.GlobalPlugin)`; an app module is a class `AppModule(appModuleHandler.AppModule)`.
- A command is a method `script_name(self, gesture)` with the decorator `@script(description=..., gesture="kb:NVDA+shift+t")` from `scriptHandler`. The description is what NVDA's input help says.
- Speak and braille with `ui.message("...")`. An event handler such as `event_gainFocus(self, obj, nextHandler)` ends by calling `nextHandler()`.
- Never block: no `time.sleep`, no long loop, no network call in a script or an event.
- To package it, zip the contents of the folder (so that `manifest.ini` is at the top of the zip) and give the file the ending `.nvda-addon`.
- To install: the person presses Enter on the `.nvda-addon` file; NVDA asks and restarts. To remove: NVDA menu, Tools, Add-on store, the add-on, Remove.

## JAWS for Windows (Freedom Scientific): scripts in the JAWS script language

- Every file is named after the program's executable, as `notepad` for `notepad.exe`: the source `notepad.jss`, the key map `notepad.jkm`, the documentation `notepad.jsd`. A file called `default` holds for every program: use it only where that is asked for.
- The source begins with `include "hjconst.jsh"`. A comment begins with a semicolon.
- A script a key starts is `Script Name ()` on a line, its lines, and `EndScript`. A function is its return type, `function`, its name and parameters, its lines, and `EndFunction`.
- Variables come after `var`, each with its type: `int`, `string`, `handle`, `object` or `variant`.
- Conditions are `if ... then`, `elif`, `else`, `endIf`. Loops are `while ... endWhile` and `for i = 1 to 10 ... endFor`.
- Speak with `SayMessage (OT_USER_REQUESTED_INFORMATION, "long text", "short text")`. Never call `SpeechOff`.
- The key map has sections such as `[Common Keys]`, with lines like `Control+Shift+T=SayTheTime`.
- The documentation has one entry for each script: `:script SayTheTime`, then `:Synopsis ...` and `:Description ...`. JAWS's keyboard help says the synopsis.
- You cannot compile it. The person copies the files into their own JAWS scripts folder (under their user folder: AppData, Roaming, Freedom Scientific, JAWS, the version, Settings, the language), opens the `.jss` file in JAWS's Script Manager and presses Control+S, which saves and compiles and says where an error is.
- To remove: take the files out of that folder again, the compiled `.jsb` file too.

## SandFly (Android): one Lua file

- The first statement is `local manifest = { ... }` with plain values: `id`, `name`, `author`, `minApiVersion` and `testedApiVersion` are required; `version`, `description`, `apps`, `permissions` and `commands` may be there.
- Ask only for the permissions the script uses: `speech`, `screen`, `actions`, `events`, `notifications`, `clipboard`, `input`, `network`, `dialogs`.
- Everything is called through the global `sf`: `sf.speak(text)`, `sf.screen.focused()`, `sf.screen.find(...)`, `sf.onFocus(function ...)`, `sf.onNotification(...)`, `sf.onCommand(id, function ...)`.
- A command is an entry of `commands` in the manifest with an `id`, a `title` and a gesture or keys.
- A call may take two seconds at most. Read SandFly's own scripting guide in its repository before you use a call that is not named here.
- To install: copy the file to the phone; in SandFly's settings choose Scripts, Import script, and the file. SandFly names the permissions first. To remove: the script's page, Remove.

## SReader (Android): one JavaScript file

- SReader's scripts are those of the Backtalk screen reader. The file holds `export const manifest = { ... }` with `id`, `name` and `author`; `version`, `description`, `apps`, `permissions` and `commands` may be there.
- Everything is called through the global `backtalk`: `backtalk.speak(text)`, `backtalk.screen.focused()`, `backtalk.screen.find(...)`, `backtalk.onFocus(...)`, `backtalk.onCommand(id, ...)`.
- There is no file system and no `require` in a script.
- To install: copy the file to the phone; under Scripts choose Import script, and the file. To remove: the script's page, Remove.
- SReader's own guide may differ from Backtalk's: say so, and ask the person to tell you what SReader says when it imports the script.

## Other screen readers

For Narrator, VoiceOver, TalkBack or Orca there are no scripts of this kind: make the program itself accessible instead, with the system's own accessibility interface. Say that plainly.
