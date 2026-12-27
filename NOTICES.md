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
