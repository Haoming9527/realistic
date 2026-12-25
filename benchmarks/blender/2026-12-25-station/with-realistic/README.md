# With Realistic

**[Read the timestamped Codex messages](https://gist.github.com/Haoming9527/60df11887de959f3281bcbb06810695e#file-02-with-realistic-md)**

[Original image](Departure.png) · [Input](input.json) · [Codex diagnostics](https://gist.github.com/Haoming9527/60df11887de959f3281bcbb06810695e#file-with-realistic-codex-diagnostics-jsonl) · [Filtered events](https://gist.github.com/Haoming9527/60df11887de959f3281bcbb06810695e#file-with-realistic-events-jsonl) · [Blender settings](settings.json) · [Result](result.json)

The session completed in **14m 10s**. It received the same one-line text as the baseline, plus a separate native skill selection. It used Realistic’s Blender geometry helpers and delegated the locomotive, coaches, clock and luggage to four workers.

The final `Dawn.blend` uses a 24 mm camera and up to 96 adaptive samples. The delivered PNG is 1152 × 698. We reopened the project and measured both hands on the clock face. The hour hand points 189° clockwise from twelve and the minute hand points 108°.

## Production reviews

Four fresh reviewers each evaluated one finished candidate. All four called it CGI. These are the main observations and the builder’s responses.

| Round | What the reviewer saw | What happened next |
| --- | --- | --- |
| 1 | Speckled steam broke the roof lines. The platform had regular gaps, the distance looked empty, the leather was mottled and the windows were dark. | The builder closed gaps, added a railing and pitched roofs, adjusted the luggage and furnished the compartments. A 108-sample render ended early. The next complete frame used up to 55 samples. |
| 2 | The wheels disappeared in shadow, steam separated from the chimney, and the new skyline weakened the reflected sunrise. The windows and cases still looked repetitive. | The builder adjusted steam, sunlight and lighting near the running gear. A bright patch appeared on the running board. Reducing the added light removed it. |
| 3 | The sunrise reflection returned. Wheels were still hard to read, glazing looked opaque, wet patches crossed joints and the two cases looked alike. Fine roof lines still broke up. | The builder changed glazing and compartment lighting, detailed the linkage, revised surface roughness and gave the small case clasps. It raised the sample ceiling to 96. |
| 4 | The windows showed seat backs and the cases were easier to distinguish. The wheel assembly, broad wet patches, continuous carriage highlight, luggage hardware and grain around the steam still looked synthetic. | The session submitted this frame with the realism review unresolved. |

**Completion and visual approval are separate.** The builder ended the session before a reviewer passed the image. The [later comparison](../review.md) measures relative preference only.
