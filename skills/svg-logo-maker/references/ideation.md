# From a name to six ideas worth drawing

A logo is good or bland before a single coordinate is written. The drawing can
only carry the idea it is given, and "a modern geometric mark" is not an idea.
This file is the part of the run that decides what to draw.

## Contents

1. Infer the brief, do not interview
2. The five-line strategy
3. The defaults a language model reaches for
4. Category clichés
5. Word map
6. The longlist
7. Choosing the six

---

## 1. Infer the brief, do not interview

Read before asking. In a repository: README, package manifest, landing page
copy, CSS custom properties or Tailwind config, any existing icon. From a
conversation: everything the person already said. Extract the name, what it
does, who it is for, the sector, existing colours and type, and where the logo
has to live.

Ask only for a fact you cannot infer and cannot sensibly assume, in one
message. In practice that is the name, and sometimes one line on what the
thing does. Never ask which style, which mark type or which colours: those are
choices a person makes by looking, so the run shows them instead. "Geometric
or emblem?" asked in words gets a guess; six drawings get a decision.

Write down every assumption you made. The gallery shows them, and a wrong
assumption is cheaper to correct after the person has seen six drawings than
before they have seen any.

## 2. The five-line strategy

Write `logos/brief.md` before any idea:

    Name:       what it is called, and how it is said aloud
    Does:       one sentence a customer would say, not a slogan
    For:        who chooses it, and what they compare it with
    Feels:      3 to 5 adjectives, with one tension pair (precise but warm)
    Form:       what the adjectives mean for corners, points and curves
    Lives on:   the three surfaces that matter most (app icon, shop fascia, invoice...)

The adjectives do the most work. "Precise but warm" eliminates half of all
possible marks before drawing; "modern and clean" eliminates none. The form
line turns them into something a designer can draw: "warm" is round terminals
and no point sharper than a right angle; "precise" is flat cuts and one
corner radius; "aggressive" is the rare brief that wants a needle point. Every
designer gets this line, so six concepts drawn by six agents share one
language without sharing one idea.

## 3. The defaults a language model reaches for

These are the shapes and choices a model produces when it has no idea yet.
Each one is fine as the result of a decision and bland as the result of none.
A concept that lands on one of them must say what it does that the default
does not, or it is dropped.

- An initial inside a rounded square. That tile is the app-icon container, not
  a logo; every icon on a phone already has it.
- Any symbol placed inside a circle, because containing feels finished.
- A ring with a gap, a dot in a ring, a C made from a ring.
- Rounded squares stepped, stacked or overlapped.
- The formula "the name's object + a hidden letter + negative space + a circle".
- Hexagons, node graphs and brackets for software; a spark or a neural net for
  AI; a shield or padlock for security; rising bars or an arrow for finance; a
  leaf for anything sustainable; a swoosh for movement.
- A geometric sans at default weight and tracking (Montserrat, Poppins, Inter
  Bold) as the wordmark.
- Blue-to-purple gradients, teal with coral, near-black with one saturated
  accent block.

The reflex test, before any concept is drawn and again before it is shown:
**would I propose this same idea, typeface or palette for a competitor in the
same sector?** If yes, it is a default wearing this brand's name.

(The idea of keeping an explicit list of model defaults comes from
fatihaydost/brand-identity-skill, MIT; see NOTICE.md.)

## 4. Category clichés

List the clichés of the sector in `brief.md` and treat them as off-limits
unless the concept gives one a form nobody in the sector has used. Starting
points:

| Sector | The clichés |
|---|---|
| Coffee, café | bean, cup with steam, leaf, coffee-ring stain |
| Restaurant, food | fork and knife, chef's hat, plate, flame |
| Bakery | wheat ear, rolling pin, croissant |
| Health, clinic | cross, heart, pulse line, hands holding a heart |
| Dental | tooth, smile curve |
| Fitness | dumbbell, flexed arm, running figure, lightning bolt |
| Beauty, cosmetics | lotus, face profile, drop, leaf |
| Fashion | hanger, needle, thread, crown |
| Finance, fintech | upward arrow, bar chart, coin, shield, lettermark in a circle |
| Legal | scales, columns, gavel |
| Real estate | roof, house outline, key, skyline |
| Construction | hammer, crane, roof line, hard hat |
| Software, developer tools | brackets, terminal prompt, node graph, hexagon, cube |
| AI | spark, sparkle cluster, brain, neural net, gradient orb |
| Security | shield, padlock, keyhole, eye |
| Logistics | arrow, box, globe, speed lines |
| Travel | plane, globe, pin, compass |
| Education | book, mortarboard, pencil, owl |
| Eco, energy | leaf, globe, sun, wind turbine, water drop |
| Pets, vet | paw, bone, cross with paw |
| Music, audio | note, waveform, headphones |

## 5. Word map

Turn language into things that can be drawn.

1. Write the core words: the name, what it does, the adjectives, the promise.
2. Branch each into **nouns you could draw**, then into associations,
   materials, processes, places, sounds, opposites, history.
3. Read the name as letters too: which letters join, which counters repeat,
   which has a stroke that could become something.
4. Circle the intersections. Where two branches meet is where an idea nobody
   else in the category has is likely to sit: a T that is also a tuning fork,
   a bay that shelters a coin, an arch that is both kiln mouth and the leg of a K.

Aim for twenty or more nouns before stopping. The first ten are the clichés.

## 6. The longlist

Write twelve one-sentence concepts in `brief.md`, spread across at least five
mark types from `mark-types.md`. Each sentence names the form and the twist:

    Good:  "An S drawn as one unbroken river bend, its counters the two banks."
    Bad:   "A modern, minimal S."

A sentence that could describe a competitor's logo is not a concept. A concept
that needs two sentences will need a paragraph to explain at 16 px, so cut it.

Score each 1 to 3 on: the idea reads in a glance, it belongs to this brand and
not the category, it is simple enough to draw from memory, and it survives at
16 px and in one colour. Note the move it uses (`classics.md` lists the moves
that carry the strongest marks).

## 7. Choosing the six

From the longlist, take six (four on a small job, eight when asked for more):

- the highest scores, but
- at least four different mark types,
- at least one led by the name's own letters (wordmark or letterform),
- at least one symbol that depicts nothing literal,
- no two using the same move,
- none that fails the reflex test in §3.

Each of the six gets its own palette proposal derived from the adjectives, not
one palette shared by all, because colour is part of what the person is
choosing between. `colour.md` has the checks every palette must pass.

Record in `brief.md` why each of the other six was dropped. When the person
says "none of these", the dropped list is where the next round starts.
