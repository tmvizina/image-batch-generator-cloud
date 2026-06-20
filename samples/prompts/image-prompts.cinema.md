# Chapter 15 — The City of Splendors · Cinema Prompts (self-hosted SDXL + IP-Adapter)

**Chapter read.** The caravan reaches Waterdeep and the company scatters into the city: the party halted at the road's edge before the mountain made of people, the warm Mermaid inn and the hearth-cat that decides Skwerker's fate, and the company dividing for separate errands. Five shots: the mountain made of people (hero), the splendor of the streets, cat thinks yes, the company divides, and the guarded egg-crate.

**Continuity calls (earlier loadout — errands not done yet).** **Gilbert** still in a **chain shirt** ("familiar and insufficient" — buys plate next chapters), glaive + mundane shield, magic flickering. **Charlie** lute, summoned greatsword, no Hazirawn; marks revealed to the party but **kept covered in the city**; he guards the **two dragon eggs in a padded crate** (Aaric's bag of holding tucked inside). **Oolong** plain battered spellbook (gilded grimoire bought next chapter), Peak, uncracked spectacles, near-black skin. **Dossi** old bow + sword. **Aaric** plain blades + bag of holding. **Skwerker** small pale/colorless, intact horns, no token yet, glued to Charlie.

**Base negative** (`[base]`): `cartoon, anime, illustration, painting, sketch, 2d, render, cgi, plastic/waxy skin, doll, oversaturated, deformed, bad anatomy, extra/fused fingers, bad hands, asymmetrical eyes, lowres, blurry, jpeg artifacts, watermark, text, logo, border, modern clothing/objects, duplicate, cloned face, twins.`

---

### Shot 1 — The mountain made of people (hero)   ·   2:3 portrait   ·   832×1216

**Positive:**
The road-worn party halts at the edge of the road and stares despite themselves: Waterdeep rises from the coast as if the world built upward until ambition became architecture — tiered towers spearing the sky, broad sure walls, a harbor crowded with masts like a leafless forest, smoke from a thousand chimneys, gulls, a sky busy with bells; the travelers tiny at the roadside — a young warrior in a chain shirt agape, an iron-gray veteran dry beside him, a near-black dwarf open-mouthed, a red-skinned tiefling quieter (this was almost his city), a small pale kobold at his leg, a lean scout faintly smiling; cinematic film still from a live-action epic fantasy film, photorealistic, hyper-detailed, shot on ARRI Alexa, 24mm wide lens, bright grey daylight, the city dwarfing the company, volumetric harbor haze, realistic stone, mast, and chimney-smoke textures, subsurface scattering on the small figures, cinematic color grading, high dynamic range, natural film grain, deep depth of field, sharp focus on the awed party with the city towering behind, 8k

**Negative:**
[base] + no combat, no dragon, no glowing magic, no plate armor on Gilbert (chain shirt), no modern skyline

**IP-Adapter references:**
- Gilbert → `seed images/Gilbert/` · weight 0.55 · face+body · region foreground-left — chain shirt, agape.
- Charlie → `seed images/Charlie/` · weight 0.5 · face · region center — quiet, half-knowing the city.
- Dossi → `seed images/Dossi/` · weight 0.45 · face · region foreground-right — dry, reading the gates.
- Oolong → `seed images/Oolong/` · weight 0.4 · face · region right — gaping upward.
- Skwerker → `seed images/Skwerker/` · weight 0.4 · face · region foreground-left — at Charlie's leg.

**Camera & light:** 24mm wide, low at the roadside; key = bright grey daylight; harbor haze; deep DOF, the city the dominant mass.

**ControlNet / img2img (optional):** depth from a tiered-city plate.

---

### Shot 2 — The splendor of the streets   ·   16:9 landscape   ·   1344×768

**Positive:**
The company moves into Waterdeep's teeming splendor: broad stone avenues climbing in tiers, market stalls bright with cloth and spice and silver, fountains, statuary, guild-banners, throngs of every kind of folk, gulls and bells; the small party threading through, a small pale kobold pressed close to a red-skinned tiefling amid the crush, faces turning at the strangers; warm sea-light over wet stone; cinematic film still from a live-action epic fantasy film, photorealistic, hyper-detailed, shot on ARRI Alexa, 35mm lens, bright clear sea-light, volumetric city haze, realistic stone, cloth, and crowd textures, subsurface scattering, cinematic color grading, high dynamic range, natural film grain, deep depth of field, sharp focus on the party in the throng, 8k

**Negative:**
[base] + no combat, no glowing magic, no plate armor on Gilbert, no modern crowd/signage, no dragon

**IP-Adapter references:**
- Charlie → `seed images/Charlie/` · weight 0.55 · face+body · region center · **lead** — lute slung, marks covered, watchful.
- Skwerker → `seed images/Skwerker/` · weight 0.45 · face · region center — pressed close, overwhelmed.
- Gilbert → `seed images/Gilbert/` · weight 0.45 · face · region left — chain shirt.
- Oolong → `seed images/Oolong/` · weight 0.4 · face · region right — taking in the splendor.

**Camera & light:** 35mm in the avenue; key = bright sea-light; city haze; deep DOF for the throng.

**ControlNet / img2img (optional):** depth from a market-street plate.

---

### Shot 3 — Cat thinks yes   ·   3:2 landscape   ·   1216×832

**Positive:**
In the warm common room of an inn — polished brass, lamplight, hot bread and beeswax — a plump hearth-cat opens one yellow eye at a small pale kobold who edges behind a red-skinned tiefling's leg, peering at the cat with grave suspicion; the tiefling looks down, gently amused; the bright room beyond — an approaching innkeeper, a few travelers, an iron-gray veteran eyeing the clean room with suspicion, a near-black dwarf already measuring the city in ink; cinematic film still from a live-action epic fantasy film, photorealistic, hyper-detailed, shot on ARRI Alexa, 50mm lens, warm hearth-and-lamp light, volumetric haze, realistic brass, fur, bread, and skin textures, subsurface scattering, catchlights in the cat's eye, cinematic color grading, high dynamic range, natural film grain, shallow depth of field, sharp focus on the stand-off between kobold and cat, 8k

**Negative:**
[base] + no combat, no glowing magic, no chest tattoos shown, no plate armor, no modern interior, no cartoon cat

**IP-Adapter references:**
- Skwerker → `seed images/Skwerker/` · weight 0.65 · face+body · region center · **lead** — half-hidden behind Charlie's leg, suspicious of the cat.
- Charlie → `seed images/Charlie/` · weight 0.55 · face+body · region right — looking down, gently amused, lute slung.
- Dossi → `seed images/Dossi/` · weight 0.4 · face · region left — suspicious of the clean room.

**Camera & light:** 50mm, low; key = hearth + lamps (warm); shallow DOF on the kobold-and-cat standoff.

**ControlNet / img2img (optional):** none.

---

### Shot 4 — Each alone in a crowd   ·   3:2 landscape   ·   1216×832

**Positive:**
At the inn door the company divides for separate errands, each stepping out into the bright Waterdeep street in a different direction — a young warrior in a chain shirt one way, an iron-gray veteran another, a near-black dwarf toward the older streets, a lean scout slipping into the crowd, a red-skinned tiefling with a small pale kobold a third way; "each walked alone in a crowd"; warm city light, throngs flowing past; cinematic film still from a live-action epic fantasy film, photorealistic, hyper-detailed, shot on ARRI Alexa, 35mm lens, bright sea-light at the inn door, volumetric haze, realistic stone, cloak, and crowd textures, subsurface scattering, cinematic color grading, high dynamic range, natural film grain, shallow depth of field, sharp focus on the company parting at the door, 8k

**Negative:**
[base] + no combat, no glowing magic, no plate armor on Gilbert, no modern street, no dragon

**IP-Adapter references:**
- Charlie → `seed images/Charlie/` · weight 0.5 · face+body · region right — with Skwerker, one way.
- Gilbert → `seed images/Gilbert/` · weight 0.5 · face+body · region left — chain shirt, another way.
- Dossi → `seed images/Dossi/` · weight 0.45 · face · region center — parting.
- Aaric → `seed images/Aaric/` · weight 0.4 · face · region background-center — slipping into the crowd.
- Skwerker → `seed images/Skwerker/` · weight 0.4 · face · region right — beside Charlie.

**Camera & light:** 35mm at the inn door; key = bright sea-light; shallow DOF on the parting.

**ControlNet / img2img (optional):** none.

---

### Shot 5 — Guarding the crate   ·   2:3 portrait   ·   832×1216

**Positive:**
In a shadowed inn back-room a broad red-skinned tiefling sits close beside a padded crate, one hand resting on its lid, watchful and quiet, a small pale kobold curled against the crate's side; inside (implied) the two chromatic dragon eggs and a plain bag of holding; lamplight, marks covered beneath his shirt; cinematic film still from a live-action epic fantasy film, photorealistic, hyper-detailed, shot on ARRI Alexa, 85mm lens, warm low lamplight against shadow, volumetric haze, realistic wood, straw, cloak, and skin textures, subsurface scattering, cinematic color grading, high dynamic range, natural film grain, shallow depth of field, sharp focus on Charlie's guarding hand and watchful face, 8k

**Negative:**
[base] + no eggs visibly exposed, no glowing magic, no chest tattoos shown, no bright light, no modern crate

**IP-Adapter references:**
- Charlie → `seed images/Charlie/` · weight 0.75 · face+body · region center · **lead** — hand on the crate lid, watchful, lute slung.
- Skwerker → `seed images/Skwerker/` · weight 0.5 · face · region foreground-right — curled against the crate.

**Camera & light:** 85mm; key = warm low lamplight; shallow DOF on Charlie's hand and face.

**ControlNet / img2img (optional):** none.
