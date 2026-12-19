# -*- coding: utf-8 -*-
"""v11 natural-language prompt compiler.

Core blueprint: the s6711 + background-word experiments (see
``persona/experiments/anime_portrait_bg_words`` in the private repo).

Differences from the v10 prompt builder (prompt authoring only; the rest of the
v10 pipeline is unchanged):

* No leading style-tag stack (no ``Style: 2025 modern top-Pixiv ...`` tag soup).
* Start from a natural-language character portrait anchor (name + full
  appearance from ``cast.json``), just like s6711's prompt.
* Add the action, a concrete scene/background paragraph, lighting, camera and
  composition as plain prose sentences.
* Keep one coherent visual language in a single natural-language style sentence.
* Never ask for "negative space for a later speech balloon" (v10 learned this
  makes the model bake blank balloons into the art). Lettering is added later.
* Close with plain cast-count and no-text / single-scene guards.

Backward-compatible extensions (added for the 2026-12 non-anime style works):

* ``work["v11_shot_leads"]`` maps a shot type to a replacement lead sentence,
  e.g. ``{"close": "Expressive digital painting close-up portrait of {who}"}``.
  ``{who}`` is replaced by the character anchor(s); leads without it keep the
  legacy ``"<lead> of <anchor>"`` shape. Shots not listed keep the anime
  defaults, so older works compile exactly as before.
* A character entry may declare ``"species": "dog"`` (plus optional
  ``"species_label": "small white dog"`` and ``"name": "Shiro"``). Panels that
  mix people and animals then get a combined count guard instead of a
  people-only one; characters without ``species`` are still treated as human.
"""
from __future__ import annotations

import re
from typing import Any

SHOT_LEAD = {
    "close": "Close-up anime portrait",
    "medium": "Anime illustration",
    "wide": "Wide anime scene illustration",
    "reaction": "Extreme close-up anime expression portrait",
    "detail": "Close-up anime detail illustration",
    "insert": "Close-up anime detail illustration",
    "splash": "Dramatic anime splash illustration",
}

# Non-anime works can override any shot lead with ``work["v11_shot_leads"]``
# (a shot -> lead-sentence mapping). Missing shots keep the defaults above, so
# every existing work compiles to exactly the same prompt as before.

ANGLE_SENTENCE = {
    "eye": "The camera sits at eye level.",
    "low": "The camera looks up from a low angle.",
    "high": "The camera looks down from a high angle.",
    "dutch": "The camera is tilted at a slight Dutch angle.",
    "over_shoulder": "The camera frames the scene over the shoulder.",
    "top": "The camera looks straight down from above.",
    "worm": "The camera looks sharply upward from a low worm's-eye angle.",
}

DEFAULT_STYLE = (
    "The image is a detailed digital painting in a modern cinematic anime style, with clean expressive "
    "linework, luminous layered colors, rich atmospheric lighting, and a shallow depth of field."
)


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "").strip())


def _sentence(text: str) -> str:
    text = _clean(text)
    if not text:
        return ""
    if text[-1] not in ".!?":
        text += "."
    return text


def _join_names(names: list[str]) -> str:
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return ", ".join(names[:-1]) + f", and {names[-1]}"


_NUM_WORDS = {0: "no", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}


def _num_word(n: int) -> str:
    return _NUM_WORDS.get(n, str(n))


def _plural(label: str, n: int) -> str:
    if n == 1 or not label:
        return label
    if label.endswith(("s", "x", "ch", "sh")):
        return label
    return label + "s"


def _mixed_cast_guard(human_names: list[str], animal_groups: dict[str, list[str]], expected_people: int | None) -> str:
    """Count sentence for panels that mix people with animals (e.g. a girl and her dog)."""
    subjects: list[str] = []
    total = 0
    if human_names:
        n = expected_people if expected_people is not None else len(human_names)
        if n > 0:
            subjects.append(f"{_num_word(n)} {'person' if n == 1 else 'people'} (only {_join_names(human_names)})")
            total += n
    for label, group_names in animal_groups.items():
        n = len(group_names)
        subjects.append(f"{_num_word(n)} {_plural(label, n)} (only {_join_names(group_names)})")
        total += n
    if not subjects:
        return ""
    verb = "appears" if total == 1 else "appear"
    return "Exactly " + " and ".join(subjects) + f" {verb} in the frame. No other people or animals appear, no extra figures and no duplicates."


