# Chapter 15 — The City of Splendors · Z-Image Prompts

Model: `eventHorizon_zitV30.safetensors` (Z-Image Turbo). One natural-language prompt per shot, exclusions inline (no negative field). CFG 1 · 8–12 steps · euler / simple.

**Chapter read.** Waterdeep makes Baldur's Gate seem small, and the company arrives road-worn and is slowly pulled apart by the city. The paintable beats: the party halted at the road's edge before "a mountain made of people" (the hero shot), the caravan creeping through the inspecting gate, the wonder/menace of the tiered streets where strangers stare at an unmastered kobold, the warm Mermaid inn and the hearth-cat that decides Skwerker's fate, Gilbert alone in his own small clean room, Charlie lining the padded crate for the eggs, and the company finally dividing at the inn door so that "each walked alone in a crowd." Nine shots, hero = the mountain made of people.

**Continuity calls (Ch 15 — errands NOT done yet; loadout is the EARLIER state).**
- **Gilbert** — still in a **chain shirt under his tunic** ("familiar and insufficient"); he means to look at armor but has not bought plate yet. Glaive / mundane fighter's shield (scratched). His quiet magic is only a faint sense; **no blessing-light** (that begins ~Ch 20), **no dragon-headed staff** (post-Ch 28).
- **Charlie** — **lute on his shoulder**; this is almost his old city, so his face holds relief and unease together. Chest marks **kept covered beneath his shirt** in the city (the two dragon eggs and his own marks both stay hidden). No summoned greatsword drawn (summoned only in battle), **no Hazirawn** yet. He guards the **two dragon eggs inside a padded crate**, with **Aaric's magic bag tucked inside** the crate.
- **Oolong** — **plain battered spellbook** under his arm (the gilded grimoire is bought in the next chapter — do NOT show a gilded/seal-cover book here); skin **near-black, polished-obsidian dark**; spectacles intact (not cracked yet); purse heavy.
- **Dossi** — **old bow** (he means to buy a proper one) + sword; iron-gray hair and beard, render grayer than any seed.
- **Aaric** — plain working blades (he buys a shortsword + concealed dagger from Ch 16, not yet); the **bag of holding** he hands to Charlie.
- **Skwerker** — **small, child-sized, pale/colorless/dull scales, both horns intact** (chips a horn only at Ch 24), no faith-token, glued to Charlie's leg; present and on-page this chapter (his Skyreach-arc absence is Ch 18–21). No dragon-tells, no wings, never man-sized.
- **Light:** bright grey/sea daylight outdoors; warm hearth-and-lamp light inside the Mermaid.

---

### Shot 1 — The mountain made of people (hero)   ·   2:3 portrait   ·   1024×1536

**Prompt:**
A small band of road-worn travelers halts at the edge of a coast road and stares up despite themselves at Waterdeep rising from the sea as if the world had decided to build upward until ambition became architecture — tiered towers spearing a pale sky, broad sure walls, a vast harbor crowded with so many masts they read like a leafless winter forest, smoke from a thousand chimneys, gulls turning over the rooftops. The travelers are tiny at the bottom of the frame: in the center a clean-shaven young human man in his early twenties, short light-brown hair, fair weather-worn skin, broad-shouldered in a plain chain shirt under a dusty tunic, mouth slightly open in awe; beside him a hard-worn iron-gray-haired and gray-bearded veteran in dark leather with an old longbow, dry and unimpressed; a stocky dwarf with skin dark as polished obsidian, black-and-gray beard, round spectacles, gaping upward, a battered plain spellbook under his arm; a tall powerfully built red-skinned tiefling with dark horns curving back from his brow, a lute on his shoulder, his face quieter and harder to read because this was once almost his city; a small pale colorless kobold with dull scales and large amber eyes pressed against the tiefling's leg; a lean dark-haired scout half in shadow at the edge, faintly smiling. The city dwarfs them. Captured as a still from a live-action epic fantasy film, shot on an ARRI Alexa with a 24mm wide lens, deep depth of field, flat bright overcast sea-daylight as the key, volumetric harbor haze, realistic stone and weathered metal, fine skin pores and stray hairs, natural film grain, sharp focus on the awed party with the towering city behind. No text, no watermark, no logo, no modern objects or skyline, no plate armor on the young man (he is in a chain shirt), no glowing magic, no dragon, no wings, no extra or duplicated figures, no distorted hands or faces.

