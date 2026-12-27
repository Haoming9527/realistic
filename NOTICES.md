# Licensing and credits

The [MIT license](LICENSE) covers the original Realistic software and documentation, including the standalone skill and npm installer. Keep the copyright and permission notice with copies or substantial portions. Third-party material retains its own terms. The software license does not grant rights to third-party marks, external references or separately licensed data.

| Distribution | What to retain |
| --- | --- |
| Skill copied into a project | [Skill license](skills/realistic/LICENSE). Check licenses for any assets or libraries you add to a production. |
| npm installer | [Installer license](tools/npm/LICENSE). The installer invokes the separate Skills CLI. |
| Static website | Deploy the entire web directory with its [credits and license](web/credits.txt), both [font licenses](web/fonts/) and the Octicons notice in the HTML. |
| Terrain and derived imagery | Terrain and aerial imagery ©swisstopo. Keep this source credit with publications and downstream distributions. See the [survey terms](https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices) and [reconstruction sources](showcase/mountains/#source-and-reconstruction), including the CC0 cliff texture. |
| Offline Three.js tests | Tests use the Three.js r180 development dependency. Keep the [upstream MIT notice](#threejs) and source comments with copies of the runtime or addons. |
| Benchmark images and records | See [run records](benchmarks/) for the rendered comparisons and their references, and [Night Shift credits](web/credits.txt) for Unreal Engine. Linked photos remain subject to their owners' terms. |

Development dependencies are listed in [package-lock.json](package-lock.json). Check their own license and notice files before redistributing a build that incorporates them. Engine executables, external services and assets acquired separately have their own terms. No endorsement by their creators is implied.

## Three.js

```text
The MIT License

Copyright © 2010-2025 three.js authors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
```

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
