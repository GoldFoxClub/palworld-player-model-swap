# Palworld Player Model Swap Pipeline

**English** | [中文](README.md)

Turn an arbitrary external character model (MMD/PMX, a Blender sculpt, etc.) into a working "female player replacement" mod for *Palworld* — a reproducible path from model file to a `.pak`.

> This repo contains **the pipeline code and documentation only**. No game assets, no third-party character models, no textures. See §9.

---

## 1. What it does

Swapping the player model is easy to describe and hard to get right: Palworld only accepts its own **65-bone skeleton**, and your model differs from it in almost every respect — bone names, hierarchy, bone orientation, joint lengths, rest pose.

| | Input | Output |
|---|---|---|
| Scope | An A-pose character model (e.g. an MMD PMX imported into Blender) + the game's vanilla female body skeleton data | A ~66 MB `.pak` that replaces the female player when dropped into `Pal\Content\Paks\~Mods\` |
| Not covered | Outfit assembly, face swapping, male players, partial/garment-only swaps, and licensing — whether you may use a model is your own responsibility |

Field-tested: it produced two Steam Workshop items (old approach `3858351542`, skeleton-baseline version `3859369422`), verified across idle, run, weapon-hold, petting, fist-clench and swing animations.

---

## 2. How it works

In one sentence: **reshape the foreign model into the game's skeleton — do not stretch the game skeleton to fit the model.**

The game side is fixed: animation curves drive the vanilla 65 bones, weapons are attached to the `hand` bone socket, and body scale, camera height and collision are all authored for the vanilla body. So the only thing that can move is our mesh. The pipeline has four layers:

### ① Bone name remapping

MMD bone names (`上半身`, `ひじ`, `手首`, `人指１`, …) map to Palworld bone names (`spine_01`, `lowerarm`, `hand`, `index_01`, …), with side suffixes `.L/.R` → `_l/_r`. Unmapped bones (hair physics, skirt, finger-corrective bones) are not dropped — their weights merge into the nearest mapped ancestor; otherwise the skin develops holes. Full table: `BONE_MAP` in `blender/build_pal_v13.py`.

### ② The rest pose must actually be baked into a T-pose

Foreign models are usually in an **A-pose** (arms hanging); the game skeleton is a **T-pose** (arms horizontal). If only the skeleton is posed to T while the mesh still hangs in A, the game animates a bent arm over a hanging mesh and the difference explodes into "arm flung behind the back, forearm and fingers stretched into strips" — the classic failure on this path.

> **The gotcha**: `bpy.ops.object.modifier_apply` on a mesh **with shape keys fails with an error but the script keeps going** (`Modifier cannot be applied to a mesh with shape keys`). You end up with a raised skeleton and a hanging mesh, while the log merely looks like "one error happened". We burned a dozen versions on this.
>
> The current approach bakes the pose with **manual LBS**: per vertex, weighted by bone weights, `DELTA = pose.matrix @ rest.matrix_local.inverted()`, written straight into vertex coordinates — no modifier evaluation involved.

### ③ Match joints by measurement, not by eyeballing scale

- After building the 65-bone skeleton, every bone's **head is translated to the exact joint position from the vanilla `.glb`** (bone orientation/roll keeps the game asset convention). This is a table lookup, not a fit.
- A least-squares fit over 14 upper-body joints yields a uniform scale `s ≈ 1.0399` and offset `t = (0, 0.009, −0.153)`, applied to the mesh; the 6 leg/foot bones are then fitted per-vertex.
- **The pivots of the 32 hand bones (`hand` + 3 phalanges × 4 fingers + 3 thumb bones, both sides) are moved back to the model's own joints.** Reason: the vanilla wrist → first phalanx is ~115.6 mm while a foreign model is often ~70 mm — a 4 cm gap. Leaving the pivot at the game position makes fingers stretch the moment a fist is clenched.

### ④ UE side: import → materials → cook → skeleton patch → pack

Blender bone roll and UE asset conventions disagree; importing directly yields "animation plays, body twists out of place". Hence a **post-cook patch**: for every mesh, `RefSkeleton` local rotations are replaced with the vanilla values while local translations are recomputed to keep world positions. Then the assets are packed. Details in `docs/PIPELINE.md`.

---

