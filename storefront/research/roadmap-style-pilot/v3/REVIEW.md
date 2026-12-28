# Independent blinded V3 comparison

Review only `blind-packet.json`; do not open key, results, metrics, ranking rules, or pre-test-repair folder until judgments and blind preference are frozen. The arms compare two frozen rule versions, randomized independently per task. The 80 seeds are disjoint from the two previous 80-seed evaluations, with 70 root-stratified adult seeds and 10 specialist controls.

For each offered item, independently rate:
1. Plausibly complementary outfit item for the exact seed: yes/no/uncertain, with source evidence and reason.
2. Evident incompatibility, especially category, age, specialist/maternity/petite, use/footwear, cold vs warm construction, indoor/outdoor or belt attachment: yes/no/uncertain. An exact literal cue confirms what description says, not user size, performance, or real-world fit.
3. Textually supported styling cue vs ambiguous vs incorrect. No asserted event, visual color match, verified physical fit or actual running suitability from nominal color/“trainers” alone.
4. Slate quality as a set or useful alternative outfit components. Choose A/B/tie/neither. Smaller/abstaining slates can be better if the other arm makes an unsupported pairing. Distinguish appropriate no-output from lost useful coverage. For footwear/bags/accessories, one-piece and top+bottom can represent different outfit ideas, not necessarily items to wear simultaneously.
5. Record visual view status and whether actual article-color visual identity was verified; photo path IDs alone are not visual proof.

Use one standard across arms; report per-item support/uncertainty, slate-level preferences, appropriate specialist abstentions and unnecessary abstentions separately. No numerical shopper lift, customer preference, or human quality claim from one AI reviewer. Freeze judgments hash before unblinding. Don't tune based on this heldout packet and call it a fresh validation afterward.
