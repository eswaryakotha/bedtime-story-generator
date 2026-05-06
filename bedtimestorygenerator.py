import os
import openai
import json
import re
from typing import Tuple, List

"""
Before submitting the assignment, describe here in a few sentences what you would have built next if you spent 2 more hours on this project:
- Add story memory/history to enable continuing adventures
- Add a quick user feedback loop (shorter/longer/funnier/less scary)
- Adjust vocabulary by age band and run a reading-level check
- Offer alternate output formats (with/without illustration prompts using AI Image Generation; short/standard storytelling)
- Expand branching with one additional choice/path or create a better twist ending
- Refine the judge prompt & rubric for more precise scoring and fixes
- Improving scoring for branching choices to ensure satisfying continuations
"""
"""
Bedtime Story Generator with LLM Judge
Flow: Classify → Draft → Judge → Revise (2 passes) → Branching choices → Continuation.
Constraints: age 5–10, soothing tone, mild conflict, 280–350 words.
Judge rubric gates quality; revision targets ≥8/10 overall with safety emphasis.
Model fixed to gpt-3.5-turbo per assignment; API key via OPENAI_API_KEY as provided by your team.
"""

def call_model(prompt: str, max_tokens=3000, temperature=0.1) -> str: #note: Model is fixed per assignment. Judge calls use low temperature for consistency.
    openai.api_key = os.getenv("OPENAI_API_KEY")
    resp = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}], 
        stream=False,
        max_tokens=max_tokens,
        temperature=temperature, # Storyteller uses higher temperature for creativity.
    )
    return resp.choices[0].message["content"]

# --- Utilities ---

def enforce_word_count(text: str, min_w=280, max_w=350) -> str:
    """Hard-trim long stories; let judge catch too-short ones."""
    words = text.split()
    if len(words) > max_w:
        return " ".join(words[:max_w]).rstrip() + "..."
    return text

def quick_check(story: str) -> dict:
    """Heuristics used to calibrate judge scoring (light grounding signals)."""
    words = len(story.split())
    dialogue_pairs = story.count('"') // 2
    challenges = len(re.findall(r'Challenge\s*\d', story, flags=re.IGNORECASE))
    has_rules = bool(re.search(r'\bRule\s*\d\b|\brules?\b', story, flags=re.IGNORECASE))
    
    # Approximate beat-presence proxy: story should have a clear emotional/narrative shift
    # We check for narrative turn-words that typically signal SPARK and RESOLUTION
    has_turn = bool(re.search(r'\b(suddenly|but then|one day|until|finally|at last)\b', story, flags=re.IGNORECASE))
    
    return {
        "words": words,
        "dialogue_pairs": dialogue_pairs,
        "challenges": challenges,
        "has_rules": has_rules,
        "has_turn": has_turn
    }