**Character anchors:**
- Gilbert — LoRA `zimg-gilbert` @ 0.8   ·   fallback Z-Image IP-Adapter `seed images/Gilbert/` @ 0.6   ·   lead (chain shirt, agape)
- Charlie — LoRA `zimg-charlie` @ 0.7   ·   fallback `seed images/Charlie/` @ 0.55   ·   center, lute slung, half-knowing the city
- Dossi — LoRA `zimg-dossi` @ 0.7   ·   fallback `seed images/Dossi/` @ 0.55   ·   render grayer than seed
- Oolong — LoRA `zimg-oolong` @ 0.7   ·   fallback `seed images/Oolong/` @ 0.55   ·   skin near-black; plain spellbook
- Skwerker — LoRA `zimg-skwerker-pre-skyreach` @ 0.7   ·   fallback `seed images/Skwerker/` @ 0.5   ·   small/pale, at Charlie's leg
- Aaric — LoRA `zimg-aaric` @ 0.65   ·   fallback `seed images/Aaric/` @ 0.5   ·   background-edge, faint smile

**Camera & light:** 24mm wide, low at the roadside; key = flat bright overcast sea-daylight; harbor haze; deep DOF, the city the dominant mass.

**Z-Image settings:** CFG 1 · 8–12 steps · sampler euler / scheduler simple · 1024×1536 · no negative prompt (exclusions are inline above).

---

### Shot 2 — The inspecting gate   ·   3:2 landscape   ·   1536×1024

**Prompt:**
A long creaking caravan of wagons files in through a great stone gate of Waterdeep under the patient, unhurried eyes of city guards who inspect papers, seals, cargo, and faces with a slowness that feels more threatening than haste. In the queue, the road-worn band waits among merchants: a clean-shaven young human man in his early twenties, short light-brown hair, broad-shouldered in a plain chain shirt under a dusty tunic, a scratched fighter's shield slung at his back; an iron-gray-haired, gray-bearded veteran in dark leather with an old longbow, dark eyes already counting the guards and the exits; a tall red-skinned tiefling with dark back-curving horns and a lute on his shoulder, keeping a small pale colorless kobold half a pace behind him, between the kobold and the street; a guard's hand drifting toward the club at his belt as he eyes the unmastered kobold. Tall walls climb out of frame, banners hanging limp, the harbor's masts crowding the gap beyond the arch. Captured as a still from a live-action epic fantasy film, shot on an ARRI Alexa with a 35mm lens, moderate depth of field, cool flat daylight under the gate-shadow as the key with brighter sky beyond, dust and coal-smoke haze, realistic stone and weathered wood and metal, fine skin pores, natural film grain, sharp focus on the party at the inspection point. No text, no watermark, no logo, no modern objects or clothing, no plate armor on the young man (chain shirt), no glowing magic, no dragon, no wings, no extra or duplicated figures, no distorted hands or faces.

**Character anchors:**
- Gilbert — LoRA `zimg-gilbert` @ 0.8   ·   fallback `seed images/Gilbert/` @ 0.6   ·   lead, chain shirt
- Dossi — LoRA `zimg-dossi` @ 0.7   ·   fallback `seed images/Dossi/` @ 0.55   ·   reading the guards
- Charlie — LoRA `zimg-charlie` @ 0.7   ·   fallback `seed images/Charlie/` @ 0.55   ·   shielding Skwerker, lute slung
- Skwerker — LoRA `zimg-skwerker-pre-skyreach` @ 0.7   ·   fallback `seed images/Skwerker/` @ 0.5   ·   half behind Charlie

**Camera & light:** 35mm, eye-level in the queue; key = cool gate-shadow daylight with brighter sky beyond the arch; dust haze; moderate DOF.

