# Fidget

A fidget spinner game for the browser. One HTML file, no build step.

- **Vault**: launch the spinner at bearings and magnets to clear layers
- **Blitz**: score as much as you can before the clock runs out
- **Zen**: just spin
- **Build**: customise the spinners and pocket EDCs you own: metal, colour, button, bearing, lube, magnets, clicks

## Run it

```
python -m http.server 5188
```

Then open http://localhost:5188.

`.dev/` holds the play-test scripts.

The bearings, buttons and the insides of the pocket EDCs are Blender renders (`assets/render/`). `.dev/render/` holds the scripts that make them, in this order, with any work folder:

```
python .dev/render/prep.py work
node .dev/render/stones.js work
blender -b --factory-startup -P .dev/render/scene.py -- work
python .dev/render/pack.py work
```
