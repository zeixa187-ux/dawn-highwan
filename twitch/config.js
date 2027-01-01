// Hier alle Texte ändern. Danach in OBS bei der Browserquelle
// "Cache der aktuellen Seite aktualisieren" klicken.
window.HW = {
  url: "highwans.com",
  countdownMinuten: 10,          // Startbildschirm. 0 = kein Countdown

  start: { zeile: "Willkommen im Club", titel: "Gleich",  gold: "geht's los.", danach: "Jetzt" },
  pause: { zeile: "Nicht weggehen",     titel: "Kurze",   gold: "Pause." },
  ende:  { zeile: "Bis zum nächsten Stream", titel: "Danke fürs", gold: "Einschalten." },
  chat:  { zeile: "Heute im Stream",    titel: "Just",    gold: "Chatting." },

  // Szene "kamera.html": Kamera im Vollbild
  event: { text: "Hash Release Event", datum: "15.–17.01." },   // text: "" blendet die Leiste aus
  zaehler: {
    offenText: "Dabs zu vernichten", offen: 27,                 // Startwerte
    fertigText: "Dabs vernichtet",   fertig: 0,
    kanal: "",              // dein Twitch-Name, z. B. "meinkanal". Dann zählen Mods per Chat:
    befehl: "!dab"          // !dab = einer vernichtet, !dab +5 = fünf kommen dazu, !dab reset
  },

  // Position der Kamera im Spiel:
  // "unten-links", "unten-rechts", "oben-links", "oben-rechts"
  kamera: "unten-links"
};