## 3. Two approaches (which one to pick)

| | Path A: uniform scale (old) | Path B: skeleton baseline (current) |
|---|---|---|
| Joint positions | built from JSON only, never backfilled | backfilled from the vanilla `.glb` |
| Rest pose | baked via `modifier_apply` | baked via manual LBS |
| Hand bones | vanilla finger lengths | pivots moved to the model's own joints |
| Appearance | slimmer, closer to the original proportions | **~14% shorter, shorter legs** |
| Animation | arm tearing in specific actions | idle / run / weapon-hold / pet / clench / swing all correct |

Path B is the default here (`blender/build_pal_v13.py`). Why Path A fails is documented in `docs/PIPELINE.md` §2 as a negative reference.

**Trade-off**: correctness of animation beats fidelity of height. Being shorter reads in-game as a slightly higher camera and a cuter proportion; it affects no interaction.

---

## 4. Requirements

| Item | Requirement | Notes |
|---|---|---|
| OS | Windows 10/11 x64 | Windows-only toolchain throughout |
| Blender | **4.5.x** (authored on 4.5.9) | 3.x armature/pose API differs; scripts are not adapted |
| Unreal Engine | **5.1** | Must match the game's current major version; driven headlessly via `UnrealEditor-Cmd.exe` |
| UE project | an empty project (e.g. `Pal.uproject`) with the built-in Python plugin | only used to cook your assets |
| Python | 3.9+ (UE's bundled Python is fine) | the `tools/` pak utilities have no third-party dependencies |
| Game | Steam copy of *Palworld* | used to extract the vanilla skeleton and to test |
| Extraction tool (**only when the game updates its skeleton**) | .NET 10 SDK + CUE4Parse | source and rebuild notes in `tools/dump_pak_Program.cs`, `tools/dump_pak_README.md` |
| Publishing (optional) | Palworld Mod Uploader (ships with Steam) | GUI only, no CLI; see `uploader/README.md` |

If you only change a model on an existing setup (same game version), you do **not** need the extraction tool: the vanilla `SK_Player_Female.glb` (65 bones) and `pal_skeleton.json` are long-lived inputs.

Disk budget reference: UE 5.1 + empty project ≈ 40 GB, Blender ≈ 1 GB, one cook output ≈ 0.5 GB.

---

## 5. Quick start (seven steps)

First follow `docs/PATHS.md` and replace the author's absolute paths. Placeholders: `%WORK%` (working root), `%UE%` (engine), `%PROJ%` (project), `%BLENDER%`.

```powershell
# 0) Prep: strip all shape keys from the source model; make sure the main mesh has no stray bones

# 1) Blender: bone mapping + 65-bone skeleton + joint table + manual LBS to T-pose + hand pivots
& "%BLENDER%" -b --python %WORK%\blender\build_pal_v13.py
#    expect: delta bones 30~40 / hand-finger pivots -> ours: 32 / hand z differs before vs after bake

# 2) Blender: export centimetre FBX (plus empty head/hair dummies)
& "%BLENDER%" -b --python %WORK%\blender\export_cm.py

# 3) UE: headless import + materials + all outfit tiers + NeverStream textures
& "%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%PROJ%\Pal.uproject" -run=pythonscript -script=%WORK%\ue\run_all_headless.py -unattended -nopause -nosplash -stdout
#    expect: Success - 0 error(s); 36 "Not valid bind pose ... Recreating bind pose succeeded" warnings are normal

# 4) UE: cook
& "%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%PROJ%\Pal.uproject" -run=cook -TargetPlatform=Windows -cookall -unattended -nopause -nosplash -stdout
#    expect: Success - 0 error(s); 120 uassets under Cooked

# 5) Skeleton patch (restore vanilla local rotations in the cooked RefSkeleton)
python %WORK%\tools\patch_cooked_skel.py
#    expect: [patch] 102/102 meshes processed

# 6) Pack the .pak (Oodle, excludes Skeleton and Body)
python %WORK%\tools\build_mod_pak.py
#    expect: OK ... ~66 MB

# 7) In-game check: local ~Mods only, run all six action types
Copy-Item %WORK%\build\*_P.pak "C:\steam\steamapps\common\Palworld\Pal\Content\Paks\~Mods\" -Force
```

Per-step acceptance criteria and why the order matters: `docs/PIPELINE.md`.

---

## 6. Layout

```
blender/    build_pal_v13.py   Path B core: mapping, skeleton build, joint table, manual LBS, hand pivots
            export_cm.py       centimetre FBX export incl. head/hair dummies
ue/         run_all_headless.py runs 00→07 headlessly
            tx_config.py       asset destinations, 9 material slots, textures, render flags, CSV paths
            00…07              folders / import+materials / duplicate tiers / label / clean / NeverStream
            csv/               asset lists for every outfit tier
tools/      patch_cooked_skel.py  post-cook skeleton patch
            build_mod_pak.py      pak builder
            cmp_pak_skel.py       compare RefSkeleton between two paks
            ue_namemap.py         NameMap reader for cooked uassets
            dump_pak_*            extraction tool source + rebuild notes (game-update only)
diag/       diag_apply.py / diag_fingerlen.py / diag_armpos2.py  three diagnostics
uploader/   Steam Workshop publishing steps and pitfalls
docs/       PIPELINE.md, PATHS.md, TROUBLESHOOTING.md
```

The three diagnostics: `diag_apply.py` demonstrates that `modifier_apply` fails on meshes with shape keys; `diag_fingerlen.py` measures wrist→first-phalanx length to decide whether hand pivots need moving; `diag_armpos2.py` measures the hand vertex centroid distance to the `hand` bone to check whether mesh and bones actually coincide.

---

## 7. Pitfalls (read this table first)

| Symptom | Root cause | Fix |
|---|---|---|
| Arm flung behind the back / forearm and fingers stretched | Rest pose never truly baked to T (silent `modifier_apply` failure with shape keys) | Strip shape keys, bake with manual LBS |
| Fingers stretch the moment a fist is clenched | Vanilla fingers are ~4 cm longer; pivots kept at game values | Move the 32 hand bone pivots to the model's own joints |
| Body twists out of place, animation amplitude off | Blender bone roll ≠ UE asset convention | Run the post-cook skeleton patch |
| Whole model turns into a checkerboard | Material lacks `used_with_skeletal_mesh`; no GPUSkin data cooked | Enable it, re-import, re-cook |
| A blob of vanilla hair on the head | Only the outfit was swapped; Head/Hair not overridden | Use the empty head/hair dummies from `export_cm.py` |
| Game crashes, or vanilla characters break too | The pak contains `Skeleton` or `Player\Body` | Pack only Outfit / Head / Hair / ModelMaterials |
| Model is 100× too big or coin-sized | Centimetre/metre conversion applied twice or skipped | Export at cm (geometry ×100), don't scale again on import |
| A stage "errors" yet the log only shows warnings | Many failures print an error and continue | Check each stage's acceptance criteria, not just the last line |

Symptom-driven troubleshooting: `docs/TROUBLESHOOTING.md`.

---

## 8. Known issues (stated plainly)

**Holding a weapon, the hand is slightly misaligned with the grip; minor clipping in close-ups.**

Cause: weapons are attached to the `hand` bone socket with an offset authored for the vanilla, larger hand. Ours is ~4 cm shorter, so the grip point falls outside the palm, and the finger envelope is smaller than the handle diameter. A pak can only change the **rest** position/orientation of bones — it cannot apply "only during weapon-hold animations" — so any adjustment also changes idle, petting and run poses.

**It does not affect play; fixing it may introduce bigger bugs, so it was left alone.** The five candidate fixes (ordered by risk) and the reasons they were not attempted are documented at the end of `docs/TROUBLESHOOTING.md`.

Other known limitations: the character is ~14% shorter than vanilla (inherent to Path B); female player only; male players and NPCs are out of scope.

---

## 9. What is not here (copyright)

Not included:

- any *Palworld* game assets (skeleton glb, textures, uassets, paks);
- any third-party character models, textures or PMX files;
- any published mod package.

Extract those from your own game installation (see `tools/`), and respect the game's and the model's own license terms. The `csv/` files are plain asset-path manifests (text identifiers only), not asset content.

If you publish a mod built with this pipeline, verify that your source model permits modification and redistribution.

---

## 10. License

Code and documentation under **MIT** (see `LICENSE`). Models and mods produced with this pipeline remain under their respective authors' rights.