**Z-Image settings:** CFG 1 · 8–12 steps · sampler euler / scheduler simple · 1536×1024 · no negative prompt (exclusions are inline above).

---

### Shot 3 — Looks down as sharply as it looks up   ·   3:2 landscape   ·   1536×1024

**Prompt:**
On a broad swept stone avenue of Waterdeep climbing in bright tiers — market stalls hung with cloth and spice, fountains, statuary, guild banners, a throng of every kind of folk, gulls overhead — a tall powerfully built red-skinned tiefling with deep brick-red skin, dark horns curving back from his brow, dark hair, a lute on his shoulder, moves protectively through the crush with a small pale colorless kobold pressed close against his leg, both hands wrapped around the strap of a little pack. Faces in the crowd turn at the strangers: a child points until a mother drags the small hand down, a fishwife makes a warding sign with two wet fingers, eyes narrow at the unmastered kobold who makes himself smaller at every crossing as if trying to fit inside the tiefling's shadow. The tiefling's chest is covered by his shirt, his expression caught between relief and unease at a city he half-remembers. Wet stone gleams underfoot, the harbor bright at the foot of the street. Captured as a still from a live-action epic fantasy film, shot on an ARRI Alexa with a 35mm lens, moderate depth of field, clear bright sea-light as the key, light city haze, realistic stone and cloth and skin, fine pores and stray hairs, natural film grain, sharp focus on the tiefling and the kobold in the throng. No text, no watermark, no logo, no modern objects or clothing or signage, no plate armor, no glowing magic, no visible chest tattoos, no dragon, no wings, no extra or duplicated figures, no distorted hands or faces.

**Character anchors:**
- Charlie — LoRA `zimg-charlie` @ 0.8   ·   fallback `seed images/Charlie/` @ 0.6   ·   lead, lute slung, marks covered, watchful
- Skwerker — LoRA `zimg-skwerker-pre-skyreach` @ 0.7   ·   fallback `seed images/Skwerker/` @ 0.5   ·   pressed close, overwhelmed, both horns intact

**Camera & light:** 35mm in the avenue, slightly above eye-level for the crowd; key = clear bright sea-light; light haze; moderate DOF.

**Z-Image settings:** CFG 1 · 8–12 steps · sampler euler / scheduler simple · 1536×1024 · no negative prompt (exclusions are inline above).

---

### Shot 4 — Cat thinks yes (hero of the inn)   ·   3:2 landscape   ·   1536×1024

**Prompt:**
In the warm bright common room of an inn — polished brass, lamplight, the smell of hot bread and onions and beeswax — a plump cat asleep by the hearth opens one yellow eye and looks levelly at a small pale colorless kobold with dull scales, large earnest amber eyes, and both horns intact, who has just edged behind the leg of a tall red-skinned tiefling, peering back at the cat with grave suspicion. The tiefling, broad and gentle-faced, dark horns curving back from his brow, a lute on his shoulder, glances down with quiet amusement. Behind them the bright room continues: an approaching brisk innkeeper, a few travelers at clean tables, an iron-gray-haired veteran in dark leather eyeing the spotless floor with open suspicion, a stocky near-black-skinned dwarf in spectacles already measuring the city in his head, a battered spellbook under his arm. Captured as a still from a live-action epic fantasy film, shot on an ARRI Alexa with a 50mm lens, shallow depth of field, warm hearth-and-lamp light as the key with a sharp catchlight in the cat's yellow eye, faint kitchen-steam haze, realistic brass and fur and bread and skin, fine pores and stray hairs, natural film grain, sharp focus on the stand-off between kobold and cat. No text, no watermark, no logo, no modern objects or interior, no cartoon or stylized cat, no plate armor, no glowing magic, no visible chest tattoos, no dragon, no wings, no extra or duplicated figures, no distorted hands or faces.

