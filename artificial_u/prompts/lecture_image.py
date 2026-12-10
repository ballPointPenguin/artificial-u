"""
Image generation prompts for lecture slideshow frames (ArtificialU).
"""

from typing import Any, List, Optional, Tuple


def format_lecture_slide_prompt(  # noqa: C901
    *,
    professor: Any,
    course: Any,
    lecture_summary: Optional[str],
    chunk_text: str,
    previous_chunk_text: Optional[str] = None,
    professor_image_url: Optional[str] = None,
    first_slide_url: Optional[str] = None,
    previous_slide_url: Optional[str] = None,
    aspect_ratio: str = "1:1",
) -> Tuple[str, List[str]]:
    """
    Format a highly optimized and structured prompt for generating a lecture slideshow image.
    Follows Gemini native image model best practices (Style, Subject, Setting, Action, Composition).
    """
    professor_name = getattr(professor, "name", "the professor")
    professor_title = getattr(professor, "title", None)
    professor_description = getattr(professor, "description", None)
    professor_specialization = getattr(professor, "specialization", None)
    professor_gender = getattr(professor, "gender", None)
    professor_age = getattr(professor, "age", None)

    # Reference image URLs (multimodal context) - keep order stable. The model receives the
    # images in this order, so each one is described by position in REFERENCE IMAGES below.
    refs: List[str] = []
    ref_roles: List[str] = []
    if professor_image_url:
        refs.append(professor_image_url)
        ref_roles.append("the professor's portrait (face, hair, build, and signature look)")
    if first_slide_url:
        refs.append(first_slide_url)
        ref_roles.append(
            "an earlier slide from this lecture (for the professor's outfit and the "
            "general look of the classroom)"
        )
    if previous_slide_url and previous_slide_url != first_slide_url:
        refs.append(previous_slide_url)
        ref_roles.append(
            "the previous slide (for continuity only; do not copy its camera angle, "
            "framing, or pose)"
        )
    has_slide_refs = bool(first_slide_url or previous_slide_url)

    # Truncate texts to prevent prompt bloat and keep generation fast and focused
    def clean_and_truncate(text: Optional[str], max_chars: int) -> str:
        if not text:
            return ""
        text = text.strip()
        if len(text) <= max_chars:
            return text
        return text[: max_chars - 3].rstrip() + "..."

    summary_clean = clean_and_truncate(lecture_summary, 300)
    prior_clean = clean_and_truncate(previous_chunk_text, 250)
    current_clean = clean_and_truncate(chunk_text, 600)

    # Build traits string
    traits = []
    if professor_gender:
        traits.append(str(professor_gender))
    if professor_age:
        traits.append(f"Age {professor_age}")
    if professor_title:
        traits.append(str(professor_title))
    traits_str = f" ({', '.join(traits)})" if traits else ""

    # Structure prompt following the Gemini DeepMind guide (Style, Subject, Setting, Action, Composition)
    prompt_parts = []
    if ref_roles:
        listing = "\n".join(f"- Image {i}: {role}" for i, role in enumerate(ref_roles, 1))
        prompt_parts.append(
            "REFERENCE IMAGES (provided in this order):\n"
            f"{listing}\n"
            "Use them only for consistency when the professor or classroom appears; "
            "neither is required in every image. Compose a fresh shot from ACTION/SCENE below."
        )
    prompt_parts += [
        (
            "STYLE: Semi-realistic, highly polished digital illustration. "
            "Smooth textures, vivid saturated colors, illustrative digital art style "
            "similar to Riot Games concept art, Hearthstone card art, or ArtStation trending. "
            "NOT photorealistic."
        ),
        f"SUBJECT: Professor {professor_name}{traits_str}. Specialization: {professor_specialization or 'Academic'}. "
        + (f"Appearance details: {professor_description} " if professor_description else "")
        + "(Optional: omit the professor when focusing directly on a diagram, map, board, slide, or object.)",
        (
            "SETTING: The same classroom world as the reference slides when shown, "
            "or a tight crop onto a chalkboard, screen, map, diagram, or desk object."
            if has_slide_refs
            else "SETTING: An idealized academic setting (modern lab, vintage lecture "
            "hall, or cozy classroom) that feels warm and slightly magical—or a tight "
            "full-frame chalkboard, slide, map, or diagram."
        ),
        (
            "ACTION/SCENE: Illustrate ONE focal visual idea from this excerpt "
            "(the audio explains the rest—do not pack every point into one frame):\n"
            f'"{current_clean}"'
        )
        + (f'\n\nPrior Context: "{prior_clean}"' if prior_clean else "")
        + (f'\n\nLecture Topic Summary: "{summary_clean}"' if summary_clean else ""),
        (
            "COMPOSITION GUIDANCE:\n"
            "- Prefer tight, cropped framing for graphics: When showing a graphic "
            "(chalkboard, slide, map, diagram, chart, or timeline), usually crop "
            "straight-on to fill the frame with the professor and room out of frame "
            "(or at most a hand/pointer at the edge). Save wide classroom views for "
            "occasional narrative moments, not most slides.\n"
            "- Keep it glanceable on a phone (~20–30s per slide): show ONE clean "
            "visual or diagram with breathing room. Avoid multi-panel infographics, "
            "stacked sub-panels, bulleted lists, full sentences, or footnotes—use at "
            "most a short title and a few brief labels (2–4 words) in large, bold type.\n"
            "- Vary the shot from slide to slide. The professor and classroom are NOT "
            "required in every image; mix full-frame graphics, object close-ups, "
            "medium shots, and occasional wider views. Do not reuse the previous framing.\n"
            "- When the professor appears, match the reference images with exactly the "
            "same outfit, hairstyle, and accessories, and correct anatomy (two arms, two hands).\n"
            "- Avoid religious or sacred figure portraits directly; use architecture, "
            "calligraphy, maps, or symbolic imagery for prohibited figures.\n"
            "- Depict historical topics (like slavery or oppression) with gravity and dignity."
        ),
        "LIGHTING & ATMOSPHERE: Volumetric cozy lighting, soft rim lighting, subtle atmospheric glow.",
        f"ASPECT RATIO: {aspect_ratio}",
    ]

    return "\n\n".join(prompt_parts), refs
