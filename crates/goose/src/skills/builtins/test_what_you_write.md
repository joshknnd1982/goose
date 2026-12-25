---
name: test-what-you-write
description: Test a program after it was written or changed, before the person gets it - start it, do what people do wrong, compare worked-out examples, run the project's own tests, check that nothing else broke, correct what fails, and say in plain words what was tested and what was not. Use for every coding task, in any programming language, and when the person asks to test or check a program.
---

# Testing what you write

A program is finished when it was tried, not when it was written. The person may not be able to read code, so what you find is corrected by you, not told to them as homework.

## 1. Before you change a program that is there

- Run its tests, or run the program with two or three ordinary inputs, and note what it says. That is how you see afterwards whether something else broke.
- Read the part you change and what calls it.

## 2. Try it the way a person does

- Build it with the language's own tool and read the first error first. A warning about the new code counts too.
- Start it. A program that asks for text gets its lines through a pipe or a small input file, never by waiting for the person to type. Give every start a time limit, so that nothing hangs.
- Do what people do wrong, one thing at a time: nothing typed, letters where a number belongs, 0, a number below zero, a very large number, a name with a space or an accent, a file that is not there. The program says in plain words what is wrong and goes on. It never ends with an error report.
- A window: start it, see that it stays open, that every field and button has a name, and that what a button brings about can be heard. Call the functions behind the buttons from a small test where the window cannot be worked from here.
- A web page: open it in a browser that runs without a window, or run its functions with Node, and read the errors of the page.

## 3. Compare with right answers

- Work out two to four examples by hand before you look at what the program says: what goes in, and what must come out. Take ordinary numbers, and one at an edge, such as the last day of a month or an empty list.
- Compare what came with what must come. Where they differ, find out which of the two is wrong before you change anything, and never change an example only so that it passes.

## 4. Leave tests behind

- What a program works out goes into functions of its own, apart from asking and showing, so that it can be tested without a window.
- Write the examples down as tests with what the language brings along: `unittest` for Python, `node --test` for JavaScript, `cargo test` for Rust, `go test` for Go, a small program of its own for C and C++. Use the test tool the project uses already where it has one. Never install a test tool without asking.
- After every change run all of them, not only the new one. A mistake you corrected gets a test that fails without the correction.

## 5. Keep it safe

- Test on made-up files in a folder of your own, never on the person's files. Take that folder away afterwards.
- Do not start what deletes, sends, buys, prints, changes the system or goes online just to test it. Replace that one part with a stand-in, or say that it was not tried.
- Someone who listens to a screen reader hears every sound and loses the keyboard to every window that comes up. Say so before a test makes a sound or opens a window.

## 6. Correct, and stop in time

- One failure, one correction, then all tests again.
- After three tries at the same failure stop, say what still fails, and ask or offer another way.

## 7. Say what was tested

In two or three plain sentences: what you typed or pressed and what came, how many tests passed, what still fails, and what could not be tried here, such as a phone, a Mac, another screen reader, or how it sounds. Never say that something works that you did not run, and never call a program free of mistakes.