**Character anchors:**
- Skwerker — LoRA `zimg-skwerker-pre-skyreach` @ 0.75   ·   fallback `seed images/Skwerker/` @ 0.55   ·   lead, half-hidden behind Charlie's leg, suspicious of the cat
- Charlie — LoRA `zimg-charlie` @ 0.7   ·   fallback `seed images/Charlie/` @ 0.55   ·   looking down, gently amused, lute slung
- Dossi — LoRA `zimg-dossi` @ 0.6   ·   fallback `seed images/Dossi/` @ 0.5   ·   background, suspicious of the clean room
- Oolong — LoRA `zimg-oolong` @ 0.6   ·   fallback `seed images/Oolong/` @ 0.5   ·   background, near-black skin, plain spellbook

**Camera & light:** 50mm, low near hearth height; key = warm hearth + lamps; catchlight in the cat's eye; shallow DOF on the kobold-and-cat standoff.

**Z-Image settings:** CFG 1 · 8–12 steps · sampler euler / scheduler simple · 1536×1024 · no negative prompt (exclusions are inline above).

---

### Shot 5 — As many private rooms as you have   ·   3:2 landscape   ·   1536×1024

**Prompt:**
At the foot of a lamplit inn stair, in a hallway smelling of wax and lavender, the road-worn company gathers as the brisk innkeeper counts off keys against his palm. A clean-shaven young human man in his early twenties, short light-brown hair, broad-shouldered in a plain chain shirt under a dusty tunic, has just spoken; an iron-gray-haired, gray-bearded veteran in dark leather gives him a single approving nod, half a wry smile under the beard. Around them: a lean dark-haired scout leaning easily against the wall with folded arms; a stocky near-black-skinned dwarf in round spectacles, a battered plain spellbook tucked under one arm and a heavy purse under the other, looking solemn and visibly eager to spend a fortune; a tall red-skinned tiefling with a lute on his shoulder, a small pale colorless kobold close at his side glancing back toward the common-room door. Warm lamp glow, plain sturdy doors down the hall, dust still in everyone's seams. Captured as a still from a live-action epic fantasy film, shot on an ARRI Alexa with a 35mm lens, moderate depth of field, warm low lamplight as the key, faint haze, realistic wood and leather and worn fabric, fine skin pores and stray hairs, natural film grain, sharp focus on the young man and the veteran's exchanged look. No text, no watermark, no logo, no modern objects or interior, no plate armor on the young man (chain shirt), no gilded book (his spellbook is plain and battered), no glowing magic, no dragon, no wings, no extra or duplicated figures, no distorted hands or faces.

**Character anchors:** (foreground the two leads; the other three are placed in prose, anchored lightly)
- Gilbert — LoRA `zimg-gilbert` @ 0.8   ·   fallback `seed images/Gilbert/` @ 0.6   ·   lead, chain shirt, just spoke
- Dossi — LoRA `zimg-dossi` @ 0.75   ·   fallback `seed images/Dossi/` @ 0.55   ·   lead, approving nod, render grayer than seed
- Oolong — LoRA `zimg-oolong` @ 0.55   ·   fallback `seed images/Oolong/` @ 0.45   ·   background, near-black skin, plain battered spellbook, heavy purse
- Aaric — LoRA `zimg-aaric` @ 0.5   ·   fallback `seed images/Aaric/` @ 0.45   ·   background, easy against the wall, arms folded
- Charlie — LoRA `zimg-charlie` @ 0.5   ·   fallback `seed images/Charlie/` @ 0.45   ·   background, lute slung, Skwerker at his side

**Camera & light:** 35mm at the stair-foot; key = warm low lamplight; moderate DOF on the Gilbert–Dossi exchange (the other three soft in the hall behind).

**Z-Image settings:** CFG 1 · 8–12 steps · sampler euler / scheduler simple · 1536×1024 · no negative prompt (exclusions are inline above).

---

### Shot 6 — His, for the moment   ·   2:3 portrait   ·   1024×1536