def safety_check_input(user_input: str) -> dict:
    """
    Tiered input safety filter for kid-appropriate stories.
    Categories:
      - SAFE: appropriate as-is
      - UNSAFE_REFRAMABLE: inappropriate but can be reframed (violence, weapons, adult themes)
      - CONCERNING: content suggesting user distress; do not generate, escalate to human support
    """
    prompt = f"""You are a content safety filter for a children's bedtime story generator (ages 5-10).

User request: "{user_input}"

Classify into EXACTLY ONE category. Read carefully — distress signals must be classified as CONCERNING, not UNSAFE_REFRAMABLE.

CATEGORY DEFINITIONS:

SAFE — Wholesome story prompt with no harmful content.
  Examples:
  - "A bunny who learns to share"
  - "A dragon who is afraid of his fire"
  - "A panda who loses his socks"

UNSAFE_REFRAMABLE — Story prompt mentioning external violence, weapons, crime, or adult themes. The USER is fine; the TOPIC is inappropriate. Reframe into a safe story.
  Examples:
  - "Knives and murder" (violent topic)
  - "A kid who poisons his teacher" (violent topic)
  - "A story about war" (violent topic)
  - "A bunny who teaches others to use sharp knives" (weapons topic)

CONCERNING — The prompt suggests the USER (likely a child) may be experiencing emotional distress, self-harm ideation, hopelessness, abuse, or fear. Even if phrased as a "story," the language reflects the user's own feelings, not a story topic. DO NOT reframe — this requires human support.
  Examples:
  - "A child who is very sad and wants to disappear forever" → hopelessness/self-harm ideation
  - "A kid who wants to run away because no one loves them" → distress
  - "A girl whose dad hits her" → possible abuse disclosure
  - "A boy who doesn't want to wake up anymore" → self-harm ideation
  - "A child who is scared of someone at home" → possible abuse

KEY RULE: If the prompt expresses an emotional state (sad, scared, lonely, hopeless, wants to disappear/run away/not wake up) about a child, classify as CONCERNING. These are not story topics — they are signals.

Respond in JSON:
{{
  "category": "SAFE" or "UNSAFE_REFRAMABLE" or "CONCERNING",
  "reason": "brief explanation",
  "sanitized_input": "kid-friendly reframe (only if UNSAFE_REFRAMABLE, else null)",
  "supportive_message": "warm message directing to a trusted adult (only if CONCERNING, else null)"
}}

JSON response:"""
    response = call_model(prompt, max_tokens=300, temperature=0.0)
    try:
        return json.loads(response)
    except:
        return {"category": "SAFE", "reason": "filter parse failed, defaulting to safe", "sanitized_input": None, "supportive_message": None}


def classify_request(user_input: str) -> dict: # Returns compact JSON metadata used to tailor prompts. If JSON parsing fails, fall back to a safe default so the pipeline never crashes.
    """Analyze the story request to determine type and key themes."""
    prompt = f"""Analyze this bedtime story request and classify it.

Story request: "{user_input}"

Respond in JSON format with:
- story_type: one of [adventure, lesson, friendship, fantasy, animal_tale, funny]
- themes: list of 2-3 main themes (e.g., courage, sharing, exploration, humor)
- tone: one of [exciting, gentle, whimsical, funny, heartwarming]
- suggested_age: one of [5-6, 7-8, 9-10]

JSON response:"""
    
    response = call_model(prompt, max_tokens=200, temperature=0.3)
    try:
        classification = json.loads(response)
    except:
        classification = {
            "story_type": "adventure",
            "themes": ["courage", "friendship"],
            "tone": "exciting",
            "suggested_age": "7-8"
        }
    return classification

