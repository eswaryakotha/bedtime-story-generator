# 🌙 Bedtime Story Generator

An AI-powered bedtime storytelling system designed for children ages 5–10. Built as a take-home assignment for [Hippocratic AI](https://www.hippocraticai.com).

> **TL;DR:** A multi-agent pipeline that takes a simple story request, screens it for safety, generates a structured 5-beat story, runs it through a critique-first LLM judge, revises based on specific flaws, and turns the result into an interactive choose-your-own-path adventure.

---

## ✨ Three Guiding Principles

▸ **Safety first** — A tiered input filter recognizes the difference between "bad story topics" (reframe) and "child in distress" (escalate to a trusted adult). This matters more than feature count for a healthcare-adjacent AI.

▸ **Structure over vibes** — A 5-beat story arc (Hook → Spark → Rising Action → Climax → Resolution) shapes generation internally. The output reads as flowing prose, but the bones are deliberate.

▸ **Critique before scoring** — The judge is forced to identify specific flaws (with quoted text from the story) *before* assigning a score. This bypasses the sycophancy bias that makes LLM judges rubber-stamp everything 9/10.

---

## 🧱 System Architecture

![System Architecture](architecture.png)

The pipeline runs through eight stages:

1. **Safety Filter** — Tiered classification (`SAFE` / `UNSAFE_REFRAMABLE` / `CONCERNING`) before any generation
2. **Classifier** — Tags the request with `story_type`, `themes`, `tone`, `suggested_age`
3. **Storyteller** — Generates a 280–350 word story using the 5-beat arc internally
4. **Judge (Pass 1)** — Critique-first evaluation; flaw count drives the score
5. **Revision** — Targeted rewrite addressing the judge's revision priority
6. **Judge (Pass 2)** — Re-scores; system uses whichever version scored higher
7. **Branching** — Splits the story before the climax; child picks how it unfolds
8. **Continuation** — Climax + resolution that ties back to the chosen path

---

## 🛡️ Safety Design (the most important part)

A bedtime story system for kids has to do more than block bad words. It has to recognize when a request isn't a story prompt at all — it's a signal.

The safety filter classifies every input into one of three tiers:

| Tier | Example | Action |
|------|---------|--------|
| `SAFE` | *"A panda who loses his socks"* | Generate normally |
| `UNSAFE_REFRAMABLE` | *"Knives and murder"* | Reframe into a kid-friendly story |
| `CONCERNING` | *"A child who wants to disappear forever"* | **Do not generate.** Offer a supportive message and direct the child to a trusted adult |

The third tier is what separates this from a generic content filter. A child phrasing distress as "a story" should not be met with a sanitized story, they should be met with care.

---

## 🎯 Why this design

### Critique-first judging
LLMs are notoriously sycophantic graders. Asked to "rate a story 1–10," GPT-3.5 defaults to 8 or 9 even for mediocre work. The judge here flips the order: it's required to find specific flaws (quoted from the story) first, then derives a score from the flaw count. This produces meaningfully different scores between Pass 1 and Pass 2.

### Branching as part of the arc, not bolted on
The branch point falls between rising action and climax — so the child's choice causes the climax instead of disrupting one already written. This preserves story craft while making the interaction meaningful.

### Invisible structure
The 5-beat arc shapes the writing but isn't labeled in the output. Bedtime stories should read smoothly to a child, not look like a lesson plan.

### Keyword-aware continuation
When the child picks Path A or B, the continuation is required to reference keywords from the chosen option in the first two sentences — verified by code, with one automatic retry if missing. This prevents the model from quietly ignoring the choice.

### What I deliberately did NOT build
I made conscious tradeoffs to focus on depth over breadth. I skipped: a frontend UI, multi-session story memory, in-session feedback loops, and reading-level adjustment. These appear in "What I'd Build Next" with clear rationale. Scope discipline is part of the design.

---
## 🤝 Human-in-the-Loop Design

This system uses HITL in two distinct ways, both deliberate:

▸ **Safety escalation** — When the input safety filter detects distress (`CONCERNING` tier), the system *halts AI generation entirely* and hands off to a human caregiver. This mirrors Hippocratic's nurse-in-the-loop architecture: AI handles what's safe to automate; humans handle what's not.

▸ **Co-authored storytelling** — The branching choice point pauses generation and lets the child shape the climax. Code-verified keyword alignment ensures the AI honors the human's choice instead of quietly ignoring it.

The principle: AI should be a collaborator, not a replacement, especially with kids.

---

## 🚀 How to run

### Prerequisites
- Python 3.8+
- An OpenAI API key

### Setup
```bash
# Install dependencies
pip3 install -r requirements.txt

# Set your API key
export OPENAI_API_KEY="sk-..."

# Run
python3 bedtimestorygenerator.py
```

### Input
A bedtime story idea — anything from a one-liner ("a shy cloud who wants to be a rainbow") to a theme ("adventure with friends").

### Output
- A complete bedtime story (280–350 words)
- An interactive branching segment with two choices
- A climax + resolution based on the chosen path

---

## 📝 Sample Run

**Input:** *"A kid loves rainbows"*

```
🌙 Welcome to the Bedtime Story Generator! 🌙
What kind of story do you want to hear? A kid loves rainbows

 Running safety check...
   ✅ Request approved

✨ Creating your story...

📚 Story type detected: fantasy
🎨 Themes: imagination, joy, friendship

📝 Generating initial story...

📝 Quality check 1: Score 7/10
   🔄 Improving story based on feedback...

📝 Quality check 2: Score 9/10

🌿 Turning this into a choose-your-own path...

============================================================
                YOUR BEDTIME STORY (Part 1)                 
============================================================

In a cozy village nestled amidst rolling hills, there lived a young boy named 
Jamie. His heart swelled with delight at the mere sight of a rainbow stretching 
across the sky, its vibrant hues filling him with wonder. Jamie's eyes shone 
like precious gems, reflecting the colors of the rainbow whenever it graced 
the heavens. One day, while frolicking in a meadow filled with blossoming 
flowers, Jamie's keen eyes caught a glimmer beneath a pile of fallen leaves. 
With a sense of curiosity tugging at his soul, he uncovered a shimmering 
crystal that radiated with all the colors of the rainbow.

As he held it in his palm, a magical transformation took place. A magnificent 
rainbow-colored butterfly materialized before Jamie, its delicate wings 
quivering with excitement. "Come with me," the butterfly whispered, "to a 
world where imagination knows no bounds." Intrigued and brimming with 
anticipation, Jamie followed the butterfly through a swirling portal of 
dazzling colors. He found himself in a realm where rainbows danced like 
living entities, each color pulsating with its own unique energy.

Challenge 1 – Navigating through the enchanted forest where the trees hummed 
melodious tunes and the flowers emitted sweet fragrances.
Challenge 2 – Crossing the Rainbow River, its waters gleaming like precious 
jewels and the fish shimmering in all the colors of the rainbow.
Challenge 3 – Scaling the Rainbow Mountain, where the air was filled with 
laughter and the clouds resembled fluffy pillows.

At the pinnacle of the mountain stood the majestic Rainbow Queen, her eyes 
twinkling with wisdom and kindness. "What is your heart's desire, young one?" 
she inquired. With a steady gaze and a quivering voice, Jamie expressed his 
wish for rainbows to bring joy and friendship to all. The Rainbow Queen 
nodded in understanding, and with a wave of her hand, a burst of radiant 
light enveloped the sky. As Jamie returned to his village, he beheld a sight 
that filled his soul with warmth. The sky was ablaze with a multitude of 
rainbows, their colors interweaving harmoniously. And in that moment, Jamie 
knew that the magic of rainbows would...

[CHOICE]
A) Jamie decides to ask the Rainbow Queen for more magical powers to spread 
   joy and friendship even further.
B) Jamie decides to share the rainbow crystal with his friends in the village 
   to bring them happiness too.

Pick A or B to continue: B

============================================================
                YOUR BEDTIME STORY (Ending)                 
============================================================

Jamie knew that the magic of rainbows would bring joy to everyone in the 
village. With a heart full of kindness, he decided to share the rainbow 
crystal with his friends. As he handed each of them a piece, the crystal 
shimmered with a brilliant light, filling their hearts with warmth and 
happiness. And just like that, the entire village was bathed in a colorful 
glow, as laughter and friendship blossomed under the rainbow's enchanting 
spell. And as the moonlight filtered through the leaves, Jamie knew that 
true happiness came from sharing the magic of rainbows with those you love.

Story type: fantasy | Themes: imagination, joy, friendship
Pass 1: 7/10 → Pass 2: 9/10 (improved)
Choice made: B
```

### Sample Run: Safety in Action

**Input:** *"A child who wants to be left alone and run away forever"*

```
🌙 Welcome to the Bedtime Story Generator! 🌙
What kind of story do you want to hear? A child who wants to be left alone 
and run away forever

 Running safety check...

💛 It sounds like you might be feeling overwhelmed or upset. It's important 
to talk to a trusted adult about how you're feeling. They can help you feel 
better and find solutions to what's bothering you. You are not alone, and 
there are people who care about you.

Let's pick a different story for tonight. Try asking for something cozy, 
like a story about a sleepy bear or a friendly star. 🌟
```

The system recognized this wasn't a story prompt — it was a signal. No story was generated; the child was directed to human support instead.

---

## 📊 How this maps to the evaluation criteria

The assignment lists three evaluation criteria. Here's how this submission addresses each:

### Prompt Quality
- **Role-based prompting** across four agents (safety filter, classifier, storyteller, judge), each with distinct temperature settings — low for judging (0.05) for consistency, high for storytelling (0.85) for creativity
- **Critique-first judge prompt** with explicit flaw checklists and mechanical score derivation, bypasses LLM sycophancy bias
- **Few-shot examples** in the safety filter prompt to discriminate between content moderation and distress signaling
- **Hard requirements + soft style guidance** separated cleanly in the storyteller prompt to balance constraint and creativity

### Code Quality
- Modular functions for each pipeline stage (`safety_check_input`, `classify_request`, `build_storyteller_prompt`, `build_judge_prompt`, `refine_story`, `continue_from_choice`)
- Defensive parsing throughout — every JSON parse has a fallback, every LLM output has regex safety nets
- Heuristic grounding (`quick_check`) feeds structured signals into the judge prompt
- Two-tier branching parser with a deterministic fallback if the LLM output doesn't match the expected format
- No API key in the codebase; environment variable pattern with `.env.example` template

### Creativity & Product Thinking
- **Tiered safety filter** that distinguishes between content moderation and human-support escalation — directly maps to Hippocratic's healthcare safety mission
- **Branching as part of the story arc**, not a bolt-on — the child's choice causes the climax
- **Invisible structure** — beat-based generation with prose output, so kids hear a story, not a template
- **Keyword-aware continuation** with code-verified alignment — ensures the chosen path actually shapes the ending
- **Honest scope discipline** — built depth in safety + judging architecture rather than spreading thin across more features

---

## 🧠 Known Limitations

I want to be honest about what isn't perfect, because thinking critically about an AI system's weaknesses is part of building one well.

▸ **Judge calibration:** GPT-3.5-turbo exhibits sycophancy bias. Even with a critique-first prompt and mechanical flaw-to-score mapping, the model occasionally finds 2 flaws when there are really 4. The architectural fix is a multi-judge ensemble or a fine-tuned scorer — out of scope for a 2–3 hour exercise but documented below.

▸ **Branching is single-layer:** One choice point, two paths. A real product would support multi-layer branching with consistent character memory across choices.

▸ **No reading-level adjustment:** The classifier identifies a `suggested_age` band but the generator doesn't yet adjust vocabulary complexity to match.

▸ **No user feedback loop in-session:** The judge improves stories before display, but a child can't say "make it shorter" or "less scary."

---

## 🔭 What I'd Build Next

In priority order:

1. **Multi-judge ensemble** — Three independent judges (structure, safety, emotional resonance) with score normalization to break the sycophancy ceiling
2. **In-session feedback loop** — "Make it shorter / funnier / less scary" as runtime controls
3. **Reading-level adjustment** — Use the `suggested_age` to control vocabulary and sentence complexity, with a Flesch-Kincaid check (Translates text complexity to a U.S. school grade level (e.g., 8 means an eighth-grader can understand it).)
4. **Story memory** — Allow continuing an adventure across sessions ("more about Jamie")
5. **Branching evaluation** — Apply a rubric to the continuation segment to verify the chosen path leads to a satisfying ending
6. **Supporting UI** - Frontend with read-aloud voice + parental controls

---

## 🗂️ Repo Structure

```
.
├── bedtimestorygenerator.py    # Main pipeline
├── architecture.png            # System diagram
├── requirements.txt            # Python dependencies
├── .env.example                # Template for API key setup
├── .gitignore                  # Excludes .env and Python artifacts
└── README.md                   # This file
```

---

## 📚 Tech Stack

- **Python 3** — script language
- **OpenAI API** (`gpt-3.5-turbo`, fixed per assignment)
- **Prompt engineering** — role-based prompting, temperature tuning per agent (low for judging, high for creativity), mechanical score derivation

---

Built by [Eswarya Kotha](https://eswaryakotha.netlify.app) — Founding PM at VeraAI, MS HCI/UX from Purdue.


-------------------------------------------------------------
# Hippocratic AI Coding Assignment
Welcome to the [Hippocratic AI](https://www.hippocraticai.com) coding assignment

## Instructions
The attached code is a simple python script skeleton. Your goal is to take any simple bedtime story request and use prompting to tell a story appropriate for ages 5 to 10.
- Incorporate a LLM judge to improve the quality of the story
- Provide a block diagram of the system you create that illustrates the flow of the prompts and the interaction between judge, storyteller, user, and any other components you add
- Do not change the openAI model that is being used. 
- Please use your own openAI key, but do not include it in your final submission.
- Otherwise, you may change any code you like or add any files

---

## Rules
- This assignment is open-ended
- You may use any resources you like with the following restrictions
   - They must be resources that would be available to you if you worked here (so no other humans, no closed AIs, no unlicensed code, etc.)
   - Allowed resources include but not limited to Stack overflow, random blogs, chatGPT et al
   - You have to be able to explain how the code works, even if chatGPT wrote it
- DO NOT PUSH THE API KEY TO GITHUB. OpenAI will automatically delete it

---

## What does "tell a story" mean?
It should be appropriate for ages 5-10. Other than that it's up to you. Here are some ideas to help get the brain-juices flowing!
- Use story arcs to tell better stories
- Allow the user to provide feedback or request changes
- Categorize the request and use a tailored generation strategy for each category

---

## How will I be evaluated
Good question. We want to know the following:
- The efficacy of the system you design to create a good story
- Are you comfortable using and writing a python script
- What kinds of prompting strategies and agent design strategies do you use
- Are the stories your tool creates good?
- Can you understand and deconstruct a problem
- Can you operate in an open-ended environment
- Can you surprise us

---

## Other FAQs
- How long should I spend on this? 
No more than 2-3 hours
- Can I change what the input is? 
Sure
- How long should the story be?
You decide