**Prompt:**
A clean-shaven young human man in his early twenties — short light-brown hair, fair weather-worn skin, strong-jawed and gravely tired, pale steady eyes, broad-shouldered in a plain chain shirt over a dusty tunic — stands a beat too long in the threshold of a small plain inn room, a road-stained pack still on one shoulder, taking in a thing he is not used to: a real bed under a clean blanket, a basin on a little table, a shuttered window, a peg for his cloak, a chest with a working latch, floor enough to cross without stepping over a sleeping man. His scuffed boots and scratched shield speak of long road; his expression is quiet wonder edged with unease, as if his own quiet were stranger than danger. Outside the shutters the muffled never-quite-silent groan of the city. Captured as a still from a live-action epic fantasy film, shot on an ARRI Alexa with an 85mm lens, shallow depth of field, warm low lamplight from one source as the key with cool dusk seeping through the shutter slats, faint haze, realistic worn leather and linen and weathered metal, fine skin pores and stray hairs, natural film grain, sharp focus on the man's face in the doorway. No text, no watermark, no logo, no modern objects or interior, no plate armor (he is in a chain shirt), no glowing magic, no dragon, no wings, no other figures, no distorted hands or face.

**Character anchors:**
- Gilbert — LoRA `zimg-gilbert` @ 0.85   ·   fallback `seed images/Gilbert/` @ 0.6   ·   lead, sole figure, chain shirt, quiet wonder

**Camera & light:** 85mm, just inside the doorway over his shoulder; key = single warm lamp; cool dusk through shutter slats; shallow DOF on his face.

**Z-Image settings:** CFG 1 · 8–12 steps · sampler euler / scheduler simple · 1024×1536 · no negative prompt (exclusions are inline above).

---

### Shot 7 — Lining the crate for the eggs   ·   2:3 portrait   ·   1024×1536

**Prompt:**
In the lamplit hush of an inn room, a tall powerfully built red-skinned tiefling — deep brick-red skin, dark horns curving back from his brow, dark hair, dark eyes faintly ember-lit in the low light, a lute set aside on the bed behind him, his shirt closed over his chest — kneels and carefully lines a small wooden crate with folded cloth, hands gentle and deliberate, his face grave and protective. A small pale colorless kobold with dull scales, large amber eyes, and both horns intact crouches beside him, watching the crate with anxious fascination as if it might speak. A plain dark cloth bag rests at the tiefling's knee, waiting to go into the padded crate; the eggs themselves are not visible. Captured as a still from a live-action epic fantasy film, shot on an ARRI Alexa with an 85mm lens, shallow depth of field, warm low lamplight as the key with deep surrounding shadow, faint haze, realistic wood and straw and cloth and red skin, fine pores and scale texture, natural film grain, sharp focus on the tiefling's careful hands and grave face. No text, no watermark, no logo, no modern objects or crate, no visible eggs, no visible chest tattoos, no glowing magic, no drawn sword, no Hazirawn, no dragon, no wings, no extra or duplicated figures, no distorted hands or faces.

**Character anchors:**
- Charlie — LoRA `zimg-charlie` @ 0.85   ·   fallback `seed images/Charlie/` @ 0.6   ·   lead, lining the crate, marks covered, lute set aside
- Skwerker — LoRA `zimg-skwerker-pre-skyreach` @ 0.7   ·   fallback `seed images/Skwerker/` @ 0.55   ·   crouched beside, anxious, both horns intact

**Camera & light:** 85mm, low and close on the crate; key = single warm lamp; deep shadow; shallow DOF on Charlie's hands and face.

**Z-Image settings:** CFG 1 · 8–12 steps · sampler euler / scheduler simple · 1024×1536 · no negative prompt (exclusions are inline above).

---

### Shot 8 — The bag changes hands   ·   3:2 landscape   ·   1536×1024

**Prompt:**
Two men exchange a small dark bag in the lamplit hallway of an inn. On one side a lean, sharp-featured human scout with dark tousled wavy collar-length hair falling across his face, light stubble, dark guarded eyes, in dark layered traveling leathers with buckles and a high collar, holds out an unremarkable cloth bag the way one hands over a purse — no flourish — his fingers lingering on its mouth for half a heartbeat. On the other a tall red-skinned tiefling with dark back-curving horns and a lute on his shoulder takes it with both hands, his grave face softening toward thanks, a padded wooden crate waiting open at his feet. A small pale colorless kobold stands close at the tiefling's side, eyes on the bag. The plainness of the bag and the weight of the moment sit oddly together. Captured as a still from a live-action epic fantasy film, shot on an ARRI Alexa with a 50mm lens, shallow depth of field, warm low lamplight as the key, faint haze, realistic leather and worn cloth and red skin, fine pores and stray hairs, natural film grain, sharp focus on the bag passing between their hands. No text, no watermark, no logo, no modern objects, no visible eggs, no visible chest tattoos, no glowing magic, no drawn weapons, no dragon, no wings, no extra or duplicated figures, no distorted hands or faces.