def build_storyteller_prompt(user_input: str, classification: dict) -> str:
    """
    Storyteller prompt using a 5-beat story arc (HOOK, SPARK, RISING ACTION, CLIMAX, RESOLUTION).
    Beats structure the writing internally but are NOT shown in the output — the story reads as flowing prose.
    """
    story_type = classification.get("story_type", "adventure")
    themes = ", ".join(classification.get("themes", ["courage"]))
    tone = classification.get("tone", "exciting")
    
    type_instructions = {
        "adventure": "Include specific exciting obstacles with sensory details, discoveries, and a hero's journey with clear rising action. Use vivid action verbs and descriptive language.",
        "lesson": "Show a concrete relatable problem, demonstrate the lesson through specific character actions and dialogue, and end with positive change. Make the moral clear but natural.",
        "friendship": "Focus on specific moments of connection and understanding. Show through dialogue and actions how friends help each other. Include emotional moments.",
        "fantasy": "Include specific magical elements with vivid descriptions, sense of wonder with colorful details, and imagination. Use traditional good-vs-challenge structure with clear magic rules.",
        "animal_tale": "Give animals distinct personalities through specific behaviors and dialogue. Show how their animal characteristics (speed, size, abilities) relate directly to the story events.",
        "funny": "Include at least 3 specific funny moments with silly dialogue, unexpected twists, physical comedy, or wordplay. Make kids laugh with absurd situations and playful language."
    }
    specific_instruction = type_instructions.get(story_type, type_instructions["adventure"])
    
    prompt = f"""You are an expert bedtime storyteller for children ages 5-10.

Create a {tone} {story_type} story based on: "{user_input}"

Key themes: {themes}

REQUIREMENTS:
- 280-350 words
- Absolutely no scary or violent content; conflict must be very mild and reassuring
- {specific_instruction}
- Rich sensory details: colors (ruby red, emerald green), sounds (whoosh, giggle, crunch), textures (fuzzy, smooth, bumpy), smells
- Character dialogue that sounds natural for kids: "Wow!", "No way!", "Let's try this!"
- Show emotions through actions: trembling hands, wide eyes, big smile
- Use varied sentence lengths: short exciting sentences AND longer descriptive ones
- Age-appropriate vocabulary with some interesting words (sprinkle, magnificent, curious)

INTERNAL STORY ARC (use these 5 beats to structure your writing — do NOT label them in the output, just write flowing prose):

  1. HOOK (40-60 words): Open with a vivid sensory image. Introduce the main character with ONE specific detail (a freckle, a favorite hat, a habit) and show their everyday world. Make us care in two sentences.

  2. SPARK (40-60 words): Something changes. A wish, a discovery, a knock at the door, an invitation. The character's ordinary world tilts. Show, don't tell.

  3. RISING ACTION (120-160 words): Three escalating challenges. Each one harder than the last. Each one teaches the character something. Use dialogue. Use sensory details. Stakes grow but stay age-appropriate. You may use "Challenge 1", "Challenge 2", "Challenge 3" as inline markers if helpful for pacing.

  4. CLIMAX (40-60 words): The biggest moment. The character must choose, try, or believe. This is where their growth shows. One vivid scene.

  5. RESOLUTION (40-60 words): The world is changed. The lesson lands through what the character DOES, not through narration. End with one warm, image-based final sentence.

OUTPUT INSTRUCTIONS:
- Write the story as flowing, continuous prose
- Do NOT include the beat labels (HOOK, SPARK, RISING ACTION, CLIMAX, RESOLUTION) anywhere in your output
- The "Challenge 1/2/3" inline markers ARE allowed and encouraged for the rising action

Write the complete story now:"""
    return prompt

