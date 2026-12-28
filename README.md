![FidgetVault](docs/cover.webp)

A fidget spinner game for the browser and the phone. One HTML file, no build step, no connection needed.

**[Play it now](https://enesbv.github.io/fgvault/)**

<p align="center">
  <img src="docs/play.webp" width="260" alt="Launching a spinner at bearings and magnets">
</p>

## Four ways to play

<table>
  <tr>
    <td width="25%" valign="top" align="center"><img src="docs/vault.webp" alt="Vault"><br><b>Vault</b><br>Launch the spinner at bearings and magnets. Every fifth layer is a door.</td>
    <td width="25%" valign="top" align="center"><img src="docs/blitz.webp" alt="Blitz"><br><b>Blitz</b><br>45 seconds. Chain hits for a higher score.</td>
    <td width="25%" valign="top" align="center"><img src="docs/zen.webp" alt="Zen"><br><b>Zen</b><br>Just spin, or click a pocket EDC.</td>
    <td width="25%" valign="top" align="center"><img src="docs/build.webp" alt="Build"><br><b>Build</b><br>Swap what is on your fidget and in it.</td>
  </tr>
</table>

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