**Character anchors:**
- Aaric — LoRA `zimg-aaric` @ 0.8   ·   fallback `seed images/Aaric/` @ 0.6   ·   lead-left, handing over the bag, fingers lingering
- Charlie — LoRA `zimg-charlie` @ 0.75   ·   fallback `seed images/Charlie/` @ 0.55   ·   right, taking the bag, grateful, lute slung
- Skwerker — LoRA `zimg-skwerker-pre-skyreach` @ 0.65   ·   fallback `seed images/Skwerker/` @ 0.5   ·   close at Charlie's side

**Camera & light:** 50mm, close on the hand-off between two figures; key = warm low lamplight; shallow DOF on the bag and hands.

**Z-Image settings:** CFG 1 · 8–12 steps · sampler euler / scheduler simple · 1536×1024 · no negative prompt (exclusions are inline above).

---

### Shot 9 — Each alone in a crowd   ·   16:9 landscape   ·   1536×864

**Prompt:**
At the door of an inn marked by a sign of a silvered mermaid combing copper hair, the road-worn company steps out into the bright Waterdeep street and divides, each going a different way into the flowing crowd as the inn doors close behind them. To one side a tall red-skinned tiefling with a lute on his shoulder and a small pale colorless kobold at his side carry a padded crate toward the quieter streets; a stocky near-black-skinned dwarf in spectacles, a battered spellbook under his arm, turns toward the older shop-streets; a lean dark-haired scout slips sideways into the throng and is half-gone already; and together down the bright clamor go a clean-shaven young human man in a plain chain shirt, an iron-gray-haired gray-bearded veteran with an old bow, and the crowd swallowing the space between all of them. Wet stone shining, gulls overhead, masts beyond the rooftops. Each of them, for the first time in weeks, alone in a crowd. Captured as a still from a live-action epic fantasy film, shot on an ARRI Alexa with a 35mm lens, moderate depth of field, bright sea-light at the inn door as the key, light city haze, realistic stone and cloak and worn fabric, fine skin pores, natural film grain, sharp focus on the company parting at the door. No text, no watermark, no logo, no modern objects or clothing or street, no plate armor on the young man (chain shirt), no gilded book (the dwarf's is plain), no glowing magic, no dragon, no wings, no extra duplicated principals, no distorted hands or faces.

**Character anchors:**
- Gilbert — LoRA `zimg-gilbert` @ 0.75   ·   fallback `seed images/Gilbert/` @ 0.55   ·   chain shirt, with Dossi
- Dossi — LoRA `zimg-dossi` @ 0.7   ·   fallback `seed images/Dossi/` @ 0.5   ·   old bow, render grayer than seed
- Charlie — LoRA `zimg-charlie` @ 0.7   ·   fallback `seed images/Charlie/` @ 0.5   ·   with Skwerker and the crate, toward quiet streets
- Oolong — LoRA `zimg-oolong` @ 0.65   ·   fallback `seed images/Oolong/` @ 0.5   ·   near-black skin, plain spellbook, toward shop-streets
- Aaric — LoRA `zimg-aaric` @ 0.65   ·   fallback `seed images/Aaric/` @ 0.5   ·   slipping into the crowd
- Skwerker — LoRA `zimg-skwerker-pre-skyreach` @ 0.6   ·   fallback `seed images/Skwerker/` @ 0.5   ·   beside Charlie

**Camera & light:** 35mm at the inn door, slightly elevated to read the dispersing paths; key = bright sea-light; light haze; moderate DOF on the parting.

**Z-Image settings:** CFG 1 · 8–12 steps · sampler euler / scheduler simple · 1536×864 · no negative prompt (exclusions are inline above).
