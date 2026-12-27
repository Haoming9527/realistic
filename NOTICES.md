# Licensing and credits

The [MIT license](LICENSE) covers the original Realistic software and documentation, including the standalone skill and npm installer. Keep the copyright and permission notice with copies or substantial portions. Third-party material retains its own terms. The software license does not grant rights to third-party marks, external references or separately licensed data.

| Distribution | What to retain |
| --- | --- |
| Skill copied into a project | [Skill license](skills/realistic/LICENSE). Check licenses for any assets or libraries you add to a production. |
| npm installer | [Installer license](tools/npm/LICENSE). The installer invokes the separate Skills CLI. |
| Static website | Deploy the entire web directory with its [credits and license](web/credits.txt), both [font licenses](web/fonts/) and the Octicons notice in the HTML. |
| Terrain and derived imagery | Terrain and aerial imagery ©swisstopo. Keep this source credit with publications and downstream distributions. See the [survey terms](https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices) and [reconstruction sources](showcase/mountains/#source-and-reconstruction), including the CC0 cliff texture. |
| Offline Three.js tests | The vendored Three.js r180 modules and addons ship with the [upstream MIT notice](tests/vendor/three/LICENSE). Retain the source comments. |
| Benchmark images and records | See [run records](benchmarks/) for the rendered comparisons and their references, and [Night Shift credits](web/credits.txt) for Unreal Engine. Linked photos remain subject to their owners' terms. |

Development dependencies are listed in [package-lock.json](package-lock.json). Check their own license and notice files before redistributing a build that incorporates them. Engine executables, external services and assets acquired separately have their own terms. No endorsement by their creators is implied.

## Inspiration and acknowledgements

I learned a lot from these creators while building Realistic. Their work changed how I test lighting and how I plan for the cost of rendering a large scene. It takes time to figure these things out, and even more time to explain them so others can follow along. Thank you for sharing what worked, what went wrong and how you solved it.

### Photorealism and world building

- [Building a photorealistic browser game with GPT-6.3 Astra](https://developers.openai.com/blog/building-afterlight-with-astra) — Thomas Ricouard, OpenAI
- [Getting started with photorealism in a custom engine](https://x.com/Dimillian/status/2132153148768985162) — @Dimillian
- [GPT-6.3 Astra Builds Worlds Now](https://x.com/woodxbt/status/2132507125611893195) — @woodxbt
- [Real-time rendering and game development vocabulary](https://x.com/ziwenxu_/status/2132028116604178724) — @ziwenxu_

### Cinematic production and rendering

- [Reconstructing the Old Summer Palace with GPT-6.3 Astra](https://x.com/Khazix0918/status/2133770464149623120) — @Khazix0918
- [How to Make 3D in Blender With Claude](https://x.com/semichenkko/status/2125607927939551327) — @semichenkko
- [How to Turn GPT-6.3 Astra Into a Motion Studio](https://x.com/slash1sol/status/2132187700958572639) — @slash1sol
- [4K cinematic rendering and cloud-based ray tracing](https://x.com/TuyetloanP81840/status/2132445408731521029) — @TuyetloanP81840

### Interactive experience

- [Afterlight — Piscine des Ormes](https://afterlight-piscine-des-ormes.openai.chatgpt.site/) — Thomas Ricouard
