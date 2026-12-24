---
name: get-what-a-task-needs
description: Find out what a task needs that is not on the computer - a library, a package, a tool, a compiler, an SDK, an add-on - ask the person, install exactly that from its official source, check it, and say how it is removed. Use before any install or download, on Windows, macOS, Linux, Android and iOS work, in any programming language.
---

# Getting what a task needs

Nothing is installed, downloaded or updated before the person said yes to exactly that. This holds for every system and every language.

## 1. Look first

- See what is there: ask the tool for its version (`python --version`, `node --version`, `cargo --version`, `dotnet --list-sdks`, `java -version`, `gcc --version`), and ask the package manager what is installed (`python -m pip show NAME`, `npm ls NAME`, `cargo tree`, `dotnet list package`).
- Prefer what is there: the language's own standard library, a library already in the project, a tool already on the computer.
- Need only what the task really needs. Never add a library for something a few lines do.

## 2. Ask, with the facts

Say, in plain words, before anything is fetched:

- what it is and what the task needs it for,
- the exact name and version, who makes it, and its licence where you can read it,
- where it comes from (the language's own index, the system's package manager, the project's own page),
- about how large it is, and what else comes along with it,
- what it changes on the computer, and whether it needs administrator or root rights,
- how it is removed again.

Then wait for a yes. A no is final: do the task another way, or say that it cannot be done without it.

## 3. Install the least, from the official place

- A library goes into the project, not into the whole computer: a virtual environment for Python, `node_modules` for Node, the project's own file for Cargo, NuGet, Go and Maven.
- Name the exact version, and write it into the project's file of dependencies so that the next build gets the same.
- A tool comes from the system's own package manager: winget on Windows, Homebrew on macOS, apt, dnf, pacman or zypper on Linux. Where it is only on a project's own page, take the file from that project's releases and hold it against the checksum the page gives.
- Never run a script fetched from the internet straight into a shell. Never turn off a check of certificates or signatures. Never use administrator or root rights unless the person said so for this step.
- Android work needs Google's SDK, whose licence only the person can accept. An app for iPhone or iPad is built on a Mac with Xcode: say so where there is none.

## 4. Check, and say what you did

- Ask the new thing for its version, or import it, and run the smallest thing that shows it works.
- Say what was installed, with its version and where it is, and the one command that removes it.
- Where it did not work, say what the tool said in plain words, and do not try another source in silence.

## 5. Accessibility comes along

What makes a program work with a screen reader counts among what a task needs: the accessibility library of the toolkit, the system's own accessibility interface, a checker for the web. Name it in the same question, and get it the same way.
