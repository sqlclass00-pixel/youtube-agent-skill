# Writing real Naija Pidgin (Ep. 11 onward)

Episodes 1-10 stay as they are. Every new episode's lines follow this guide, so the cast sounds like
people from Lagos, not a script translated from English.

## The grammar that makes it sound real
| Say | Means | Example |
| --- | --- | --- |
| **dey** | am / is / are + -ing, or "is at" | *I dey come.* · *Where you dey?* |
| **don** | already / has (done) | *Food don finish.* · *E don happen again.* |
| **go** | will | *I go show you.* |
| **wan** | want to / about to | *You wan kill me?* |
| **make** | let / should | *Make we chop.* · *Make you no try am.* |
| **na** | it is / it's (pointing) | *Na you do am!* · *Na wa o.* |
| **e** | he / she / it (subject) | *E sweet well well.* |
| **am** | him / her / it (object) | *Carry am go.* · *I see am.* |
| **una** | you (plural) | *Una don start again?* |
| **dem** | they / them | *Dem don chop everything.* |
| **no** | not / don't | *I no fit.* · *No touch am.* |
| **fit** | can | *You fit help me?* |
| **sabi** | know / know how | *You no sabi anything.* |

- Drop English helper words: **not** "I am going to eat", **say** "I wan chop" / "I go chop".
- Questions keep the word order and add **shey** or **abi**: *Shey you dey hear me?* · *You chop am, abi?*
- Doubling words means "very" or "carefully": *small small*, *quick quick*, *sharp sharp*, *well well*.

## The little words at the end
Real speakers end lines with a particle. Use at most one per line:
**o** (emphasis: *I warn you o!*), **sef** (even: *You sef!*), **abi** (right?), **ehn** (softener: *You hear ehn?*), **jare** (please / just: *Leave am jare.*).

## Exclamations (pick by mood)
- Shock: *Ah ahn!* · *Chai!* · *Kai!* · *Haba!*
- Disbelief or "this is too much": *Na wa o.* · *Omo!* · *E don do!*
- "Exactly" or "go on": *Ehen!* · *Oya!*
- Disgust: *Mtchew* (the long hiss).

## Everyday words
chop (eat) · wahala (trouble) · comot (get out) · waka (walk, leave) · gist (gossip) · yarn (talk) ·
belle (belly) · pikin (child) · ginger (excite) · jollof · suya · danfo · japa (run away) ·
my guy / my padi (friend) · oga (boss) · abeg (please) · wetin (what) · how far (hi, what's up) ·
I no send you (I don't care about you) · e no concern me · no vex (sorry) · I hail o (respect).

## Each character's voice
- **Bingo**: slow, calm, a little proud. Short lines, dry jokes. *"Oga. Calm down. Na me be the brain for this house."*
- **Oga Jacob**: fast, mostly English mixed with Pidgin, gets loud when he's frustrated. *"Bingo! Wetin be this? Ah ahn!"*
- **Emeka** (Igbo, from the village): smooth, always smiling, slips in Igbo: *Nna* (my guy), *nwanne* (brother), *biko* (please), *Chineke!* (God!). *"Nwanne, no vex. The chicken call my name."*
- **Aunty Nkechi** (Igbo, the nosy neighbor): loud and dramatic, all gist: *Chei!*, *Nne*, *I don hear!* *"Chei! Jacob, na so you go do? I don put am for WhatsApp."*
- **Shine Shine**: high-pitched, fast, a show-off. *"Look my head! E dey shine pass your future!"*

## Before and after
| Too stiff (old) | Real (new) |
| --- | --- |
| Christmas food don ready! Make we enjoy. | Christmas food don ready o! Oya, make we chop. |
| No wahala, na Christmas. Chop well. | No wahala, na Christmas. Chop well well. |
| Okay. Your head get work. | Ehen! So your bald head dey work sef. |
| Me, I go stop to lie. | Me? I no go lie again. From today. |
| Oga, dem don finish everything. Even my own. | Oga. Dem don chop everything. Even my own portion! |

## Rules
- Keep every line under ~10 words. Kling has 3-4 seconds per shot.
- Spell it the way it sounds (*wetin*, *comot*, *abeg*), so the voice reads it right.
- One or two Pidgin words the whole world gets (*wahala*, *abeg*, *oya*) help non-Nigerian viewers follow.
- Laugh with the characters, never at Nigerians: no 419 scam, juju or "dog meat" jokes, no insults like *werey* or *mumu* aimed at real groups.
- Read the line out loud. If it sounds like English with an accent, rewrite it.

## Making the voices sound less robotic (Ep. 11 onward, automatic)
- `series.json` -> `voice_v2` gives every character a real Nigerian voice (Lagos, Yoruba or Igbo accent)
  and tells Kling: native speakers, natural intonation, laughs, gasps and *mtchew*, no flat TTS voice.
  It only applies from `from_episode` (11), so Ep. 1-10 keep their exact prompt.
- Give each shot a `"delivery"`, the way the line is said, so it doesn't come out flat:
  `"delivery": "shouting in shock, voice cracking"` · `"under his breath, unbothered"` · `"laughing while talking"`.
- Short lines with an exclamation (*Ah ahn!*, *Chai!*) sound more human than long, tidy sentences.
- If Kling's voices still sound fake, the real fix is real voices: record the lines on a phone
  (you, or Nigerian friends) and lip-sync them onto the video. Ask Claude to set that up.