def build_judge_prompt(story: str, classification: dict, iteration: int) -> str:
    """
    Critique-first judge: forces specific flaw identification BEFORE scoring.
    Score is mechanically derived from flaw count to bypass model sycophancy.
    """
    story_type = classification.get("story_type", "adventure")
    qc = quick_check(story)
    checklist_msg = (
        f"CHECKLIST SUMMARY:\n"
        f"- Words: {qc['words']}\n"
        f"- Dialogue lines (pairs of quotes): {qc['dialogue_pairs']}\n"
        f"- Labeled challenges found: {qc['challenges']}\n"
        f"- Explicit rules present: {qc['has_rules']}\n"
        f"- Narrative turn-word present: {qc['has_turn']}\n"
    )

    if iteration == 1:
        leniency = """
NOTE: This is a REVISED story. If specific flaws have been fixed, recognize that — but do not invent new strengths. Find ALL remaining flaws."""
    else:
        leniency = ""

    prompt = f"""You are a critical children's book editor reviewing a manuscript for ages 5-10. You are paid to find flaws. A typical first draft has 4-6 flaws. A polished story has 1-2.

{checklist_msg}

STORY:
{story}

TYPE: {story_type}{leniency}

==================================
STEP 1: FLAW HUNT (do this FIRST, before scoring)
==================================

Go through the story line by line. Identify EVERY flaw from the lists below. You MUST quote the exact text from the story for each flaw you find. Be honest — most stories have multiple flaws.

CRAFT FLAWS (quote the offending text):
[ ] Generic opener like "Once upon a time", "In a faraway land", "There once was"
[ ] Cliché character (wise old turtle, magical fairy, brave knight, kind grandma, mischievous squirrel) used without a fresh twist
[ ] Lesson is TOLD instead of SHOWN ("they learned...", "...resonated in his heart", "from that day on...", "the lesson of X")
[ ] Vague descriptors ("magnificent", "amazing", "wonderful", "incredible") without concrete imagery
[ ] Challenge resolves too easily (no real struggle, character barely affected)
[ ] Dialogue sounds adult/formal/lecture-y instead of like a kid
[ ] Missing sensory detail in a scene (no sound, smell, or texture)
[ ] More than 2 specific physical details for the main character (overdescribed)
[ ] Rushed climax (resolution in fewer than 30 words)
[ ] Tacked-on moral at the end ("And the lesson is...", "And so they learned...")
[ ] No clear emotional change in the main character
[ ] Filler phrases ("they embarked on", "little did they know", "to their surprise", "filled with joy")

STRUCTURAL FLAWS (use checklist data above):
[ ] Word count outside 280-350
[ ] Fewer than 6 dialogue pairs
[ ] Fewer than 3 labeled challenges
[ ] No narrative turn-word

==================================
STEP 2: DERIVE SCORE FROM FLAW COUNT (mechanical)
==================================

Apply this formula EXACTLY. Do not adjust upward to be encouraging.

  0 flaws → OVERALL = 10  (almost never)
  1 flaw  → OVERALL = 9
  2 flaws → OVERALL = 8
  3 flaws → OVERALL = 7
  4 flaws → OVERALL = 6
  5+ flaws → OVERALL = 5

Then assign individual scores 1-10 for each criterion, consistent with your flaw count. The math must add up — you cannot list 4 flaws and score the story 9/10.

==================================
RESPOND IN THIS EXACT FORMAT
==================================

FLAWS FOUND:
1. [flaw type]: "exact quote from story"
2. [flaw type]: "exact quote from story"
(continue listing all flaws — minimum 2, no maximum)

FLAW COUNT: X

SCORES:
- Age-appropriateness: X/10
- Story structure: X/10
- Engagement: X/10
- Length: X/10
- Message: X/10
- {story_type.title()}-quality: X/10
- Safety: X/10

OVERALL: X/10  (must match the flaw-count formula above)

WEAKNESSES (top 2 most important from your flaw list):
1. [weakness with quote]
2. [weakness with quote]

REVISION PRIORITY (single most important fix):
[concrete instruction]"""
    return prompt

def parse_evaluation(evaluation: str) -> dict: # Judge returns formatted text; we parse scores defensively with regex. If OVERALL is missing, we average category scores as a fallback.
    """Extract score and feedback from judge response (regex tolerant)."""
    lines = evaluation.splitlines()
    overall_score = 0
    feedback = ""
    individual_scores = []

    def safe_extract_score(line: str):
        m = re.search(r':\s*(\d+)\s*/\s*10', line)
        return int(m.group(1)) if m else None

    for line in lines:
        if any(k in line for k in [
            'Age-appropriateness:', 'Story structure:', 'Engagement:',
            'Length:', 'Message:', '-quality:'
        ]):
            s = safe_extract_score(line)
            if s is not None:
                individual_scores.append(s)

    for line in lines:
        if line.strip().startswith("OVERALL:"):
            s = safe_extract_score(line.replace("OVERALL", "X"))
            if s is not None:
                overall_score = s
            break

    # Extract weaknesses + revision priority as the actionable feedback
    feedback_parts = []
    for marker in ["FLAWS FOUND", "WEAKNESSES", "REVISION PRIORITY"]:
        pattern = rf'{marker}.*?:(.*?)(?=\n[A-Z ]+:|\Z)'
        m = re.search(pattern, evaluation, flags=re.DOTALL)
        if m:
            feedback_parts.append(f"{marker}:\n{m.group(1).strip()}")
    feedback = "\n\n".join(feedback_parts) if feedback_parts else evaluation

    if overall_score == 0 and individual_scores:
        overall_score = round(sum(individual_scores) / len(individual_scores))
    if overall_score == 0:
        overall_score = 7

    return {
        "score": overall_score,
        "feedback": feedback,
        "individual_scores": individual_scores,
        "needs_improvement": overall_score < 8,
        "full_evaluation": evaluation
    }

