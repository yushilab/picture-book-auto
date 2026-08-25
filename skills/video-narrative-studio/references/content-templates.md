# Content templates

## children-story

Use one observable child-scale problem per episode. Define stable character, costume, prop, and scene anchors before writing shots. The opening should quickly establish who, where, and what is happening. Show the character's own choice and result; do not end with shame, punishment, or a lecture.

## classic-commentary

Record the work, edition or source, and chapter/section scope in `brief.yaml` and `episode.yaml`. State one thesis per episode. Each factual claim requires a reviewable chapter, scene, or short necessary quotation. Label inferences as interpretation. Prefer original visual scenes, public-domain source material, or licensed assets over reproducing long text.

## Shared output contract

All templates must compile into an `episode.yaml` with sequential two-digit shot IDs. Each shot must contain narration, visual focus, animation, and a minimum hold. Image templates also require an image path for every shot; the single-clip template uses its episode-level `media` block instead. The project-level `series.yaml` supplies voice, subtitle, render, and publishing defaults.

## single-clip-narration

Use exactly one locally downloaded, licensed clip as the visual layer. Store its path, selected start/end time, source page, platform, author, licence, and download date in the `media` block. Generate a script that fits within the selected range. The renderer must discard the full original audio track and map only newly generated narration plus optional BGM; do not split music from dialogue or loop the clip by default.
