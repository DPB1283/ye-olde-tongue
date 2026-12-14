# Ye Olde Tongue

Turn modern text into gloriously silly medieval speech, right in your terminal.

```
> medieval my teacher is so annoying, she gave us a pop quiz on a Friday
Zounds! My learned master is so irksome, she gave us a surprise inquisition on a Frigg's day

> medieval I'm so hungry I could eat a horse
My belly roareth like a dragon I could devour an ox
```

About 28,000 words and phrases with 74,000 medieval versions, picked at random each time. It also does
the grammar: "you know" becomes "thou knowest", "he wants" becomes "he desireth", "your apple"
becomes "thine apple".

## Install

You need [Python 3.8+](https://www.python.org/downloads/). Then paste one line:

**Windows (PowerShell)**
```powershell
irm https://raw.githubusercontent.com/DPB1283/ye-olde-tongue/main/install.ps1 | iex
```

**macOS / Linux**
```sh
curl -fsSL https://raw.githubusercontent.com/DPB1283/ye-olde-tongue/main/install.sh | sh
```

**Or with pip directly**
```
pip install https://github.com/DPB1283/ye-olde-tongue/archive/refs/heads/main.zip
```

To get the newest words later, run `medieval --update`.
To remove it, run `pip uninstall ye-olde-tongue`.

## Use

```
medieval                          interactive mode: type a line, get it back medieval
medieval how are you doing bro    translate the words after the command
medieval -l 5 your car is ugly    pick a level from 1 to 5 (see below)
medieval -n 3 hello friend        three different random versions
medieval -c i love pizza          also copy the result to the clipboard
medieval --insult -n 5            five random insults
medieval --stats                  how big the word bank is
echo some text | medieval         translate piped text
```

`olde` does the same thing as `medieval`.

In PowerShell, put text with apostrophes in double quotes: `medieval "I don't know"`.
Interactive mode doesn't have that problem.

## Levels

| level | name | what it does |
|---|---|---|
| 1 | light | word swaps only |
| 2 | normal | more swaps, a few "Hark!"s and "forsooth"s |
| 3 | thick (default) | every word that can change does; old grammar: "I know not", "thou carest not" |
| 4 | ye olde | adds old spellings (shoppe, magick, call'd) and "ye" for "the" |
| 5 | unhinged | everything maxed: insults, mid-sentence "verily", *stage directions* |

Interactive commands: `:1` to `:5` change level, `:insult`, `:copy` toggle auto-copy, `:q` quit.

## Add your own words

Every `.txt` file in `medieval_speak/bank/` is loaded. Run `medieval --stats` to see where that
folder is on your machine. Add lines like:

```
skibidi = most foul and nonsensical | befuddling
go to sleep = retire to thy chamber | take to thy straw pallet
```

One option is picked at random each time. You don't need to add plurals: "car" covers "cars".
If you add a new verb, also list it on a `[verbs]` line at the end of a file so it gets endings
like "thou ___est". Note that `medieval --update` replaces the bank, so keep your own lines in
a separate file too.

| files | what's in them |
|---|---|
| core, modern, slang, phrases | everyday words, modern stuff, slang, contractions |
| flourish | random openers/closers ("Hark!", ", forsooth") and insult parts |
| more_* | verbs, modern things, nature, people, slang and phrases |
| big_verbs_* | about 4,800 verbs with past/-ing forms and phrasal verbs |
| big_adj_* | about 5,000 adjectives and adverbs |
| big_things_* | about 4,700 objects, foods, brands and tech |
| big_world_* | about 4,700 animals, plants, science, places, countries |
| big_social_* | about 4,500 jobs, events, slang, and about 2,400 phrases |

## Run from source

```
git clone https://github.com/DPB1283/ye-olde-tongue
cd ye-olde-tongue
pip install -e .
```

With `-e`, edits to the bank files take effect right away.

## License

MIT
