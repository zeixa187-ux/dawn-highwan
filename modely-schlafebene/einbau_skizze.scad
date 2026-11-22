// Nur zur Veranschaulichung: Querschnitt Unterflurfach-Kante + Reiter + angehobene Bodenplatte
include <modely_bodenheber.scad>
teil = "keins";
// Auto-Karosserie (grau): Wand + Auflagekante + Fach
color("gray") {
    translate([-10, -15, -80]) cube([reiter_laenge + 20, 15, 120]);        // Seitenwand
    translate([-10, 0, -30]) cube([reiter_laenge + 20, kante_breite, 30]); // Auflagekante
    translate([-10, kante_breite, -80]) cube([reiter_laenge + 20, 120, 5]); // Fachboden
}
// Reiter (blau)
color("royalblue") translate([0, spiel/2, 0]) reiter();
// Mittelstütze (orange) + Gewindestange
color("orange") translate([reiter_laenge/2, kante_breite + 90, -75]) stuetze_fuss();
color("silver") translate([reiter_laenge/2, kante_breite + 90, -70]) cylinder(d = 8, h = 70 + hoehe - 18);
color("orange") translate([reiter_laenge/2, kante_breite + 90, hoehe - 4]) stuetze_kopf();
// Originale Bodenplatte (beige, transparent), jetzt um "hoehe" angehoben
color("burlywood", 0.6) translate([-10, 0, hoehe]) cube([reiter_laenge + 20, 140, 8]);
// Matratze
color("white", 0.5) translate([-10, 0, hoehe + 8]) cube([reiter_laenge + 20, 140, 40]);
