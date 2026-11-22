// =====================================================================
//  Tesla Model Y – Kofferraumboden-Heber (Schlafebene)
//  Parametrisch: Werte unten an DEIN Auto anpassen, dann F6 + STL-Export.
//  Material: PETG / ASA (kein PLA!), 4 Wände, 40 % Gyroid, ohne Stützen.
// =====================================================================

/* [Welches Teil?] */
teil = "reiter"; // [reiter, distanzplatte, stift, stuetze_fuss, stuetze_kopf, alles, platte1, platte2]

/* [Reiter – sitzt auf der Auflagekante des Unterflurfachs] */
// Breite der Auflagekante, auf der die Bodenplatte liegt (mm)
kante_breite   = 18;
// Wie tief die Nase in das Fach hinunterragt (mm) – nicht tiefer als die Kante hoch ist
nase_tiefe     = 12;
// Dicke der Nase (mm)
nase_dicke     = 4;
// Länge des Reiters entlang der Kante (mm)
reiter_laenge  = 70;
// Anhebung = gemessener Höhenunterschied (mm)
hoehe          = 30;
// Keilwinkel entlang der Reiterlänge (°), 0 = flach
keil_winkel    = 0;

/* [Distanzplatte – zum Feinjustieren auf den Reiter stecken] */
platte_dicke   = 5;

/* [Mittelstütze – steht im Unterflurfach, M8-Gewindestange] */
fuss_d         = 70;
kopf_d         = 90;
teller_h       = 12;
// M8: Schlüsselweite der Mutter + Spiel
mutter_sw      = 13.4;
mutter_h       = 6.8;
loch_d         = 8.6;

/* [Hidden] */
$fn = 64;
spiel = 0.4;             // Passungsspiel auf der Kante
pin_d = 5; pin_h = 3;    // Steckzapfen
breite = kante_breite - spiel;
zusatz = reiter_laenge * tan(keil_winkel);

module pins(z0) {
    for (x = [reiter_laenge*0.25, reiter_laenge*0.75])
        translate([x, breite/2, z0]) cylinder(d = pin_d, h = pin_h);
}
module pin_loecher(z0) {
    for (x = [reiter_laenge*0.25, reiter_laenge*0.75])
        translate([x, breite/2, z0 - pin_h - 0.5]) cylinder(d = pin_d + 0.5, h = pin_h + 0.6);
}

// Reiter: Körper auf der Kante + Nase, die innen am Fach runtergeht (verhindert Rutschen)
module reiter() {
    difference() {
        union() {
            // Körper, oben optional keilförmig
            hull() {
                cube([reiter_laenge, breite, 0.01]);
                translate([0, 0, hoehe - 0.01]) cube([0.01, breite, 0.01]);
                translate([reiter_laenge - 0.01, 0, hoehe + zusatz - 0.01]) cube([0.01, breite, 0.01]);
            }
            // Nase (Richtung Fach-Innenseite = +Y)
            hull() {
                translate([0, breite, -nase_tiefe + 2]) cube([reiter_laenge, nase_dicke, nase_tiefe + min(hoehe, hoehe + zusatz) - 2]);
                translate([0, breite, -nase_tiefe]) cube([reiter_laenge, 0.01, 2]);
            }
        }
        if (keil_winkel == 0) pin_loecher(hoehe);
    }
}

// Distanzplatte mit Durchgangslöchern; mit den Stiften (Teil "stift") auf den Reiter stecken
module distanzplatte() {
    difference() {
        cube([reiter_laenge, breite, platte_dicke]);
        for (x = [reiter_laenge*0.25, reiter_laenge*0.75])
            translate([x, breite/2, -1]) cylinder(d = pin_d + 0.5, h = platte_dicke + 2);
    }
}
// Verbindungsstift (2 pro Reiter), Länge = Reiterloch + Platten
module stift() cylinder(d = pin_d, h = pin_h + platte_dicke + 2);

module hex(sw, h) cylinder(d = sw / cos(30), h = h, $fn = 6);

// Fuß: Mutter von oben eingelegt, Stange wird eingeschraubt
module stuetze_fuss() {
    difference() {
        union() {
            cylinder(d = fuss_d, h = 4);
            cylinder(d1 = fuss_d * 0.55, d2 = 26, h = teller_h + 6);
        }
        translate([0,0,-1]) cylinder(d = loch_d, h = 100);
        translate([0,0,teller_h + 6 - mutter_h]) hex(mutter_sw, mutter_h + 1);
    }
}

// Kopf: Mutter von unten gefangen, Sackloch -> Kopf drehen = Höhe verstellen
module stuetze_kopf() {
    difference() {
        union() {
            cylinder(d = kopf_d, h = 4);
            translate([0,0,-teller_h]) cylinder(d1 = 26, d2 = kopf_d * 0.6, h = teller_h);
        }
        translate([0,0,-teller_h - 1]) hex(mutter_sw, mutter_h + 1);
        translate([0,0,-teller_h - 1]) cylinder(d = loch_d, h = teller_h + 2); // Sackloch, oben geschlossen
    }
}

// Druckausrichtung: alles flach auf dem Bett
if (teil == "reiter" || teil == "alles")
    // stehend auf der Stirnseite: Schichten liegen parallel zur Last -> stabil, keine Stützen
    translate([0, 0, reiter_laenge]) rotate([0, 90, 0]) reiter();
if (teil == "distanzplatte" || teil == "alles")
    translate([0, -60, 0]) distanzplatte();
if (teil == "stift" || teil == "alles")
    for (i = [0:1]) translate([-20 - i*10, -40, 0]) stift();
if (teil == "stuetze_fuss" || teil == "alles")
    translate([reiter_laenge + 60, 0, 0]) stuetze_fuss();
if (teil == "stuetze_kopf" || teil == "alles")
    translate([reiter_laenge + 60, 110, 4]) rotate([180,0,0]) stuetze_kopf();

// ---------- Fertige Druckplatten für 256 x 256 mm (Bambu Lab X2D) ----------
module reiter_stehend() translate([nase_tiefe, 0, reiter_laenge]) rotate([0, 90, 0]) reiter();
// Platte 1: 8 Reiter, 16 Stifte, 4 Distanzplatten
if (teil == "platte1") {
    for (i = [0:3], j = [0:1]) translate([10 + i*58, 10 + j*40, 0]) reiter_stehend();
    for (i = [0:15]) translate([15 + i*13, 100, 0]) stift();
    for (i = [0:1], j = [0:1]) translate([10 + i*90, 120 + j*30, 0]) distanzplatte();
}
// Platte 2: Mittelstützen (2 x Fuß, 2 x Kopf)
if (teil == "platte2") {
    for (i = [0:1]) translate([60 + i*110, 60, 4]) rotate([180,0,0]) stuetze_kopf();
    for (i = [0:1]) translate([60 + i*110, 175, 0]) stuetze_fuss();
}
