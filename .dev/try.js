// __try(layer, tray): plays the game on the hand-cranked clock from a given vault layer (see stepper.js).
window.__try = (layer, tray) => {
  localStorage.fv_mode = 'vault'; localStorage.fv_vault_layer = String(layer); localStorage.fv_tray = tray;
  setTimeout(() => __crank('index.html?dev=1'), 30);
};