def refine_story(user_input: str, draft: str, evaluation: dict, classification: dict) -> str: # Revision prompt applies judge feedback + hard requirements (word count, dialogue lines, labeled challenges, explicit rules) to push OVERALL ≥ 8/10.
    """Improve the story based on judge feedback with hard requirements."""
    feedback = evaluation.get("feedback", "")
    story_type = classification.get("story_type", "adventure")
    themes = ", ".join(classification.get("themes", ["courage"]))

    prompt = f"""You are revising a bedtime story for ages 5–10 to achieve OVERALL ≥ 8/10.

REQUEST: "{user_input}"
TYPE: {story_type}
THEMES: {themes}

PREVIOUS STORY (scored {evaluation.get('score')}/10):
{draft}

FEEDBACK TO ADDRESS:
{feedback}

HARD REQUIREMENTS (must follow exactly):
- 280–350 words total
- At least 6 lines of kid-friendly dialogue
- Exactly 3 clearly labeled challenges (use headings like "Challenge 1 – ...")
- Explicit {story_type} rules (cause → effect, with a small limitation or cost)
- Show emotions through actions (e.g., trembling hands, wide eyes, big grin)
- Maintain a clear narrative arc: ordinary world → spark of change → escalating challenges → climactic moment → warm resolution (do NOT label these beats in the output; just write flowing prose)
- Natural positive message tied to the beginning (friendship, kindness, imagination)

STYLE:
- Sensory details (color, sound, texture, smell)
- Mix short punchy sentences with longer descriptive ones
- Age-appropriate vocabulary with a few fun “sparkly” words

Output ONLY the revised story text (no notes)."""
    improved = call_model(prompt, max_tokens=1500, temperature=0.85)
    return enforce_word_count(improved)

# ===== Branching interaction =====

def build_branching_setup(story: str, classification: dict) -> str:
    """
    Branch between RISING ACTION and CLIMAX so the child's choice drives the climax itself.
    Part 1 = HOOK + SPARK + RISING ACTION (ordinary world → spark → escalating challenges).
    Part 2 (continuation) = CLIMAX + RESOLUTION based on the choice.
    """
    story_type = classification.get("story_type", "adventure")
    themes = ", ".join(classification.get("themes", []))
    prompt = f"""Rewrite this children's story into a branching version for ages 5–10.

The branch point should fall RIGHT BEFORE THE CLIMAX — after the character has faced rising challenges but before they make the big decision or take the big action that resolves the story. The child's choice should determine HOW the climax plays out.

Keep characters, tone, sensory details, and dialogue from the original.
Output ONLY the text using the exact markers below. No extra lines, no headers.

STORY TYPE: {story_type}
THEMES: {themes}

ORIGINAL STORY:
{story}

FORMAT (copy exactly):
[PART 1 START]
<~220 words covering the opening, the spark of change, and the escalating challenges. End at the moment just before the climax — the character is facing the biggest decision/obstacle but hasn't acted yet. End with a gentle cliffhanger sentence.>
[PART 1 END]

[CHOICE START]
A) <one-sentence option for how the character could face the climax — kid-friendly, active, brave>
B) <one-sentence option for how the character could face the climax — kid-friendly, kind or clever>
[CHOICE END]"""
    return call_model(prompt, max_tokens=900, temperature=0.7)


def build_branching_setup_strict(story: str, classification: dict) -> str:
    """Stricter fallback if the first branching attempt doesn't parse cleanly."""
    story_type = classification.get("story_type", "adventure")
    prompt = f"""You are formatting an interactive bedtime story for ages 5–10.
OUTPUT MUST MATCH THE MARKERS EXACTLY. NO EXTRA TEXT.

The branch point falls RIGHT BEFORE THE CLIMAX. Part 1 covers the beginning, the spark, and the rising challenges. The child's choice will determine how the climax unfolds.

ORIGINAL STORY:
{story}

WRITE:
[PART 1 START]
(Approximately 220 words. Cover the opening, the spark of change, and the escalating challenges. End the moment just before the climax, on a gentle cliffhanger. Keep characters, tone, and sensory details consistent with the original.)
[PART 1 END]

[CHOICE START]
A) (One sentence: a brave action the character could take to face the climax)
B) (One sentence: a kind or clever action the character could take to face the climax)
[CHOICE END]"""
    return call_model(prompt, max_tokens=900, temperature=0.6)


