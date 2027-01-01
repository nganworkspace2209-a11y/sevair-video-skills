---
name: ad-script-writer
description: Write short English video ad and reel scripts (15-30 s, default 20-25 s) built to be read by a text-to-speech voice and cut against existing footage. Uses proven short-form structures (hook, problem, solution, proof, call to action), stays inside a word budget, and outputs one beat per line with matching shots, on-screen text and a post caption. Use whenever the user asks for a "kịch bản", script, voiceover copy, hook or CTA for a reel, TikTok, Short or video ad, wants to rewrite or "cook lại" an existing reel with a new angle, or a remix pipeline needs fresh narration.
---

# ad-script-writer

The goal is a script that sounds good read aloud by a TTS voice, fits 20–25 s, and can be cut against footage the user already has.

## 1. Gather inputs (ask only what you can't infer)

- **Product or offer**: what is sold, the main benefit, the price or deal. If it is unclear, ask in one short question. Don't invent features, prices, discounts or stats; use a placeholder like "[price]" and flag it.
- **Audience and tone**: who it's for, and whether the feel is energetic, friendly or premium. The default is friendly.
- **Footage**: when there is a source video, look at it first. The `reel-remix` skill makes a contact sheet. Write beats that the available shots can actually show; a line about "pressing one button" needs a shot of a button being pressed.
- **The original reel** (when remixing): read its caption and counts to understand why it worked (hook type, format), then write a **new** script in your own words. Keep the format and energy, never the creator's sentences.

## 2. Word budget

`say` voices read about 165–200 words per minute, and each new line adds a pause.

| Length | Words | Lines |
|---|---|---|
| 15 s | 38–45 | 4–5 |
| 20–25 s | **55–65** | 5–7 |
| 30 s | 75–85 | 7–8 |

Keep each line under about 12 words, so that it is one breath and one caption group.

## 3. Structure (pick one and name it to the user)

- **Hook → Problem → Solution → Proof → CTA** (default for products)
- **Problem → Agitate → Solve** (pain-point products)
- **"POV / Before → After"** (transformations, beauty, home, fitness)
- **"3 reasons" listicle** (feature-rich products)

The first line is the most important one: the hook must work in under 2 seconds. Good hook shapes are a question that names the pain, a surprising claim, a "stop doing X", or "POV:". Close with one clear action ("Tap the link", "Follow for part two"); one CTA only.

## 4. Write for TTS

- Use plain spoken English, contractions and short words. No symbols, emoji, hashtags, "&", "%" or "10k" in the read script; write "fifty percent off" and "ten thousand".
- Use commas for small pauses and a new line for a beat change. A question mark makes the voice rise, which suits hooks.
- Spell brand names the way they should be pronounced if they're unusual, for example "Brew Pod".
- Make honest claims only: no fake testimonials, made-up numbers, "#1" claims or health claims you can't back. Social proof must come from the user.

## 5. Output format

Write the files the next steps use and show the user a compact version:

**`script.txt`**: only the spoken lines, one per line, nothing else (the `say-voiceover` skill reads this file).

**Beat sheet** (in chat, and save as `beats.md`):

```
| # | Voiceover line | Shot (source time) | On-screen text |
|---|----------------|--------------------|----------------|
| 1 | Tired of coffee that tastes like cardboard? | 0:02–0:04 sad mug close-up | "Still drinking THIS?" |
...
```

Also give the following:
- the total word count and the estimated length (words ÷ 2.8 ≈ seconds of speech, plus about 0.4 s per line break)
- a post caption (1–2 lines, with a CTA) and 3–5 relevant hashtags
- 2 alternative hooks the user can swap in

Explain the choices to the user in their language (Vietnamese if they wrote in Vietnamese). The script itself stays in English.

## Example (20–25 s, friendly, 56 words)

```
Tired of coffee that tastes like cardboard?
Meet Brew Pod, real cafe flavor in sixty seconds.
Drop a pod, press once, and that's it.
No mess, no barista, no line out the door.
Just a rich, smooth cup, every single morning.
Tap the link and get your first box half off today.
```

(The "half off" deal came from the user. Without a real offer, end with "Tap the link to try it.")
