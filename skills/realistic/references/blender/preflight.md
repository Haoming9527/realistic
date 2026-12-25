# Check Blender before scripting

Run the intended Blender executable from your project. Export `R` as the path to the installed `realistic` directory. To inspect a saved scene, insert `shot.blend` after `--disable-autoexec`.

```sh
blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 2 -P "$R/scripts/preflight.py" -- --sockets
```

Use the reported Principled input names. Assign one number for `VALUE`, three for `VECTOR` and four for `RGBA`. Omit `-- --sockets` to skip the list.

`modules_found` checks discovery without importing. `null` means unknown. The Cycles device and denoising switch are settings. OpenImageDenoise build support is separate. Preserve locked settings and verify actual use in the next permitted render log. This check never edits, renders or probes GPUs.