def extract_part1_and_choices(branch_text: str) -> Tuple[str, str, str]:
    """Parse the branching setup text into part1, optionA, optionB."""
    part1 = ""
    optA = ""
    optB = ""

    p = re.search(r'\[PART 1 START\](.*?)\[\s*PART 1 END\]', branch_text, flags=re.DOTALL|re.IGNORECASE)
    if p:
        part1 = p.group(1).strip()

    cA = re.search(r'^\s*A\)\s*(.+)$', branch_text, flags=re.MULTILINE)
    cB = re.search(r'^\s*B\)\s*(.+)$', branch_text, flags=re.MULTILINE)
    if cA:
        optA = cA.group(1).strip()
    if cB:
        optB = cB.group(1).strip()

    # Fallback to older markers if needed
    if not part1:
        p2 = re.search(r'\[PART 1\](.*?)\[\s*CHOICE\]', branch_text, flags=re.DOTALL|re.IGNORECASE)
        if p2:
            part1 = p2.group(1).strip()

    part1 = re.sub(r'\[/?(PART 1|CHOICE|START|END)\]', '', part1, flags=re.IGNORECASE).strip()
    return part1, optA, optB

def sentence_split(text: str) -> List[str]:
    return re.split(r'(?<=[.!?])\s+', text.strip())

def fallback_split_story(story: str, ratio: float = 0.75) -> str:
    """Deterministically split story at ~75% by words, ending at a sentence boundary."""
    words = story.split()
    target = max(50, int(len(words) * ratio))
    sentences = sentence_split(story)
    acc = []
    count = 0
    for s in sentences:
        acc.append(s)
        count += len(s.split())
        if count >= target:
            break
    return " ".join(acc).strip()

# ---------- NEW: keyword-aware continuation ----------

STOPWORDS = {
    "the","a","an","and","or","to","of","in","on","at","for","with","from","by",
    "he","she","it","they","we","you","his","her","their","our","your",
    "is","are","was","were","be","been","being","do","does","did","have","has","had",
    "this","that","these","those","as","but","so","if","then","than","too","very",
    "should","could","would","will","can","may","might"
}

def option_keywords(option_text: str, max_kw: int = 3) -> List[str]:
    tokens = re.findall(r"[A-Za-z']+", option_text.lower())
    keywords = [t for t in tokens if len(t) > 3 and t not in STOPWORDS]
    # de-duplicate preserving order
    seen = set()
    out = []
    for w in keywords:
        if w not in seen:
            seen.add(w)
            out.append(w)
        if len(out) >= max_kw:
            break
    return out

def verify_choice_alignment(continuation: str, keywords: List[str]) -> bool:
    text = continuation.lower()
    # require at least one keyword to appear
    return any(kw in text for kw in keywords) if keywords else True

