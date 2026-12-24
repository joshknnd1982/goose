---
name: audiogames
description: Make an audiogame, a game played by ear alone - by blind players, with speech and with sounds that tell where things are, worked from the keyboard or by touch. Use whenever the task is a game for blind people, an audio game, or a game with sounds in place of pictures, on any system and in any programming language.
---

# Audiogames: games played by ear

An audiogame has nothing to look at. The player hears what is there, where it is and what happened, and plays with the keyboard, a controller or touch. Many players are blind and use a screen reader. Make the game so that it can be won without ever seeing the screen.

## What every audiogame needs

- **Speech for what is said in words.** Menus, rules, the score, what just happened. Speak through the screen reader that is running where the system lets a program do that, so that the player hears their own voice and speed, and fall back to the system's own speech where no screen reader runs. Keep sentences short. A new sentence may cut off the one before it only when it matters more.
- **Sounds for what happens.** A sound of its own for each thing and each event: a step, a wall, a hit, a miss, an enemy, a pickup, winning, losing. The same event always has the same sound.
- **Place by sound.** Left and right by where the sound is heard between the two ears. Near and far by how loud it is. Up and down, or forward and back, by pitch or by another sound. Say in the rules what stands for what.
- **Several sounds at once.** A background sound, the thing that moves, and the player's own sounds play together. A sound library that plays only one sound at a time is not enough.
- **Keys only, and few of them.** Arrow keys, Space, Enter and Escape carry most games. Every key is told in the help. No key that the screen reader itself needs is taken away, and nothing needs a mouse.
- **The state on request.** One key says the score, one says where the player is and what is around, one repeats the last thing that was said, one says the keys. They work at any time.
- **Time that fits a listener.** Begin slowly and get faster only as the player gets on. Offer a pause. Give no time limit unless the game is about time.
- **Menus that talk.** Up and down move, Enter chooses, Escape goes back; each entry is spoken when it is reached, with its place, as "Start game, 1 of 4". Settings for the speed of speech and the volume of sounds and of music are kept for the next time.
- **A game loop that never blocks.** Use the toolkit's timer or its own loop. Never sleep in the thread that reads the keys.
- **Rules as plain functions.** Keep what the game decides apart from sound and keys, so that it can be tested without playing.

## Ways that work, by system

Ask before you install any of them (see the skill get-what-a-task-needs), and say what each is for.

- **Windows, Python**: a window from wxPython to read the keys; speech through the running screen reader with a library such as accessible_output2 or cytolk, which fall back to SAPI 5; sounds with a library that mixes and places them, or with Windows' own Media Control Interface, which plays several files at once and sets the volume of the left and the right channel.
- **Windows, C#**: a Windows Forms or WPF window for the keys; speech through UI Automation notifications to the screen reader, with System.Speech as the fallback; sounds through a mixing library, since System.Media.SoundPlayer plays one sound at a time.
- **The web**: one page that works in any browser. Speech through an element with aria-live, or the browser's speech synthesis where no screen reader runs; sounds through the Web Audio API, whose stereo panner node places a sound left or right and whose gain node sets how loud it is. A sound may only begin after the player pressed a key or a button. Put the game in an element with role="application" so that the keys reach it, and say how to leave it.
- **Linux**: speech through Speech Dispatcher, which the Orca screen reader uses too; sounds through OpenAL or SDL's mixer.
- **Android and iPhone**: say things with the system's accessibility announcement so that TalkBack or VoiceOver speaks them; play with gestures that the screen reader passes on, or say how to turn its explore-by-touch off for the game; place sounds with the system's own audio engine.

## Sounds without sound files

You cannot record or draw a sound. Make the sounds in code: a tone of a pitch and a length for a beep, a tone that glides down for something falling and up for something rising, a short burst of noise that dies away for a hit or a step, and two or three tones in a row for winning or losing. Give each a short fade at its beginning and its end so that it does not click. Where the person gives you sound files, use those, and work on copies.

## Before you say it is done

- Read the game again as a player who sees nothing: is everything that is drawn or printed also said or heard?
- Is there a key for the score, for where the player is, for the help, and for leaving?
- Does it start slowly, and can it be paused?
- Say plainly what you could not try: you cannot hear, so say that the sounds and the speech were not listened to, and ask the person to tell you how it plays.
