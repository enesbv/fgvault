![FidgetVault](docs/cover.webp)

A fidget spinner game for the browser and the phone. One HTML file, no build step, no connection needed.

<p align="center">
  <img src="docs/play.webp" width="260" alt="Launching a spinner at bearings and magnets">
</p>

## Four ways to play

| Vault | Blitz | Zen | Build |
|:---:|:---:|:---:|:---:|
| <img src="docs/vault.webp" width="190" alt="Vault"> | <img src="docs/blitz.webp" width="190" alt="Blitz"> | <img src="docs/zen.webp" width="190" alt="Zen"> | <img src="docs/build.webp" width="190" alt="Build"> |
| Launch the spinner at bearings and magnets. Every fifth layer is a door. | 45 seconds. Chain hits for a higher score. | Just spin, or click a pocket EDC. | Swap what is on your fidget and in it. |

## Made for people who own a few

- **Real fidgets**: spinners, sliders, coins and stacks, cut from product photos
- **Real parts**: bearings, balls, lube, magnets, contact plates, metals and finishes, and each one changes the weight, spin time, launch and noise
- **Sound from the parts**: nothing is a recording; bearing, body and clicks are synthesised from what you fitted
- **Upkeep**: bearings collect dust and need a wash

<p align="center">
  <img src="docs/light.webp" width="220" alt="The light tray">
  &nbsp;&nbsp;
  <img src="docs/drawer.webp" width="220" alt="The collection">
</p>

## Run it

```
python -m http.server 5188
```

Then open http://localhost:5188.

## Controls

| | Touch or mouse | Keyboard |
|---|---|---|
| Spin | Swipe around the edge | |
| Launch | Pull the centre back, release | |
| Shake | Shake the phone | `R` |
| Blow | Microphone button | `F` |
| Tilt | Tilt the phone, or the tilt pad | `W` `A` `S` `D` |

## Behind the scenes

`.dev/` holds the play-test scripts.

The targets, bearings, buttons and the insides of the pocket EDCs are Blender renders (`assets/render/`). `.dev/render/` holds the scripts that make them, in this order, with any work folder:

```
python .dev/render/prep.py work
node .dev/render/stones.js work
blender -b --factory-startup -P .dev/render/scene.py -- work
python .dev/render/pack.py work
```

The fonts are Poppins and JetBrains Mono, both under the SIL Open Font License (`assets/fonts/`).