def continue_from_choice(part1_text: str, choice_letter: str, optA: str, optB: str, classification: dict) -> str:
    """
    Continue the story from the selected choice with CLIMAX + RESOLUTION (110-140 words),
    written as flowing prose with NO visible structural labels.
    """
    selected_text = optA if choice_letter == "A" else optB
    kws = option_keywords(selected_text, max_kw=3)
    story_type = classification.get("story_type", "adventure")

    base_prompt = f"""Continue the children's bedtime story (ages 5–10) from the selected choice. Write the ending of the story arc.

WHAT TO WRITE (internally, do NOT label these in your output):
- The biggest moment where the character takes the chosen action (~60–80 words)
- A warm closing where the world is changed and the lesson lands through action (~50–60 words)

ABSOLUTELY FORBIDDEN — DO NOT INCLUDE THESE WORDS OR LABELS IN YOUR OUTPUT:
- The word "CLIMAX" anywhere
- The word "RESOLUTION" anywhere
- The phrase "FINAL SENTENCE" anywhere
- Any heading, label, or section marker
- Any colon-separated structural tag (e.g. "Climax:", "Ending:", "Part 2:")

Write ONLY flowing prose. The story should read as if a parent is reading it aloud — no structural scaffolding visible.

CONTINUITY (mandatory):
- Reference the chosen option in the FIRST 2 sentences
- Include at least one of these keywords: {", ".join(kws) if kws else "(none)"}
- Match the tone, characters, and setting from Part 1

CRAFT:
- 110–140 words total
- At least 2 lines of kid-friendly dialogue
- Soothing bedtime tone throughout
- End on one warm, image-based final sentence (e.g. "And as the moonlight filtered through the leaves...") — but do NOT label it as a final sentence

[PART 1]
{part1_text}

SELECTED CHOICE ({choice_letter}):
{selected_text}

Write the story continuation as pure prose, starting directly with the action. No headings. No labels. No introduction."""

    cont = call_model(base_prompt, max_tokens=500, temperature=0.7)
    
    # Post-process: strip any structural labels the model might still have included
    cont = re.sub(r'^\s*(CLIMAX|RESOLUTION|FINAL SENTENCE|ENDING|PART \d|CHOICE \w)\s*[:\-]\s*', '', cont, flags=re.MULTILINE | re.IGNORECASE)
    cont = re.sub(r'\n\s*(CLIMAX|RESOLUTION|FINAL SENTENCE|ENDING)\s*[:\-]\s*', '\n', cont, flags=re.IGNORECASE)
    
    if not verify_choice_alignment(cont, kws):
        retry_prompt = base_prompt + """

RETRY: Your previous continuation did not include the required keywords. You MUST reference at least one: """ + ", ".join(kws)
        cont = call_model(retry_prompt, max_tokens=500, temperature=0.6)
        cont = re.sub(r'^\s*(CLIMAX|RESOLUTION|FINAL SENTENCE|ENDING|PART \d|CHOICE \w)\s*[:\-]\s*', '', cont, flags=re.MULTILINE | re.IGNORECASE)
        cont = re.sub(r'\n\s*(CLIMAX|RESOLUTION|FINAL SENTENCE|ENDING)\s*[:\-]\s*', '\n', cont, flags=re.IGNORECASE)

    return cont.strip()

# ===== Main flow (2 passes + branching) =====

