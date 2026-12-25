# Check Blender before scripting

Run the intended Blender executable from your project. If `blender` is unavailable on the command path, use the installed executable, such as `blender.exe` on Windows or the `Contents/MacOS/Blender` executable inside the macOS app. Set the environment variable `R` to the installed `realistic` directory before starting Blender. To inspect a saved scene, insert `shot.blend` after `--disable-autoexec`.

```sh
blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 2 -P "$R/scripts/preflight.py" -- --sockets
```

In PowerShell, with the executable path in `$Blender` and the skill path in `$env:R`, use

```powershell
& $Blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 2 -P (Join-Path $env:R 'scripts/preflight.py') -- --sockets
```

Use the reported Principled input names. Assign one number for `VALUE`, three for `VECTOR` and four for `RGBA`. Omit `-- --sockets` to skip the list.

`modules_found` checks discovery without importing. `null` means unknown. The Cycles device and denoising switch are settings. OpenImageDenoise build support is separate. Preserve locked settings and verify actual use in the next permitted render log. This check never edits, renders or probes GPUs.