def build_v11_panel_prompt(panel: dict, cast: dict, work: dict) -> str:
    """Compile a single manga panel into a v11 natural-language prompt."""
    chars: list[str] = list(panel.get("characters") or [])
    characters = cast.get("characters", {})
    locations = cast.get("locations", {})
    overrides = panel.get("appearance_override") or {}

    shot = panel.get("shot", "medium")
    leads = dict(SHOT_LEAD)
    extra_leads = work.get("v11_shot_leads") or {}
    if isinstance(extra_leads, dict):
        leads.update({str(k): str(v) for k, v in extra_leads.items() if v})
    lead = leads.get(shot, leads["medium"])

    parts: list[str] = []

    # 1) Character-led opening sentence: "Close-up anime portrait of Rui, a 17-year-old ...; and Kaito, ..."
    if chars:
        anchors = []
        names = []
        for cid in chars:
            c = characters.get(cid, {})
            app = _clean(overrides.get(cid) or c.get("appearance") or cid).rstrip(".")
            explicit = _clean(c.get("name") or "")
            m = re.match(r"([A-Za-z][A-Za-z0-9_ ]*?)\s*,", app)
            names.append(explicit or (m.group(1) if m else cid))
            anchors.append(app)
        if len(anchors) == 1:
            who = anchors[0]
        elif len(anchors) == 2:
            who = f"{anchors[0]}; and {anchors[1]}"
        else:
            who = "; ".join(anchors[:-1]) + f"; and {anchors[-1]}"
        if "{who}" in lead:
            opening = _sentence(lead.replace("{who}", who))
        else:
            opening = f"{lead} of {who}."
        parts.append(opening)
    else:
        names = []

    # 2) Action / staging written as prose.
    action = _sentence(panel.get("action", ""))
    if action:
        parts.append(action)

    # 3) Scene / background: prefer the panel's own background prose; otherwise the location description.
    bg = _sentence(panel.get("background", ""))
    if not bg and panel.get("location"):
        loc = locations.get(panel["location"], {})
        bg = _sentence(loc.get("description", ""))
    if bg:
        parts.append(bg)

    # 4) Lighting: panel override or work-level default.
    lighting = _clean(panel.get("lighting") or work.get("v11_default_lighting") or "")
    if lighting:
        parts.append(_sentence(lighting))

    # 5) Camera + composition in natural language.
    angle_text = ANGLE_SENTENCE.get(panel.get("angle", "eye"), ANGLE_SENTENCE["eye"])
    cam = _clean(panel.get("camera") or "")
    if cam:
        parts.append(_sentence(cam))
    parts.append(angle_text)
    comp = _sentence(panel.get("composition", ""))
    if comp:
        parts.append(comp)

    # 6) One coherent natural-language style sentence (work override or default).
    style = _sentence(work.get("v11_style_prompt") or DEFAULT_STYLE)
    if style:
        parts.append(style)

    # 7) Cast count / consistency / text guard / single scene guards.
    if chars:
        human_names: list[str] = []
        animal_groups: dict[str, list[str]] = {}
        for cid, nm in zip(chars, names):
            c = characters.get(cid, {})
            sp = _clean(c.get("species") or "").lower()
            if sp and sp not in ("human", "person", "people"):
                label = _clean(c.get("species_label") or sp).lower()
                animal_groups.setdefault(label, []).append(nm)
            else:
                human_names.append(nm)
    else:
        human_names, animal_groups = [], {}
    if "expected_people" in panel:
        n = int(panel["expected_people"])
        if animal_groups:
            guard = _mixed_cast_guard(human_names, animal_groups, n)
            if guard:
                parts.append(guard)
        elif n <= 0:
            parts.append("No people appear in the frame.")
        elif chars:
            who = _join_names(names)
            if n == 1:
                parts.append(f"Exactly one person appears in the frame: only {who}. No other people, no second figure and no duplicate person.")
            else:
                parts.append(f"Exactly {n} people appear in the frame: only {who}. No other people, no extra figure and no duplicate person.")
        else:
            parts.append(f"Exactly {n} people appear in the frame, and no additional people.")
    elif animal_groups:
        guard = _mixed_cast_guard(human_names, animal_groups, None)
        if guard:
            parts.append(guard)
    if chars:
        parts.append("Keep each character's face, hairstyle, accessories and outfit consistent.")
    if work.get("text_guard", True):
        parts.append(
            "All signs, wooden boards, papers, books, notebooks, phone screens and labels are blank or show only soft "
            "abstract light, with no readable text or lettering."
        )
    parts.append("Single scene, no panel border, no text, no letters, no speech bubbles, no empty balloons, no watermark.")

    return " ".join(p for p in parts if p)