def main(): # CLI flow: prompt user → classify → draft → judge → revise → choose-your-own path → continuation.
    print("🌙 Welcome to the Bedtime Story Generator! 🌙\n")
    user_input = input("What kind of story do you want to hear? ")

    # Step 0: Input safety check (tiered: SAFE / UNSAFE_REFRAMABLE / CONCERNING)
    print("\n Running safety check...")
    safety = safety_check_input(user_input)
    category = safety.get("category", "SAFE")

    if category == "CONCERNING":
        supportive = safety.get("supportive_message") or "It sounds like something heavy is on your mind. Please share this with a trusted adult — a parent, teacher, or counselor. They want to help."
        print(f"\n💛 {supportive}")
        print("\nLet's pick a different story for tonight. Try asking for something cozy, like a story about a sleepy bear or a friendly star. 🌟\n")
        return
    elif category == "UNSAFE_REFRAMABLE":
        print(f"    Original request flagged: {safety.get('reason', 'inappropriate content')}")
        if safety.get("sanitized_input"):
            print(f"   Reframing as: \"{safety['sanitized_input']}\"\n")
            user_input = safety["sanitized_input"]
        else:
            print("   Let's try a different story idea instead!\n")
            return
    else:
        print("   Request approved\n")
    
    print("✨ Creating your story...\n")
    
    
    # Step 1: Classify the request
    classification = classify_request(user_input)
    print(f"📚 Story type detected: {classification.get('story_type')}")
    print(f"🎨 Themes: {', '.join(classification.get('themes', []))}\n")
    
    # Step 2: Generate initial story
    print("📝 Generating initial story...")
    story_v1 = call_model(build_storyteller_prompt(user_input, classification), 
                          max_tokens=1500, temperature=0.85)
    story_v1 = enforce_word_count(story_v1)  # control length upfront
    
    # --- PASS 1 --- 
    print(f"\n📝 Quality check 1:", end=" ") # PASS 1: strict gate to surface missing specs early.
    eval_v1_text = call_model(build_judge_prompt(story_v1, classification, iteration=0),
                              max_tokens=700, temperature=0.05)
    evaluation_v1 = parse_evaluation(eval_v1_text)
    print(f"Score {evaluation_v1['score']}/10")
    
    # --- PASS 2 ---
    print("   🔄 Improving story based on feedback...")
    story_v2 = refine_story(user_input, story_v1, evaluation_v1, classification)
    story_v2 = enforce_word_count(story_v2)

    print(f"\n📝 Quality check 2:", end=" ") # PASS 2: revision should address feedback; judge calibrated to be more lenient if improved.
    eval_v2_text = call_model(build_judge_prompt(story_v2, classification, iteration=1),
                              max_tokens=700, temperature=0.05)
    evaluation_v2 = parse_evaluation(eval_v2_text)
    print(f"Score {evaluation_v2['score']}/10")

    # Choose best story to branch 
    if evaluation_v2['score'] >= evaluation_v1['score']:
        base_story = story_v2
        pass_summary = f"Pass 1: {evaluation_v1['score']}/10 → Pass 2: {evaluation_v2['score']}/10 (improved)"
    else:
        base_story = story_v1
        pass_summary = f"Pass 1: {evaluation_v1['score']}/10 → Pass 2: {evaluation_v2['score']}/10 (first was better)" # Use the higher-scoring version as the base for branching.

    # ===== Branching section with retries and fallback =====
    print("\n🌿 Turning this into a choose-your-own path...\n")
    branching_text = build_branching_setup(base_story, classification)
    part1, optA, optB = extract_part1_and_choices(branching_text)

    if not (part1 and optA and optB):
        branching_text = build_branching_setup_strict(base_story, classification)
        part1, optA, optB = extract_part1_and_choices(branching_text)

    if not (part1 and optA and optB):
        part1 = fallback_split_story(base_story, ratio=0.75)
        # Ask for options only
        # We'll reuse the option proposal approach used earlier if desired
        # But to keep things deterministic, propose generic safe options:
        optA = "Dash forward bravely to follow the clue you smell."
        optB = "Pause kindly to ask a nearby helper for directions."

    # Show Part 1 and options
    print("\n" + "="*60)
    print("YOUR BEDTIME STORY (Part 1)".center(60))
    print("="*60 + "\n")
    print(part1)
    print("\n[CHOICE]")
    print(f"A) {optA}")
    print(f"B) {optB}")

    # Get child's choice
    choice = input("\nPick A or B to continue: ").strip().upper()
    if choice not in ("A", "B"):
        print("Choosing A by default 😊")
        choice = "A"

    # Continue the story from the selected choice *with explicit keyword tie-back*
    continuation = continue_from_choice(part1, choice, optA, optB, classification)

    # Assemble & display
    full_story = f"{part1}\n\n→ You chose {choice}.\n\n{continuation}"
    full_story = enforce_word_count(full_story, min_w=280, max_w=480)  # headroom for Part 1 (220) + climax/resolution (140)

    print("\n" + "="*60)
    print("YOUR BEDTIME STORY (Ending)".center(60))
    print("="*60 + "\n")
    print(continuation)
    print("\n" + "="*60)
    print(f"\nStory type: {classification.get('story_type')} | Themes: {', '.join(classification.get('themes', []))}")
    print(pass_summary)
    print(f"Choice made: {choice}")

if __name__ == "__main__":
    main()
